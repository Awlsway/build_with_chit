"""Performance tests for backup encryption operations.

Tests encryption/decryption performance, key derivation time,
and scalability with various data sizes.

Phase E1: WP-09A Integration Testing
"""

import pytest
import os
import time
from pathlib import Path

from app.services.backup.crypto import (
    derive_key,
    encrypt_archive,
    decrypt_archive,
    generate_salt,
    generate_iv,
    calculate_sha256
)
from app.services.backup.archive_format import SCRYPT_N


class TestEncryptionPerformance:
    """Performance tests for encryption operations."""

    def test_key_derivation_performance(self):
        """Test key derivation completes within acceptable time."""
        password = "TestPassword123"
        salt = generate_salt()

        start = time.time()
        key = derive_key(password, salt)
        elapsed = time.time() - start

        # scrypt with N=32768 should complete within 1 second
        assert elapsed < 1.0, f"Key derivation took {elapsed:.3f}s (target: <1.0s)"

        # Log performance
        print(f"\nKey derivation (N={SCRYPT_N}): {elapsed:.3f}s")

    def test_small_data_encryption_performance(self):
        """Test encryption of small data (< 1 KB)."""
        plaintext = os.urandom(512)  # 512 bytes
        password = "TestPassword123"
        salt = generate_salt()
        iv = generate_iv()

        start = time.time()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        elapsed = time.time() - start

        # Small data should encrypt very quickly
        assert elapsed < 0.1, f"Small data encryption took {elapsed:.3f}s"

        print(f"\nSmall data (512 bytes) encryption: {elapsed:.3f}s")

    def test_medium_data_encryption_performance(self):
        """Test encryption of medium data (1 MB)."""
        plaintext = os.urandom(1024 * 1024)  # 1 MB
        password = "TestPassword123"
        salt = generate_salt()
        iv = generate_iv()

        start = time.time()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        elapsed = time.time() - start

        # 1 MB should encrypt within 0.5 seconds
        assert elapsed < 0.5, f"1 MB encryption took {elapsed:.3f}s"

        print(f"\n1 MB encryption: {elapsed:.3f}s ({1024*1024/elapsed/1024/1024:.1f} MB/s)")

    def test_large_data_encryption_performance(self):
        """Test encryption of large data (10 MB)."""
        plaintext = os.urandom(10 * 1024 * 1024)  # 10 MB
        password = "TestPassword123"
        salt = generate_salt()
        iv = generate_iv()

        start = time.time()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        elapsed = time.time() - start

        # 10 MB should encrypt within 3 seconds
        assert elapsed < 3.0, f"10 MB encryption took {elapsed:.3f}s"

        throughput_mbps = (10 / elapsed)
        print(f"\n10 MB encryption: {elapsed:.3f}s ({throughput_mbps:.1f} MB/s)")

    def test_decryption_performance(self):
        """Test decryption performance is comparable to encryption."""
        plaintext = os.urandom(1024 * 1024)  # 1 MB
        password = "TestPassword123"
        salt = generate_salt()
        iv = generate_iv()

        # Encrypt
        ciphertext = encrypt_archive(plaintext, password, salt, iv)

        # Measure decryption
        start = time.time()
        decrypted = decrypt_archive(ciphertext, password, salt, iv)
        elapsed = time.time() - start

        # Decryption should be as fast as encryption
        assert elapsed < 0.5, f"1 MB decryption took {elapsed:.3f}s"

        print(f"\n1 MB decryption: {elapsed:.3f}s")

    def test_hash_calculation_performance(self):
        """Test SHA-256 hash calculation performance."""
        data = os.urandom(10 * 1024 * 1024)  # 10 MB

        start = time.time()
        hash_value = calculate_sha256(data)
        elapsed = time.time() - start

        # SHA-256 of 10 MB should be very fast
        assert elapsed < 0.5, f"10 MB hash took {elapsed:.3f}s"

        print(f"\n10 MB SHA-256: {elapsed:.3f}s ({10/elapsed:.1f} MB/s)")

    def test_encryption_scalability(self):
        """Test encryption performance scales linearly with data size."""
        password = "TestPassword123"
        salt = generate_salt()
        iv = generate_iv()

        sizes = [
            (100 * 1024, "100 KB"),
            (500 * 1024, "500 KB"),
            (1024 * 1024, "1 MB"),
            (5 * 1024 * 1024, "5 MB")
        ]

        results = []

        for size_bytes, label in sizes:
            plaintext = os.urandom(size_bytes)

            start = time.time()
            ciphertext = encrypt_archive(plaintext, password, salt, iv)
            elapsed = time.time() - start

            throughput = size_bytes / elapsed / 1024 / 1024  # MB/s
            results.append((label, elapsed, throughput))

            print(f"\n{label}: {elapsed:.3f}s ({throughput:.1f} MB/s)")

        # Throughput should be relatively consistent (not degrade significantly)
        throughputs = [r[2] for r in results]
        min_throughput = min(throughputs)
        max_throughput = max(throughputs)

        # Variation should be within 50% (allowing for overhead on small files)
        ratio = max_throughput / min_throughput
        assert ratio < 2.0, f"Throughput varies too much: {ratio:.2f}x"


