"""Tests for CertificateService."""
import pytest
import uuid
import hashlib
from pathlib import Path
from datetime import datetime, timezone, timedelta

from app.repositories.outreach.storage_repo import OutreachStorageRepository
from app.repositories.outreach.certificates import CertificateRepository
from app.repositories.outreach.devices import DeviceRepository
from app.repositories.outreach.workers import WorkerRepository
from app.services.outreach.certificate import CertificateService
from app.repositories.outreach.constants import TrustStatus, CertificateStatus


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
def certificate_repo(db_path, storage_repo):
    """Create certificate repository."""
    return CertificateRepository(db_path)


@pytest.fixture
def device_repo(db_path, storage_repo):
    """Create device repository."""
    return DeviceRepository(db_path)


@pytest.fixture
def worker_repo(db_path, storage_repo):
    """Create worker repository."""
    return WorkerRepository(db_path)


@pytest.fixture
def certificate_service(certificate_repo, device_repo):
    """Create certificate service."""
    return CertificateService(
        certificate_repo=certificate_repo,
        device_repo=device_repo
    )


@pytest.fixture
def enrolled_device(device_repo, worker_repo):
    """Create an enrolled device for testing."""
    worker_id = str(uuid.uuid4())
    device_id = str(uuid.uuid4())

    # Create worker
    worker_repo.create_worker({
        'worker_id': worker_id,
        'username': 'testworker',
        'display_name': 'Test Worker',
        'status': 'provisional',
        'current_revision': 0
    })

    # Create device
    now = datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
    credential_verifier = hashlib.sha256(b'test-credential').hexdigest()

    device_repo.create_device({
        'device_id': device_id,
        'device_name': 'Test Phone',
        'worker_id': worker_id,
        'credential_verifier': credential_verifier,
        'status': 'active',
        'paired_at': now,
        'certificate_sha256': None,
        'certificate_generation': None,
        'trust_status': TrustStatus.PENDING_BOOTSTRAP.value
    })

    return {
        'device_id': device_id,
        'worker_id': worker_id
    }


class TestIssueCertificate:
    """Tests for issue_certificate method."""

    def test_issue_certificate_on_enrollment(self, certificate_service, enrolled_device, certificate_repo, device_repo):
        """Test issuing initial certificate for newly enrolled device."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        result = certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={
                'certificate_sha256': certificate_sha256
            }
        )

        assert result['success'] is True
        assert result['error'] is None
        assert result['certificate_id'] is not None
        assert result['generation'] == 1
        assert result['certificate_sha256'] == certificate_sha256

        # Verify certificate created
        cert = certificate_repo.get_active_certificate(device_id)
        assert cert is not None
        assert cert['generation'] == 1
        assert cert['certificate_sha256'] == certificate_sha256
        assert cert['status'] == CertificateStatus.ACTIVE.value

        # Verify device updated
        device = device_repo.get_device_by_id(device_id)
        assert device['certificate_sha256'] == certificate_sha256
        assert device['certificate_generation'] == 1
        assert device['trust_status'] == TrustStatus.PENDING_BOOTSTRAP.value

    def test_reject_certificate_for_nonexistent_device(self, certificate_service):
        """Test rejecting certificate issuance for non-existent device."""
        result = certificate_service.issue_certificate(
            device_id=str(uuid.uuid4()),
            certificate_data={
                'certificate_sha256': 'abc123'
            }
        )

        assert result['success'] is False
        assert result['error'] == 'device_not_found'

    def test_reject_duplicate_certificate(self, certificate_service, enrolled_device):
        """Test rejecting duplicate certificate issuance."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Issue first certificate
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        # Try to issue second certificate
        result = certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': 'different-cert'}
        )

        assert result['success'] is False
        assert result['error'] == 'device_already_has_certificate'


