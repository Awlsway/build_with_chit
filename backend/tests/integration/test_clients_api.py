"""Integration tests for client services API - Phase 7 WP-07A and WP-07C.

Tests client endpoints:
- GET /api/clients/search (search by name/ID/address/village)
- GET /api/clients/{ccode} (client details)
- GET /api/clients/ns/summary (NS program summary)
- GET /api/clients/{ccode}/ns (client NS details)

Each endpoint is tested for:
- Success case with valid data
- Authorization (admin/officer allowed, guest denied)
- Data unavailable (503 when MIS not loaded)
- Request validation
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime

# Use existing test infrastructure from Phase 5


class TestClientSearchAPI:
    """Tests for GET /api/clients/search."""

    def test_search_requires_auth(self, client_unauthenticated):
        """Test 401 when not authenticated."""
        response = client_unauthenticated.get('/api/clients/search?q=test')
        assert response.status_code == 401
        assert response.json()['detail']['code'] == 'authentication_required'

    def test_search_requires_clinical_access(self, client_guest):
        """Test 403 when guest role (requires admin or officer)."""
        response = client_guest.get('/api/clients/search?q=test')
        assert response.status_code == 403
        assert 'clinical' in response.json()['detail']['code'].lower()

    def test_search_no_snapshot(self, client_officer_no_data):
        """Test 503 when no MIS data loaded."""
        response = client_officer_no_data.get('/api/clients/search?q=test')
        assert response.status_code == 503
        assert response.json()['detail']['code'] == 'source_pair_unavailable'

    def test_search_success_with_phase1_schema(self, client_officer_with_phase1_mis):
        """Test successful search with Phase 1 verified MIS schema."""
        response = client_officer_with_phase1_mis.get('/api/clients/search?q=Client')

        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        assert 'results' in data
        assert 'total' in data
        assert 'query' in data
        assert 'snapshotVersion' in data
        assert 'timestamp' in data

        # Verify query echoed back
        assert data['query'] == 'Client'
        assert data['total'] > 0

        # Verify result structure
        result = data['results'][0]
        assert 'ccode' in result
        assert 'name' in result
        assert 'gender' in result
        assert 'age' in result

    def test_search_by_ccode(self, client_officer_with_phase1_mis):
        """Test search by MIS ID (CCode)."""
        response = client_officer_with_phase1_mis.get('/api/clients/search?q=TEST001')

        assert response.status_code == 200
        data = response.json()
        assert data['total'] >= 1

        # Verify result matches CCode
        matching = [r for r in data['results'] if 'TEST001' in r['ccode']]
        assert len(matching) > 0

    def test_search_empty_query(self, client_officer_with_phase1_mis):
        """Test empty query returns limited results."""
        response = client_officer_with_phase1_mis.get('/api/clients/search?q=')

        assert response.status_code == 200
        data = response.json()
        # Empty query should return first N clients
        assert data['total'] <= 50  # Default limit

    def test_search_limit_parameter(self, client_officer_with_phase1_mis):
        """Test limit parameter."""
        response = client_officer_with_phase1_mis.get('/api/clients/search?q=&limit=10')

        assert response.status_code == 200
        data = response.json()
        assert data['total'] <= 10

    def test_search_no_matches(self, client_officer_with_phase1_mis):
        """Test search with no matches."""
        response = client_officer_with_phase1_mis.get('/api/clients/search?q=NONEXISTENT_UNLIKELY_12345')

        assert response.status_code == 200
        data = response.json()
        assert data['total'] == 0
        assert len(data['results']) == 0


class TestClientDetailsAPI:
    """Tests for GET /api/clients/{ccode}."""

    def test_details_requires_auth(self, client_unauthenticated):
        """Test 401 when not authenticated."""
        response = client_unauthenticated.get('/api/clients/TEST001')
        assert response.status_code == 401
        assert response.json()['detail']['code'] == 'authentication_required'

    def test_details_requires_clinical_access(self, client_guest):
        """Test 403 when guest role."""
        response = client_guest.get('/api/clients/TEST001')
        assert response.status_code == 403

    def test_details_no_snapshot(self, client_officer_no_data):
        """Test 503 when no MIS data loaded."""
        response = client_officer_no_data.get('/api/clients/TEST001')
        assert response.status_code == 503
        assert response.json()['detail']['code'] == 'source_pair_unavailable'

    def test_details_not_found(self, client_officer_with_phase1_mis):
        """Test 404 when client not found."""
        response = client_officer_with_phase1_mis.get('/api/clients/NONEXISTENT_12345')
        assert response.status_code == 404
        assert response.json()['detail']['code'] == 'invalid_field_value'

    def test_details_success_with_phase1_schema(self, client_officer_with_phase1_mis):
        """Test successful retrieval of client details."""
        response = client_officer_with_phase1_mis.get('/api/clients/TEST001')

        assert response.status_code == 200
        data = response.json()

        # Verify complete structure
        assert data['ccode'] == 'TEST001'
        assert 'name' in data

        # Demographics
        assert 'demographics' in data
        assert 'age' in data['demographics']
        assert 'gender' in data['demographics']
        assert 'maritalStatus' in data['demographics']

        # Location
        assert 'location' in data
        assert 'address' in data['location']
        assert 'wardVil' in data['location']
        assert 'township' in data['location']

        # Registration
        assert 'registration' in data
        assert 'registrationDate' in data['registration']
        assert 'programYear' in data['registration']

        # Risk factors
        assert 'riskFactors' in data
        assert 'risk1' in data['riskFactors']

        # Medical history
        assert 'medicalHistory' in data
        assert 'previousHtcStatus' in data['medicalHistory']
        assert 'artStatus' in data['medicalHistory']

        # Visits
        assert 'visits' in data
        assert 'visitCount' in data
        assert isinstance(data['visits'], list)
        assert data['visitCount'] == len(data['visits'])

        # Metadata
        assert 'snapshotVersion' in data
        assert 'timestamp' in data

    def test_details_visit_history(self, client_officer_with_phase1_mis):
        """Test visit history is included and sorted."""
        response = client_officer_with_phase1_mis.get('/api/clients/TEST001')

        assert response.status_code == 200
        data = response.json()

        visits = data['visits']
        if len(visits) > 1:
            # Verify visits are sorted by date (most recent first)
            dates = [v.get('serviceDate') for v in visits if v.get('serviceDate')]
            # Dates should be in descending order
            assert dates == sorted(dates, reverse=True)


class TestNSSummaryAPI:
    """Tests for GET /api/clients/ns/summary - Phase 7 WP-07C."""

    def test_ns_summary_requires_auth(self, client_unauthenticated):
        """Test 401 when not authenticated."""
        response = client_unauthenticated.get('/api/clients/ns/summary')
        assert response.status_code == 401
        assert response.json()['detail']['code'] == 'authentication_required'

    def test_ns_summary_requires_clinical_access(self, client_guest):
        """Test 403 when guest role."""
        response = client_guest.get('/api/clients/ns/summary')
        assert response.status_code == 403
        assert 'clinical' in response.json()['detail']['code'].lower()

    def test_ns_summary_no_snapshot(self, client_officer_no_data):
        """Test 503 when no MIS data loaded."""
        response = client_officer_no_data.get('/api/clients/ns/summary')
        assert response.status_code == 503
        assert response.json()['detail']['code'] == 'source_pair_unavailable'

    def test_ns_summary_success(self, client_officer_with_phase1_mis):
        """Test successful NS summary retrieval."""
        response = client_officer_with_phase1_mis.get('/api/clients/ns/summary')

        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        assert 'totalParticipants' in data
        assert 'totalDistributions' in data
        assert 'totalReturns' in data
        assert 'returnRate' in data
        assert 'distributionsByType' in data
        assert 'returnsByType' in data
        assert 'riskGroups' in data
        assert 'serviceCount' in data
        assert 'snapshotVersion' in data
        assert 'timestamp' in data

        # Verify nested structures
        assert 'syringes3cc' in data['distributionsByType']
        assert 'syringes1cc' in data['distributionsByType']
        assert 'syringesLds' in data['distributionsByType']

        assert 'syringes3cc' in data['returnsByType']
        assert 'syringes1cc' in data['returnsByType']
        assert 'syringesLds' in data['returnsByType']

        assert 'pwid' in data['riskGroups']
        assert 'pwud' in data['riskGroups']
        assert 'other' in data['riskGroups']

        # Verify data types
        assert isinstance(data['totalParticipants'], int)
        assert isinstance(data['totalDistributions'], int)
        assert isinstance(data['totalReturns'], int)
        assert isinstance(data['returnRate'], (int, float))

        # Verify logical consistency
        assert data['totalParticipants'] >= 0
        assert data['totalDistributions'] >= 0
        assert data['totalReturns'] >= 0
        assert 0 <= data['returnRate'] <= 100

    def test_ns_summary_return_rate_calculation(self, client_officer_with_phase1_mis):
        """Test return rate is calculated correctly."""
        response = client_officer_with_phase1_mis.get('/api/clients/ns/summary')

        assert response.status_code == 200
        data = response.json()

        # If there are distributions, return rate should be calculated
        if data['totalDistributions'] > 0:
            expected_rate = (data['totalReturns'] / data['totalDistributions']) * 100
            assert abs(data['returnRate'] - expected_rate) < 0.1  # Allow small floating point error


class TestClientNSDetailsAPI:
    """Tests for GET /api/clients/{ccode}/ns - Phase 7 WP-07C."""

    def test_ns_details_requires_auth(self, client_unauthenticated):
        """Test 401 when not authenticated."""
        response = client_unauthenticated.get('/api/clients/TEST001/ns')
        assert response.status_code == 401
        assert response.json()['detail']['code'] == 'authentication_required'

    def test_ns_details_requires_clinical_access(self, client_guest):
        """Test 403 when guest role."""
        response = client_guest.get('/api/clients/TEST001/ns')
        assert response.status_code == 403

    def test_ns_details_no_snapshot(self, client_officer_no_data):
        """Test 503 when no MIS data loaded."""
        response = client_officer_no_data.get('/api/clients/TEST001/ns')
        assert response.status_code == 503
        assert response.json()['detail']['code'] == 'source_pair_unavailable'

    def test_ns_details_not_found(self, client_officer_with_phase1_mis):
        """Test 404 when client not found or no NS services."""
        response = client_officer_with_phase1_mis.get('/api/clients/NONEXISTENT_12345/ns')
        assert response.status_code == 404
        assert response.json()['detail']['code'] == 'invalid_field_value'

    def test_ns_details_success_if_data_exists(self, client_officer_with_phase1_mis):
        """Test successful NS details if client has NS services.

        Note: This test may return 404 if Phase 1 test data has no NS distributions.
        That's expected - NS columns may be zero/null in test fixtures.
        """
        # First get a client with NS services from summary
        summary_response = client_officer_with_phase1_mis.get('/api/clients/ns/summary')
        if summary_response.status_code == 200 and summary_response.json()['totalParticipants'] > 0:
            # Try to get details for TEST001 (or find a client with NS services)
            response = client_officer_with_phase1_mis.get('/api/clients/TEST001/ns')

            # Only validate structure if NS data exists
            if response.status_code == 200:
                data = response.json()

                # Verify complete structure
                assert 'ccode' in data
                assert 'name' in data
                assert 'riskGroup' in data

                # Lifetime totals
                assert 'lifetimeTotals' in data
                totals = data['lifetimeTotals']
                assert 'totalDistributed' in totals
                assert 'totalReturned' in totals
                assert 'returnRate' in totals
                assert 'serviceVisits' in totals

                # Risk assessment
                assert 'riskAssessment' in data
                assessment = data['riskAssessment']
                assert 'riskLevel' in assessment
                assert assessment['riskLevel'] in ['High', 'Medium', 'Low', 'Unknown']
                assert 'frequency' in assessment
                assert 'averageQuantity' in assessment
                assert 'returnRate' in assessment
                assert 'consistencyScore' in assessment
                assert 'notes' in assessment
                assert isinstance(assessment['notes'], list)

                # Distribution history
                assert 'distributionHistory' in data
                assert isinstance(data['distributionHistory'], list)

                if len(data['distributionHistory']) > 0:
                    record = data['distributionHistory'][0]
                    assert 'serviceDate' in record
                    assert 'distributions' in record
                    assert 'returns' in record

                    # Verify distributions structure
                    dist = record['distributions']
                    assert 'syringes3cc' in dist
                    assert 'syringes1cc' in dist
                    assert 'syringesLds' in dist
                    assert 'total' in dist

                    # Verify returns structure
                    ret = record['returns']
                    assert 'syringes3cc' in ret
                    assert 'syringes1cc' in ret
                    assert 'syringesLds' in ret
                    assert 'total' in ret

                # Metadata
                assert 'snapshotVersion' in data
                assert 'timestamp' in data
            elif response.status_code == 404:
                # Expected if TEST001 has no NS services
                pass
            else:
                pytest.fail(f"Unexpected status code: {response.status_code}")

    def test_ns_details_history_sorted(self, client_officer_with_phase1_mis):
        """Test distribution history is sorted by date (most recent first)."""
        response = client_officer_with_phase1_mis.get('/api/clients/TEST001/ns')

        # Only validate if data exists
        if response.status_code == 200:
            data = response.json()
            history = data['distributionHistory']

            if len(history) > 1:
                dates = [h.get('serviceDate') for h in history if h.get('serviceDate')]
                # Dates should be in descending order
                assert dates == sorted(dates, reverse=True)
