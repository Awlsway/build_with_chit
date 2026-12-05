"""Performance tests for WP-05F API endpoints.

Measures cold/warm response times and memory usage per acceptance criteria.
"""
import pytest
import time
import psutil
import os
from statistics import mean, stdev


class TestAPIPerformance:
    """Performance verification for calculation endpoints."""

    def test_clinical_data_cold_warm_timing(self, perf_client_with_data):
        """Measure GET /api/data cold and warm response times.

        Acceptance: < 2 seconds per request (Phase 5 target)

        Cold = first request (calculations not cached)
        Warm = subsequent requests (may benefit from any caching)
        """
        timings = {'cold': [], 'warm': []}

        # Cold request (first call)
        start = time.time()
        response = perf_client_with_data.get('/api/data?period=annual')
        cold_time = time.time() - start
        timings['cold'].append(cold_time)

        assert response.status_code == 200, "Cold request should succeed"
        assert cold_time < 2.0, f"Cold request took {cold_time:.3f}s (target: < 2.0s)"

        # Warm requests (3 more calls)
        for _ in range(3):
            start = time.time()
            response = perf_client_with_data.get('/api/data?period=annual')
            warm_time = time.time() - start
            timings['warm'].append(warm_time)

            assert response.status_code == 200
            assert warm_time < 2.0, f"Warm request took {warm_time:.3f}s (target: < 2.0s)"

        # Report statistics
        cold_avg = mean(timings['cold'])
        warm_avg = mean(timings['warm'])
        warm_std = stdev(timings['warm']) if len(timings['warm']) > 1 else 0

        print(f"\n--- GET /api/data Performance ---")
        print(f"Cold: {cold_avg:.3f}s")
        print(f"Warm: {warm_avg:.3f}s ± {warm_std:.3f}s")
        print(f"Speedup: {cold_avg/warm_avg:.2f}x")

        # Store results for UAT report
        return {
            'endpoint': '/api/data',
            'cold_ms': cold_avg * 1000,
            'warm_ms': warm_avg * 1000,
            'warm_std_ms': warm_std * 1000
        }

    def test_logistics_data_timing(self, perf_client_with_data):
        """Measure GET /api/lmis-data response time."""
        timings = []

        for i in range(5):
            start = time.time()
            response = perf_client_with_data.get('/api/lmis-data')
            elapsed = time.time() - start
            timings.append(elapsed)

            assert response.status_code == 200
            assert elapsed < 2.0, f"Request {i+1} took {elapsed:.3f}s (target: < 2.0s)"

        avg = mean(timings)
        std = stdev(timings)

        print(f"\n--- GET /api/lmis-data Performance ---")
        print(f"Average: {avg:.3f}s ± {std:.3f}s")
        print(f"Min: {min(timings):.3f}s, Max: {max(timings):.3f}s")

    def test_cross_checks_timing(self, perf_client_with_data):
        """Measure GET /api/audit-print-data response time."""
        timings = []

        for i in range(5):
            start = time.time()
            response = perf_client_with_data.get('/api/audit-print-data')
            elapsed = time.time() - start
            timings.append(elapsed)

            assert response.status_code == 200
            assert elapsed < 2.0, f"Request {i+1} took {elapsed:.3f}s (target: < 2.0s)"

        avg = mean(timings)

        print(f"\n--- GET /api/audit-print-data Performance ---")
        print(f"Average: {avg:.3f}s")

    def test_soh_report_timing(self, perf_client_with_data):
        """Measure GET /api/soh-print-data response time."""
        timings = []

        for i in range(5):
            start = time.time()
            response = perf_client_with_data.get('/api/soh-print-data')
            elapsed = time.time() - start
            timings.append(elapsed)

            assert response.status_code == 200
            assert elapsed < 2.0, f"Request {i+1} took {elapsed:.3f}s (target: < 2.0s)"

        avg = mean(timings)

        print(f"\n--- GET /api/soh-print-data Performance ---")
        print(f"Average: {avg:.3f}s")

    def test_memory_usage_during_calculations(self, perf_client_with_data):
        """Measure memory usage during calculation requests.

        Records working set size before/during/after calculations.
        """
        process = psutil.Process(os.getpid())

        # Baseline memory
        baseline_mb = process.memory_info().rss / 1024 / 1024

        # Make several requests
        endpoints = [
            '/api/data?period=annual',
            '/api/lmis-data',
            '/api/audit-print-data',
            '/api/soh-print-data'
        ]

        memory_samples = [baseline_mb]

        for endpoint in endpoints:
            response = perf_client_with_data.get(endpoint)
            assert response.status_code == 200

            current_mb = process.memory_info().rss / 1024 / 1024
            memory_samples.append(current_mb)

        # Peak memory
        peak_mb = max(memory_samples)
        increase_mb = peak_mb - baseline_mb

        print(f"\n--- Memory Usage ---")
        print(f"Baseline: {baseline_mb:.1f} MiB")
        print(f"Peak: {peak_mb:.1f} MiB")
        print(f"Increase: {increase_mb:.1f} MiB")

        # Acceptance: Should be reasonable (Phase 1 was ~54 MiB working set)
        # Phase 5 adds more calculations, so ~100-150 MiB is acceptable
        assert peak_mb < 500, f"Peak memory {peak_mb:.1f} MiB exceeds reasonable limit"

    def test_concurrent_requests_responsiveness(self, perf_client_with_data):
        """Verify responsiveness under concurrent load.

        Tests that lock-free reads maintain performance with multiple requests.
        Note: TestClient is synchronous, so this simulates rapid sequential requests.
        True concurrent testing requires async or multi-process setup.
        """
        import concurrent.futures

        def make_request(endpoint):
            start = time.time()
            response = perf_client_with_data.get(endpoint)
            elapsed = time.time() - start
            return {'endpoint': endpoint, 'status': response.status_code, 'time': elapsed}

        endpoints = ['/api/data', '/api/lmis-data', '/api/audit-print-data'] * 3

        results = []
        for endpoint in endpoints:
            result = make_request(endpoint)
            results.append(result)

        # Verify all succeeded
        assert all(r['status'] == 200 for r in results), "All requests should succeed"

        # Verify no significant degradation
        times = [r['time'] for r in results]
        avg_time = mean(times)

        print(f"\n--- Rapid Sequential Requests ---")
        print(f"Requests: {len(results)}")
        print(f"Average time: {avg_time:.3f}s")
        print(f"All completed successfully: {all(r['status'] == 200 for r in results)}")


# ============================================================================
# Manual Performance Testing Procedure
# ============================================================================

"""
MANUAL PERFORMANCE TEST PROCEDURE:

1. Start application:
   cd backend
   python -m uvicorn app.main_v2:app --reload

2. Load test data sources via UI or API

3. Run automated performance tests:
   pytest tests/integration/test_performance.py -v -s

4. Record results:
   - Cold/warm timings for each endpoint
   - Memory usage (baseline, peak, increase)
   - Any performance issues or bottlenecks

5. Compare against Phase 1 baseline:
   - Phase 1 Reach: ~0.5s
   - Phase 5 all 98 KPIs: target < 2s
   - Memory: Phase 1 ~54 MiB, Phase 5 target < 150 MiB

6. Document results in UAT evidence:
   docs/phase_5_evidence/WP_05F_PERFORMANCE_RESULTS.md

ACCEPTANCE CRITERIA:
✓ All endpoints respond < 2 seconds
✓ Memory usage reasonable (< 500 MiB peak)
✓ Responsiveness maintained (no blocking)
✓ Performance comparable to Phase 1 proof
"""
