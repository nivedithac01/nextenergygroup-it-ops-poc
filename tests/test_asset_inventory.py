"""Tests for endpoint asset inventory and compliance reporting."""

import pytest
from datetime import datetime, timedelta
from network.asset_inventory import (
    Endpoint, Site, ComplianceStatus,
    load_asset_inventory, generate_compliance_report
)


def make_endpoint(days_since_patch=10, antimalware=True, encryption=True,
                  site=Site.LONDON, asset_tag="NE-T-001"):
    last_patch = datetime.now() - timedelta(days=days_since_patch)
    return Endpoint(
        asset_tag=asset_tag,
        hostname=f"test-host-{asset_tag}",
        device_type="Laptop",
        site=site,
        assigned_user="test.user",
        os_version="Windows 11 22H2",
        last_patch_date=last_patch,
        last_seen=datetime.now(),
        antimalware_active=antimalware,
        disk_encryption=encryption,
    )


class TestEndpointCompliance:
    def test_compliant_when_recently_patched(self):
        ep = make_endpoint(days_since_patch=5)
        assert ep.compliance_status == ComplianceStatus.COMPLIANT

    def test_pending_patch_when_over_30_days(self):
        ep = make_endpoint(days_since_patch=35)
        assert ep.compliance_status == ComplianceStatus.PENDING_PATCH

    def test_non_compliant_when_over_60_days(self):
        ep = make_endpoint(days_since_patch=65)
        assert ep.compliance_status == ComplianceStatus.NON_COMPLIANT

    def test_non_compliant_when_antimalware_inactive(self):
        ep = make_endpoint(days_since_patch=5, antimalware=False)
        assert ep.compliance_status == ComplianceStatus.NON_COMPLIANT

    def test_non_compliant_when_no_disk_encryption(self):
        ep = make_endpoint(days_since_patch=5, encryption=False)
        assert ep.compliance_status == ComplianceStatus.NON_COMPLIANT

    def test_days_since_patch_calculation(self):
        ep = make_endpoint(days_since_patch=20)
        assert 19 <= ep.days_since_patch <= 21

    def test_days_since_seen_calculation(self):
        ep = make_endpoint()
        assert ep.days_since_seen == 0  # last_seen is now


class TestGenerateComplianceReport:
    def test_report_includes_all_sites(self):
        assets = [
            make_endpoint(site=Site.LONDON, asset_tag="NE-L-001"),
            make_endpoint(site=Site.ITALY, asset_tag="NE-I-001"),
        ]
        report = generate_compliance_report(assets)
        assert "London" in report["by_site"]
        assert "Italy" in report["by_site"]

    def test_non_compliant_assets_listed(self):
        assets = [
            make_endpoint(days_since_patch=65, asset_tag="NE-BAD-001"),
            make_endpoint(days_since_patch=5, asset_tag="NE-OK-001"),
        ]
        report = generate_compliance_report(assets)
        non_compliant_tags = [a["asset_tag"] for a in report["non_compliant_assets"]]
        assert "NE-BAD-001" in non_compliant_tags
        assert "NE-OK-001" not in non_compliant_tags

    def test_compliance_pct_100_all_good(self):
        assets = [make_endpoint(days_since_patch=5, asset_tag=f"NE-T-{i:03d}") for i in range(5)]
        report = generate_compliance_report(assets)
        assert report["by_site"]["London"]["compliance_pct"] == 100.0

    def test_load_asset_inventory_returns_data(self):
        assets = load_asset_inventory()
        assert len(assets) >= 5

    def test_inventory_has_both_sites(self):
        assets = load_asset_inventory()
        sites = {a.site for a in assets}
        assert Site.LONDON in sites
        assert Site.ITALY in sites
