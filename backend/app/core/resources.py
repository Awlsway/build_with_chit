"""Resource manifest structure for static assets and metadata.

Defines catalogs, targets, fonts, and other immutable versioned resources.
Phase 2: Structure and validation.
Phase 4+: Population with actual KPI catalog, targets (EDB dropped).
"""
from enum import Enum
from typing import List, Optional
from pathlib import Path
from pydantic import BaseModel, Field


class ResourceType(str, Enum):
    """Types of resources in the manifest."""
    KPI_CATALOG = "kpi_catalog"      # 98formatKPI.csv metadata
    TARGETS = "targets"               # Year-specific targets
    # EDB_CSV = "edb_csv"            # EDB reference data - DROPPED (see DECISION_DROP_EDB_FEATURE.md)
    FONT = "font"                     # Local font files
    DEPLOYMENT_POLICY = "deployment_policy"
    STYLING = "styling"               # CSS, design tokens


class ResourceStatus(str, Enum):
    """Resource requirement status."""
    REQUIRED = "required"             # Must exist for operation
    OPTIONAL = "optional"             # Enhances functionality
    DEVELOPMENT = "development"       # Dev/test only


class ResourceEntry(BaseModel):
    """Single resource entry in manifest."""
    path: str = Field(..., description="Relative path from resources/ root")
    type: ResourceType
    status: ResourceStatus
    version: Optional[str] = None
    hash: Optional[str] = None       # SHA256 for integrity
    owner: str = Field(..., description="Owning module/phase")
    description: str


class FontResource(ResourceEntry):
    """Font resource with licensing info."""
    type: ResourceType = ResourceType.FONT
    family: str                       # Font family name
    license: str                      # License type (OFL, MIT, etc.)
    offline: bool = True              # True = local copy, no CDN


class ResourceManifest(BaseModel):
    """Complete resource manifest."""
    version: str = "1.0"
    resources: List[ResourceEntry] = Field(default_factory=list)

    def get_by_type(self, resource_type: ResourceType) -> List[ResourceEntry]:
        """Get all resources of specified type."""
        return [r for r in self.resources if r.type == resource_type]

    def get_required(self) -> List[ResourceEntry]:
        """Get all required resources."""
        return [r for r in self.resources if r.status == ResourceStatus.REQUIRED]

    def get_fonts(self) -> List[FontResource]:
        """Get all font resources."""
        return [r for r in self.resources if r.type == ResourceType.FONT]


# Example manifest structure (to be populated in later phases)
EXAMPLE_MANIFEST = ResourceManifest(
    resources=[
        ResourceEntry(
            path="fonts/Inter/Inter-Regular.woff2",
            type=ResourceType.FONT,
            status=ResourceStatus.REQUIRED,
            owner="Phase 2",
            description="Inter font - primary UI font",
            version="4.0"
        ),
        ResourceEntry(
            path="catalogs/98formatKPI.csv",
            type=ResourceType.KPI_CATALOG,
            status=ResourceStatus.REQUIRED,
            owner="Phase 5",
            description="KPI metadata catalog (not executable)",
            version="2026.1"
        ),
    ]
)


def validate_manifest(manifest: ResourceManifest, resources_root: Path) -> List[str]:
    """Validate that required resources exist.

    Args:
        manifest: ResourceManifest to validate
        resources_root: Root directory for resources

    Returns:
        List of error messages (empty if valid)
    """
    errors = []

    for resource in manifest.get_required():
        resource_path = resources_root / resource.path
        if not resource_path.exists():
            errors.append(f"Required resource missing: {resource.path}")

    return errors
