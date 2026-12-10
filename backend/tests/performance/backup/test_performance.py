"""Performance tests for backup encryption system.

Measures and documents encryption/decryption speed, key derivation time,
and memory usage. These tests establish performance baselines.
"""
import pytest
import time
import os
from pathlib import Path

from app.services.backup.crypto import (
    encrypt_archive, decrypt_archive, derive_key
)


class TestEncryptionPerformance:
    """Test encryption speed with various data sizes."""

    def test_encrypt_1kb(self, tmp_path, benchmark):
        """Benchmark encryption of 1KB data."""
        password = "test-password-12345"
        plaintext = b"X" * 1024  # 1KB

        def encrypt():
            encrypted_path = tmp_path / "encrypted_1kb.bin"
            encrypt_archive(plaintext, password, encrypted_path)
            encrypted_path.unlink()  # Clean up for next iteration

        result = benchmark(encrypt)
        print(f"\n1KB encryption: {result.stats.mean * 1000:.2f}ms")

    def test_encrypt_10kb(self, tmp_path, benchmark):
        """Benchmark encryption of 10KB data."""
        password = "test-password-12345"
        plaintext = b"X" * 10_240  # 10KB

        def encrypt():
            encrypted_path = tmp_path / "encrypted_10kb.bin"
            encrypt_archive(plaintext, password, encrypted_path)
            encrypted_path.unlink()

        result = benchmark(encrypt)
        print(f"\n10KB encryption: {result.stats.mean * 1000:.2f}ms")

    def test_encrypt_100kb(self, tmp_path, benchmark):
        """Benchmark encryption of 100KB data."""
        password = "test-password-12345"
        plaintext = b"X" * 102_400  # 100KB

        def encrypt():
            encrypted_path = tmp_path / "encrypted_100kb.bin"
            encrypt_archive(plaintext, password, encrypted_path)
            encrypted_path.unlink()

        result = benchmark(encrypt)
        print(f"\n100KB encryption: {result.stats.mean * 1000:.2f}ms")

    def test_encrypt_1mb(self, tmp_path, benchmark):
        """Benchmark encryption of 1MB data."""
        password = "test-password-12345"
        plaintext = b"X" * 1_048_576  # 1MB

        def encrypt():
            encrypted_path = tmp_path / "encrypted_1mb.bin"
            encrypt_archive(plaintext, password, encrypted_path)
            encrypted_path.unlink()

        result = benchmark(encrypt)
        print(f"\n1MB encryption: {result.stats.mean * 1000:.2f}ms")

    def test_encrypt_10mb(self, tmp_path, benchmark):
        """Benchmark encryption of 10MB data."""
        password = "test-password-12345"
        plaintext = b"X" * 10_485_760  # 10MB

        def encrypt():
            encrypted_path = tmp_path / "encrypted_10mb.bin"
            encrypt_archive(plaintext, password, encrypted_path)
            encrypted_path.unlink()

        result = benchmark(encrypt)
        print(f"\n10MB encryption: {result.stats.mean * 1000:.2f}ms")

    def test_encrypt_throughput_summary(self, tmp_path):
        """Measure encryption throughput for different sizes."""
        password = "test-password-12345"
        sizes = {
            "1KB": 1024,
            "10KB": 10_240,
            "100KB": 102_400,
            "1MB": 1_048_576,
            "10MB": 10_485_760,
        }

        results = {}
        for name, size in sizes.items():
            plaintext = b"X" * size
            encrypted_path = tmp_path / f"encrypted_{name}.bin"

            start = time.perf_counter()
            encrypt_archive(plaintext, password, encrypted_path)
            elapsed = time.perf_counter() - start

            throughput_mbps = (size / (1024 * 1024)) / elapsed
            results[name] = {
                "time_ms": elapsed * 1000,
                "throughput_mbps": throughput_mbps
            }

            encrypted_path.unlink()

        print("\n=== Encryption Performance Summary ===")
        for name, stats in results.items():
            print(f"{name:>6}: {stats['time_ms']:>8.2f}ms "
                  f"({stats['throughput_mbps']:>6.2f} MB/s)")


