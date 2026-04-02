"""
M365 License Auditor — NextEnergy IT Ops POC
Reports on M365 license allocation and unused licenses across the tenant.
Helps IT identify cost savings and ensure compliance.
"""

import os
import requests
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

TENANT_ID = os.getenv("AZURE_TENANT_ID", "demo-tenant-id")
CLIENT_ID = os.getenv("AZURE_CLIENT_ID", "demo-client-id")
CLIENT_SECRET = os.getenv("AZURE_CLIENT_SECRET", "demo-secret")
GRAPH_BASE = "https://graph.microsoft.com/v1.0"


@dataclass
class LicenseReport:
    sku_part_number: str
    total_purchased: int
    consumed: int
    available: int
    suspended: int

    @property
    def utilisation_pct(self) -> float:
        if self.total_purchased == 0:
            return 0.0
        return round(self.consumed / self.total_purchased * 100, 1)

    @property
    def is_over_allocated(self) -> bool:
        return self.available < 0


def get_license_report(token: Optional[str] = None) -> list[LicenseReport]:
    """Fetch M365 license usage from Microsoft Graph API."""
    if not token:
        return _mock_license_data()

    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(f"{GRAPH_BASE}/subscribedSkus", headers=headers, timeout=10)
    resp.raise_for_status()

    reports = []
    for sku in resp.json().get("value", []):
        units = sku.get("prepaidUnits", {})
        consumed = sku.get("consumedUnits", 0)
        total = units.get("enabled", 0)
        reports.append(LicenseReport(
            sku_part_number=sku.get("skuPartNumber", "UNKNOWN"),
            total_purchased=total,
            consumed=consumed,
            available=total - consumed,
            suspended=units.get("suspended", 0),
        ))
    return reports


def print_license_report(reports: list[LicenseReport]) -> None:
    """Print a formatted license usage table."""
    print("\nM365 LICENSE AUDIT REPORT")
    print(f"{'License':<30} {'Total':>6} {'Used':>6} {'Free':>6} {'Util%':>7} {'Status':>12}")
    print("-" * 70)
    for r in sorted(reports, key=lambda x: -x.utilisation_pct):
        status = "OVER-ALLOCATED" if r.is_over_allocated else (
            "UNDERUSED" if r.utilisation_pct < 50 else "OK"
        )
        print(f"{r.sku_part_number:<30} {r.total_purchased:>6} {r.consumed:>6} "
              f"{r.available:>6} {r.utilisation_pct:>6}% {status:>12}")


def _mock_license_data() -> list[LicenseReport]:
    return [
        LicenseReport("ENTERPRISEPACK", 50, 43, 7, 0),       # E3 — 86% used
        LicenseReport("POWER_BI_PRO", 20, 8, 12, 0),          # Power BI Pro — 40% used (underused)
        LicenseReport("PROJECTPREMIUM", 10, 11, -1, 0),        # Project Premium — over-allocated!
        LicenseReport("INTUNE_A_D", 50, 43, 7, 2),             # Intune — aligned with E3
        LicenseReport("AAD_PREMIUM_P2", 10, 3, 7, 0),          # Entra ID P2 — 30% used
    ]


if __name__ == "__main__":
    from azure_ad.user_lifecycle import get_access_token
    token = get_access_token()
    reports = get_license_report(token)
    print_license_report(reports)
