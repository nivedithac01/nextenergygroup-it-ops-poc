"""Tests for Freshdesk ticket monitor and SLA logic."""

import pytest
from datetime import datetime, timedelta, timezone
from freshdesk.ticket_monitor import Ticket, triage_tickets, PRIORITY_MAP, STATUS_MAP


def make_ticket(ticket_id=1, priority=2, status=2, age_hours=1, subject="Test ticket"):
    """Helper: create a Ticket with configurable age."""
    created = (datetime.now(timezone.utc) - timedelta(hours=age_hours)).isoformat()
    return Ticket(
        ticket_id=ticket_id,
        subject=subject,
        priority=priority,
        status=status,
        created_at=created,
        requester_name="Test User",
    )


class TestTicketProperties:
    def test_priority_label_urgent(self):
        t = make_ticket(priority=4)
        assert t.priority_label == "Urgent"

    def test_priority_label_high(self):
        t = make_ticket(priority=3)
        assert t.priority_label == "High"

    def test_priority_label_medium(self):
        t = make_ticket(priority=2)
        assert t.priority_label == "Medium"

    def test_priority_label_low(self):
        t = make_ticket(priority=1)
        assert t.priority_label == "Low"

    def test_status_label_open(self):
        t = make_ticket(status=2)
        assert t.status_label == "Open"

    def test_age_hours_approximate(self):
        t = make_ticket(age_hours=5)
        assert 4.9 <= t.age_hours <= 5.1

    def test_sla_breached_urgent_over_threshold(self):
        """Urgent ticket older than 4 hours should be SLA breached."""
        t = make_ticket(priority=4, age_hours=5)
        assert t.is_sla_breached is True

    def test_sla_not_breached_urgent_within_threshold(self):
        """Urgent ticket under 4 hours should NOT be breached."""
        t = make_ticket(priority=4, age_hours=2)
        assert t.is_sla_breached is False

    def test_sla_breached_high_over_threshold(self):
        """High priority ticket older than 4 hours should be SLA breached."""
        t = make_ticket(priority=3, age_hours=5)
        assert t.is_sla_breached is True

    def test_sla_not_breached_medium_within_double_threshold(self):
        """Medium ticket under 8 hours should NOT be breached."""
        t = make_ticket(priority=2, age_hours=6)
        assert t.is_sla_breached is False

    def test_sla_breached_medium_over_double_threshold(self):
        """Medium ticket older than 8 hours should be breached."""
        t = make_ticket(priority=2, age_hours=9)
        assert t.is_sla_breached is True


class TestTriageTickets:
    def test_triage_categorises_urgent(self):
        tickets = [make_ticket(priority=4, age_hours=1)]
        result = triage_tickets(tickets)
        assert len(result["urgent"]) == 1

    def test_triage_categorises_high(self):
        tickets = [make_ticket(priority=3, age_hours=1)]
        result = triage_tickets(tickets)
        assert len(result["high"]) == 1

    def test_triage_sla_breached_included(self):
        tickets = [make_ticket(priority=4, age_hours=5)]  # Urgent, over threshold
        result = triage_tickets(tickets)
        assert len(result["sla_breached"]) == 1

    def test_triage_total_count(self):
        tickets = [make_ticket(i, priority=i % 4 + 1) for i in range(6)]
        result = triage_tickets(tickets)
        assert result["total"] == 6

    def test_triage_empty_list(self):
        result = triage_tickets([])
        assert result["total"] == 0
        assert result["urgent"] == []
        assert result["sla_breached"] == []

    def test_triage_standard_only_low_priority(self):
        tickets = [make_ticket(priority=1, age_hours=1)]
        result = triage_tickets(tickets)
        assert len(result["standard"]) == 1

    def test_multiple_breached_tickets(self):
        tickets = [
            make_ticket(1, priority=4, age_hours=6),
            make_ticket(2, priority=3, age_hours=5),
            make_ticket(3, priority=2, age_hours=1),
        ]
        result = triage_tickets(tickets)
        assert len(result["sla_breached"]) == 2
