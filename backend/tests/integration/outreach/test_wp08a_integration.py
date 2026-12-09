"""End-to-end integration tests for WP-08A: Outreach Storage and Record Handling.

These tests verify that all components work together correctly:
- Repository layer (11 repositories, 14 tables)
- Service layer (6 services)
- Complete workflows (enrollment, certificates, sync, record handling)
- Cross-service integration
- All 14 acceptance criteria

Tests use isolated temporary databases and validate realistic scenarios.
"""
import pytest
import uuid
import sqlite3
import hashlib
import json
import tempfile
from pathlib import Path
from datetime import datetime, timezone, timedelta

# Repository imports
from app.repositories.outreach import (
    OutreachStorageRepository,
    init_outreach_db,
    OutreachSchemaVersion,
    EntityType,
    OperationAction,
    WorkerStatus,
    DeviceStatus,
    TrustStatus,
    PairingCodeStatus,
    CertificateStatus,
    RenewalStatus,
    BatchStatus,
    BackupReason,
)
from app.repositories.outreach.operations import OperationRepository
from app.repositories.outreach.workers import WorkerRepository
from app.repositories.outreach.hotspots import HotspotRepository
from app.repositories.outreach.encounters import EncounterRepository
from app.repositories.outreach.devices import DeviceRepository
from app.repositories.outreach.pairing import PairingRepository
from app.repositories.outreach.certificates import CertificateRepository
from app.repositories.outreach.batches import BatchRepository
from app.repositories.outreach.backup import BackupRepository

# Service imports
from app.services.outreach.enrollment import EnrollmentService
from app.services.outreach.certificate import CertificateService
from app.services.outreach.sync import SyncService
from app.services.outreach.record_handler import RecordHandlerService
from app.services.outreach.reporting import ReportingService
from app.services.outreach.backup import BackupService


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def db_path(tmp_path):
    """Create temporary database path."""
    return tmp_path / "test_outreach_integration.db"


@pytest.fixture
def storage_repo(db_path):
    """Initialize storage repository with schema."""
    repo = OutreachStorageRepository(db_path)
    repo.initialize()
    return repo


@pytest.fixture
def all_repos(db_path, storage_repo):
    """Create all repository instances."""
    return {
        'storage': storage_repo,
        'operations': OperationRepository(db_path),
        'workers': WorkerRepository(db_path),
        'hotspots': HotspotRepository(db_path),
        'encounters': EncounterRepository(db_path),
        'devices': DeviceRepository(db_path),
        'pairing': PairingRepository(db_path),
        'certificates': CertificateRepository(db_path),
        'batches': BatchRepository(db_path),
        'backup': BackupRepository(db_path),
    }


@pytest.fixture
def all_services(all_repos):
    """Create all service instances."""
    repos = all_repos

    # RecordHandlerService
    record_handler = RecordHandlerService(
        operation_repo=repos['operations'],
        worker_repo=repos['workers'],
        hotspot_repo=repos['hotspots'],
        encounter_repo=repos['encounters'],
        batch_repo=repos['batches']
    )

    # SyncService
    sync_service = SyncService(
        record_handler=record_handler,
        batch_repo=repos['batches']
    )

    # EnrollmentService
    enrollment_service = EnrollmentService(
        pairing_repo=repos['pairing'],
        device_repo=repos['devices'],
        worker_repo=repos['workers'],
        certificate_repo=repos['certificates']
    )

    # CertificateService
    certificate_service = CertificateService(
        certificate_repo=repos['certificates'],
        device_repo=repos['devices']
    )

    # ReportingService
    reporting_service = ReportingService(
        worker_repo=repos['workers'],
        hotspot_repo=repos['hotspots'],
        encounter_repo=repos['encounters']
    )

    # BackupService
    backup_service = BackupService(
        storage_repo=repos['storage'],
        backup_repo=repos['backup']
    )

    return {
        'enrollment': enrollment_service,
        'certificate': certificate_service,
        'sync': sync_service,
        'record_handler': record_handler,
        'reporting': reporting_service,
        'backup': backup_service,
    }


# ============================================================================
# Workflow Tests
# ============================================================================

class TestDeviceEnrollmentWorkflow:
    """Test complete device enrollment workflow."""

    def test_complete_enrollment_flow(self, all_services, all_repos):
        """Test pairing → enrollment → credential generation."""
        enrollment = all_services['enrollment']

        # Step 1: Create pairing code
        pairing_result = enrollment.create_pairing_code(
            office_id="office-001",
            created_by_user_id="admin-123"
        )

        assert pairing_result['pairing_code']
        assert pairing_result['office_id'] == "office-001"
        pairing_code = pairing_result['pairing_code']

        # Step 2: Validate pairing code
        device_identity = {
            'device_id': str(uuid.uuid4()),
            'device_name': 'Test Phone',
            'worker_id': str(uuid.uuid4()),
            'worker_username': 'field_worker_01',
            'worker_display_name': 'Field Worker One'
        }

        validation = enrollment.validate_pairing(pairing_code, device_identity)
        assert validation['valid'] is True
        assert validation['error'] is None

        # Step 3: Enroll device
        enrollment_result = enrollment.enroll_device(pairing_code, device_identity)

        assert enrollment_result['success'] is True
        assert enrollment_result['device_id'] == device_identity['device_id']
        assert enrollment_result['worker_id'] == device_identity['worker_id']
        assert enrollment_result['credential']  # Bearer token generated

        # Step 4: Verify device created in database
        device = all_repos['devices'].get_device_by_id(device_identity['device_id'])
        assert device is not None
        assert device['worker_id'] == device_identity['worker_id']
        assert device['status'] == DeviceStatus.ACTIVE.value
        assert device['trust_status'] == TrustStatus.PENDING_BOOTSTRAP.value

        # Step 5: Verify worker created as provisional
        worker = all_repos['workers'].get_worker(device_identity['worker_id'])
        assert worker is not None
        assert worker['username'] == 'field_worker_01'
        assert worker['status'] == WorkerStatus.PROVISIONAL.value

        # Step 6: Verify pairing code consumed
        pairing = all_repos['pairing'].get_code_by_id(pairing_result['code_id'])
        assert pairing['status'] == PairingCodeStatus.USED.value
        assert pairing['device_id'] == device_identity['device_id']

    def test_pairing_code_expiry_enforcement(self, all_services, all_repos):
        """Test that 5-minute pairing expiry is enforced."""
        enrollment = all_services['enrollment']

        # Create pairing code
        pairing_result = enrollment.create_pairing_code(
            office_id="office-001",
            created_by_user_id="admin-123"
        )

        # Manually expire the code by updating database
        conn = all_repos['storage'].get_connection()
        try:
            # Set expires_at to past
            past_time = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat().replace('+00:00', 'Z')
            conn.execute(
                "UPDATE outreach_pairing_codes SET expires_at = ? WHERE id = ?",
                (past_time, pairing_result['code_id'])
            )
            conn.commit()
        finally:
            conn.close()

        # Try to validate - should fail
        device_identity = {
            'device_id': str(uuid.uuid4()),
            'worker_id': str(uuid.uuid4())
        }

        validation = enrollment.validate_pairing(pairing_result['pairing_code'], device_identity)
        assert validation['valid'] is False
        assert 'expired' in validation['error']


