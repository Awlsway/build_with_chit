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


def discover_database_files(folder_path: Path, kind: str) -> tuple[List[FileEntry], List[InvalidEntry]]:
    """Discover Access database files in a folder.

    Args:
        folder_path: Folder to scan
        kind: Source kind ('mis' or 'lmis')

    Returns:
        Tuple of (valid_files, invalid_files)
    """
    valid_files: List[FileEntry] = []
    invalid_files: List[InvalidEntry] = []

    if not folder_path.exists():
        return valid_files, invalid_files

    if not folder_path.is_dir():
        return valid_files, invalid_files

    # Scan for .accdb and .mdb files
    extensions = ['.accdb', '.mdb']

    try:
        for file_path in folder_path.iterdir():
            # Skip directories
            if not file_path.is_file():
                continue

            # Check extension
            if file_path.suffix.lower() not in extensions:
                continue

            file_name = file_path.name

            try:
                # Get file stats
                stat = file_path.stat()

                # Validate file is readable
                if not os.access(file_path, os.R_OK):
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
