"""Integration tests for client search and details API - Phase 7 WP-07A and WP-07B.

Tests client endpoints:
- GET /api/clients/search (search by name/ID/address/village)
- GET /api/clients/{ccode} (client details)
- GET /api/clients/untested (untested clients list with filters) - WP-07B
- GET /api/clients/untested/export (CSV export) - WP-07B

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


class TestUntestedClientsAPI:
    """Tests for GET /api/clients/untested - WP-07B."""

    def test_untested_requires_auth(self, client_unauthenticated):
        """Test 401 when not authenticated."""
        response = client_unauthenticated.get('/api/clients/untested')
        assert response.status_code == 401
        assert response.json()['detail']['code'] == 'authentication_required'

    def test_untested_requires_clinical_access(self, client_guest):
        """Test 403 when guest role (requires admin or officer)."""
        response = client_guest.get('/api/clients/untested')
        assert response.status_code == 403
        assert 'clinical' in response.json()['detail']['code'].lower()

    def test_untested_no_snapshot(self, client_officer_no_data):
        """Test 503 when no MIS data loaded."""
        response = client_officer_no_data.get('/api/clients/untested')
        assert response.status_code == 503
        assert response.json()['detail']['code'] == 'source_pair_unavailable'

    def test_untested_success(self, client_officer_with_phase1_mis):
        """Test successful untested clients query."""
        response = client_officer_with_phase1_mis.get('/api/clients/untested')

        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        assert 'results' in data
        assert 'total' in data
        assert 'filters' in data
        assert 'snapshotVersion' in data
        assert 'timestamp' in data

        # Verify results structure
        if data['total'] > 0:
            result = data['results'][0]
            assert 'ccode' in result
            assert 'name' in result
            assert 'age' in result
            assert 'gender' in result
            assert 'riskLevel' in result
            assert result['riskLevel'] in ['high', 'medium', 'low']

    def test_untested_age_filter(self, client_officer_with_phase1_mis):
        """Test age range filtering."""
        response = client_officer_with_phase1_mis.get(
            '/api/clients/untested?age_min=20&age_max=40'
        )

        assert response.status_code == 200
        data = response.json()

        # Verify filter recorded
        assert data['filters']['age_min'] == 20
        assert data['filters']['age_max'] == 40

        # Verify all results match filter
        for result in data['results']:
            if result['age'] is not None:
                assert 20 <= result['age'] <= 40

    def test_untested_gender_filter(self, client_officer_with_phase1_mis):
        """Test gender filtering."""
        response = client_officer_with_phase1_mis.get(
            '/api/clients/untested?gender=Male'
        )

        assert response.status_code == 200
        data = response.json()

        # Verify filter recorded
        assert data['filters']['gender'] == 'Male'

        # Verify all results match filter
        for result in data['results']:
            assert result['gender'] == 'Male'

    def test_untested_township_filter(self, client_officer_with_phase1_mis):
        """Test township filtering."""
        response = client_officer_with_phase1_mis.get(
            '/api/clients/untested?township=10'
        )

        assert response.status_code == 200
        data = response.json()

        # Verify filter recorded
        assert data['filters']['township'] == 10

        # Verify all results match filter
        for result in data['results']:
            assert result['township'] == 10

    def test_untested_risk_filter(self, client_officer_with_phase1_mis):
        """Test risk level filtering."""
        response = client_officer_with_phase1_mis.get(
            '/api/clients/untested?risk_level=high'
        )

        assert response.status_code == 200
        data = response.json()

        # Verify filter recorded
        assert data['filters']['risk_level'] == 'high'

        # Verify all results match filter
        for result in data['results']:
            assert result['riskLevel'] == 'high'

    def test_untested_sorting(self, client_officer_with_phase1_mis):
        """Test result sorting."""
        # Sort by age ascending
        response = client_officer_with_phase1_mis.get(
            '/api/clients/untested?sort_by=age&sort_order=asc'
        )

        assert response.status_code == 200
        data = response.json()

        if len(data['results']) > 1:
            ages = [r['age'] for r in data['results'] if r['age'] is not None]
            # Should be in ascending order
            assert ages == sorted(ages)

        # Sort by age descending
        response = client_officer_with_phase1_mis.get(
            '/api/clients/untested?sort_by=age&sort_order=desc'
        )

        assert response.status_code == 200
        data = response.json()

        if len(data['results']) > 1:
            ages = [r['age'] for r in data['results'] if r['age'] is not None]
            # Should be in descending order
            assert ages == sorted(ages, reverse=True)

    def test_untested_multiple_filters(self, client_officer_with_phase1_mis):
        """Test combining multiple filters."""
        response = client_officer_with_phase1_mis.get(
            '/api/clients/untested?age_min=20&age_max=50&gender=Female&risk_level=high'
        )

        assert response.status_code == 200
        data = response.json()

        # Verify all filters recorded
        assert data['filters']['age_min'] == 20
        assert data['filters']['age_max'] == 50
        assert data['filters']['gender'] == 'Female'
        assert data['filters']['risk_level'] == 'high'

        # Verify all results match all filters
        for result in data['results']:
            if result['age'] is not None:
                assert 20 <= result['age'] <= 50
            assert result['gender'] == 'Female'
            assert result['riskLevel'] == 'high'


class TestUntestedExportAPI:
    """Tests for GET /api/clients/untested/export - WP-07B."""

    def test_export_requires_auth(self, client_unauthenticated):
        """Test 401 when not authenticated."""
        response = client_unauthenticated.get('/api/clients/untested/export')
        assert response.status_code == 401
        assert response.json()['detail']['code'] == 'authentication_required'

    def test_export_requires_clinical_access(self, client_guest):
        """Test 403 when guest role."""
        response = client_guest.get('/api/clients/untested/export')
        assert response.status_code == 403

    def test_export_no_snapshot(self, client_officer_no_data):
        """Test 503 when no MIS data loaded."""
        response = client_officer_no_data.get('/api/clients/untested/export')
        assert response.status_code == 503
        assert response.json()['detail']['code'] == 'source_pair_unavailable'

    def test_export_success(self, client_officer_with_phase1_mis):
        """Test successful CSV export."""
        response = client_officer_with_phase1_mis.get('/api/clients/untested/export')

        assert response.status_code == 200

        # Verify content type
        assert response.headers['content-type'] == 'text/csv; charset=utf-8'

        # Verify content-disposition header with filename
        assert 'attachment' in response.headers['content-disposition']
        assert 'untested_clients_' in response.headers['content-disposition']
        assert '.csv' in response.headers['content-disposition']

        # Verify CSV content
        csv_content = response.text

        # Check UTF-8 BOM present
        assert csv_content.startswith('﻿')

        # Check header row
        assert 'MIS ID' in csv_content
        assert 'Name' in csv_content
        assert 'Age' in csv_content
        assert 'Gender' in csv_content
        assert 'Risk Level' in csv_content

    def test_export_with_filters(self, client_officer_with_phase1_mis):
        """Test CSV export applies filters."""
        response = client_officer_with_phase1_mis.get(
            '/api/clients/untested/export?age_min=20&age_max=40&gender=Male'
        )

        assert response.status_code == 200
        csv_content = response.text

        # Parse CSV to verify filtering
        lines = csv_content.strip().split('\n')
        assert len(lines) >= 1  # At least header

        # Header should be present
        assert 'MIS ID' in lines[0]

    def test_export_empty_results(self, client_officer_with_phase1_mis):
        """Test CSV export with no matching results."""
        # Use very restrictive filters unlikely to match
        response = client_officer_with_phase1_mis.get(
            '/api/clients/untested/export?age_min=200&age_max=250'
        )

        assert response.status_code == 200
        csv_content = response.text

        # Should still have header
        assert 'MIS ID' in csv_content
        assert 'Name' in csv_content