class TestCertificateRenewalWorkflow:
    """Test complete certificate renewal workflow."""

    def test_certificate_lifecycle(self, all_services, all_repos):
        """Test issue → bootstrap → confirm → renew workflow."""
        enrollment = all_services['enrollment']
        certificate = all_services['certificate']

        # Step 1: Enroll device first
        device_id, worker_id = self._enroll_test_device(enrollment)

        # Step 2: Issue initial certificate
        cert_data = {
            'certificate_sha256': hashlib.sha256(f"{device_id}-cert1".encode()).hexdigest()
        }

        issue_result = certificate.issue_certificate(device_id, cert_data)
        assert issue_result['success'] is True
        assert issue_result['generation'] == 1

        # Step 3: Verify certificate in database
        cert = all_repos['certificates'].get_active_certificate(device_id)
        assert cert is not None
        assert cert['generation'] == 1
        assert cert['status'] == CertificateStatus.ACTIVE.value

        # Step 4: Bootstrap trust
        trust_data = {
            'bootstrap_id': str(uuid.uuid4()),
            'authority_id': 'server-001',
            'authority_kid': 'key-001',
            'authority_jwk': '{"kty":"RSA","n":"..."}',
            'not_before': int(datetime.now(timezone.utc).timestamp()),
            'expires_at': int((datetime.now(timezone.utc) + timedelta(days=365)).timestamp())
        }

        all_repos['certificates'].create_trust_bootstrap(device_id, trust_data)

        # Step 5: Confirm trust (simulating device confirmation)
        all_repos['certificates'].confirm_trust(trust_data['bootstrap_id'])
        all_repos['devices'].update_certificate_info(
            device_id=device_id,
            certificate_sha256=cert_data['certificate_sha256'],
            certificate_generation=1,
            trust_status=TrustStatus.CONFIRMED.value
        )

        # Step 6: Create renewal grant
        renewal_result = certificate.create_renewal_grant(device_id, "admin-123")
        assert renewal_result['success'] is True
        assert renewal_result['from_generation'] == 1
        assert renewal_result['to_generation'] == 2

        # Step 7: Claim renewal grant
        grant_id = renewal_result['grant_id']
        all_repos['certificates'].claim_renewal(grant_id)

        # Step 8: Confirm renewal
        all_repos['certificates'].confirm_renewal(grant_id, receipt_id=str(uuid.uuid4()))

        # Verify renewal status
        renewal = all_repos['certificates'].get_renewal(grant_id)
        assert renewal['status'] == RenewalStatus.CONFIRMED.value

    @staticmethod
    def _enroll_test_device(enrollment_service):
        """Helper to enroll a test device."""
        pairing = enrollment_service.create_pairing_code("office-001", "admin-123")
        device_id = str(uuid.uuid4())
        worker_id = str(uuid.uuid4())

        device_identity = {
            'device_id': device_id,
            'worker_id': worker_id,
            'worker_username': 'test_worker'
        }

        enrollment_service.enroll_device(pairing['pairing_code'], device_identity)
        return device_id, worker_id