class TestCreateRenewalGrant:
    """Tests for create_renewal_grant method."""

    def test_create_renewal_grant_successfully(self, certificate_service, enrolled_device, device_repo):
        """Test creating renewal grant for renewable device."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Issue certificate
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        # Update device to confirmed trust status (make it renewable)
        device_repo.update_certificate_info(
            device_id=device_id,
            certificate_sha256=certificate_sha256,
            certificate_generation=1,
            trust_status=TrustStatus.CONFIRMED.value
        )

        # Create renewal grant
        result = certificate_service.create_renewal_grant(
            device_id=device_id,
            created_by_user_id='user-123'
        )

        assert result['success'] is True
        assert result['error'] is None
        assert result['grant_id'] is not None
        assert result['from_generation'] == 1
        assert result['to_generation'] == 2
        assert result['expires_at'] is not None

        # Verify grant ID is a UUID
        assert uuid.UUID(result['grant_id'])

    def test_reject_renewal_for_nonexistent_device(self, certificate_service):
        """Test rejecting renewal grant for non-existent device."""
        result = certificate_service.create_renewal_grant(
            device_id=str(uuid.uuid4()),
            created_by_user_id='user-123'
        )

        assert result['success'] is False
        assert result['error'] == 'device_not_found'

    def test_reject_renewal_for_device_without_certificate(self, certificate_service, enrolled_device):
        """Test rejecting renewal grant for device without certificate."""
        result = certificate_service.create_renewal_grant(
            device_id=enrolled_device['device_id'],
            created_by_user_id='user-123'
        )

        assert result['success'] is False
        assert result['error'] == 'no_active_certificate'

    def test_reject_renewal_for_non_renewable_device(self, certificate_service, enrolled_device):
        """Test rejecting renewal grant for device not in renewable state."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Issue certificate (device is in PENDING_BOOTSTRAP state, not renewable)
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        # Try to create renewal grant
        result = certificate_service.create_renewal_grant(
            device_id=device_id,
            created_by_user_id='user-123'
        )

        assert result['success'] is False
        assert result['error'] == 'device_not_renewable'


