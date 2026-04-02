"""
Dashboard Export — NextEnergy IT Ops POC
Aggregates data from all modules and exports Power BI-ready CSV files
for IT operations management reporting.
"""

import csv
import io
import os
from datetime import datetime

from freshdesk.ticket_monitor import fetch_open_tickets, triage_tickets
from freshdesk.sla_reporter import compute_sla_compliance, export_sla_csv
from azure_ad.license_auditor import get_license_report
from network.asset_inventory import load_asset_inventory, generate_compliance_report
from network.patch_status import generate_patch_report


def export_all_reports(output_dir: str = "reports") -> dict:
    """
    Generate all IT ops reports and export as CSV files.
    Returns a summary of exported files and key metrics.
    """
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    exported = {}

    # 1. Freshdesk ticket SLA report
    tickets = fetch_open_tickets()
    sla_csv = export_sla_csv(tickets, os.path.join(output_dir, f"sla_report_{timestamp}.csv"))
    sla_metrics = compute_sla_compliance(tickets)
    exported["sla_report"] = {
        "file": f"sla_report_{timestamp}.csv",
        "total_tickets": len(tickets),
        "sla_breached": sum(m["breached"] for m in sla_metrics.values()),
    }

    # 2. Asset compliance report
    assets = load_asset_inventory()
    compliance = generate_compliance_report(assets)
    asset_file = os.path.join(output_dir, f"asset_compliance_{timestamp}.csv")
    _write_asset_csv(assets, asset_file)
    exported["asset_compliance"] = {
        "file": f"asset_compliance_{timestamp}.csv",
        "total_assets": len(assets),
        "non_compliant": len(compliance["non_compliant_assets"]),
    }

    # 3. Patch remediation report
    patch_report = generate_patch_report(assets)
    patch_file = os.path.join(output_dir, f"patch_remediation_{timestamp}.csv")
    _write_patch_csv(patch_report, patch_file)
    exported["patch_remediation"] = {
        "file": f"patch_remediation_{timestamp}.csv",
        "overdue_patches": len(patch_report),
    }

    # 4. M365 license usage
    license_reports = get_license_report()
    license_file = os.path.join(output_dir, f"license_usage_{timestamp}.csv")
    _write_license_csv(license_reports, license_file)
    exported["license_usage"] = {
        "file": f"license_usage_{timestamp}.csv",
        "skus_reported": len(license_reports),
    }

    return exported


def _write_asset_csv(assets, path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "asset_tag", "hostname", "device_type", "site", "assigned_user",
            "os_version", "days_since_patch", "compliance_status",
            "antimalware_active", "disk_encryption"
        ])
        writer.writeheader()
        for a in assets:
            writer.writerow({
                "asset_tag": a.asset_tag,
                "hostname": a.hostname,
                "device_type": a.device_type,
                "site": a.site.value,
                "assigned_user": a.assigned_user,
                "os_version": a.os_version,
                "days_since_patch": a.days_since_patch,
                "compliance_status": a.compliance_status.value,
                "antimalware_active": a.antimalware_active,
                "disk_encryption": a.disk_encryption,
            })


def _write_patch_csv(patch_report: list, path: str) -> None:
    if not patch_report:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(patch_report[0].keys()))
        writer.writeheader()
        writer.writerows(patch_report)


def _write_license_csv(reports, path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "sku_part_number", "total_purchased", "consumed",
            "available", "utilisation_pct", "is_over_allocated"
        ])
        writer.writeheader()
        for r in reports:
            writer.writerow({
                "sku_part_number": r.sku_part_number,
                "total_purchased": r.total_purchased,
                "consumed": r.consumed,
                "available": r.available,
                "utilisation_pct": r.utilisation_pct,
                "is_over_allocated": r.is_over_allocated,
            })


if __name__ == "__main__":
    print("Generating NextEnergy IT Ops reports...")
    summary = export_all_reports()
    for report_name, data in summary.items():
        print(f"  {report_name}: {data}")
    print("\nAll reports exported to ./reports/")