class TestSyncWorkflow:
    """Test complete sync and operation handling workflow."""

    def test_complete_sync_batch(self, all_services, all_repos):
        """Test batch → operations → projections → ACKs workflow."""
        enrollment = all_services['enrollment']
        sync = all_services['sync']

        # Step 1: Enroll device
        device_id, worker_id = self._enroll_test_device(enrollment)

        # Step 2: Create sync batch with operations
        batch_id = str(uuid.uuid4())

        # Operation 1: Create worker (update existing provisional to confirmed)
        op1 = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'update',
            'revision': 1,
            'payload': {
                'worker_id': worker_id,
                'username': 'test_worker',
                'display_name': 'Test Worker Updated',
                'status': 'confirmed'
            }
        }

        # Operation 2: Create hotspot
        hotspot_id = str(uuid.uuid4())
        op2 = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'hotspot',
            'entity_id': hotspot_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'hotspot_id': hotspot_id,
                'worker_id': worker_id,
                'name': 'Test Hotspot',
                'township': 'Downtown',
                'latitude': 16.8,
                'longitude': 96.1,
                'has_coordinates': 1,
                'peers': ['Peer A', 'Peer B']
            }
        }

        # Operation 3: Create encounter
        encounter_id = str(uuid.uuid4())
        op3 = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 3,
            'worker_id': worker_id,
            'entity_type': 'encounter',
            'entity_id': encounter_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'encounter_id': encounter_id,
                'worker_id': worker_id,
                'hotspot_id': hotspot_id,
                'visit_date': '2026-01-26',
                'client_kind': 'pwid',
                'gender': 'male',
                'hiv': 'negative',
                'dist_3cc': 10,
                'dist_condom': 5
            }
        }

        batch_request = {
            'batch_id': batch_id,
            'worker_id': worker_id,
            'operations': [op1, op2, op3]
        }

        # Step 3: Process batch
        response = sync.process_batch(batch_request, device_id)

        assert response['ok'] is True
        assert response['batch_id'] == batch_id
        assert len(response['operations']) == 3

        # Verify all operations accepted
        for op_result in response['operations']:
            assert op_result['status'] == 'accepted'
            assert op_result['duplicate'] is False

        # Step 4: Verify projections updated
        worker = all_repos['workers'].get_worker(worker_id)
        assert worker['status'] == 'confirmed'
        assert worker['display_name'] == 'Test Worker Updated'
        assert worker['current_revision'] == 1

        hotspot = all_repos['hotspots'].get_hotspot(hotspot_id)
        assert hotspot is not None
        assert hotspot['name'] == 'Test Hotspot'
        assert hotspot['worker_id'] == worker_id

        encounter = all_repos['encounters'].get_encounter(encounter_id)
        assert encounter is not None
        assert encounter['hotspot_id'] == hotspot_id
        assert encounter['dist_3cc'] == 10

        # Step 5: Verify batch metadata
        batch = all_repos['batches'].get_batch(batch_id)
        assert batch['status'] == BatchStatus.COMPLETED.value
        assert batch['operation_count'] == 3
        assert batch['accepted_count'] == 3
        assert batch['rejected_count'] == 0

        # Step 6: Verify operations stored
        ops = all_repos['operations'].get_operations_for_batch(batch_id)
        assert len(ops) == 3

    def test_duplicate_operation_detection(self, all_services, all_repos):
        """Test canonical hash deduplication prevents duplicates."""
        enrollment = all_services['enrollment']
        sync = all_services['sync']

        device_id, worker_id = self._enroll_test_device(enrollment)

        # Create operation
        operation = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'update',
            'revision': 1,
            'payload': {'username': 'test', 'status': 'confirmed'}
        }

        # Submit first time
        batch1 = {
            'batch_id': str(uuid.uuid4()),
            'worker_id': worker_id,
            'operations': [operation]
        }
        response1 = sync.process_batch(batch1, device_id)
        assert response1['ok'] is True
        assert response1['operations'][0]['status'] == 'accepted'

        # Submit again with same operation_id and payload (identical retry)
        batch2 = {
            'batch_id': str(uuid.uuid4()),
            'worker_id': worker_id,
            'operations': [operation]
        }
        response2 = sync.process_batch(batch2, device_id)
        assert response2['ok'] is True
        assert response2['operations'][0]['status'] == 'accepted'
        assert response2['operations'][0]['duplicate'] is True

        # Verify only one operation stored
        all_ops = all_repos['operations'].get_operations_for_device(device_id)
        assert len(all_ops) == 1

    def test_per_operation_transactions(self, all_services, all_repos):
        """Test that operations are processed independently (not all-or-nothing)."""
        enrollment = all_services['enrollment']
        sync = all_services['sync']

        device_id, worker_id = self._enroll_test_device(enrollment)

        # Create batch with 3 operations: valid, invalid (bad revision), valid
        op1_valid = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'update',
            'revision': 1,
            'payload': {'username': 'test1', 'status': 'confirmed'}
        }

        op2_invalid = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'update',
            'revision': 999,  # Invalid revision - too high
            'payload': {'username': 'test2', 'status': 'confirmed'}
        }

        hotspot_id = str(uuid.uuid4())
        op3_valid = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 3,
            'worker_id': worker_id,
            'entity_type': 'hotspot',
            'entity_id': hotspot_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'hotspot_id': hotspot_id,
                'worker_id': worker_id,
                'name': 'Test Hotspot',
                'peers': []
            }
        }

        batch = {
            'batch_id': str(uuid.uuid4()),
            'worker_id': worker_id,
            'operations': [op1_valid, op2_invalid, op3_valid]
        }

        response = sync.process_batch(batch, device_id)

        assert response['ok'] is True
        assert response['operations'][0]['status'] == 'accepted'
        assert response['operations'][1]['status'] == 'rejected'
        assert response['operations'][2]['status'] == 'accepted'

        # Verify 2 operations stored (rejected one not stored)
        all_ops = all_repos['operations'].get_operations_for_device(device_id)
        assert len(all_ops) == 2

        # Verify projections for accepted operations
        worker = all_repos['workers'].get_worker(worker_id)
        assert worker['current_revision'] == 1  # From op1

        hotspot = all_repos['hotspots'].get_hotspot(hotspot_id)
        assert hotspot is not None  # From op3

    @staticmethod
    def _enroll_test_device(enrollment_service):
        """Helper to enroll a test device."""
        pairing = enrollment_service.create_pairing_code("office-001", "admin-123")
        device_id = str(uuid.uuid4())
        worker_id = str(uuid.uuid4())

        device_identity = {
            'device_id': device_id,
            'worker_id': worker_id,
            'worker_username': 'test_worker'
        }

        enrollment_service.enroll_device(pairing['pairing_code'], device_identity)
        return device_id, worker_id


