"""KPI metadata catalog - R.No 1-98.

Source: Extracted from D:\\LAN\\resources\\98formatKPI.csv
Reference: PHASE_05_CLINICAL_SPECIFICATIONS.md
"""

from typing import List, Dict, Optional

# Full catalog of 98 KPIs
# Phase 5 Batch 1 implements R.No 1-10
KPI_CATALOG = [
    # R.No 1-5: Reach
    {
        "r_no": 1,
        "risk": "PWID",
        "category": "Reach",
        "indicator": "Number of people who inject drugs (PWID) reached with HIV prevention programmes",
        "mx_id": 1,
        "implemented": True,  # Phase 1
        "formula": "COUNT(distinct [01Client].CCode) where Risk1=1",
        "tables": ["01Client"],
    },
    {
        "r_no": 2,
        "risk": "PWID",
        "category": "New Reach",
        "indicator": "Percentage of New KP (new PWID) reached with HIV prevention programs",
        "mx_id": 2,
        "implemented": False,
        "formula": "COUNT(distinct CCode) where LEFT(CCode, 4) = year and Risk1=1",
        "tables": ["01Client"],
    },
    {
        "r_no": 3,
        "risk": "PWUD",
        "category": "Reach",
        "indicator": "Number of people who use drugs (PWUD) reached with HIV prevention programmes",
        "mx_id": 3,
        "implemented": False,
        "formula": "COUNT(distinct CCode) where Risk1=2",
        "tables": ["01Client"],
    },
    {
        "r_no": 4,
        "risk": "SP/PT/FM/other",
        "category": "Reach",
        "indicator": "Number of sex partners/partners in treatment/family members/other reached",
        "mx_id": 4,
        "implemented": False,
        "formula": "COUNT(distinct CCode) where Risk1>2",
        "tables": ["01Client"],
    },
    {
        "r_no": 5,
        "risk": "OVP",
        "category": "Reach",
        "indicator": "Number of other vulnerable populations (OVP) reached with HIV prevention programmes",
        "mx_id": 5,
        "implemented": False,
        "formula": "R.No 3 + R.No 4 (aggregate)",
        "tables": ["01Client"],
    },
    # R.No 6-10: HTS (new)
    {
        "r_no": 6,
        "risk": "PWID",
        "category": "HTS",
        "indicator": "Number of PWID tested for HIV (new)",
        "mx_id": 6,
        "implemented": False,
        "formula": "COUNT(distinct CCode) earliest occurrence, Testing_for in (1;3;5;7;12;15;16;18), Retesting NAP=0, Retesting GF=0, Risk1=1",
        "tables": ["01Client", "02IService"],
    },
    {
        "r_no": 7,
        "risk": "PWUD",
        "category": "HTS",
        "indicator": "Number of PWUD tested for HIV (new)",
        "mx_id": 7,
        "implemented": False,
        "formula": "COUNT(distinct CCode) earliest occurrence, Testing_for in (1;3;5;7;12;15;16;18), Retesting NAP=0, Retesting GF=0, Risk1=2",
        "tables": ["01Client", "02IService"],
    },
    {
        "r_no": 8,
        "risk": "SP/PT/FM/other",
        "category": "HTS",
        "indicator": "Number of sex partners/partners in treatment/family members/other tested for HIV (new)",
        "mx_id": 8,
        "implemented": False,
        "formula": "COUNT(distinct CCode) earliest occurrence, Testing_for in (1;3;5;7;12;15;16;18), Retesting NAP=0, Retesting GF=0, Risk1>2",
        "tables": ["01Client", "02IService"],
    },
    {
        "r_no": 9,
        "risk": "OVP",
        "category": "HTS",
        "indicator": "Number of OVP tested for HIV (new)",
        "mx_id": 9,
        "implemented": False,
        "formula": "R.No 7 + R.No 8 (aggregate)",
        "tables": ["01Client", "02IService"],
    },
    {
        "r_no": 10,
        "risk": "PWID",
        "category": "HIV+",
        "indicator": "Number of PWID newly diagnosed HIV-positive",
        "mx_id": 10,
        "implemented": False,
        "formula": "COUNT(CCode) where Results=1, Testing_for in (1;3;5;7;12;15;16;18), Retesting GF=0, Risk1=1",
        "tables": ["01Client", "05HIV"],
        "note": "COUNT (not distinct) - counts test records",
    },
]


def get_kpi_by_r_no(r_no: int) -> Optional[Dict]:
    """Get KPI metadata by R.No."""
    for kpi in KPI_CATALOG:
        if kpi["r_no"] == r_no:
            return kpi
    return None


def get_kpis_by_category(category: str) -> List[Dict]:
    """Get all KPIs in a category."""
    return [kpi for kpi in KPI_CATALOG if kpi["category"] == category]


def get_kpis_by_risk(risk: str) -> List[Dict]:
    """Get all KPIs for a risk group."""
    return [kpi for kpi in KPI_CATALOG if kpi["risk"] == risk]


def get_implemented_kpis() -> List[Dict]:
    """Get all implemented KPIs."""
    return [kpi for kpi in KPI_CATALOG if kpi.get("implemented", False)]


def get_batch_1_kpis() -> List[Dict]:
    """Get Batch 1 KPIs (R.No 1-10)."""
    return [kpi for kpi in KPI_CATALOG if 1 <= kpi["r_no"] <= 10]
