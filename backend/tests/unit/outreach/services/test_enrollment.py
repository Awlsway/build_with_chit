"""Tests for EnrollmentService."""
import pytest
import uuid
import time
from pathlib import Path
from datetime import datetime, timezone, timedelta

from app.repositories.outreach.storage_repo import OutreachStorageRepository
from app.repositories.outreach.pairing import PairingRepository
from app.repositories.outreach.devices import DeviceRepository
from app.repositories.outreach.workers import WorkerRepository
from app.repositories.outreach.certificates import CertificateRepository
from app.services.outreach.enrollment import EnrollmentService


@pytest.fixture
def db_path(tmp_path):
    """Create temporary test database."""
    return tmp_path / "test_outreach.db"


@pytest.fixture
def storage_repo(db_path):
    """Initialize test database."""
    repo = OutreachStorageRepository(db_path)
    repo.initialize()
    return repo


@pytest.fixture
def pairing_repo(db_path, storage_repo):
    """Create pairing repository."""
    return PairingRepository(db_path)


@pytest.fixture
def device_repo(db_path, storage_repo):
    """Create device repository."""
    return DeviceRepository(db_path)


@pytest.fixture
def worker_repo(db_path, storage_repo):
    """Create worker repository."""
    return WorkerRepository(db_path)


@pytest.fixture
def certificate_repo(db_path, storage_repo):
    """Create certificate repository."""
    return CertificateRepository(db_path)


@pytest.fixture
def enrollment_service(pairing_repo, device_repo, worker_repo, certificate_repo):
    """Create enrollment service."""
    return EnrollmentService(
        pairing_repo=pairing_repo,
        device_repo=device_repo,
        worker_repo=worker_repo,
        certificate_repo=certificate_repo
    )


