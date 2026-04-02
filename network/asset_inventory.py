"""
Asset Inventory — NextEnergy IT Ops POC
Tracks endpoint assets across London HQ and Italy office.
Monitors hardware/software compliance status for IT asset management.
"""

import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional
from enum import Enum


class Site(Enum):
    LONDON = "London"
    ITALY = "Italy"
    REMOTE = "Remote"


class ComplianceStatus(Enum):
    COMPLIANT = "Compliant"
    PENDING_PATCH = "Pending Patch"
    NON_COMPLIANT = "Non-Compliant"
    DECOMMISSIONED = "Decommissioned"


@dataclass
class Endpoint:
    asset_tag: str
    hostname: str
    device_type: str  # Laptop, Desktop, Mobile, Peripheral
    site: Site
    assigned_user: str
    os_version: str
    last_patch_date: datetime
    last_seen: datetime
    serial_number: str = ""
    manufacturer: str = ""
    model: str = ""
    antimalware_active: bool = True
    disk_encryption: bool = True

    @property
    def days_since_patch(self) -> int:
        return (datetime.now() - self.last_patch_date).days

    @property
    def compliance_status(self) -> ComplianceStatus:
        if self.days_since_patch > 60:
            return ComplianceStatus.NON_COMPLIANT
        if self.days_since_patch > 30:
            return ComplianceStatus.PENDING_PATCH
        if not self.antimalware_active or not self.disk_encryption:
            return ComplianceStatus.NON_COMPLIANT
        return ComplianceStatus.COMPLIANT

    @property
    def days_since_seen(self) -> int:
        return (datetime.now() - self.last_seen).days


def load_asset_inventory() -> list[Endpoint]:
    """Load asset inventory — from CMDB API or mock data for demo."""
    now = datetime.now()
    return [
        Endpoint("NE-L-001", "nxg-lon-001", "Laptop", Site.LONDON, "alice.smith",
                 "Windows 11 22H2", now - timedelta(days=5), now - timedelta(days=1),
                 "SN123456", "Dell", "Latitude 5540"),
        Endpoint("NE-L-002", "nxg-lon-002", "Laptop", Site.LONDON, "bob.jones",
                 "Windows 11 21H2", now - timedelta(days=45), now - timedelta(days=2),
                 "SN234567", "Dell", "Latitude 5540"),
        Endpoint("NE-L-003", "nxg-lon-003", "Laptop", Site.LONDON, "carol.white",
                 "macOS 14 Sonoma", now - timedelta(days=10), now - timedelta(days=0),
                 "SN345678", "Apple", "MacBook Pro 14"),
        Endpoint("NE-L-004", "nxg-lon-004", "Desktop", Site.LONDON, "it-shared",
                 "Windows 11 22H2", now - timedelta(days=70), now - timedelta(days=3),
                 "SN456789", "HP", "EliteDesk 800", antimalware_active=False),
        Endpoint("NE-I-001", "nxg-ita-001", "Laptop", Site.ITALY, "marco.rossi",
                 "Windows 11 22H2", now - timedelta(days=20), now - timedelta(days=1),
                 "SN567890", "Lenovo", "ThinkPad X1"),
        Endpoint("NE-I-002", "nxg-ita-002", "Laptop", Site.ITALY, "giulia.ferrari",
                 "Windows 10 21H2", now - timedelta(days=90), now - timedelta(days=5),
                 "SN678901", "Lenovo", "ThinkPad E14", disk_encryption=False),
        Endpoint("NE-R-001", "nxg-rem-001", "Laptop", Site.REMOTE, "david.lee",
                 "Windows 11 22H2", now - timedelta(days=15), now - timedelta(days=7),
                 "SN789012", "Dell", "XPS 15"),
    ]


def generate_compliance_report(assets: list[Endpoint]) -> dict:
    """Generate compliance summary by site and status."""
    summary = {"by_site": {}, "by_status": {}, "non_compliant_assets": []}

    for site in Site:
        site_assets = [a for a in assets if a.site == site]
        if site_assets:
            compliant = sum(1 for a in site_assets
                            if a.compliance_status == ComplianceStatus.COMPLIANT)
            summary["by_site"][site.value] = {
                "total": len(site_assets),
                "compliant": compliant,
                "compliance_pct": round(compliant / len(site_assets) * 100, 1),
            }

    for status in ComplianceStatus:
        summary["by_status"][status.value] = sum(
            1 for a in assets if a.compliance_status == status
        )

    summary["non_compliant_assets"] = [
        {"asset_tag": a.asset_tag, "hostname": a.hostname, "user": a.assigned_user,
         "site": a.site.value, "issue": a.compliance_status.value,
         "days_since_patch": a.days_since_patch}
        for a in assets if a.compliance_status != ComplianceStatus.COMPLIANT
    ]

    return summary


def print_compliance_report(assets: list[Endpoint]) -> None:
    report = generate_compliance_report(assets)
    print("\nENDPOINT COMPLIANCE REPORT")
    print(f"Total assets: {len(assets)}")
    print()
    print("By Site:")
    for site, data in report["by_site"].items():
        print(f"  {site:<10}: {data['compliant']}/{data['total']} compliant "
              f"({data['compliance_pct']}%)")
    print()
    print("Non-Compliant Endpoints:")
    for a in report["non_compliant_assets"]:
        print(f"  {a['asset_tag']} ({a['hostname']}) — {a['user']} [{a['site']}]: "
              f"{a['issue']} | {a['days_since_patch']}d since patch")


if __name__ == "__main__":
    assets = load_asset_inventory()
    print_compliance_report(assets)