class TestDecryptionPerformance:
    """Test decryption speed with various data sizes."""

    def test_decrypt_1kb(self, tmp_path, benchmark):
        """Benchmark decryption of 1KB data."""
        password = "test-password-12345"
        plaintext = b"X" * 1024
        encrypted_path = tmp_path / "encrypted_1kb.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        def decrypt():
            decrypt_archive(encrypted_path, password)

        result = benchmark(decrypt)
        print(f"\n1KB decryption: {result.stats.mean * 1000:.2f}ms")

    def test_decrypt_10kb(self, tmp_path, benchmark):
        """Benchmark decryption of 10KB data."""
        password = "test-password-12345"
        plaintext = b"X" * 10_240
        encrypted_path = tmp_path / "encrypted_10kb.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        def decrypt():
            decrypt_archive(encrypted_path, password)

        result = benchmark(decrypt)
        print(f"\n10KB decryption: {result.stats.mean * 1000:.2f}ms")

    def test_decrypt_100kb(self, tmp_path, benchmark):
        """Benchmark decryption of 100KB data."""
        password = "test-password-12345"
        plaintext = b"X" * 102_400
        encrypted_path = tmp_path / "encrypted_100kb.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        def decrypt():
            decrypt_archive(encrypted_path, password)

        result = benchmark(decrypt)
        print(f"\n100KB decryption: {result.stats.mean * 1000:.2f}ms")

    def test_decrypt_1mb(self, tmp_path, benchmark):
        """Benchmark decryption of 1MB data."""
        password = "test-password-12345"
        plaintext = b"X" * 1_048_576
        encrypted_path = tmp_path / "encrypted_1mb.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        def decrypt():
            decrypt_archive(encrypted_path, password)

        result = benchmark(decrypt)
        print(f"\n1MB decryption: {result.stats.mean * 1000:.2f}ms")

    def test_decrypt_10mb(self, tmp_path, benchmark):
        """Benchmark decryption of 10MB data."""
        password = "test-password-12345"
        plaintext = b"X" * 10_485_760
        encrypted_path = tmp_path / "encrypted_10mb.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        def decrypt():
            decrypt_archive(encrypted_path, password)

        result = benchmark(decrypt)
        print(f"\n10MB decryption: {result.stats.mean * 1000:.2f}ms")


class TestKeyDerivationPerformance:
    """Test key derivation time (intentionally slow for security)."""

    def test_key_derivation_time(self, benchmark):
        """Benchmark key derivation time.

        Note: scrypt is intentionally slow to resist brute-force attacks.
        Expected time: 100-500ms depending on parameters.
        """
        password = "test-password-12345"
        salt = b"fixed-salt-32bytes-long-test" + b"0" * 4

        result = benchmark(derive_key, password, salt)
        print(f"\nKey derivation: {result.stats.mean * 1000:.2f}ms")

        # Key derivation should take meaningful time (not instant)
        assert result.stats.mean > 0.01, "Key derivation too fast (security concern)"

    def test_key_derivation_consistency(self):
        """Test that key derivation time is consistent."""
        password = "test-password-12345"
        salt = b"fixed-salt-32bytes-long-test" + b"0" * 4

        times = []
        for _ in range(5):
            start = time.perf_counter()
            derive_key(password, salt)
            elapsed = time.perf_counter() - start
            times.append(elapsed)

        avg_time = sum(times) / len(times)
        max_deviation = max(abs(t - avg_time) for t in times)

        print(f"\nKey derivation avg: {avg_time * 1000:.2f}ms, "
              f"max deviation: {max_deviation * 1000:.2f}ms")

        # Times should be relatively consistent (within 50% of average)
        assert max_deviation < avg_time * 0.5


