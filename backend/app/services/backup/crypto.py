"""Cryptographic services for backup archive encryption and decryption.

This module provides AES-256-GCM authenticated encryption with scrypt key
derivation, maintaining compatibility with the existing D:\\LAN backup system.

Security Features:
- AES-256-GCM: Authenticated encryption with tamper detection
- scrypt: Password-based key derivation with high computational cost
- Per-archive salt: Unique salt for each backup
- Authentication tags: 128-bit tags prevent tampering
"""

import hashlib
import os
from typing import Tuple

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.backends import default_backend

from .archive_format import (
    MAGIC,
    HEADER_SIZE,
    TAG_SIZE,
    SCRYPT_N,
    SCRYPT_R,
    SCRYPT_P,
    SCRYPT_DKLEN,
    GCM_IV_SIZE,
    create_archive_header,
    parse_archive_header,
    validate_magic_header
)


class CryptoError(Exception):
    """Base exception for cryptographic operations."""
    pass


class DecryptionError(CryptoError):
    """Raised when decryption fails (wrong password or corrupted data)."""
    pass


class InvalidArchiveError(CryptoError):
    """Raised when archive format is invalid."""
    pass


def derive_key(password: str, salt: bytes) -> bytes:
    """Derive encryption key from password using scrypt.

    Uses parameters matching the existing system:
    - N=32768 (CPU/memory cost)
    - r=8 (block size)
    - p=1 (parallelization)
    - dkLen=32 (256-bit key)

    Args:
        password: User password (UTF-8 encoded)
        salt: 16-byte random salt

    Returns:
        32-byte derived key for AES-256

    Raises:
        ValueError: If salt length is incorrect
        CryptoError: If key derivation fails
    """
    if len(salt) != 16:
        raise ValueError(f"Salt must be 16 bytes, got {len(salt)}")

    try:
        kdf = Scrypt(
            salt=salt,
            length=SCRYPT_DKLEN,
            n=SCRYPT_N,
            r=SCRYPT_R,
            p=SCRYPT_P,
            backend=default_backend()
        )
        key = kdf.derive(password.encode('utf-8'))
        return key
    except Exception as e:
        raise CryptoError(f"Key derivation failed: {e}")


def encrypt_archive(
    plaintext: bytes,
    password: str,
    salt: bytes | None = None,
    iv: bytes | None = None
) -> bytes:
    """Encrypt SQLite database into archive format.

    Creates encrypted archive with structure:
    - 36-byte header (magic + salt + IV)
    - Encrypted ciphertext
    - 16-byte authentication tag

    Args:
        plaintext: SQLite database bytes to encrypt
        password: Encryption password
        salt: 16-byte salt (generated if None)
        iv: 12-byte IV (generated if None)

    Returns:
        Complete encrypted archive bytes

    Raises:
        ValueError: If salt or IV have wrong length
        CryptoError: If encryption fails
    """
    # Generate salt and IV if not provided
    if salt is None:
        salt = os.urandom(16)
    if iv is None:
        iv = os.urandom(GCM_IV_SIZE)

    # Validate lengths
    if len(salt) != 16:
        raise ValueError(f"Salt must be 16 bytes, got {len(salt)}")
    if len(iv) != GCM_IV_SIZE:
        raise ValueError(f"IV must be {GCM_IV_SIZE} bytes, got {len(iv)}")

    # Derive key
    key = derive_key(password, salt)

    # Create header
    header = create_archive_header(salt, iv)

    # Encrypt with AES-256-GCM
    # AAD (Additional Authenticated Data) = header
    try:
        aesgcm = AESGCM(key)
        ciphertext_with_tag = aesgcm.encrypt(iv, plaintext, header)

        # AESGCM.encrypt returns ciphertext + tag appended
        ciphertext = ciphertext_with_tag[:-TAG_SIZE]
        tag = ciphertext_with_tag[-TAG_SIZE:]

        # Assemble final archive: header + ciphertext + tag
        archive = header + ciphertext + tag

        return archive

    except Exception as e:
        raise CryptoError(f"Encryption failed: {e}")