class TestPasswordSetupPerformance:
    """Performance tests for password setup operations."""

    def test_password_setup_end_to_end_performance(self):
        """Test complete password setup workflow performance."""
        from app.services.backup.password_setup import PasswordSetupService
        from pathlib import Path
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp_dir:
            credential_path = Path(temp_dir) / "credential.bin"
            service = PasswordSetupService(credential_path=credential_path)

            with patch('app.services.backup.password_setup.check_dpapi_available',
                      return_value=(True, "OK")), \
                 patch('app.services.backup.password_setup.protect_password',
                      return_value=b"PROTECTED"):

                start = time.time()
                service.setup_backup_password("ValidPassword123")
                elapsed = time.time() - start

                # Complete setup should be fast
                assert elapsed < 2.0, f"Password setup took {elapsed:.3f}s"

                print(f"\nPassword setup: {elapsed:.3f}s")

    def test_password_retrieval_performance(self):
        """Test password retrieval performance."""
        from app.services.backup.password_setup import PasswordSetupService
        from pathlib import Path
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp_dir:
            credential_path = Path(temp_dir) / "credential.bin"
            service = PasswordSetupService(credential_path=credential_path)

            with patch('app.services.backup.password_setup.check_dpapi_available',
                      return_value=(True, "OK")), \
                 patch('app.services.backup.password_setup.protect_password',
                      return_value=b"PROTECTED"), \
                 patch('app.services.backup.password_setup.unprotect_password',
                      return_value="ValidPassword123"):

                # Setup
                service.setup_backup_password("ValidPassword123")

                # Measure retrieval
                start = time.time()
                password = service.get_backup_password()
                elapsed = time.time() - start

                # Retrieval should be very fast
                assert elapsed < 0.5, f"Password retrieval took {elapsed:.3f}s"

                print(f"\nPassword retrieval: {elapsed:.3f}s")


class TestPerformanceTargets:
    """Test that performance meets Phase 9 targets."""

    def test_typical_backup_encryption_target(self):
        """Test that typical backup size encrypts within target time."""
        # Phase 9 target: 500 MB backup in < 10 minutes
        # Test with smaller sample to verify scalability

        # Test 50 MB (1/10th of target)
        plaintext = os.urandom(50 * 1024 * 1024)
        password = "TestPassword123"
        salt = generate_salt()
        iv = generate_iv()

        start = time.time()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        elapsed = time.time() - start

        # 50 MB should complete within 60 seconds (1/10th of 10 minutes)
        assert elapsed < 60.0, f"50 MB encryption took {elapsed:.3f}s"

        # Extrapolate to 500 MB
        estimated_500mb = elapsed * 10
        print(f"\n50 MB: {elapsed:.3f}s")
        print(f"Estimated 500 MB: {estimated_500mb/60:.1f} minutes")

        # Estimated time for 500 MB should be under target
        assert estimated_500mb < 600, f"Estimated 500 MB: {estimated_500mb/60:.1f} min (target: 10 min)"

    @pytest.mark.slow
    def test_large_dataset_encryption_target(self):
        """Test encryption of large dataset (4 GB target)."""
        # This is a slow test - only run if explicitly requested
        # Tests the upper limit mentioned in Phase 9 requirements

        # Test 100 MB as representative sample
        plaintext = os.urandom(100 * 1024 * 1024)
        password = "TestPassword123"
        salt = generate_salt()
        iv = generate_iv()

        start = time.time()
        ciphertext = encrypt_archive(plaintext, password, salt, iv)
        elapsed = time.time() - start

        throughput_mbps = 100 / elapsed
        estimated_4gb_minutes = (4 * 1024) / throughput_mbps / 60

        print(f"\n100 MB: {elapsed:.3f}s ({throughput_mbps:.1f} MB/s)")
        print(f"Estimated 4 GB: {estimated_4gb_minutes:.1f} minutes")

        # 4 GB should be achievable (even if slow)
        assert elapsed < 300, f"100 MB took {elapsed:.3f}s (too slow for 4 GB target)"


class TestMemoryUsage:
    """Test memory usage during encryption operations."""

    def test_encryption_memory_efficiency(self):
        """Test that encryption doesn't require excessive memory."""
        import psutil
        import os

        process = psutil.Process(os.getpid())

        # Measure baseline
        baseline_mb = process.memory_info().rss / 1024 / 1024

        # Encrypt 10 MB
        plaintext = os.urandom(10 * 1024 * 1024)
        password = "TestPassword123"
        salt = generate_salt()
        iv = generate_iv()

        ciphertext = encrypt_archive(plaintext, password, salt, iv)

        # Measure after encryption
        after_mb = process.memory_info().rss / 1024 / 1024
        increase_mb = after_mb - baseline_mb

        print(f"\nMemory increase for 10 MB: {increase_mb:.1f} MB")

        # Memory increase should be reasonable (< 50 MB for 10 MB data)
        # Note: Python's memory management may keep some overhead
        assert increase_mb < 50, f"Memory increased by {increase_mb:.1f} MB"

    @pytest.mark.skipif(not __import__('importlib.util').find_spec('psutil'),
                       reason="psutil not available")
    def test_no_memory_leaks_in_repeated_operations(self):
        """Test that repeated operations don't leak memory."""
        import psutil
        import os

        process = psutil.Process(os.getpid())

        # Measure baseline
        baseline_mb = process.memory_info().rss / 1024 / 1024

        # Perform multiple encryptions
        password = "TestPassword123"

        for i in range(100):
            plaintext = os.urandom(100 * 1024)  # 100 KB
            salt = generate_salt()
            iv = generate_iv()
            ciphertext = encrypt_archive(plaintext, password, salt, iv)

        # Measure after operations
        after_mb = process.memory_info().rss / 1024 / 1024
        increase_mb = after_mb - baseline_mb

        print(f"\nMemory increase after 100 operations: {increase_mb:.1f} MB")

        # Should not leak significantly (< 10 MB for 100 small operations)
        assert increase_mb < 10, f"Possible memory leak: {increase_mb:.1f} MB"