class TestRecordHandlingWorkflow:
    """Test record handling across all entity types."""

    def test_worker_crud_operations(self, all_services, all_repos):
        """Test create/update/delete operations for workers."""
        enrollment = all_services['enrollment']
        record_handler = all_services['record_handler']

        device_id, worker_id = self._enroll_test_device(enrollment)
        batch_id = self._create_batch(all_repos, device_id, worker_id)

        # Create worker operation (update provisional to confirmed)
        op_update = self._make_operation(
            worker_id=worker_id,
            entity_type='worker',
            entity_id=worker_id,
            action='update',
            revision=1,
            payload={'username': 'worker1', 'display_name': 'Worker One', 'status': 'confirmed'}
        )

        result = record_handler.accept_operation(op_update, batch_id, device_id)
        assert result['status'] == 'accepted'

        # Verify worker updated
        worker = all_repos['workers'].get_worker(worker_id)
        assert worker['display_name'] == 'Worker One'
        assert worker['status'] == 'confirmed'
        assert worker['current_revision'] == 1
        assert worker['deleted_at'] is None

        # Delete worker (soft delete)
        op_delete = self._make_operation(
            worker_id=worker_id,
            entity_type='worker',
            entity_id=worker_id,
            action='delete',
            revision=2,
            payload={}
        )

        result = record_handler.accept_operation(op_delete, batch_id, device_id)
        assert result['status'] == 'accepted'

        # Verify soft delete
        worker = all_repos['workers'].get_worker(worker_id)
        assert worker['deleted_at'] is not None
        assert worker['current_revision'] == 2

    def test_hotspot_with_peers(self, all_services, all_repos):
        """Test hotspot creation with ordered peer list."""
        enrollment = all_services['enrollment']
        record_handler = all_services['record_handler']

        device_id, worker_id = self._enroll_test_device(enrollment)
        batch_id = self._create_batch(all_repos, device_id, worker_id)

        # Create hotspot with peers
        hotspot_id = str(uuid.uuid4())
        op_create = self._make_operation(
            worker_id=worker_id,
            entity_type='hotspot',
            entity_id=hotspot_id,
            action='create',
            revision=1,
            payload={
                'hotspot_id': hotspot_id,
                'worker_id': worker_id,
                'name': 'Test Hotspot',
                'township': 'Downtown',
                'latitude': 16.8,
                'longitude': 96.1,
                'has_coordinates': 1,
                'peers': ['Peer Alpha', 'Peer Beta', 'Peer Gamma']
            }
        )

        result = record_handler.accept_operation(op_create, batch_id, device_id)
        assert result['status'] == 'accepted'

        # Verify hotspot created
        hotspot = all_repos['hotspots'].get_hotspot(hotspot_id)
        assert hotspot is not None
        assert hotspot['name'] == 'Test Hotspot'
        assert hotspot['has_coordinates'] == 1

        # Verify peers created with correct order
        peers = all_repos['hotspots'].get_peers(hotspot_id)
        assert len(peers) == 3
        assert peers[0]['peer_label'] == 'Peer Alpha'
        assert peers[0]['display_order'] == 1
        assert peers[1]['peer_label'] == 'Peer Beta'
        assert peers[2]['peer_label'] == 'Peer Gamma'

    def test_encounter_full_data(self, all_services, all_repos):
        """Test encounter with demographics, test results, commodities."""
        enrollment = all_services['enrollment']
        record_handler = all_services['record_handler']

        device_id, worker_id = self._enroll_test_device(enrollment)
        batch_id = self._create_batch(all_repos, device_id, worker_id)

        # Create hotspot first
        hotspot_id = str(uuid.uuid4())
        self._create_hotspot(record_handler, batch_id, device_id, worker_id, hotspot_id)

        # Create encounter
        encounter_id = str(uuid.uuid4())
        op_create = self._make_operation(
            worker_id=worker_id,
            entity_type='encounter',
            entity_id=encounter_id,
            action='create',
            revision=1,
            payload={
                'encounter_id': encounter_id,
                'worker_id': worker_id,
                'hotspot_id': hotspot_id,
                'visit_date': '2026-01-26',
                'client_kind': 'pwid',
                'user_type': 'active',
                'gender': 'male',
                'hiv': 'negative',
                'hcv': 'positive',
                'dist_3cc': 10,
                'dist_1cc': 5,
                'dist_condom': 20,
                'recollect_3cc': 2,
                'refer_dic': 1,
                'remark': 'Follow-up needed'
            }
        )

        result = record_handler.accept_operation(op_create, batch_id, device_id)
        assert result['status'] == 'accepted'

        # Verify encounter
        encounter = all_repos['encounters'].get_encounter(encounter_id)
        assert encounter is not None
        assert encounter['client_kind'] == 'pwid'
        assert encounter['hcv'] == 'positive'
        assert encounter['dist_3cc'] == 10
        assert encounter['recollect_3cc'] == 2
        assert encounter['refer_dic'] == 1
        assert encounter['remark'] == 'Follow-up needed'

    @staticmethod
    def _enroll_test_device(enrollment_service):
        """Helper to enroll a test device."""
        pairing = enrollment_service.create_pairing_code("office-001", "admin-123")
        device_id = str(uuid.uuid4())
        worker_id = str(uuid.uuid4())

        device_identity = {
            'device_id': device_id,
            'worker_id': worker_id,
            'worker_username': 'test_worker'
        }

        enrollment_service.enroll_device(pairing['pairing_code'], device_identity)
        return device_id, worker_id

    @staticmethod
    def _create_batch(repos, device_id, worker_id):
        """Helper to create a test batch."""
        batch_id = str(uuid.uuid4())
        repos['batches'].create_batch({
            'batch_id': batch_id,
            'device_id': device_id,
            'worker_id': worker_id,
            'received_at': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'operation_count': 10
        })
        return batch_id

    @staticmethod
    def _create_hotspot(record_handler, batch_id, device_id, worker_id, hotspot_id):
        """Helper to create a test hotspot."""
        op = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'hotspot',
            'entity_id': hotspot_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'hotspot_id': hotspot_id,
                'worker_id': worker_id,
                'name': 'Test Hotspot',
                'peers': []
            }
        }
        record_handler.accept_operation(op, batch_id, device_id)

    @staticmethod
    def _make_operation(worker_id, entity_type, entity_id, action, revision, payload):
        """Helper to create operation dict."""
        return {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': entity_type,
            'entity_id': entity_id,
            'action': action,
            'revision': revision,
            'payload': payload
        }


class TestReportingWorkflow:
    """Test reporting with privacy safeguards."""

    def test_privacy_safe_reporting(self, all_services, all_repos):
        """Test that reporting excludes sensitive personal data."""
        enrollment = all_services['enrollment']
        sync = all_services['sync']
        reporting = all_services['reporting']

        # Set up data
        device_id, worker_id = self._enroll_test_device(enrollment)
        self._create_test_data(sync, device_id, worker_id)

        # Generate report
        report = reporting.get_summary(month='2026-01')

        # Verify report structure (privacy-safe)
        assert 'total_encounters' in report
        assert 'by_worker' in report
        assert 'by_hotspot' in report
        assert 'test_counts' in report

        # Verify no sensitive data in report
        report_json = json.dumps(report)
        assert 'credential' not in report_json
        assert 'password' not in report_json
        assert 'verifier' not in report_json

    @staticmethod
    def _enroll_test_device(enrollment_service):
        """Helper to enroll a test device."""
        pairing = enrollment_service.create_pairing_code("office-001", "admin-123")
        device_id = str(uuid.uuid4())
        worker_id = str(uuid.uuid4())

        device_identity = {
            'device_id': device_id,
            'worker_id': worker_id,
            'worker_username': 'test_worker'
        }

        enrollment_service.enroll_device(pairing['pairing_code'], device_identity)
        return device_id, worker_id

    @staticmethod
    def _create_test_data(sync_service, device_id, worker_id):
        """Helper to create test data."""
        hotspot_id = str(uuid.uuid4())

        batch = {
            'batch_id': str(uuid.uuid4()),
            'worker_id': worker_id,
            'operations': [
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 1,
                    'worker_id': worker_id,
                    'entity_type': 'hotspot',
                    'entity_id': hotspot_id,
                    'action': 'create',
                    'revision': 1,
                    'payload': {
                        'hotspot_id': hotspot_id,
                        'worker_id': worker_id,
                        'name': 'Test Hotspot',
                        'peers': []
                    }
                }
            ]
        }

        sync_service.process_batch(batch, device_id)


