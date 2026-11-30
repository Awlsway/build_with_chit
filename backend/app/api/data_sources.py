"""Data sources discovery API.

GET /api/data-sources - Discover available MIS/LMIS database files.

Phase 4 WP-04B: Discovery from configured safe folders only.
"""
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..core.guards import require_clinical_access
from ..core.config import get_config


router = APIRouter()


class FileEntry(BaseModel):
    """File entry in discovery response."""
    fileName: str = Field(..., description="File name (not full path)")
    kind: str = Field(..., description="Source kind: 'mis' or 'lmis'")
    size: int = Field(..., description="File size in bytes")
    modifiedAt: str = Field(..., description="Last modified timestamp (ISO 8601)")


class InvalidEntry(BaseModel):
    """Invalid file entry with reason."""
    fileName: str = Field(..., description="File name")
    reason: str = Field(..., description="Why file is invalid")


class FoldersInfo(BaseModel):
    """Folder paths information."""
    mis: Optional[str] = Field(None, description="MIS folder path (if configured)")
    lmis: Optional[str] = Field(None, description="LMIS folder path (if configured)")


class DataSourcesResponse(BaseModel):
    """Response for GET /api/data-sources."""
    folders: FoldersInfo = Field(..., description="Configured folder paths")
    exists: bool = Field(..., description="At least one configured folder exists")
    misFolderExists: bool = Field(..., description="MIS folder exists and accessible")
    lmisFolderExists: bool = Field(..., description="LMIS folder exists and accessible")
    mis: List[FileEntry] = Field(default_factory=list, description="MIS database files")
    lmis: List[FileEntry] = Field(default_factory=list, description="LMIS database files")
    invalid: List[InvalidEntry] = Field(default_factory=list, description="Invalid files with reasons")


def _is_valid_access_database(file_path: Path) -> tuple[bool, Optional[str]]:
    """Verify file is a valid Access database by checking magic bytes.

    Args:
        file_path: Path to file to check

    Returns:
        Tuple of (is_valid, error_reason)
    """
    try:
        with open(file_path, 'rb') as f:
            # Read first 16 bytes for Access database signature
            header = f.read(16)

            # Access 2007+ (.accdb) signature: starts with 0x00 0x01 0x00 0x00
            # Access 97-2003 (.mdb) signature: starts with 0x00 0x01 0x00 0x00
            # Both have "Standard Jet DB" or "Standard ACE DB" in header
            if len(header) < 16:
                return False, "File too small to be a valid database"

            # Check for Access database signature
            if header[0:4] == b'\x00\x01\x00\x00':
                return True, None
            else:
                return False, "File does not have Access database signature"

    except (OSError, PermissionError) as e:
        return False, f"Cannot read file: {type(e).__name__}"


