#!/usr/bin/env python3
"""
Create a format-compatible backup archive sample for Phase 9 testing.

This script creates a backup archive in the EXACT format used by the old
D:\LAN backup system (Node.js/TypeScript), following the specifications
discovered through code analysis.

Format:
- SQLite container with 3 tables: manifest, files, chunks
- Encrypted with AES-256-GCM
- Key derived with scrypt (N=32768, r=8, p=1)
- Magic header: "KSCLAN01" (8 bytes)
- Header: magic(8) + salt(16) + IV(12) = 36 bytes total
- Auth tag: 16 bytes at end
"""

import hashlib
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

# Try to import cryptography (should be available)
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    from cryptography.hazmat.backends import default_backend
except ImportError:
    print("ERROR: cryptography library not installed")
    print("Install with: pip install cryptography")
    sys.exit(1)

# Constants from old system
MAGIC = b"KSCLAN01"
HEADER_SIZE = 36
TAG_SIZE = 16
CHUNK_SIZE = 1024 * 1024  # 1 MB
ARCHIVE_ID = 0x4C414E42  # "LANB" in hex
SCRYPT_N = 32768
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32  # 256 bits for AES-256


def create_unencrypted_archive(archive_path: Path, password: str = "test-password-123") -> dict:
    """Create an unencrypted SQLite archive with test data.

    Returns metadata about the archive for verification.
    """
    print(f"Creating unencrypted archive: {archive_path}")

    # Remove if exists
    if archive_path.exists():
        archive_path.unlink()

    # Create SQLite database
    conn = sqlite3.connect(archive_path)
    conn.execute(f"PRAGMA application_id = {ARCHIVE_ID}")
    conn.execute("PRAGMA user_version = 1")
    conn.execute("PRAGMA journal_mode = OFF")
    conn.execute("PRAGMA temp_store = MEMORY")

    # Create schema (exact match to old system)
    conn.execute("""
        CREATE TABLE manifest (
            id INTEGER PRIMARY KEY CHECK(id=1),
            json TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE files (
            name TEXT PRIMARY KEY,
            size INTEGER NOT NULL,
            sha256 TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE chunks (
            name TEXT NOT NULL,
            sequence INTEGER NOT NULL,
            bytes BLOB NOT NULL,
            PRIMARY KEY(name, sequence)
        )
    """)

    # Create test files data
    test_files = [
        {
            "name": "accounts/test-users.json",
            "content": json.dumps({
                "version": 1,
                "users": [
                    {"id": "user-001", "username": "testuser", "role": "admin"}
                ]
            }, indent=2).encode('utf-8')
        },
        {
            "name": "mis/test-data.txt",
            "content": b"Test MIS data content for format validation"
        },
        {
            "name": "registry/test-clients.csv",
            "content": b"client_id,name,status\n001,Test Client,active\n"
        }
    ]

    # Add files to archive
    files_metadata = []
    for file_info in test_files:
        name = file_info["name"]
        content = file_info["content"]
        size = len(content)
        sha256 = hashlib.sha256(content).hexdigest()

        # Insert file metadata
        conn.execute("INSERT INTO files VALUES (?, ?, ?)", (name, size, sha256))

        # Chunk and insert content
        sequence = 0
        offset = 0
        while offset < size:
            chunk = content[offset:offset + CHUNK_SIZE]
            conn.execute("INSERT INTO chunks VALUES (?, ?, ?)", (name, sequence, chunk))
            sequence += 1
            offset += CHUNK_SIZE

        files_metadata.append({"name": name, "size": size, "sha256": sha256})
        print(f"  Added file: {name} ({size} bytes)")

    # Create manifest
    manifest = {
        "format": "ksc-lan-data",
        "version": 1,
        "backupId": "sample-backup-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"),
        "dashboardId": "00000000-0000-0000-0000-000000000000",
        "applicationVersion": "phase-9-test-sample",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "outreachSchema": 1,
        "groups": {
            "mis": {"present": True},
            "lmis": {"present": False},
            "accounts": {"present": True},
            "reviews": {"present": False},
            "documents": {"present": False},
            "registry": {"present": True},
            "outreach": {"present": False}
        },
        "files": files_metadata
    }

    # Insert manifest
    conn.execute("INSERT INTO manifest (id, json) VALUES (1, ?)", (json.dumps(manifest),))

    conn.commit()
    conn.close()

    print(f"[OK] Unencrypted archive created: {archive_path.stat().st_size} bytes")
    return manifest