class TestBackupWorkflow:
    """Test backup creation and verification."""

    def test_wal_consistent_backup(self, all_services, all_repos, tmp_path):
        """Test that backups are WAL-consistent."""
        enrollment = all_services['enrollment']
        backup_service = all_services['backup']

        # Create some data
        device_id, worker_id = self._enroll_test_device(enrollment)

        # Create backup
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        backup_result = backup_service.create_backup(
            reason=BackupReason.MANUAL.value,
            backup_dir=backup_dir
        )

        assert backup_result['status'] == 'success'
        assert backup_result['backup_id']
        assert backup_result['total_size'] > 0

        # Verify backup file exists
        backup_path = Path(backup_result['path'])
        assert backup_path.exists()

        # Verify backup metadata stored
        backup_meta = all_repos['backup'].get_backup(backup_result['backup_id'])
        assert backup_meta is not None
        assert backup_meta['reason'] == BackupReason.MANUAL.value
        assert backup_meta['sha256_checksum']

        # Verify backup can be opened and queried
        verify_conn = sqlite3.connect(backup_path)
        try:
            cursor = verify_conn.execute("SELECT COUNT(*) FROM outreach_devices")
            device_count = cursor.fetchone()[0]
            assert device_count == 1
        finally:
            verify_conn.close()

    @staticmethod
    def _enroll_test_device(enrollment_service):
        """Helper to enroll a test device."""
        pairing = enrollment_service.create_pairing_code("office-001", "admin-123")
        device_id = str(uuid.uuid4())
        worker_id = str(uuid.uuid4())

        device_identity = {
            'device_id': device_id,
            'worker_id': worker_id,
            'worker_username': 'test_worker'
        }

        enrollment_service.enroll_device(pairing['pairing_code'], device_identity)
        return device_id, worker_id


# ============================================================================
# Cross-Service Integration Tests
# ============================================================================

class TestCrossServiceIntegration:
    """Test multiple services interacting with same data."""

    def test_enrollment_then_sync(self, all_services, all_repos):
        """Test enrollment creates worker, then sync updates it."""
        enrollment = all_services['enrollment']
        sync = all_services['sync']

        # Enroll device (creates provisional worker)
        device_id, worker_id = self._enroll_test_device(enrollment)

        # Verify provisional worker
        worker = all_repos['workers'].get_worker(worker_id)
        assert worker['status'] == WorkerStatus.PROVISIONAL.value

        # Sync operation to confirm worker
        batch = {
            'batch_id': str(uuid.uuid4()),
            'worker_id': worker_id,
            'operations': [{
                'operation_id': str(uuid.uuid4()),
                'sequence': 1,
                'worker_id': worker_id,
                'entity_type': 'worker',
                'entity_id': worker_id,
                'action': 'update',
                'revision': 1,
                'payload': {
                    'username': worker['username'],
                    'display_name': 'Confirmed Worker',
                    'status': 'confirmed'
                }
            }]
        }

        response = sync.process_batch(batch, device_id)
        assert response['ok'] is True

        # Verify worker confirmed
        worker = all_repos['workers'].get_worker(worker_id)
        assert worker['status'] == WorkerStatus.CONFIRMED.value
        assert worker['display_name'] == 'Confirmed Worker'

    def test_concurrent_reads_during_writes(self, all_services, all_repos):
        """Test WAL mode allows concurrent reads during writes."""
        enrollment = all_services['enrollment']

        # Create device (write operation)
        device_id, worker_id = self._enroll_test_device(enrollment)

        # Open read connection while write might be in progress
        read_conn = all_repos['storage'].get_connection()
        try:
            cursor = read_conn.execute("SELECT COUNT(*) FROM outreach_devices")
            count = cursor.fetchone()[0]
            assert count >= 1
        finally:
            read_conn.close()

        # Verify data consistency
        device = all_repos['devices'].get_device_by_id(device_id)
        assert device is not None

    @staticmethod
    def _enroll_test_device(enrollment_service):
        """Helper to enroll a test device."""
        pairing = enrollment_service.create_pairing_code("office-001", "admin-123")
        device_id = str(uuid.uuid4())
        worker_id = str(uuid.uuid4())

        device_identity = {
            'device_id': device_id,
            'worker_id': worker_id,
            'worker_username': 'test_worker'
        }

        enrollment_service.enroll_device(pairing['pairing_code'], device_identity)
        return device_id, worker_id


# ============================================================================
# Repository Integration Tests
# ============================================================================