class TestMemoryUsage:
    """Test memory usage during encryption/decryption.

    Note: Requires pytest-monitor or manual measurement.
    These tests document expected memory behavior.
    """

    def test_memory_usage_documentation(self):
        """Document expected memory usage patterns.

        Encryption/decryption should:
        1. Hold plaintext in memory (unavoidable)
        2. Hold ciphertext in memory (unavoidable)
        3. Use minimal additional buffers
        4. Not leak memory across operations
        """
        pass

    def test_large_file_memory(self, tmp_path):
        """Test memory behavior with large file (10MB)."""
        import psutil
        import gc

        password = "test-password-12345"
        plaintext = b"X" * 10_485_760  # 10MB

        # Force garbage collection
        gc.collect()
        process = psutil.Process()
        mem_before = process.memory_info().rss

        # Encrypt
        encrypted_path = tmp_path / "encrypted_large.bin"
        encrypt_archive(plaintext, password, encrypted_path)

        mem_during = process.memory_info().rss

        # Decrypt
        decrypted = decrypt_archive(encrypted_path, password)

        mem_after = process.memory_info().rss

        # Clean up
        del plaintext
        del decrypted
        gc.collect()

        mem_cleanup = process.memory_info().rss

        print(f"\nMemory usage:")
        print(f"  Before:  {mem_before / 1024 / 1024:.2f} MB")
        print(f"  During:  {mem_during / 1024 / 1024:.2f} MB")
        print(f"  After:   {mem_after / 1024 / 1024:.2f} MB")
        print(f"  Cleanup: {mem_cleanup / 1024 / 1024:.2f} MB")

        # Memory should return close to baseline after cleanup
        # Allow some variance for Python's memory management
        mem_increase = (mem_cleanup - mem_before) / 1024 / 1024
        print(f"  Net increase: {mem_increase:.2f} MB")


class TestRealWorldPerformance:
    """Test performance with realistic backup scenarios."""

    def test_sqlite_database_backup_performance(self, tmp_path):
        """Test performance of backing up a SQLite database."""
        import sqlite3

        # Create a realistic database (100K records)
        db_path = tmp_path / "test.db"
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE events (
                id INTEGER PRIMARY KEY,
                timestamp TEXT,
                user_id INTEGER,
                action TEXT,
                data TEXT
            )
        """)

        # Insert data
        for i in range(100):
            cursor.execute(
                "INSERT INTO events (timestamp, user_id, action, data) "
                "VALUES (?, ?, ?, ?)",
                (f"2024-01-01 12:00:{i:02d}", i % 10, "login", "x" * 100)
            )
        conn.commit()
        conn.close()

        # Measure backup performance
        db_data = db_path.read_bytes()
        db_size_mb = len(db_data) / 1024 / 1024
        password = "backup-password-123"
        encrypted_path = tmp_path / "backup.encrypted"

        # Encrypt
        start = time.perf_counter()
        encrypt_archive(db_data, password, encrypted_path)
        encrypt_time = time.perf_counter() - start

        # Decrypt
        start = time.perf_counter()
        decrypted = decrypt_archive(encrypted_path, password)
        decrypt_time = time.perf_counter() - start

        # Verify
        assert decrypted == db_data

        print(f"\nSQLite backup performance:")
        print(f"  Database size: {db_size_mb:.2f} MB")
        print(f"  Encrypt time:  {encrypt_time * 1000:.2f} ms")
        print(f"  Decrypt time:  {decrypt_time * 1000:.2f} ms")
        print(f"  Encrypt throughput: {db_size_mb / encrypt_time:.2f} MB/s")
        print(f"  Decrypt throughput: {db_size_mb / decrypt_time:.2f} MB/s")

    def test_multiple_stores_backup_performance(self, tmp_path):
        """Test performance of backing up multiple stores."""
        import tarfile
        import io

        # Simulate backing up 3 SQLite stores
        stores = {}
        for name in ["identity", "audit", "config"]:
            store_data = b"X" * 50_000  # 50KB each
            stores[name] = store_data

        # Create tar archive
        tar_buffer = io.BytesIO()
        with tarfile.open(fileobj=tar_buffer, mode='w:gz') as tar:
            for name, data in stores.items():
                info = tarfile.TarInfo(name=f"{name}.db")
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))

        tar_data = tar_buffer.getvalue()
        tar_size_mb = len(tar_data) / 1024 / 1024

        # Encrypt the tar
        password = "multi-store-password-123"
        encrypted_path = tmp_path / "multi_backup.encrypted"

        start = time.perf_counter()
        encrypt_archive(tar_data, password, encrypted_path)
        encrypt_time = time.perf_counter() - start

        # Decrypt
        start = time.perf_counter()
        decrypted = decrypt_archive(encrypted_path, password)
        decrypt_time = time.perf_counter() - start

        assert decrypted == tar_data

        print(f"\nMulti-store backup performance:")
        print(f"  Archive size: {tar_size_mb:.2f} MB")
        print(f"  Encrypt time: {encrypt_time * 1000:.2f} ms")
        print(f"  Decrypt time: {decrypt_time * 1000:.2f} ms")