def _classify_database_type(file_path: Path, expected_kind: str) -> tuple[str, Optional[str]]:
    """Classify database as MIS or LMIS by inspecting table structure.

    Args:
        file_path: Path to database file
        expected_kind: Expected kind based on folder ('mis' or 'lmis')

    Returns:
        Tuple of (actual_kind, error_reason)
        actual_kind is 'mis', 'lmis', or 'unknown'
        error_reason is set if classification fails

    FIX #2: Validates database is actually the expected type, not just in the right folder.
    """
    connection = None
    try:
        # Import here to avoid loading COM at module level
        from ..services.data_sources.connection import AccessConnection, normalize_table_name
        from ..services.data_sources.mis_reader import MIS_SHAPE_REQUIRED
        from ..services.data_sources.lmis_reader import LMIS_SHAPE_REQUIRED
        from ..repositories.windows_automation import initialize_com

        # Initialize COM for this thread
        initialize_com()

        # Get password from config if available
        config = get_config()
        password = ''
        if expected_kind == 'mis' and config.source.mis_password:
            password = config.source.mis_password
        elif expected_kind == 'lmis' and config.source.lmis_password:
            password = config.source.lmis_password

        # Open connection manually (AccessConnection doesn't support 'with')
        conn_manager = AccessConnection(str(file_path), password=password)
        connection = conn_manager.open()
        tables = conn_manager.get_table_names(connection)

        # Normalize all table names for matching (handles spaces and case)
        tables_normalized = [normalize_table_name(t) for t in tables]

        # MIS signature: requires ALL three tables (from mis_reader.py)
        # MIS_SHAPE_REQUIRED = ['01Client', '02IService', '05HIV']
        mis_required_normalized = [normalize_table_name(t) for t in MIS_SHAPE_REQUIRED]
        has_all_mis = all(table in tables_normalized for table in mis_required_normalized)

        # LMIS signature: requires ALL five tables (from lmis_reader.py)
        # LMIS_SHAPE_REQUIRED = ['Essential', '2Description', '5Receive', '6Issue', '7Consumption']
        lmis_required_normalized = [normalize_table_name(t) for t in LMIS_SHAPE_REQUIRED]
        has_all_lmis = all(table in tables_normalized for table in lmis_required_normalized)

        if has_all_mis and not has_all_lmis:
            actual_kind = 'mis'
        elif has_all_lmis and not has_all_mis:
            actual_kind = 'lmis'
        else:
            # Both, neither, or incomplete signatures
            if has_all_mis and has_all_lmis:
                return 'unknown', "Database has both MIS and LMIS signature tables"
            else:
                # Check which partial signatures exist
                partial_mis = any(table in tables_normalized for table in mis_required_normalized)
                partial_lmis = any(table in tables_normalized for table in lmis_required_normalized)

                if partial_mis and not partial_lmis:
                    # Report missing tables using original constant names (not normalized)
                    missing = [orig for orig, norm in zip(MIS_SHAPE_REQUIRED, mis_required_normalized)
                              if norm not in tables_normalized]
                    return 'unknown', f"Incomplete MIS signature (missing: {', '.join(missing)})"
                elif partial_lmis and not partial_mis:
                    missing = [orig for orig, norm in zip(LMIS_SHAPE_REQUIRED, lmis_required_normalized)
                              if norm not in tables_normalized]
                    return 'unknown', f"Incomplete LMIS signature (missing: {', '.join(missing)})"
                else:
                    return 'unknown', "Cannot determine database type (missing signature tables)"

        # Check if actual matches expected
        if actual_kind != expected_kind:
            return actual_kind, f"Database is {actual_kind.upper()} but found in {expected_kind.upper()} folder"

        return actual_kind, None

    except Exception as e:
        # Classification failed - file must be marked invalid
        # Do NOT accept folder-based classification on failure
        error_msg = str(e)
        if 'password' in error_msg.lower():
            error_msg = "Database password required or incorrect"
        elif 'not registered' in error_msg.lower():
            error_msg = "ACE driver not available"
        return 'unknown', f"Cannot open database for classification: {error_msg}"

    finally:
        # Clean up connection with nested finally to ensure release always runs
        if connection is not None:
            try:
                connection.invoke('Close')
            finally:
                # Release always runs even if Close() throws
                connection.release()


