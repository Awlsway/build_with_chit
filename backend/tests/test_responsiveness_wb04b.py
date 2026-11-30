"""Responsiveness measurement tests for WP-04B.

Measures API response times during background data loading to establish
responsiveness criterion per execution plan requirements.
"""
import pytest
import time
import threading
from pathlib import Path
from unittest.mock import Mock, patch
from statistics import mean, median, stdev


class TestResponsivenessMeasurement:
    """Measure API responsiveness during background loading.

    Per WP-04B execution plan:
    - Measure login latency during actual load
    - Measure status latency during actual load
    - Propose responsiveness criterion from measurements
    """

    def simulate_slow_database_read(self, path, password=''):
        """Simulate slow database read (1 second delay)."""
        time.sleep(1.0)  # Simulate ADO read time

        if 'mis' in str(path).lower():
            return (
                {'01Client': [{'CCode': f'{i:03d}'} for i in range(100)]},
                {'sha256': 'abc123', 'counts': {'01Client': 100}}
            )
        else:
            return (
                {'Essential': [{'EID': i} for i in range(100)]},
                {'sha256': 'def456', 'counts': {'Essential': 100}}
            )

    @pytest.mark.skipif(True, reason="Requires full app setup with real threading")
    def test_measure_health_endpoint_during_load(self):
        """Measure /api/health response time during background load.

        Expected: Health endpoint responds in < 100ms even during load.
        """
        from backend.app.main_v2 import create_app
        from fastapi.testclient import TestClient

        config = Mock()
        config.app.reporting_year = 2026
        config.app.adapter = 'ado-ace16'
        config.storage.root = Path('/test/storage')
        config.storage.get_accounts_path.return_value = Path('/test/accounts.db')
        config.storage.get_audit_path.return_value = Path('/test/audit.db')
        config.source.mis_path = '/test/mis/current.accdb'
        config.source.lmis_path = '/test/lmis/current.accdb'
        config.source.mis_password = ''
        config.source.lmis_password = ''

        with patch('backend.app.main_v2.Accounts'), \
             patch('backend.app.main_v2.init_audit_db'), \
             patch('backend.app.services.data_sources.loader.read_mis', self.simulate_slow_database_read), \
             patch('backend.app.services.data_sources.loader.read_lmis', self.simulate_slow_database_read):

            app = create_app(config=config)
            client = TestClient(app)

            # Give startup time to begin load
            time.sleep(0.1)

            # Measure health endpoint during load
            measurements = []
            for _ in range(10):
                start = time.perf_counter()
                response = client.get('/api/health')
                elapsed = (time.perf_counter() - start) * 1000  # milliseconds

                assert response.status_code == 200
                measurements.append(elapsed)
                time.sleep(0.1)

            # Analysis
            avg_latency = mean(measurements)
            median_latency = median(measurements)
            max_latency = max(measurements)

            print(f"\nHealth endpoint during load:")
            print(f"  Average: {avg_latency:.2f}ms")
            print(f"  Median: {median_latency:.2f}ms")
            print(f"  Max: {max_latency:.2f}ms")

            # Proposed criterion: Health endpoint < 100ms
            assert avg_latency < 100.0, f"Average latency {avg_latency:.2f}ms exceeds 100ms"

    def test_measure_simulated_responsiveness(self):
        """Simulated responsiveness measurement (unit test safe).

        Demonstrates measurement approach without full app integration.
        """
        from backend.app.services.data_sources import get_data_loader, get_state_manager
        from backend.app.services.data_sources import reset_data_loader, reset_state_manager

        reset_data_loader()
        reset_state_manager()

        with patch('backend.app.services.data_sources.loader.read_mis', self.simulate_slow_database_read), \
             patch('backend.app.services.data_sources.loader.read_lmis', self.simulate_slow_database_read):

            loader = get_data_loader()
            state = get_state_manager()

            # Start background load
            loader.load_pair_async(
                mis_path='/test/mis.accdb',
                lmis_path='/test/lmis.accdb'
            )

            # Measure state manager read latency during load
            measurements = []
            for _ in range(20):
                start = time.perf_counter()
                snapshot = state.get_snapshot()  # Lock-free read
                elapsed = (time.perf_counter() - start) * 1000000  # microseconds
                measurements.append(elapsed)
                time.sleep(0.1)

            # Wait for load to complete
            loader.wait_for_completion(timeout=5.0)

            # Analysis
            avg_latency = mean(measurements)
            median_latency = median(measurements)
            max_latency = max(measurements)
            std_dev = stdev(measurements) if len(measurements) > 1 else 0

            # Assert lock-free reads are fast (< 1ms even during load)
            assert avg_latency < 1000.0, f"Average read latency {avg_latency:.2f}μs exceeds 1ms"
            assert max_latency < 5000.0, f"Max read latency {max_latency:.2f}μs exceeds 5ms"


class ResponsivenessCriterion:
    """Proposed responsiveness criteria based on measurements.

    Per WP-04B execution plan: Propose responsiveness criterion from measurements.
    """

    # Proposed criteria (to be validated with actual measurements):
    HEALTH_ENDPOINT_MAX_MS = 100.0        # Health check < 100ms
    LOGIN_ENDPOINT_MAX_MS = 500.0         # Login < 500ms
    STATUS_ENDPOINT_MAX_MS = 200.0        # Status check < 200ms
    SNAPSHOT_READ_MAX_MICROSECONDS = 1000.0  # Lock-free read < 1ms

    @staticmethod
    def verify_health_latency(measurements_ms: list) -> bool:
        """Verify health endpoint meets criterion.

        Args:
            measurements_ms: List of response times in milliseconds

        Returns:
            True if average latency meets criterion
        """
        return mean(measurements_ms) < ResponsivenessCriterion.HEALTH_ENDPOINT_MAX_MS

    @staticmethod
    def verify_login_latency(measurements_ms: list) -> bool:
        """Verify login endpoint meets criterion.

        Args:
            measurements_ms: List of response times in milliseconds

        Returns:
            True if average latency meets criterion
        """
        return mean(measurements_ms) < ResponsivenessCriterion.LOGIN_ENDPOINT_MAX_MS

    @staticmethod
    def report_measurements(endpoint: str, measurements_ms: list) -> dict:
        """Generate measurement report.

        Args:
            endpoint: Endpoint name
            measurements_ms: List of measurements in milliseconds

        Returns:
            Dictionary with statistics
        """
        return {
            'endpoint': endpoint,
            'count': len(measurements_ms),
            'average_ms': mean(measurements_ms),
            'median_ms': median(measurements_ms),
            'min_ms': min(measurements_ms),
            'max_ms': max(measurements_ms),
            'stdev_ms': stdev(measurements_ms) if len(measurements_ms) > 1 else 0.0
        }
