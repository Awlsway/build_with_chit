"""Integration tests for WP-04B startup loading and discovery API.

Tests full application startup flow, router registration, and API responses.
"""
import pytest
import time
from pathlib import Path
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient


class TestStartupIntegration:
    """Integration tests for startup loading behavior."""

    @pytest.fixture
    def mock_config_with_sources(self):
        """Mock config with MIS/LMIS paths configured."""
        config = Mock()
        config.app.reporting_year = 2026
        config.app.adapter = 'ado-ace16'
        config.storage.root = Path('/test/storage')
        config.storage.get_accounts_path.return_value = Path('/test/accounts.db')
        config.storage.get_audit_path.return_value = Path('/test/audit.db')
        config.source.mis_path = '/test/data/mis/current.accdb'
        config.source.lmis_path = '/test/data/lmis/current.accdb'
        config.source.mis_password = ''
        config.source.lmis_password = ''
        return config

    @pytest.fixture
    def mock_config_no_sources(self):
        """Mock config without data sources."""
        config = Mock()
        config.app.reporting_year = 2026
        config.app.adapter = 'ado-ace16'
        config.storage.root = Path('/test/storage')
        config.storage.get_accounts_path.return_value = Path('/test/accounts.db')
        config.storage.get_audit_path.return_value = Path('/test/audit.db')
        config.source.mis_path = None
        config.source.lmis_path = None
        config.source.mis_password = ''
        config.source.lmis_password = ''
        return config

    def test_startup_loads_configured_sources(self, mock_config_with_sources):
        """Startup loads data when sources configured."""
        from backend.app.main_v2 import create_app
        from backend.app.services.data_sources import reset_data_loader, reset_state_manager

        # Reset singletons
        reset_data_loader()
        reset_state_manager()

        with patch('backend.app.main_v2.Accounts'), \
             patch('backend.app.main_v2.init_audit_db'), \
             patch('backend.app.services.data_sources.loader.read_mis') as mock_mis, \
             patch('backend.app.services.data_sources.loader.read_lmis') as mock_lmis:

            # Mock successful reads
            mock_mis.return_value = (
                {'01Client': [{'CCode': '001'}]},
                {'sha256': 'abc123', 'counts': {'01Client': 1}}
            )
            mock_lmis.return_value = (
                {'Essential': [{'EID': 1}]},
                {'sha256': 'def456', 'counts': {'Essential': 1}}
            )

            # Create app (triggers startup)
            app = create_app(config=mock_config_with_sources)

            # Give background load time to start
            time.sleep(0.1)

            from backend.app.services.data_sources import get_data_loader
            loader = get_data_loader()

            # Wait for load to complete (max 2 seconds)
            assert loader.wait_for_completion(timeout=2.0), "Load did not complete"

            # Verify data loaded
            from backend.app.services.data_sources import get_state_manager
            state = get_state_manager()
            snapshot = state.get_snapshot()

            assert snapshot.version > 0, "Snapshot version should be incremented"
            assert snapshot.has_pair(), "Should have both MIS and LMIS loaded"

    def test_startup_skips_when_no_sources_configured(self, mock_config_no_sources):
        """Startup does not attempt load when sources not configured."""
        from backend.app.main_v2 import create_app
        from backend.app.services.data_sources import reset_data_loader, reset_state_manager

        # Reset singletons
        reset_data_loader()
        reset_state_manager()

        with patch('backend.app.main_v2.Accounts'), \
             patch('backend.app.main_v2.init_audit_db'), \
             patch('backend.app.services.data_sources.loader.read_mis') as mock_mis:

            # Create app
            app = create_app(config=mock_config_no_sources)

            # Give time for any startup actions
            time.sleep(0.1)

            # Verify no load was attempted
            mock_mis.assert_not_called()

            # Verify state remains empty
            from backend.app.services.data_sources import get_state_manager
            state = get_state_manager()
            snapshot = state.get_snapshot()

            assert snapshot.version == 0, "Should still be initial empty snapshot"
            assert snapshot.is_empty(), "Should have no data"


