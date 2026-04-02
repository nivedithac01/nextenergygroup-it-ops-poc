"""Tests for SLA reporter and compliance metrics."""

import pytest
from datetime import datetime, timedelta, timezone
from freshdesk.ticket_monitor import Ticket
from freshdesk.sla_reporter import compute_sla_compliance, export_sla_csv


def make_ticket(ticket_id=1, priority=2, age_hours=1):
    created = (datetime.now(timezone.utc) - timedelta(hours=age_hours)).isoformat()
    return Ticket(
        ticket_id=ticket_id,
        subject=f"Test ticket {ticket_id}",
        priority=priority,
        status=2,
        created_at=created,
        requester_name="Test User",
    )


class TestSLACompliance:
    def test_100_pct_compliance_all_within_sla(self):
        tickets = [make_ticket(i, priority=3, age_hours=1) for i in range(5)]
        metrics = compute_sla_compliance(tickets)
        assert metrics["High"]["compliance_pct"] == 100.0

    def test_0_pct_compliance_all_breached(self):
        tickets = [make_ticket(i, priority=4, age_hours=6) for i in range(3)]
        metrics = compute_sla_compliance(tickets)
        assert metrics["Urgent"]["compliance_pct"] == 0.0

    def test_50_pct_compliance_half_breached(self):
        tickets = [
            make_ticket(1, priority=3, age_hours=1),   # within SLA
            make_ticket(2, priority=3, age_hours=6),   # breached
        ]
        metrics = compute_sla_compliance(tickets)
        assert metrics["High"]["compliance_pct"] == 50.0

    def test_empty_priority_not_in_metrics(self):
        tickets = [make_ticket(1, priority=3, age_hours=1)]
        metrics = compute_sla_compliance(tickets)
        assert "Urgent" not in metrics  # No urgent tickets

    def test_metrics_include_total_and_breached(self):
        tickets = [make_ticket(i, priority=4, age_hours=6) for i in range(4)]
        metrics = compute_sla_compliance(tickets)
        assert metrics["Urgent"]["total"] == 4
        assert metrics["Urgent"]["breached"] == 4
        assert metrics["Urgent"]["compliant"] == 0

    def test_multiple_priorities_tracked(self):
        tickets = [
            make_ticket(1, priority=4, age_hours=1),
            make_ticket(2, priority=3, age_hours=1),
            make_ticket(3, priority=2, age_hours=1),
        ]
        metrics = compute_sla_compliance(tickets)
        assert "Urgent" in metrics
        assert "High" in metrics
        assert "Medium" in metrics


class TestExportSLACsv:
    def test_csv_has_header_row(self):
        tickets = [make_ticket(1)]
        csv_content = export_sla_csv(tickets)
        assert "ticket_id" in csv_content
        assert "sla_breached" in csv_content

    def test_csv_has_ticket_data(self):
        tickets = [make_ticket(42)]
        csv_content = export_sla_csv(tickets)
        assert "42" in csv_content

    def test_csv_empty_tickets_still_has_header(self):
        csv_content = export_sla_csv([])
        assert "ticket_id" in csv_content

    def test_csv_sla_breach_flag(self):
        breached = make_ticket(1, priority=4, age_hours=6)
        csv_content = export_sla_csv([breached])
        assert "True" in csv_content  # sla_breached column