def encrypt_archive(input_path: Path, output_path: Path, password: str) -> dict:
    """Encrypt SQLite archive using old system format.

    Returns encryption metadata for verification.
    """
    print(f"\nEncrypting archive...")
    print(f"  Input: {input_path}")
    print(f"  Output: {output_path}")

    # Generate random salt and IV
    salt = os.urandom(16)
    iv = os.urandom(12)  # GCM standard IV size

    print(f"  Salt: {salt.hex()[:32]}...")
    print(f"  IV: {iv.hex()}")

    # Derive key using scrypt (matching old system parameters)
    print(f"  Deriving key with scrypt (N={SCRYPT_N}, r={SCRYPT_R}, p={SCRYPT_P})...")
    kdf = Scrypt(
        salt=salt,
        length=SCRYPT_DKLEN,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        backend=default_backend()
    )
    key = kdf.derive(password.encode('utf-8'))
    print(f"  Key derived: {len(key)} bytes")

    # Create header (magic + salt + IV)
    header = MAGIC + salt + iv
    assert len(header) == HEADER_SIZE, f"Header size mismatch: {len(header)} != {HEADER_SIZE}"
    print(f"  Header: {len(header)} bytes")

    # Read plaintext SQLite archive
    with open(input_path, 'rb') as f:
        plaintext = f.read()
    print(f"  Plaintext: {len(plaintext)} bytes")

    # Encrypt with AES-256-GCM
    # AAD (Additional Authenticated Data) = header
    print(f"  Encrypting with AES-256-GCM...")
    aesgcm = AESGCM(key)
    ciphertext_with_tag = aesgcm.encrypt(iv, plaintext, header)

    # In AESGCM, the tag is appended to ciphertext automatically
    ciphertext = ciphertext_with_tag[:-TAG_SIZE]
    tag = ciphertext_with_tag[-TAG_SIZE:]

    print(f"  Ciphertext: {len(ciphertext)} bytes")
    print(f"  Auth tag: {len(tag)} bytes = {tag.hex()}")

    # Write encrypted archive: header + ciphertext + tag
    with open(output_path, 'wb') as f:
        f.write(header)
        f.write(ciphertext)
        f.write(tag)

    final_size = output_path.stat().st_size
    print(f"[OK] Encrypted archive created: {final_size} bytes")

    return {
        "salt": salt.hex(),
        "iv": iv.hex(),
        "tag": tag.hex(),
        "plaintext_size": len(plaintext),
        "ciphertext_size": len(ciphertext),
        "total_size": final_size
    }


def decrypt_and_validate(encrypted_path: Path, password: str, output_path: Path) -> bool:
    """Decrypt archive and validate format.

    Returns True if decryption and validation succeeded.
    """
    print(f"\nDecrypting and validating archive...")
    print(f"  Encrypted: {encrypted_path}")

    # Read encrypted archive
    with open(encrypted_path, 'rb') as f:
        data = f.read()

    print(f"  Total size: {len(data)} bytes")

    # Parse header
    if len(data) < HEADER_SIZE + TAG_SIZE:
        print("  [X] File too small")
        return False

    magic = data[0:8]
    salt = data[8:24]
    iv = data[24:36]
    ciphertext = data[36:-TAG_SIZE]
    tag = data[-TAG_SIZE:]

    print(f"  Magic: {magic}")
    print(f"  Salt: {salt.hex()[:32]}...")
    print(f"  IV: {iv.hex()}")
    print(f"  Ciphertext: {len(ciphertext)} bytes")
    print(f"  Tag: {tag.hex()}")

    # Validate magic
    if magic != MAGIC:
        print(f"  [X] Invalid magic: {magic} != {MAGIC}")
        return False
    print(f"  [OK] Magic header valid")

    # Derive key
    header = magic + salt + iv
    print(f"  Deriving key...")
    kdf = Scrypt(
        salt=salt,
        length=SCRYPT_DKLEN,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        backend=default_backend()
    )
    key = kdf.derive(password.encode('utf-8'))

    # Decrypt with AES-256-GCM
    print(f"  Decrypting...")
    try:
        aesgcm = AESGCM(key)
        # AESGCM.decrypt expects ciphertext + tag together
        ciphertext_with_tag = ciphertext + tag
        plaintext = aesgcm.decrypt(iv, ciphertext_with_tag, header)
        print(f"  [OK] Decryption successful: {len(plaintext)} bytes")
    except Exception as e:
        print(f"  [X] Decryption failed: {e}")
        return False

    # Write decrypted SQLite
    with open(output_path, 'wb') as f:
        f.write(plaintext)
    print(f"  [OK] Written to: {output_path}")

    # Validate SQLite
    print(f"  Validating SQLite structure...")
    try:
        conn = sqlite3.connect(output_path)

        # Check application_id
        cursor = conn.execute("PRAGMA application_id")
        app_id = cursor.fetchone()[0]
        if app_id != ARCHIVE_ID:
            print(f"  [X] Invalid application_id: {app_id:08x} != {ARCHIVE_ID:08x}")
            return False
        print(f"  [OK] application_id valid: {app_id:08x}")

        # Check tables
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = [row[0] for row in cursor.fetchall()]
        expected_tables = ['chunks', 'files', 'manifest']
        if tables != expected_tables:
            print(f"  [X] Tables mismatch: {tables} != {expected_tables}")
            return False
        print(f"  [OK] Tables: {', '.join(tables)}")

        # Check manifest
        cursor = conn.execute("SELECT json FROM manifest WHERE id=1")
        row = cursor.fetchone()
        if not row:
            print(f"  [X] No manifest found")
            return False

        manifest = json.loads(row[0])
        print(f"  [OK] Manifest valid:")
        print(f"    - format: {manifest['format']}")
        print(f"    - version: {manifest['version']}")
        print(f"    - backupId: {manifest['backupId']}")
        print(f"    - files: {len(manifest['files'])}")

        # Check files
        cursor = conn.execute("SELECT COUNT(*) FROM files")
        file_count = cursor.fetchone()[0]
        print(f"  [OK] Files table: {file_count} entries")

        # Check chunks
        cursor = conn.execute("SELECT COUNT(*) FROM chunks")
        chunk_count = cursor.fetchone()[0]
        print(f"  [OK] Chunks table: {chunk_count} entries")

        conn.close()
        print(f"  [OK] SQLite validation successful")

    except Exception as e:
        print(f"  [X] SQLite validation failed: {e}")
        return False

    return True