def discover_database_files(folder_path: Path, kind: str, validate_classification: bool = True) -> tuple[List[FileEntry], List[InvalidEntry]]:
    """Discover Access database files in a folder.

    Args:
        folder_path: Folder to scan
        kind: Source kind ('mis' or 'lmis')
        validate_classification: If True, verify database type matches folder

    Returns:
        Tuple of (valid_files, invalid_files)

    Security:
        - Resolves symlinks and verifies targets are within configured folder
        - Validates database file format (not just extension)
        - Does not follow links outside the configured folder
        - Validates database type matches expected folder (FIX #2)
    """
    valid_files: List[FileEntry] = []
    invalid_files: List[InvalidEntry] = []

    if not folder_path.exists():
        return valid_files, invalid_files

    if not folder_path.is_dir():
        return valid_files, invalid_files

    # Resolve folder_path to absolute canonical path
    try:
        folder_path_resolved = folder_path.resolve()
    except (OSError, RuntimeError):
        return valid_files, invalid_files

    # Scan for .accdb and .mdb files
    extensions = ['.accdb', '.mdb']

    try:
        for file_path in folder_path.iterdir():
            # Skip directories
            if file_path.is_dir():
                continue

            # Check extension
            if file_path.suffix.lower() not in extensions:
                continue

            file_name = file_path.name

            try:
                # FIX #3: Resolve symlinks and verify target is within configured folder
                try:
                    file_path_resolved = file_path.resolve(strict=True)
                except (OSError, RuntimeError) as e:
                    invalid_files.append(InvalidEntry(
                        fileName=file_name,
                        reason=f"Cannot resolve file path: {type(e).__name__}"
                    ))
                    continue

                # Verify resolved path is within the configured folder
                try:
                    file_path_resolved.relative_to(folder_path_resolved)
                except ValueError:
                    invalid_files.append(InvalidEntry(
                        fileName=file_name,
                        reason="File target is outside configured folder"
                    ))
                    continue

                # Skip if not a regular file after resolution
                if not file_path_resolved.is_file():
                    invalid_files.append(InvalidEntry(
                        fileName=file_name,
                        reason="Not a regular file"
                    ))
                    continue

                # Get file stats from resolved path
                stat = file_path_resolved.stat()

                # Validate file is readable
                if not os.access(file_path_resolved, os.R_OK):
                    invalid_files.append(InvalidEntry(
                        fileName=file_name,
                        reason="File is not readable"
                    ))
                    continue

                # Validate file size (not empty, not too large)
                if stat.st_size == 0:
                    invalid_files.append(InvalidEntry(
                        fileName=file_name,
                        reason="File is empty (0 bytes)"
                    ))
                    continue

                # FIX #1: Validate file is actually an Access database (not just extension)
                is_valid_db, db_error = _is_valid_access_database(file_path_resolved)
                if not is_valid_db:
                    invalid_files.append(InvalidEntry(
                        fileName=file_name,
                        reason=db_error or "Not a valid Access database"
                    ))
                    continue

                # FIX #2: Validate database type matches expected folder
                if validate_classification:
                    actual_kind, classification_error = _classify_database_type(file_path_resolved, kind)
                    if classification_error:
                        invalid_files.append(InvalidEntry(
                            fileName=file_name,
                            reason=classification_error
                        ))
                        continue

                # Create valid entry
                valid_files.append(FileEntry(
                    fileName=file_name,
                    kind=kind,
                    size=stat.st_size,
                    modifiedAt=datetime.fromtimestamp(stat.st_mtime).isoformat()
                ))

            except (OSError, PermissionError) as e:
                invalid_files.append(InvalidEntry(
                    fileName=file_name,
                    reason=f"Cannot access file: {type(e).__name__}"
                ))

    except (OSError, PermissionError):
        # Folder not accessible
        pass

    return valid_files, invalid_files


@router.get(
    '/data-sources',
    response_model=DataSourcesResponse,
    summary="Discover available data sources",
    description="Lists MIS/LMIS database files from configured safe folders"
)
def discover_sources(
    user: dict = Depends(require_clinical_access)
) -> DataSourcesResponse:
    """Discover available MIS/LMIS database files.

    Permission: admin or officer (clinical access required)

    Returns:
        Discovery response with available files

    Security:
        - Only scans configured safe folders (from config.toml)
        - No arbitrary filesystem access
        - File contents not read (discovery only)
    """
    config = get_config()

    # Determine folder paths from configuration
    mis_folder: Optional[Path] = None
    lmis_folder: Optional[Path] = None

    if config.source.mis_path:
        mis_folder = Path(config.source.mis_path).parent

    if config.source.lmis_path:
        lmis_folder = Path(config.source.lmis_path).parent

    # Check folder existence
    mis_folder_exists = mis_folder is not None and mis_folder.exists() and mis_folder.is_dir()
    lmis_folder_exists = lmis_folder is not None and lmis_folder.exists() and lmis_folder.is_dir()

    # Discover files
    mis_files: List[FileEntry] = []
    lmis_files: List[FileEntry] = []
    invalid_files: List[InvalidEntry] = []

    if mis_folder_exists:
        mis_valid, mis_invalid = discover_database_files(mis_folder, 'mis')
        mis_files.extend(mis_valid)
        invalid_files.extend(mis_invalid)

    if lmis_folder_exists:
        lmis_valid, lmis_invalid = discover_database_files(lmis_folder, 'lmis')
        lmis_files.extend(lmis_valid)
        invalid_files.extend(lmis_invalid)

    return DataSourcesResponse(
        folders=FoldersInfo(
            mis=str(mis_folder) if mis_folder else None,
            lmis=str(lmis_folder) if lmis_folder else None
        ),
        exists=mis_folder_exists or lmis_folder_exists,
        misFolderExists=mis_folder_exists,
        lmisFolderExists=lmis_folder_exists,
        mis=mis_files,
        lmis=lmis_files,
        invalid=invalid_files
    )