class TestClaimRenewal:
    """Tests for claim_renewal method."""

    def test_claim_renewal_successfully(self, certificate_service, enrolled_device, device_repo, certificate_repo):
        """Test device successfully claims a renewal grant."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Setup: Issue certificate and make device renewable
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        device_repo.update_certificate_info(
            device_id=device_id,
            certificate_sha256=certificate_sha256,
            certificate_generation=1,
            trust_status=TrustStatus.CONFIRMED.value
        )

        # Create renewal grant
        grant_result = certificate_service.create_renewal_grant(
            device_id=device_id,
            created_by_user_id='user-123'
        )

        # Claim renewal
        claim_result = certificate_service.claim_renewal(
            grant_id=grant_result['grant_id'],
            device_id=device_id
        )

        assert claim_result['success'] is True
        assert claim_result['error'] is None
        assert claim_result['receipt_id'] is not None

        # Verify receipt ID is a UUID
        assert uuid.UUID(claim_result['receipt_id'])

        # Verify renewal is marked as claimed
        renewal = certificate_repo.get_renewal_by_grant_id(grant_result['grant_id'])
        assert renewal['status'] == 'claimed'
        assert renewal['receipt_id'] == claim_result['receipt_id']

    def test_reject_claim_for_nonexistent_grant(self, certificate_service, enrolled_device):
        """Test rejecting claim for non-existent renewal grant."""
        result = certificate_service.claim_renewal(
            grant_id=str(uuid.uuid4()),
            device_id=enrolled_device['device_id']
        )

        assert result['success'] is False
        assert result['error'] == 'grant_not_found'

    def test_reject_claim_from_wrong_device(self, certificate_service, enrolled_device, device_repo):
        """Test rejecting claim from wrong device."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Setup: Issue certificate and make device renewable
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        device_repo.update_certificate_info(
            device_id=device_id,
            certificate_sha256=certificate_sha256,
            certificate_generation=1,
            trust_status=TrustStatus.CONFIRMED.value
        )

        # Create renewal grant
        grant_result = certificate_service.create_renewal_grant(
            device_id=device_id,
            created_by_user_id='user-123'
        )

        # Try to claim from different device
        wrong_device_id = str(uuid.uuid4())
        result = certificate_service.claim_renewal(
            grant_id=grant_result['grant_id'],
            device_id=wrong_device_id
        )

        assert result['success'] is False
        assert result['error'] == 'device_mismatch'

    def test_reject_claim_for_already_claimed_grant(self, certificate_service, enrolled_device, device_repo):
        """Test rejecting claim for already-claimed grant."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Setup
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        device_repo.update_certificate_info(
            device_id=device_id,
            certificate_sha256=certificate_sha256,
            certificate_generation=1,
            trust_status=TrustStatus.CONFIRMED.value
        )

        # Create and claim renewal grant
        grant_result = certificate_service.create_renewal_grant(
            device_id=device_id,
            created_by_user_id='user-123'
        )

        certificate_service.claim_renewal(
            grant_id=grant_result['grant_id'],
            device_id=device_id
        )

        # Try to claim again
        result = certificate_service.claim_renewal(
            grant_id=grant_result['grant_id'],
            device_id=device_id
        )

        assert result['success'] is False
        assert 'claimed' in result['error']


class TestConfirmRenewal:
    """Tests for confirm_renewal method."""

    def test_confirm_renewal_successfully(self, certificate_service, enrolled_device, device_repo, certificate_repo):
        """Test device successfully confirms renewal."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Setup: Issue certificate, make renewable, create and claim grant
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        device_repo.update_certificate_info(
            device_id=device_id,
            certificate_sha256=certificate_sha256,
            certificate_generation=1,
            trust_status=TrustStatus.CONFIRMED.value
        )

        grant_result = certificate_service.create_renewal_grant(
            device_id=device_id,
            created_by_user_id='user-123'
        )

        certificate_service.claim_renewal(
            grant_id=grant_result['grant_id'],
            device_id=device_id
        )

        # Confirm renewal
        confirm_result = certificate_service.confirm_renewal(
            grant_id=grant_result['grant_id'],
            device_id=device_id
        )

        assert confirm_result['success'] is True
        assert confirm_result['error'] is None
        assert confirm_result['new_generation'] == 2
        assert confirm_result['certificate_sha256'] is not None

        # Verify new certificate is active
        new_cert = certificate_repo.get_active_certificate(device_id)
        assert new_cert['generation'] == 2
        assert new_cert['status'] == CertificateStatus.ACTIVE.value

        # Verify old certificate is superseded
        old_cert = certificate_repo.get_certificate_by_generation(device_id, 1)
        assert old_cert['status'] == CertificateStatus.SUPERSEDED.value

        # Verify device updated
        device = device_repo.get_device_by_id(device_id)
        assert device['certificate_generation'] == 2

        # Verify renewal is confirmed
        renewal = certificate_repo.get_renewal_by_grant_id(grant_result['grant_id'])
        assert renewal['status'] == 'confirmed'

    def test_reject_confirm_for_nonexistent_grant(self, certificate_service, enrolled_device):
        """Test rejecting confirmation for non-existent grant."""
        result = certificate_service.confirm_renewal(
            grant_id=str(uuid.uuid4()),
            device_id=enrolled_device['device_id']
        )

        assert result['success'] is False
        assert result['error'] == 'grant_not_found'

    def test_reject_confirm_from_wrong_device(self, certificate_service, enrolled_device, device_repo):
        """Test rejecting confirmation from wrong device."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Setup
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        device_repo.update_certificate_info(
            device_id=device_id,
            certificate_sha256=certificate_sha256,
            certificate_generation=1,
            trust_status=TrustStatus.CONFIRMED.value
        )

        grant_result = certificate_service.create_renewal_grant(
            device_id=device_id,
            created_by_user_id='user-123'
        )

        certificate_service.claim_renewal(
            grant_id=grant_result['grant_id'],
            device_id=device_id
        )

        # Try to confirm from different device
        wrong_device_id = str(uuid.uuid4())
        result = certificate_service.confirm_renewal(
            grant_id=grant_result['grant_id'],
            device_id=wrong_device_id
        )

        assert result['success'] is False
        assert result['error'] == 'device_mismatch'

    def test_reject_confirm_for_unclaimed_grant(self, certificate_service, enrolled_device, device_repo):
        """Test rejecting confirmation for unclaimed grant."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Setup: Create grant but don't claim it
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        device_repo.update_certificate_info(
            device_id=device_id,
            certificate_sha256=certificate_sha256,
            certificate_generation=1,
            trust_status=TrustStatus.CONFIRMED.value
        )

        grant_result = certificate_service.create_renewal_grant(
            device_id=device_id,
            created_by_user_id='user-123'
        )

        # Try to confirm without claiming first
        result = certificate_service.confirm_renewal(
            grant_id=grant_result['grant_id'],
            device_id=device_id
        )

        assert result['success'] is False
        assert 'not_claimed' in result['error']