def main():
    """Create format-compatible archive sample."""
    print("=" * 70)
    print("Creating Format-Compatible Backup Archive Sample")
    print("=" * 70)

    # Setup paths
    script_dir = Path(__file__).parent
    samples_dir = script_dir.parent / "docs" / "execution" / "samples"
    samples_dir.mkdir(parents=True, exist_ok=True)

    temp_dir = samples_dir / "temp"
    temp_dir.mkdir(exist_ok=True)

    unencrypted_path = temp_dir / "archive-unencrypted.db"
    encrypted_path = samples_dir / "sample-backup-compatible.lanbackup"
    decrypted_path = temp_dir / "archive-decrypted.db"

    password = "test-password-2026"

    print(f"\nConfiguration:")
    print(f"  Password: {password}")
    print(f"  Samples directory: {samples_dir}")
    print(f"  Output: {encrypted_path.name}")

    try:
        # Step 1: Create unencrypted archive
        print("\n" + "=" * 70)
        print("STEP 1: Create Unencrypted Archive")
        print("=" * 70)
        manifest = create_unencrypted_archive(unencrypted_path, password)

        # Step 2: Encrypt archive
        print("\n" + "=" * 70)
        print("STEP 2: Encrypt Archive")
        print("=" * 70)
        encryption_info = encrypt_archive(unencrypted_path, encrypted_path, password)

        # Step 3: Decrypt and validate
        print("\n" + "=" * 70)
        print("STEP 3: Decrypt and Validate")
        print("=" * 70)
        success = decrypt_and_validate(encrypted_path, password, decrypted_path)

        if success:
            print("\n" + "=" * 70)
            print("[OK] SUCCESS: Archive Sample Created and Validated")
            print("=" * 70)
            print(f"\nArchive Location: {encrypted_path}")
            print(f"Archive Size: {encrypted_path.stat().st_size:,} bytes")
            print(f"Password: {password}")
            print(f"\nThis archive can be used for Phase 9 WP-09A testing.")
            print(f"It follows the exact format of the old D:\\LAN backup system.")

            # Save metadata
            metadata_path = samples_dir / "sample-backup-compatible.json"
            metadata = {
                "created_at": datetime.now(timezone.utc).isoformat(),
                "password": password,
                "format_version": 1,
                "magic_header": MAGIC.decode('utf-8'),
                "encryption": "AES-256-GCM",
                "key_derivation": f"scrypt(N={SCRYPT_N}, r={SCRYPT_R}, p={SCRYPT_P})",
                "manifest": manifest,
                "encryption_info": encryption_info,
                "file_path": str(encrypted_path.relative_to(script_dir.parent)),
                "notes": "Format-compatible archive sample for Phase 9 testing. Created to match old D:\\LAN backup system format exactly."
            }

            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)

            print(f"\nMetadata saved: {metadata_path}")
            return 0
        else:
            print("\n[X] FAILED: Validation failed")
            return 1

    except Exception as e:
        print(f"\n[X] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