def decrypt_archive(encrypted: bytes, password: str) -> bytes:
    """Decrypt archive and return SQLite database bytes.

    Validates magic header, derives key from password and salt,
    then decrypts and authenticates the archive contents.

    Args:
        encrypted: Complete encrypted archive bytes
        password: Decryption password

    Returns:
        Decrypted SQLite database bytes

    Raises:
        InvalidArchiveError: If archive format is invalid
        DecryptionError: If decryption fails (wrong password or tampered data)
    """
    # Validate minimum size
    if len(encrypted) < HEADER_SIZE + TAG_SIZE:
        raise InvalidArchiveError(
            f"Archive too small: {len(encrypted)} < {HEADER_SIZE + TAG_SIZE}"
        )

    # Parse header
    try:
        magic, salt, iv = parse_archive_header(encrypted[:HEADER_SIZE])
    except ValueError as e:
        raise InvalidArchiveError(f"Invalid archive header: {e}")

    # Validate magic
    if not validate_magic_header(encrypted):
        raise InvalidArchiveError(
            f"Invalid magic header: {encrypted[:8]} != {MAGIC}"
        )

    # Extract components
    header = encrypted[:HEADER_SIZE]
    ciphertext = encrypted[HEADER_SIZE:-TAG_SIZE]
    tag = encrypted[-TAG_SIZE:]

    # Derive key
    try:
        key = derive_key(password, salt)
    except Exception as e:
        raise DecryptionError(f"Key derivation failed: {e}")

    # Decrypt with AES-256-GCM
    try:
        aesgcm = AESGCM(key)
        # AESGCM.decrypt expects ciphertext + tag together
        ciphertext_with_tag = ciphertext + tag
        plaintext = aesgcm.decrypt(iv, ciphertext_with_tag, header)

        return plaintext

    except Exception as e:
        # Decryption failure usually means wrong password or tampered data
        raise DecryptionError(
            f"Decryption failed (wrong password or corrupted archive): {e}"
        )


def calculate_sha256(data: bytes) -> str:
    """Calculate SHA-256 checksum of data.

    Args:
        data: Bytes to hash

    Returns:
        Hex-encoded SHA-256 digest
    """
    return hashlib.sha256(data).hexdigest()


def calculate_file_sha256(file_path: str, chunk_size: int = 65536) -> str:
    """Calculate SHA-256 checksum of a file.

    Reads file in chunks to handle large files efficiently.

    Args:
        file_path: Path to file
        chunk_size: Bytes to read per iteration (default 64KB)

    Returns:
        Hex-encoded SHA-256 digest

    Raises:
        FileNotFoundError: If file doesn't exist
        IOError: If file read fails
    """
    sha256_hash = hashlib.sha256()

    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(chunk_size), b''):
            sha256_hash.update(chunk)

    return sha256_hash.hexdigest()


def secure_zero(data: bytearray) -> None:
    """Securely zero out sensitive data in memory.

    Overwrites bytearray with zeros to prevent password/key recovery
    from memory dumps.

    Args:
        data: Bytearray containing sensitive data to zero

    Note:
        This is best-effort. Python's memory management may leave
        copies of sensitive data in memory. For production use,
        consider using libraries specifically designed for secure
        memory handling.
    """
    if isinstance(data, bytearray):
        for i in range(len(data)):
            data[i] = 0


def validate_password_strength(password: str, min_length: int = 12) -> Tuple[bool, str]:
    """Validate password meets minimum security requirements.

    Args:
        password: Password to validate
        min_length: Minimum password length (default 12)

    Returns:
        Tuple of (is_valid, error_message)
        - is_valid: True if password is acceptable
        - error_message: Empty string if valid, error description if invalid
    """
    if len(password) < min_length:
        return False, f"Password must be at least {min_length} characters"

    # Additional checks could be added here:
    # - Character diversity (upper/lower/digits/special)
    # - Common password blacklist
    # - Entropy calculation

    return True, ""


def generate_salt() -> bytes:
    """Generate cryptographically secure random salt.

    Returns:
        16-byte random salt
    """
    return os.urandom(16)


def generate_iv() -> bytes:
    """Generate cryptographically secure random IV for GCM.

    Returns:
        12-byte random IV (96 bits, GCM standard)
    """
    return os.urandom(GCM_IV_SIZE)