class TestGetCertificateStatus:
    """Tests for get_certificate_status method."""

    def test_get_status_for_device_with_certificate(self, certificate_service, enrolled_device, device_repo):
        """Test getting certificate status for device with certificate."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Issue certificate
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        # Get status
        status = certificate_service.get_certificate_status(device_id)

        assert status['device_id'] == device_id
        assert status['has_certificate'] is True
        assert status['generation'] == 1
        assert status['certificate_sha256'] == certificate_sha256
        assert status['trust_status'] == TrustStatus.PENDING_BOOTSTRAP.value
        assert status['is_renewable'] is False  # Not renewable until trust confirmed

    def test_get_status_for_renewable_device(self, certificate_service, enrolled_device, device_repo):
        """Test getting certificate status for renewable device."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Issue certificate and confirm trust
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        device_repo.update_certificate_info(
            device_id=device_id,
            certificate_sha256=certificate_sha256,
            certificate_generation=1,
            trust_status=TrustStatus.CONFIRMED.value
        )

        # Get status
        status = certificate_service.get_certificate_status(device_id)

        assert status['device_id'] == device_id
        assert status['has_certificate'] is True
        assert status['generation'] == 1
        assert status['trust_status'] == TrustStatus.CONFIRMED.value
        assert status['is_renewable'] is True

    def test_get_status_for_device_without_certificate(self, certificate_service, enrolled_device):
        """Test getting certificate status for device without certificate."""
        status = certificate_service.get_certificate_status(enrolled_device['device_id'])

        assert status['device_id'] == enrolled_device['device_id']
        assert status['has_certificate'] is False
        assert status['generation'] is None
        assert status['certificate_sha256'] is None
        assert status['trust_status'] == TrustStatus.PENDING_BOOTSTRAP.value
        assert status['is_renewable'] is False

    def test_get_status_for_nonexistent_device(self, certificate_service):
        """Test getting certificate status for non-existent device."""
        fake_device_id = str(uuid.uuid4())
        status = certificate_service.get_certificate_status(fake_device_id)

        assert status['device_id'] == fake_device_id
        assert status['has_certificate'] is False
        assert status['generation'] is None
        assert status['certificate_sha256'] is None
        assert status['trust_status'] is None
        assert status['is_renewable'] is False


class TestTrustStateTransitions:
    """Tests for trust state machine transitions."""

    def test_trust_state_pending_to_confirmed(self, certificate_service, enrolled_device, device_repo):
        """Test trust state transition from pending to confirmed."""
        device_id = enrolled_device['device_id']
        certificate_sha256 = hashlib.sha256(f"cert-{device_id}".encode()).hexdigest()

        # Issue certificate (starts in PENDING_BOOTSTRAP)
        certificate_service.issue_certificate(
            device_id=device_id,
            certificate_data={'certificate_sha256': certificate_sha256}
        )

        # Verify initial state
        device = device_repo.get_device_by_id(device_id)
        assert device['trust_status'] == TrustStatus.PENDING_BOOTSTRAP.value

        # Transition to CONFIRMED (simulating bootstrap confirmation)
        device_repo.update_certificate_info(
            device_id=device_id,
            certificate_sha256=certificate_sha256,
            certificate_generation=1,
            trust_status=TrustStatus.CONFIRMED.value
        )

        # Verify new state
        device = device_repo.get_device_by_id(device_id)
        assert device['trust_status'] == TrustStatus.CONFIRMED.value

        # Verify device is now renewable
        status = certificate_service.get_certificate_status(device_id)
        assert status['is_renewable'] is True
