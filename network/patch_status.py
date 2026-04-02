"""
Patch Status Monitor — NextEnergy IT Ops POC
Monitors patching compliance across endpoints.
Identifies overdue patches and generates remediation priority list.
"""

from datetime import datetime
from network.asset_inventory import load_asset_inventory, Endpoint, ComplianceStatus

PATCH_THRESHOLDS = {
    "critical": 14,   # days — patches older than this need urgent attention
    "high": 30,
    "medium": 60,
}


def get_patch_priority(endpoint: Endpoint) -> str:
    days = endpoint.days_since_patch
    if days > PATCH_THRESHOLDS["medium"]:
        return "CRITICAL"
    if days > PATCH_THRESHOLDS["high"]:
        return "HIGH"
    if days > PATCH_THRESHOLDS["critical"]:
        return "MEDIUM"
    return "OK"


def generate_patch_report(assets: list[Endpoint]) -> list[dict]:
    """Generate a prioritised patch remediation list."""
    report = []
    for asset in assets:
        priority = get_patch_priority(asset)
        if priority != "OK":
            report.append({
                "priority": priority,
                "asset_tag": asset.asset_tag,
                "hostname": asset.hostname,
                "site": asset.site.value,
                "user": asset.assigned_user,
                "os": asset.os_version,
                "days_overdue": asset.days_since_patch,
                "antimalware": "Active" if asset.antimalware_active else "INACTIVE",
                "encryption": "Enabled" if asset.disk_encryption else "DISABLED",
            })

    # Sort: CRITICAL first, then HIGH, then by days overdue desc
    priority_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}
    report.sort(key=lambda x: (priority_order[x["priority"]], -x["days_overdue"]))
    return report


def print_patch_report() -> None:
    assets = load_asset_inventory()
    report = generate_patch_report(assets)
    total = len(assets)
    overdue = len(report)

    print("\nPATCH STATUS REPORT")
    print(f"Checked: {total} endpoints | Overdue: {overdue} | "
          f"Compliant: {total - overdue}")
    print()
    print(f"{'Priority':<10} {'Asset':<10} {'Hostname':<15} {'Site':<8} "
          f"{'User':<20} {'Days':<6} {'AV':<8} {'Enc':<8}")
    print("-" * 90)
    for item in report:
        print(f"{item['priority']:<10} {item['asset_tag']:<10} {item['hostname']:<15} "
              f"{item['site']:<8} {item['user']:<20} {item['days_overdue']:<6} "
              f"{item['antimalware']:<8} {item['encryption']:<8}")


if __name__ == "__main__":
    print_patch_report()