class TestDiscoveryAPIIntegration:
    """Integration tests for GET /api/data-sources endpoint."""

    @pytest.fixture
    def client_with_sources(self, tmp_path):
        """Test client with configured sources."""
        from backend.app.main_v2 import create_app

        # Create test database files
        mis_folder = tmp_path / 'mis'
        lmis_folder = tmp_path / 'lmis'
        mis_folder.mkdir()
        lmis_folder.mkdir()

        (mis_folder / 'test1.accdb').write_bytes(b'fake mis content')
        (mis_folder / 'test2.mdb').write_bytes(b'fake mis content')
        (lmis_folder / 'test1.accdb').write_bytes(b'fake lmis content')

        # Mock config
        config = Mock()
        config.app.reporting_year = 2026
        config.app.adapter = 'ado-ace16'
        config.storage.root = Path('/test/storage')
        config.storage.get_accounts_path.return_value = Path('/test/accounts.db')
        config.storage.get_audit_path.return_value = Path('/test/audit.db')
        config.source.mis_path = str(mis_folder / 'current.accdb')
        config.source.lmis_path = str(lmis_folder / 'current.accdb')
        config.source.mis_password = ''
        config.source.lmis_password = ''

        with patch('backend.app.main_v2.Accounts'), \
             patch('backend.app.main_v2.init_audit_db'), \
             patch('backend.app.api.data_sources.get_config', return_value=config):

            app = create_app(config=config)
            client = TestClient(app)

            # Mock authentication
            with patch('backend.app.core.guards.get_current_user', return_value={'username': 'test', 'role': 'admin'}):
                yield client

    def test_discovery_api_returns_correct_structure(self, client_with_sources):
        """GET /api/data-sources returns all required fields."""
        response = client_with_sources.get('/api/data-sources')

        assert response.status_code == 200
        data = response.json()

        # Verify all required fields present
        assert 'folders' in data
        assert 'exists' in data
        assert 'misFolderExists' in data
        assert 'lmisFolderExists' in data
        assert 'mis' in data
        assert 'lmis' in data
        assert 'invalid' in data

    def test_discovery_api_finds_database_files(self, client_with_sources):
        """API discovers .accdb and .mdb files."""
        response = client_with_sources.get('/api/data-sources')

        assert response.status_code == 200
        data = response.json()

        # Should find MIS files
        assert len(data['mis']) >= 2
        file_names = {f['fileName'] for f in data['mis']}
        assert 'test1.accdb' in file_names or 'test2.mdb' in file_names

        # Should find LMIS files
        assert len(data['lmis']) >= 1

    def test_discovery_api_file_entries_have_required_fields(self, client_with_sources):
        """File entries have fileName, kind, size, modifiedAt."""
        response = client_with_sources.get('/api/data-sources')

        assert response.status_code == 200
        data = response.json()

        if data['mis']:
            file_entry = data['mis'][0]
            assert 'fileName' in file_entry
            assert 'kind' in file_entry
            assert 'size' in file_entry
            assert 'modifiedAt' in file_entry
            assert file_entry['kind'] == 'mis'
            assert file_entry['size'] > 0

    def test_discovery_api_requires_authentication(self):
        """Endpoint requires clinical access (admin/officer)."""
        from backend.app.main_v2 import create_app

        config = Mock()
        config.app.reporting_year = 2026
        config.app.adapter = 'ado-ace16'
        config.storage.root = Path('/test/storage')
        config.storage.get_accounts_path.return_value = Path('/test/accounts.db')
        config.storage.get_audit_path.return_value = Path('/test/audit.db')
        config.source.mis_path = None
        config.source.lmis_path = None
        config.source.mis_password = ''
        config.source.lmis_password = ''

        with patch('backend.app.main_v2.Accounts'), \
             patch('backend.app.main_v2.init_audit_db'):

            app = create_app(config=config)
            client = TestClient(app)

            # Request without auth should fail
            response = client.get('/api/data-sources')

            # Should return 401 or 403 (depending on guard implementation)
            assert response.status_code in (401, 403)


class TestApplicationResponsiveness:
    """Test that application remains responsive during data loading."""

    def test_health_endpoint_responsive_during_load(self, mock_config_with_sources=None):
        """Health endpoint responds quickly even during background load."""
        # Note: This is a placeholder structure
        # Actual implementation requires running app with real load
        # and measuring response times
        pass

    def test_login_available_during_load(self):
        """Login endpoint available during background data load."""
        # Placeholder - actual test would:
        # 1. Start app with configured sources
        # 2. Trigger load
        # 3. Immediately attempt login
        # 4. Verify login succeeds and response time acceptable
        pass


# Integration test requires actual FastAPI app setup
# These tests serve as structure for manual/CI testing