class TestCreatePairingCode:
    """Tests for create_pairing_code method."""

    def test_generate_valid_pairing_code(self, enrollment_service):
        """Test generating a valid pairing code."""
        result = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        assert 'code_id' in result
        assert 'pairing_code' in result
        assert 'office_id' in result
        assert 'issued_at' in result
        assert 'expires_at' in result

        # Code should be a UUID
        assert uuid.UUID(result['pairing_code'])

        # Office ID should match
        assert result['office_id'] == "office-001"

        # Expiry should be 5 minutes from issue
        issued_dt = datetime.fromisoformat(result['issued_at'].replace('Z', '+00:00'))
        expires_dt = datetime.fromisoformat(result['expires_at'].replace('Z', '+00:00'))
        delta = expires_dt - issued_dt
        assert delta.total_seconds() == 300  # 5 minutes

    def test_pairing_code_stored_in_database(self, enrollment_service, pairing_repo):
        """Test that pairing code is stored in database."""
        result = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        # Verify code exists in database (need to hash it first)
        import os
        import hmac
        import hashlib

        pepper = os.getenv('OUTREACH_PAIRING_PEPPER', 'default-pepper-change-in-production')
        code_hash = hmac.new(
            pepper.encode('utf-8'),
            result['pairing_code'].encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        code_record = pairing_repo.get_code_by_hash(code_hash)
        assert code_record is not None
        assert code_record['status'] == 'unused'


class TestValidatePairing:
    """Tests for validate_pairing method."""

    def test_validate_unexpired_code(self, enrollment_service):
        """Test validating an unexpired pairing code."""
        # Create code
        code_result = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        # Validate immediately
        device_identity = {
            'device_id': str(uuid.uuid4()),
            'worker_id': str(uuid.uuid4()),
            'device_name': 'Test Phone'
        }

        validation = enrollment_service.validate_pairing(
            pairing_code=code_result['pairing_code'],
            device_identity=device_identity
        )

        assert validation['valid'] is True
        assert validation['error'] is None
        assert validation['code_id'] == code_result['code_id']

    def test_reject_expired_code(self, enrollment_service, pairing_repo):
        """Test rejecting an expired pairing code."""
        # Create code
        code_result = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        # Manually expire the code by setting expires_at to past
        import os
        import hmac
        import hashlib
        from datetime import datetime, timezone, timedelta

        pepper = os.getenv('OUTREACH_PAIRING_PEPPER', 'default-pepper-change-in-production')
        code_hash = hmac.new(
            pepper.encode('utf-8'),
            code_result['pairing_code'].encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        # Update expiry to 1 minute ago
        past = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(
            timespec='milliseconds'
        ).replace('+00:00', 'Z')

        conn = pairing_repo._get_connection()
        try:
            conn.execute(
                "UPDATE outreach_pairing_codes SET expires_at = ? WHERE code_hash = ?",
                (past, code_hash)
            )
            conn.commit()
        finally:
            conn.close()

        # Try to validate
        device_identity = {
            'device_id': str(uuid.uuid4()),
            'worker_id': str(uuid.uuid4())
        }

        validation = enrollment_service.validate_pairing(
            pairing_code=code_result['pairing_code'],
            device_identity=device_identity
        )

        assert validation['valid'] is False
        assert validation['error'] == 'code_expired'

    def test_reject_already_used_code(self, enrollment_service):
        """Test rejecting an already-used pairing code."""
        # Create code
        code_result = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        # Enroll device with this code
        device_identity = {
            'device_id': str(uuid.uuid4()),
            'worker_id': str(uuid.uuid4()),
            'worker_username': 'testworker',
            'device_name': 'Test Phone'
        }

        enrollment_service.enroll_device(
            pairing_code=code_result['pairing_code'],
            device_identity=device_identity
        )

        # Try to validate same code again
        validation = enrollment_service.validate_pairing(
            pairing_code=code_result['pairing_code'],
            device_identity=device_identity
        )

        assert validation['valid'] is False
        assert 'used' in validation['error']

    def test_reject_cancelled_code(self, enrollment_service):
        """Test rejecting a cancelled pairing code."""
        # Create code
        code_result = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        # Cancel the code
        enrollment_service.cancel_pairing_code(str(code_result['code_id']))

        # Try to validate
        device_identity = {
            'device_id': str(uuid.uuid4()),
            'worker_id': str(uuid.uuid4())
        }

        validation = enrollment_service.validate_pairing(
            pairing_code=code_result['pairing_code'],
            device_identity=device_identity
        )

        assert validation['valid'] is False
        assert 'cancelled' in validation['error']

    def test_reject_missing_device_id(self, enrollment_service):
        """Test rejecting device identity without device_id."""
        code_result = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        device_identity = {
            'worker_id': str(uuid.uuid4())
        }

        validation = enrollment_service.validate_pairing(
            pairing_code=code_result['pairing_code'],
            device_identity=device_identity
        )

        assert validation['valid'] is False
        assert validation['error'] == 'missing_device_id'

    def test_reject_missing_worker_id(self, enrollment_service):
        """Test rejecting device identity without worker_id."""
        code_result = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        device_identity = {
            'device_id': str(uuid.uuid4())
        }

        validation = enrollment_service.validate_pairing(
            pairing_code=code_result['pairing_code'],
            device_identity=device_identity
        )

        assert validation['valid'] is False
        assert validation['error'] == 'missing_worker_id'

    def test_reject_nonexistent_code(self, enrollment_service):
        """Test rejecting a non-existent pairing code."""
        device_identity = {
            'device_id': str(uuid.uuid4()),
            'worker_id': str(uuid.uuid4())
        }

        validation = enrollment_service.validate_pairing(
            pairing_code=str(uuid.uuid4()),  # Random code that doesn't exist
            device_identity=device_identity
        )

        assert validation['valid'] is False
        assert validation['error'] == 'code_not_found'


class TestEnrollDevice:
    """Tests for enroll_device method."""

    def test_enroll_device_successfully(self, enrollment_service, device_repo, worker_repo):
        """Test successful device enrollment."""
        # Create pairing code
        code_result = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        # Enroll device
        device_id = str(uuid.uuid4())
        worker_id = str(uuid.uuid4())

        device_identity = {
            'device_id': device_id,
            'worker_id': worker_id,
            'worker_username': 'testworker',
            'worker_display_name': 'Test Worker',
            'device_name': 'Test Phone'
        }

        result = enrollment_service.enroll_device(
            pairing_code=code_result['pairing_code'],
            device_identity=device_identity
        )

        assert result['success'] is True
        assert result['error'] is None
        assert result['device_id'] == device_id
        assert result['worker_id'] == worker_id
        assert result['credential'] is not None

        # Verify device created
        device = device_repo.get_device_by_id(device_id)
        assert device is not None
        assert device['worker_id'] == worker_id
        assert device['status'] == 'active'

        # Verify worker created as provisional
        worker = worker_repo.get_worker(worker_id)
        assert worker is not None
        assert worker['username'] == 'testworker'
        assert worker['status'] == 'provisional'

    def test_reject_duplicate_device_enrollment(self, enrollment_service):
        """Test rejecting duplicate device enrollment."""
        # Create first pairing code and enroll
        code_result1 = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        device_id = str(uuid.uuid4())
        worker_id = str(uuid.uuid4())

        device_identity = {
            'device_id': device_id,
            'worker_id': worker_id,
            'worker_username': 'testworker',
            'device_name': 'Test Phone'
        }

        enrollment_service.enroll_device(
            pairing_code=code_result1['pairing_code'],
            device_identity=device_identity
        )

        # Try to enroll same device again with new code
        code_result2 = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        result = enrollment_service.enroll_device(
            pairing_code=code_result2['pairing_code'],
            device_identity=device_identity
        )

        assert result['success'] is False
        assert result['error'] == 'device_already_enrolled'

    def test_reject_worker_with_existing_active_device(self, enrollment_service):
        """Test rejecting enrollment when worker already has active device."""
        worker_id = str(uuid.uuid4())

        # Enroll first device for worker
        code_result1 = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        device_identity1 = {
            'device_id': str(uuid.uuid4()),
            'worker_id': worker_id,
            'worker_username': 'testworker',
            'device_name': 'Test Phone 1'
        }

        enrollment_service.enroll_device(
            pairing_code=code_result1['pairing_code'],
            device_identity=device_identity1
        )

        # Try to enroll second device for same worker
        code_result2 = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        device_identity2 = {
            'device_id': str(uuid.uuid4()),
            'worker_id': worker_id,
            'worker_username': 'testworker',
            'device_name': 'Test Phone 2'
        }

        result = enrollment_service.enroll_device(
            pairing_code=code_result2['pairing_code'],
            device_identity=device_identity2
        )

        assert result['success'] is False
        assert result['error'] == 'worker_already_has_device'

    def test_enroll_with_expired_code_fails(self, enrollment_service, pairing_repo):
        """Test enrollment fails with expired code."""
        # Create code
        code_result = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        # Manually expire the code
        import os
        import hmac
        import hashlib
        from datetime import datetime, timezone, timedelta

        pepper = os.getenv('OUTREACH_PAIRING_PEPPER', 'default-pepper-change-in-production')
        code_hash = hmac.new(
            pepper.encode('utf-8'),
            code_result['pairing_code'].encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        past = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(
            timespec='milliseconds'
        ).replace('+00:00', 'Z')

        conn = pairing_repo._get_connection()
        try:
            conn.execute(
                "UPDATE outreach_pairing_codes SET expires_at = ? WHERE code_hash = ?",
                (past, code_hash)
            )
            conn.commit()
        finally:
            conn.close()

        # Try to enroll
        device_identity = {
            'device_id': str(uuid.uuid4()),
            'worker_id': str(uuid.uuid4()),
            'worker_username': 'testworker',
            'device_name': 'Test Phone'
        }

        result = enrollment_service.enroll_device(
            pairing_code=code_result['pairing_code'],
            device_identity=device_identity
        )

        assert result['success'] is False
        assert result['error'] == 'code_expired'


class TestCancelPairingCode:
    """Tests for cancel_pairing_code method."""

    def test_cancel_unused_pairing_code(self, enrollment_service, pairing_repo):
        """Test cancelling an unused pairing code."""
        # Create code
        code_result = enrollment_service.create_pairing_code(
            office_id="office-001",
            created_by_user_id="user-123"
        )

        # Cancel code
        success = enrollment_service.cancel_pairing_code(str(code_result['code_id']))
        assert success is True

        # Verify code is cancelled
        import os
        import hmac
        import hashlib

        pepper = os.getenv('OUTREACH_PAIRING_PEPPER', 'default-pepper-change-in-production')
        code_hash = hmac.new(
            pepper.encode('utf-8'),
            code_result['pairing_code'].encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        code_record = pairing_repo.get_code_by_hash(code_hash)
        assert code_record['status'] == 'cancelled'

    def test_cancel_nonexistent_code_returns_false(self, enrollment_service):
        """Test cancelling non-existent code returns False."""
        success = enrollment_service.cancel_pairing_code("99999")
        assert success is False
