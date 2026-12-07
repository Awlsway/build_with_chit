"""Tests for untested clients service - WP-07B."""
import pytest
from unittest.mock import Mock
from backend.app.services.clients.untested import (
    get_untested_clients,
    generate_untested_csv,
    _matches_filters,
    _calculate_risk_level
)


@pytest.fixture
def mock_snapshot():
    """Mock data snapshot with test clients and HIV tests."""
    snapshot = Mock()
    snapshot.has_mis.return_value = True

    # Sample clients
    snapshot.mis_data = {
        '01Client': [
            {
                'CCode': 'C001',
                'CName': 'Test Client 1',
                'Age': 25,
                'Genders': 1,  # Male
                'Address': '123 Main St',
                'WardVil': 1,
                'Township': 10,
                'RDate': '2024-01-15',
                'Risk1': 1,
                'Risk2': 0
            },
            {
                'CCode': 'C002',
                'CName': 'Test Client 2',
                'Age': 35,
                'Genders': 2,  # Female
                'Address': '456 Oak Ave',
                'WardVil': 2,
                'Township': 20,
                'RDate': '2024-02-20',
                'Risk1': 2,
                'Risk2': 1
            },
            {
                'CCode': 'C003',
                'CName': 'Tested Client',
                'Age': 30,
                'Genders': 1,
                'Address': '789 Pine Rd',
                'WardVil': 3,
                'Township': 10,
                'RDate': '2024-03-10',
                'Risk1': 0,
                'Risk2': 0
            }
        ],
        '05HIV': [
            # C003 has a test, should be excluded
            {
                'CCode': 'C003',
                'Testing Date': '2024-06-01'
            }
        ]
    }

    return snapshot


def test_get_untested_clients_basic(mock_snapshot):
    """Test basic untested clients query."""
    results = get_untested_clients(mock_snapshot)

    # Should return C001 and C002, not C003 (has HIV test)
    assert len(results) == 2

    ccodes = [r['ccode'] for r in results]
    assert 'C001' in ccodes
    assert 'C002' in ccodes
    assert 'C003' not in ccodes


def test_get_untested_clients_no_mis_data():
    """Test error when MIS data not loaded."""
    snapshot = Mock()
    snapshot.has_mis.return_value = False

    with pytest.raises(ValueError, match='MIS data not loaded'):
        get_untested_clients(snapshot)


def test_get_untested_clients_age_filter(mock_snapshot):
    """Test age range filtering."""
    # Filter for ages 30-40
    results = get_untested_clients(
        mock_snapshot,
        age_min=30,
        age_max=40
    )

    # Should only return C002 (age 35)
    assert len(results) == 1
    assert results[0]['ccode'] == 'C002'
    assert results[0]['age'] == 35


def test_get_untested_clients_gender_filter(mock_snapshot):
    """Test gender filtering."""
    # Filter for Female
    results = get_untested_clients(
        mock_snapshot,
        gender='Female'
    )

    # Should only return C002
    assert len(results) == 1
    assert results[0]['ccode'] == 'C002'
    assert results[0]['gender'] == 'Female'


def test_get_untested_clients_township_filter(mock_snapshot):
    """Test township filtering."""
    # Filter for township 10
    results = get_untested_clients(
        mock_snapshot,
        township=10
    )

    # Should only return C001 (C003 is tested)
    assert len(results) == 1
    assert results[0]['ccode'] == 'C001'
    assert results[0]['township'] == 10


def test_get_untested_clients_risk_filter(mock_snapshot):
    """Test risk level filtering."""
    # Filter for high risk
    results = get_untested_clients(
        mock_snapshot,
        risk_level='high'
    )

    # C002 should be high risk (age 35, Risk1=2, Risk2=1)
    assert len(results) == 1
    assert results[0]['ccode'] == 'C002'
    assert results[0]['riskLevel'] == 'high'


def test_get_untested_clients_sorting(mock_snapshot):
    """Test result sorting."""
    # Sort by age ascending
    results = get_untested_clients(
        mock_snapshot,
        sort_by='age',
        sort_order='asc'
    )

    assert len(results) == 2
    assert results[0]['age'] == 25  # C001
    assert results[1]['age'] == 35  # C002

    # Sort by age descending
    results = get_untested_clients(
        mock_snapshot,
        sort_by='age',
        sort_order='desc'
    )

    assert results[0]['age'] == 35  # C002
    assert results[1]['age'] == 25  # C001


def test_matches_filters_age():
    """Test age filter matching."""
    client = {'Age': 25}

    assert _matches_filters(client, age_min=20, age_max=30, gender=None, township=None)
    assert not _matches_filters(client, age_min=30, age_max=40, gender=None, township=None)
    assert _matches_filters(client, age_min=25, age_max=25, gender=None, township=None)


def test_matches_filters_gender():
    """Test gender filter matching."""
    client = {'Genders': 1}  # Male

    assert _matches_filters(client, None, None, 'Male', None)
    assert not _matches_filters(client, None, None, 'Female', None)


def test_matches_filters_township():
    """Test township filter matching."""
    client = {'Township': 10}

    assert _matches_filters(client, None, None, None, 10)
    assert not _matches_filters(client, None, None, None, 20)


def test_calculate_risk_level_high():
    """Test high risk calculation."""
    # Young adult (25) + Risk1=2 + Risk2=1 = high risk
    client = {
        'Age': 25,
        'Risk1': 2,
        'Risk2': 1,
        'Previous HTC Status': None
    }

    risk = _calculate_risk_level(client)
    assert risk == 'high'


def test_calculate_risk_level_medium():
    """Test medium risk calculation."""
    # Young adult (30) + Risk1=1 = medium risk
    client = {
        'Age': 30,
        'Risk1': 1,
        'Risk2': 0,
        'Previous HTC Status': None
    }

    risk = _calculate_risk_level(client)
    assert risk == 'medium'


def test_calculate_risk_level_low():
    """Test low risk calculation."""
    # Older adult (55) + no risk factors = low risk
    client = {
        'Age': 55,
        'Risk1': 0,
        'Risk2': 0,
        'Previous HTC Status': None
    }

    risk = _calculate_risk_level(client)
    assert risk == 'low'


def test_generate_csv():
    """Test CSV generation."""
    clients = [
        {
            'ccode': 'C001',
            'name': 'Test Client',
            'age': 25,
            'gender': 'Male',
            'township': 10,
            'wardVil': 1,
            'address': '123 Main St',
            'registrationDate': '2024-01-15',
            'riskLevel': 'high',
            'risk1': 2,
            'risk2': 1
        }
    ]

    csv_content = generate_untested_csv(clients)

    # Check UTF-8 BOM present
    assert csv_content.startswith('﻿')

    # Check header row
    assert 'MIS ID' in csv_content
    assert 'Name' in csv_content
    assert 'Risk Level' in csv_content

    # Check data row
    assert 'C001' in csv_content
    assert 'Test Client' in csv_content
    assert 'high' in csv_content


def test_generate_csv_empty():
    """Test CSV generation with no results."""
    csv_content = generate_untested_csv([])

    # Should still have header
    assert 'MIS ID' in csv_content
    assert 'Name' in csv_content