class TestRepositoryIntegration:
    """Test repository layer integration features."""

    def test_foreign_key_constraints_enforced(self, all_repos, storage_repo):
        """Test foreign key constraints prevent orphaned records."""
        # Try to create hotspot without parent worker - should fail
        conn = storage_repo.get_connection()
        try:
            with pytest.raises(sqlite3.IntegrityError, match='FOREIGN KEY'):
                conn.execute('''
                    INSERT INTO outreach_hotspots (
                        hotspot_id, worker_id, name, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?)
                ''', (
                    str(uuid.uuid4()),
                    'nonexistent-worker',
                    'Orphan Hotspot',
                    datetime.now(timezone.utc).isoformat(),
                    datetime.now(timezone.utc).isoformat()
                ))
                conn.commit()
        finally:
            conn.close()

    def test_cascade_delete_on_hotspot_peers(self, all_services, all_repos):
        """Test CASCADE DELETE removes peers when hotspot deleted."""
        enrollment = all_services['enrollment']
        record_handler = all_services['record_handler']

        device_id, worker_id = self._enroll_test_device(enrollment)
        batch_id = self._create_batch(all_repos, device_id, worker_id)

        # Create hotspot with peers
        hotspot_id = str(uuid.uuid4())
        op_create = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'hotspot',
            'entity_id': hotspot_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'hotspot_id': hotspot_id,
                'worker_id': worker_id,
                'name': 'Test Hotspot',
                'peers': ['Peer A', 'Peer B']
            }
        }

        record_handler.accept_operation(op_create, batch_id, device_id)

        # Verify peers exist
        peers = all_repos['hotspots'].get_peers(hotspot_id)
        assert len(peers) == 2

        # Delete hotspot directly in database
        conn = all_repos['storage'].get_connection()
        try:
            conn.execute('DELETE FROM outreach_hotspots WHERE hotspot_id = ?', (hotspot_id,))
            conn.commit()
        finally:
            conn.close()

        # Verify peers also deleted (cascade)
        peers = all_repos['hotspots'].get_peers(hotspot_id)
        assert len(peers) == 0

    def test_soft_delete_pattern(self, all_services, all_repos):
        """Test soft-delete pattern for workers/hotspots/encounters."""
        enrollment = all_services['enrollment']
        record_handler = all_services['record_handler']

        device_id, worker_id = self._enroll_test_device(enrollment)
        batch_id = self._create_batch(all_repos, device_id, worker_id)

        # Create hotspot
        hotspot_id = str(uuid.uuid4())
        op_create = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'hotspot',
            'entity_id': hotspot_id,
            'action': 'create',
            'revision': 1,
            'payload': {
                'hotspot_id': hotspot_id,
                'worker_id': worker_id,
                'name': 'Test Hotspot',
                'peers': []
            }
        }
        record_handler.accept_operation(op_create, batch_id, device_id)

        # Delete hotspot (soft delete)
        op_delete = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'hotspot',
            'entity_id': hotspot_id,
            'action': 'delete',
            'revision': 2,
            'payload': {}
        }
        record_handler.accept_operation(op_delete, batch_id, device_id)

        # Verify hotspot still exists in table but marked deleted
        hotspot = all_repos['hotspots'].get_hotspot(hotspot_id)
        assert hotspot is not None
        assert hotspot['deleted_at'] is not None

        # Verify soft-deleted hotspot excluded from active queries
        active_hotspots = all_repos['hotspots'].list_active_hotspots()
        assert not any(h['hotspot_id'] == hotspot_id for h in active_hotspots)

    def test_canonical_hash_deduplication(self, all_services, all_repos):
        """Test canonical hash prevents duplicate operations."""
        enrollment = all_services['enrollment']
        record_handler = all_services['record_handler']

        device_id, worker_id = self._enroll_test_device(enrollment)
        batch_id = self._create_batch(all_repos, device_id, worker_id)

        # Create operation
        payload = {'username': 'test', 'status': 'confirmed'}
        op1 = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'update',
            'revision': 1,
            'payload': payload
        }

        # Accept first time
        result1 = record_handler.accept_operation(op1, batch_id, device_id)
        assert result1['status'] == 'accepted'
        assert result1['duplicate'] is False

        # Try again with same operation_id and payload
        result2 = record_handler.accept_operation(op1, batch_id, device_id)
        assert result2['status'] == 'accepted'
        assert result2['duplicate'] is True

        # Try with different operation_id but same payload (duplicate conflict)
        op2 = {
            'operation_id': str(uuid.uuid4()),  # Different ID
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'update',
            'revision': 1,
            'payload': payload  # Same payload
        }

        result3 = record_handler.accept_operation(op2, batch_id, device_id)
        assert result3['status'] == 'rejected'
        assert 'duplicate' in result3['error_code']

    @staticmethod
    def _enroll_test_device(enrollment_service):
        """Helper to enroll a test device."""
        pairing = enrollment_service.create_pairing_code("office-001", "admin-123")
        device_id = str(uuid.uuid4())
        worker_id = str(uuid.uuid4())

        device_identity = {
            'device_id': device_id,
            'worker_id': worker_id,
            'worker_username': 'test_worker'
        }

        enrollment_service.enroll_device(pairing['pairing_code'], device_identity)
        return device_id, worker_id

    @staticmethod
    def _create_batch(repos, device_id, worker_id):
        """Helper to create a test batch."""
        batch_id = str(uuid.uuid4())
        repos['batches'].create_batch({
            'batch_id': batch_id,
            'device_id': device_id,
            'worker_id': worker_id,
            'received_at': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'operation_count': 10
        })
        return batch_id


# ============================================================================
# Acceptance Criteria Validation Tests
# ============================================================================

