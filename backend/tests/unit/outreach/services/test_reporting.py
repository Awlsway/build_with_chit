"""Tests for ReportingService."""
import pytest
import sqlite3
import tempfile
from pathlib import Path
from datetime import datetime, timezone

from app.repositories.outreach.storage_repo import OutreachStorageRepository
from app.repositories.outreach.workers import WorkerRepository
from app.repositories.outreach.hotspots import HotspotRepository
from app.repositories.outreach.encounters import EncounterRepository
from app.services.outreach.reporting import ReportingService


@pytest.fixture
def temp_db():
    """Create temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'test_outreach.db'
        storage_repo = OutreachStorageRepository(db_path)
        storage_repo.initialize()
        yield db_path


@pytest.fixture
def repositories(temp_db):
    """Create repository instances."""
    worker_repo = WorkerRepository(temp_db)
    hotspot_repo = HotspotRepository(temp_db)
    encounter_repo = EncounterRepository(temp_db)
    return worker_repo, hotspot_repo, encounter_repo


@pytest.fixture
def reporting_service(repositories):
    """Create ReportingService instance."""
    worker_repo, hotspot_repo, encounter_repo = repositories
    return ReportingService(worker_repo, hotspot_repo, encounter_repo)


@pytest.fixture
def sample_data(repositories):
    """Create sample test data."""
    worker_repo, hotspot_repo, encounter_repo = repositories

    # Create workers
    worker1 = {
        'worker_id': 'worker-001',
        'username': 'alice',
        'display_name': 'Alice Worker',
        'status': 'confirmed',
        'current_revision': 1
    }
    worker2 = {
        'worker_id': 'worker-002',
        'username': 'bob',
        'display_name': 'Bob Worker',
        'status': 'confirmed',
        'current_revision': 1
    }
    worker_repo.create_worker(worker1)
    worker_repo.create_worker(worker2)

    # Create hotspots
    hotspot1 = {
        'hotspot_id': 'hotspot-001',
        'worker_id': 'worker-001',
        'name': 'Hotspot A',
        'township': 'Downtown',
        'latitude': 16.8,
        'longitude': 96.1,
        'current_revision': 1
    }
    hotspot2 = {
        'hotspot_id': 'hotspot-002',
        'worker_id': 'worker-002',
        'name': 'Hotspot B',
        'township': 'Uptown',
        'latitude': 16.9,
        'longitude': 96.2,
        'current_revision': 1
    }
    hotspot_repo.create_hotspot(hotspot1)
    hotspot_repo.create_hotspot(hotspot2)

    # Create encounters for January 2026
    encounters_jan = [
        {
            'encounter_id': 'enc-001',
            'worker_id': 'worker-001',
            'hotspot_id': 'hotspot-001',
            'visit_date': '2026-01-15',
            'client_kind': 'New',
            'user_type': 'PWID',
            'gender': 'Male',
            'hiv': 'Non-Reactive',
            'hcv': 'Reactive',
            'hbv': 'Not Tested',
            'syphilis': 'Non-Reactive',
            'dist_3cc': 10,
            'dist_condom': 5,
            'remark': 'Private remark - should not appear',
            'current_revision': 1
        },
        {
            'encounter_id': 'enc-002',
            'worker_id': 'worker-001',
            'hotspot_id': 'hotspot-001',
            'visit_date': '2026-01-20',
            'client_kind': 'Follow-up',
            'user_type': 'PWID',
            'gender': 'Female',
            'hiv': 'Non-Reactive',
            'hcv': 'Non-Reactive',
            'hbv': 'Non-Reactive',
            'syphilis': 'Not Tested',
            'dist_1cc': 5,
            'remark': 'Another private remark',
            'current_revision': 1
        },
        {
            'encounter_id': 'enc-003',
            'worker_id': 'worker-002',
            'hotspot_id': 'hotspot-002',
            'visit_date': '2026-01-25',
            'client_kind': 'New',
            'user_type': 'PWUD',
            'gender': 'Male',
            'hiv': 'Reactive',
            'hcv': 'Non-Reactive',
            'hbv': 'Non-Reactive',
            'syphilis': 'Non-Reactive',
            'dist_3cc': 20,
            'refer_dic': 1,
            'current_revision': 1
        }
    ]

    # Create encounters for February 2026
    encounters_feb = [
        {
            'encounter_id': 'enc-004',
            'worker_id': 'worker-002',
            'hotspot_id': 'hotspot-002',
            'visit_date': '2026-02-10',
            'client_kind': 'New',
            'user_type': 'PWID',
            'gender': 'Male',
            'hiv': 'Non-Reactive',
            'hcv': 'Non-Reactive',
            'hbv': 'Reactive',
            'syphilis': 'Reactive',
            'dist_lds': 15,
            'current_revision': 1
        }
    ]

    for enc in encounters_jan + encounters_feb:
        encounter_repo.create_encounter(enc)

    # Create a deleted encounter (should not appear)
    deleted_enc = {
        'encounter_id': 'enc-deleted',
        'worker_id': 'worker-001',
        'hotspot_id': 'hotspot-001',
        'visit_date': '2026-01-30',
        'client_kind': 'New',
        'user_type': 'PWID',
        'gender': 'Male',
        'hiv': 'Non-Reactive',
        'current_revision': 1
    }
    encounter_repo.create_encounter(deleted_enc)
    encounter_repo.soft_delete_encounter('enc-deleted', datetime.now(timezone.utc).isoformat())

    return {
        'workers': [worker1, worker2],
        'hotspots': [hotspot1, hotspot2],
        'encounters_jan': encounters_jan,
        'encounters_feb': encounters_feb
    }


def test_get_summary_all_data(reporting_service, sample_data):
    """Test getting summary for all data."""
    summary = reporting_service.get_summary()

    assert summary['total_encounters'] == 4  # Excludes deleted
    assert summary['month'] is None

    # Check worker breakdown
    assert len(summary['by_worker']) == 2
    worker_counts = {w['worker_name']: w['count'] for w in summary['by_worker']}
    assert worker_counts['alice'] == 2
    assert worker_counts['bob'] == 2

    # Check hotspot breakdown
    assert len(summary['by_hotspot']) == 2
    hotspot_counts = {h['hotspot_name']: h['count'] for h in summary['by_hotspot']}
    assert hotspot_counts['Hotspot A'] == 2
    assert hotspot_counts['Hotspot B'] == 2

    # Check test counts
    test_counts = summary['test_counts']
    assert test_counts['hiv_tested'] == 4
    assert test_counts['hiv_reactive'] == 1  # Only enc-003
    assert test_counts['hcv_tested'] == 4
    assert test_counts['hcv_reactive'] == 1  # Only enc-001
    assert test_counts['hbv_tested'] == 3  # enc-001 not tested
    assert test_counts['hbv_reactive'] == 1  # Only enc-004


def test_get_summary_filtered_by_month(reporting_service, sample_data):
    """Test getting summary filtered by month."""
    summary = reporting_service.get_summary(month='2026-01')

    assert summary['total_encounters'] == 3  # Only January
    assert summary['month'] == '2026-01'

    # Check test counts for January only
    test_counts = summary['test_counts']
    assert test_counts['hiv_tested'] == 3
    assert test_counts['hiv_reactive'] == 1  # enc-003


def test_get_summary_filtered_by_worker(reporting_service, sample_data):
    """Test getting summary filtered by worker."""
    summary = reporting_service.get_summary(worker_id='worker-001')

    assert summary['total_encounters'] == 2  # Only Alice's encounters
    assert len(summary['by_worker']) == 1
    assert summary['by_worker'][0]['worker_name'] == 'alice'


def test_get_summary_filtered_by_hotspot(reporting_service, sample_data):
    """Test getting summary filtered by hotspot."""
    summary = reporting_service.get_summary(hotspot_id='hotspot-002')

    assert summary['total_encounters'] == 2  # Only Hotspot B
    assert len(summary['by_hotspot']) == 1
    assert summary['by_hotspot'][0]['hotspot_name'] == 'Hotspot B'


def test_get_summary_month_and_worker(reporting_service, sample_data):
    """Test getting summary with multiple filters."""
    summary = reporting_service.get_summary(month='2026-01', worker_id='worker-001')

    assert summary['total_encounters'] == 2
    assert summary['month'] == '2026-01'


def test_get_records_with_pagination(reporting_service, sample_data):
    """Test getting records with pagination."""
    result = reporting_service.get_records(page=1, page_size=2)

    assert len(result['records']) == 2
    assert result['pagination']['page'] == 1
    assert result['pagination']['page_size'] == 2
    assert result['pagination']['total_count'] == 4
    assert result['pagination']['total_pages'] == 2

    # Get second page
    result_page2 = reporting_service.get_records(page=2, page_size=2)
    assert len(result_page2['records']) == 2


def test_get_records_privacy_filtering(reporting_service, sample_data):
    """Test that records exclude private data."""
    result = reporting_service.get_records()

    for record in result['records']:
        # Privacy rules: NO client_code, NO remark, NO GPS
        assert 'client_code' not in record
        assert 'remark' not in record
        assert 'gps_latitude' not in record
        assert 'gps_longitude' not in record
        assert 'latitude' not in record
        assert 'longitude' not in record

        # Should have safe data
        assert 'encounter_id' in record
        assert 'visit_date' in record
        assert 'worker_name' in record
        assert 'hotspot_name' in record
        assert 'test_results' in record


def test_get_records_filtered_by_month(reporting_service, sample_data):
    """Test getting records filtered by month."""
    result = reporting_service.get_records(month='2026-01')

    assert result['pagination']['total_count'] == 3
    for record in result['records']:
        assert record['visit_date'].startswith('2026-01')


def test_get_records_excludes_deleted(reporting_service, sample_data):
    """Test that deleted encounters are excluded."""
    result = reporting_service.get_records()

    # Should not include the deleted encounter
    encounter_ids = [r['encounter_id'] for r in result['records']]
    assert 'enc-deleted' not in encounter_ids
    assert result['pagination']['total_count'] == 4


def test_get_available_months(reporting_service, sample_data):
    """Test getting available months."""
    months = reporting_service.get_available_months()

    assert len(months) == 2
    assert '2026-02' in months
    assert '2026-01' in months
    # Should be sorted descending
    assert months[0] == '2026-02'
    assert months[1] == '2026-01'


def test_get_filter_options_for_month(reporting_service, sample_data):
    """Test getting filter options for a specific month."""
    options = reporting_service.get_filter_options(month='2026-01')

    # January has both workers
    assert len(options['workers']) == 2
    worker_names = [w['worker_name'] for w in options['workers']]
    assert 'alice' in worker_names
    assert 'bob' in worker_names

    # January has both hotspots
    assert len(options['hotspots']) == 2


def test_get_filter_options_for_february(reporting_service, sample_data):
    """Test getting filter options for February."""
    options = reporting_service.get_filter_options(month='2026-02')

    # February has only Bob
    assert len(options['workers']) == 1
    assert options['workers'][0]['worker_name'] == 'bob'

    # February has only Hotspot B
    assert len(options['hotspots']) == 1
    assert options['hotspots'][0]['hotspot_name'] == 'Hotspot B'


def test_normalize_test_result(reporting_service):
    """Test test result normalization."""
    assert reporting_service._normalize_test_result('Non reactive') == 'Non-Reactive'
    assert reporting_service._normalize_test_result('Non-Reactive') == 'Non-Reactive'
    assert reporting_service._normalize_test_result('Reactive') == 'Reactive'
    assert reporting_service._normalize_test_result('No') == 'Not Tested'
    assert reporting_service._normalize_test_result('Not Done') == 'Not Tested'
    assert reporting_service._normalize_test_result(None) == 'Not Tested'


def test_is_performed_test(reporting_service):
    """Test performed test detection."""
    assert reporting_service._is_performed_test('Non-Reactive') is True
    assert reporting_service._is_performed_test('Reactive') is True
    assert reporting_service._is_performed_test('Inconclusive') is True
    assert reporting_service._is_performed_test('Not Tested') is False
    assert reporting_service._is_performed_test('No') is False
    assert reporting_service._is_performed_test(None) is False


def test_is_reactive(reporting_service):
    """Test reactive result detection."""
    assert reporting_service._is_reactive('Reactive') is True
    assert reporting_service._is_reactive('reactive') is True
    assert reporting_service._is_reactive('Non-Reactive') is False
    assert reporting_service._is_reactive('Not Tested') is False
    assert reporting_service._is_reactive(None) is False


def test_empty_database(reporting_service):
    """Test reporting on empty database."""
    summary = reporting_service.get_summary()

    assert summary['total_encounters'] == 0
    assert len(summary['by_worker']) == 0
    assert len(summary['by_hotspot']) == 0
    assert all(count == 0 for count in summary['test_counts'].values())

    # Records
    result = reporting_service.get_records()
    assert len(result['records']) == 0
    assert result['pagination']['total_count'] == 0
    assert result['pagination']['total_pages'] == 0

    # Months
    months = reporting_service.get_available_months()
    assert len(months) == 0


def test_test_results_in_records(reporting_service, sample_data):
    """Test that test results are properly included in records."""
    result = reporting_service.get_records(month='2026-01')

    # Find enc-001 which has multiple tests
    enc_001 = next(r for r in result['records'] if r['encounter_id'] == 'enc-001')

    test_results = enc_001['test_results']
    assert len(test_results) == 4  # HIV, HCV, HBV, Syphilis

    # Check test names and results
    test_dict = {t['test']: t['result'] for t in test_results}
    assert test_dict['HIV'] == 'Non-Reactive'
    assert test_dict['HCV'] == 'Reactive'
    assert test_dict['HBV'] == 'Not Tested'
    assert test_dict['Syphilis'] == 'Non-Reactive'


def test_distributions_in_records(reporting_service, sample_data):
    """Test that distribution data is included in records."""
    result = reporting_service.get_records()

    # Find enc-001
    enc_001 = next(r for r in result['records'] if r['encounter_id'] == 'enc-001')

    distributions = enc_001['distributions']
    assert distributions['3cc'] == 10
    assert distributions['condom'] == 5
    assert distributions['1cc'] == 0  # Not distributed in this encounter


def test_referral_in_records(reporting_service, sample_data):
    """Test that referral flag is included."""
    result = reporting_service.get_records()

    # Find enc-003 which has referral
    enc_003 = next(r for r in result['records'] if r['encounter_id'] == 'enc-003')
    assert enc_003['referred_to_dic'] is True

    # Find enc-001 which has no referral
    enc_001 = next(r for r in result['records'] if r['encounter_id'] == 'enc-001')
    assert enc_001['referred_to_dic'] is False