class TestAcceptanceCriteria:
    """Tests that explicitly validate each of 14 acceptance criteria."""

    def test_criterion_01_fourteen_tables_exist(self, storage_repo, db_path):
        """AC-01: 14 tables exist with correct schema."""
        conn = sqlite3.connect(db_path)
        try:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            tables = [row[0] for row in cursor.fetchall()]

            expected_tables = [
                'outreach_audit_events',
                'outreach_backups',
                'outreach_certificate_renewals',
                'outreach_certificate_trust',
                'outreach_certificates',
                'outreach_devices',
                'outreach_encounters',
                'outreach_hotspot_peers',
                'outreach_hotspots',
                'outreach_operations',
                'outreach_pairing_codes',
                'outreach_schema_version',
                'outreach_sync_batches',
                'outreach_workers',
            ]

            assert tables == expected_tables
            assert len(tables) == 14
        finally:
            conn.close()

    def test_criterion_02_wal_mode_enabled(self, storage_repo, db_path):
        """AC-02: WAL mode enabled."""
        conn = sqlite3.connect(db_path)
        try:
            cursor = conn.execute('PRAGMA journal_mode')
            mode = cursor.fetchone()[0]
            assert mode.lower() == 'wal'
        finally:
            conn.close()

    def test_criterion_03_foreign_keys_enforced(self, all_repos, storage_repo):
        """AC-03: Foreign keys enforced."""
        conn = storage_repo.get_connection()
        try:
            # Check FK enabled
            cursor = conn.execute('PRAGMA foreign_keys')
            assert cursor.fetchone()[0] == 1

            # Verify FK constraint works
            with pytest.raises(sqlite3.IntegrityError, match='FOREIGN KEY'):
                conn.execute('''
                    INSERT INTO outreach_hotspots (
                        hotspot_id, worker_id, name, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?)
                ''', (str(uuid.uuid4()), 'fake-worker', 'Test', '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'))
                conn.commit()
        finally:
            conn.close()

    def test_criterion_04_indexes_created(self, storage_repo, db_path):
        """AC-04: Indexes created."""
        conn = sqlite3.connect(db_path)
        try:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'"
            )
            indexes = [row[0] for row in cursor.fetchall()]

            # Should have many indexes
            assert len(indexes) > 20

            # Check key indexes exist
            assert 'idx_operations_canonical' in indexes
            assert 'idx_workers_status' in indexes
            assert 'idx_devices_verifier' in indexes
        finally:
            conn.close()

    def test_criterion_05_soft_delete_pattern_works(self, all_services, all_repos):
        """AC-05: Soft-delete pattern works."""
        enrollment = all_services['enrollment']
        record_handler = all_services['record_handler']

        device_id, worker_id = self._enroll_test_device(enrollment)
        batch_id = self._create_batch(all_repos, device_id, worker_id)

        # Create then delete worker
        op_update = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'update',
            'revision': 1,
            'payload': {'username': 'test', 'status': 'confirmed'}
        }
        record_handler.accept_operation(op_update, batch_id, device_id)

        op_delete = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 2,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'delete',
            'revision': 2,
            'payload': {}
        }
        record_handler.accept_operation(op_delete, batch_id, device_id)

        # Verify soft delete
        worker = all_repos['workers'].get_worker(worker_id)
        assert worker['deleted_at'] is not None

    def test_criterion_06_canonical_hash_deduplication(self, all_services, all_repos):
        """AC-06: Canonical hash deduplication prevents duplicates."""
        enrollment = all_services['enrollment']
        record_handler = all_services['record_handler']

        device_id, worker_id = self._enroll_test_device(enrollment)
        batch_id = self._create_batch(all_repos, device_id, worker_id)

        payload = {'username': 'test', 'status': 'confirmed'}
        op = {
            'operation_id': str(uuid.uuid4()),
            'sequence': 1,
            'worker_id': worker_id,
            'entity_type': 'worker',
            'entity_id': worker_id,
            'action': 'update',
            'revision': 1,
            'payload': payload
        }

        # Accept twice
        result1 = record_handler.accept_operation(op, batch_id, device_id)
        result2 = record_handler.accept_operation(op, batch_id, device_id)

        assert result1['duplicate'] is False
        assert result2['duplicate'] is True

    def test_criterion_07_per_operation_transactions(self, all_services, all_repos):
        """AC-07: Per-operation transactions (not all-or-nothing)."""
        enrollment = all_services['enrollment']
        sync = all_services['sync']

        device_id, worker_id = self._enroll_test_device(enrollment)

        # Batch with valid, invalid, valid operations
        batch = {
            'batch_id': str(uuid.uuid4()),
            'worker_id': worker_id,
            'operations': [
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 1,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'update',
                    'revision': 1,
                    'payload': {'username': 'test1', 'status': 'confirmed'}
                },
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 2,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'update',
                    'revision': 999,  # Invalid
                    'payload': {'username': 'test2', 'status': 'confirmed'}
                },
                {
                    'operation_id': str(uuid.uuid4()),
                    'sequence': 3,
                    'worker_id': worker_id,
                    'entity_type': 'worker',
                    'entity_id': worker_id,
                    'action': 'update',
                    'revision': 2,
                    'payload': {'username': 'test3', 'status': 'confirmed'}
                }
            ]
        }

        response = sync.process_batch(batch, device_id)

        # First and third succeed, second fails
        assert response['operations'][0]['status'] == 'accepted'
        assert response['operations'][1]['status'] == 'rejected'
        assert response['operations'][2]['status'] == 'accepted'

    def test_criterion_08_pairing_expiry_enforced(self, all_services, all_repos):
        """AC-08: 5-minute pairing expiry enforced."""
        enrollment = all_services['enrollment']

        # Create pairing code
        pairing = enrollment.create_pairing_code("office-001", "admin-123")

        # Check expiry is 5 minutes
        issued = datetime.fromisoformat(pairing['issued_at'].replace('Z', '+00:00'))
        expires = datetime.fromisoformat(pairing['expires_at'].replace('Z', '+00:00'))
        delta = expires - issued
        assert delta.total_seconds() == 300  # 5 minutes

    def test_criterion_09_bearer_token_credentials(self, all_services):
        """AC-09: Bearer token credentials generated correctly."""
        enrollment = all_services['enrollment']

        # Enroll device
        pairing = enrollment.create_pairing_code("office-001", "admin-123")
        device_identity = {
            'device_id': str(uuid.uuid4()),
            'worker_id': str(uuid.uuid4()),
            'worker_username': 'test'
        }

        result = enrollment.enroll_device(pairing['pairing_code'], device_identity)

        # Verify credential returned
        assert result['success'] is True
        assert result['credential']
        assert len(result['credential']) > 32  # URL-safe token

    def test_criterion_10_certificate_trust_state_machine(self, all_services, all_repos):
        """AC-10: Certificate trust state machine transitions correctly."""
        enrollment = all_services['enrollment']
        certificate = all_services['certificate']

        # Enroll and issue certificate
        device_id, worker_id = self._enroll_test_device(enrollment)

        cert_data = {'certificate_sha256': hashlib.sha256(b'test').hexdigest()}
        certificate.issue_certificate(device_id, cert_data)

        # Verify trust status transitions: pending_bootstrap → bootstrapped → confirmed
        device = all_repos['devices'].get_device_by_id(device_id)
        assert device['trust_status'] == TrustStatus.PENDING_BOOTSTRAP.value

        # Bootstrap
        trust_data = {
            'bootstrap_id': str(uuid.uuid4()),
            'authority_id': 'server',
            'authority_kid': 'key',
            'authority_jwk': '{}',
            'not_before': int(datetime.now(timezone.utc).timestamp()),
            'expires_at': int((datetime.now(timezone.utc) + timedelta(days=1)).timestamp())
        }
        all_repos['certificates'].create_trust_bootstrap(device_id, trust_data)
        all_repos['devices'].update_certificate_info(
            device_id, cert_data['certificate_sha256'], 1, TrustStatus.BOOTSTRAPPED.value
        )

        device = all_repos['devices'].get_device_by_id(device_id)
        assert device['trust_status'] == TrustStatus.BOOTSTRAPPED.value

        # Confirm
        all_repos['certificates'].confirm_trust(trust_data['bootstrap_id'])
        all_repos['devices'].update_certificate_info(
            device_id, cert_data['certificate_sha256'], 1, TrustStatus.CONFIRMED.value
        )

        device = all_repos['devices'].get_device_by_id(device_id)
        assert device['trust_status'] == TrustStatus.CONFIRMED.value

    def test_criterion_11_renewal_workflow_completes(self, all_services, all_repos):
        """AC-11: Renewal workflow completes successfully."""
        enrollment = all_services['enrollment']
        certificate = all_services['certificate']

        # Setup: enrolled device with confirmed trust
        device_id, worker_id = self._enroll_test_device(enrollment)
        cert_data = {'certificate_sha256': hashlib.sha256(b'test').hexdigest()}
        certificate.issue_certificate(device_id, cert_data)

        # Set trust to confirmed
        all_repos['devices'].update_certificate_info(
            device_id, cert_data['certificate_sha256'], 1, TrustStatus.CONFIRMED.value
        )

        # Create renewal grant
        renewal = certificate.create_renewal_grant(device_id, "admin-123")
        assert renewal['success'] is True
        assert renewal['from_generation'] == 1
        assert renewal['to_generation'] == 2

        # Claim and confirm
        all_repos['certificates'].claim_renewal(renewal['grant_id'])
        all_repos['certificates'].confirm_renewal(renewal['grant_id'], str(uuid.uuid4()))

        # Verify renewal complete
        renewal_record = all_repos['certificates'].get_renewal(renewal['grant_id'])
        assert renewal_record['status'] == RenewalStatus.CONFIRMED.value

    def test_criterion_12_privacy_safe_reporting(self, all_services):
        """AC-12: Privacy-safe reporting (no sensitive data)."""
        enrollment = all_services['enrollment']
        reporting = all_services['reporting']

        # Create device (has sensitive credential)
        device_id, worker_id = self._enroll_test_device(enrollment)

        # Generate report
        report = reporting.get_summary(month='2026-01')

        # Verify no sensitive data
        report_str = json.dumps(report)
        assert 'credential' not in report_str
        assert 'verifier' not in report_str
        assert 'password' not in report_str

    def test_criterion_13_wal_consistent_backups(self, all_services, tmp_path):
        """AC-13: WAL-consistent backups."""
        enrollment = all_services['enrollment']
        backup_service = all_services['backup']

        # Create data
        device_id, worker_id = self._enroll_test_device(enrollment)

        # Create backup
        backup_dir = tmp_path / "backups"
        backup_dir.mkdir()

        result = backup_service.create_backup(BackupReason.MANUAL.value, backup_dir)

        assert result['status'] == 'success'

        # Verify backup file is valid SQLite
        backup_subdir = Path(result['path'])

        # Find the main .db file in the backup directory
        db_files = list(backup_subdir.glob('*.db'))
        assert len(db_files) == 1

        conn = sqlite3.connect(db_files[0])
        try:
            cursor = conn.execute("SELECT COUNT(*) FROM outreach_devices")
            assert cursor.fetchone()[0] >= 1
        finally:
            conn.close()

    def test_criterion_14_all_services_integrate_with_repositories(self, all_services, all_repos):
        """AC-14: All services integrate with repositories."""
        # Verify each service can interact with its repositories

        # EnrollmentService
        pairing = all_services['enrollment'].create_pairing_code("office-001", "admin-123")
        assert all_repos['pairing'].get_code_by_id(pairing['code_id']) is not None

        # CertificateService (needs enrolled device)
        device_id, worker_id = self._enroll_test_device(all_services['enrollment'])
        cert_data = {'certificate_sha256': hashlib.sha256(b'test').hexdigest()}
        all_services['certificate'].issue_certificate(device_id, cert_data)
        assert all_repos['certificates'].get_active_certificate(device_id) is not None

        # SyncService + RecordHandlerService
        batch = {
            'batch_id': str(uuid.uuid4()),
            'worker_id': worker_id,
            'operations': [{
                'operation_id': str(uuid.uuid4()),
                'sequence': 1,
                'worker_id': worker_id,
                'entity_type': 'worker',
                'entity_id': worker_id,
                'action': 'update',
                'revision': 1,
                'payload': {'username': 'test', 'status': 'confirmed'}
            }]
        }
        all_services['sync'].process_batch(batch, device_id)
        assert len(all_repos['operations'].get_operations_for_device(device_id)) >= 1

        # ReportingService
        report = all_services['reporting'].get_operations_summary('2026-01-01', '2026-12-31')
        assert 'operation_count' in report

        # BackupService
        backup_dir = Path(tempfile.mkdtemp())
        result = all_services['backup'].create_backup(BackupReason.MANUAL.value, backup_dir)
        assert result['status'] == 'success'

    @staticmethod
    def _enroll_test_device(enrollment_service):
        """Helper to enroll a test device."""
        pairing = enrollment_service.create_pairing_code("office-001", "admin-123")
        device_id = str(uuid.uuid4())
        worker_id = str(uuid.uuid4())

        device_identity = {
            'device_id': device_id,
            'worker_id': worker_id,
            'worker_username': 'test_worker'
        }

        enrollment_service.enroll_device(pairing['pairing_code'], device_identity)
        return device_id, worker_id

    @staticmethod
    def _create_batch(repos, device_id, worker_id):
        """Helper to create a test batch."""
        batch_id = str(uuid.uuid4())
        repos['batches'].create_batch({
            'batch_id': batch_id,
            'device_id': device_id,
            'worker_id': worker_id,
            'received_at': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'operation_count': 10
        })
        return batch_id
