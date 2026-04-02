"""
Freshdesk Ticket Monitor — NextEnergy IT Ops POC
Polls Freshdesk API for open tickets, detects SLA breaches, and surfaces
high-priority incidents for first/second-line triage.
"""

import os
import requests
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

FRESHDESK_API_KEY = os.getenv("FRESHDESK_API_KEY", "demo_key")
FRESHDESK_DOMAIN = os.getenv("FRESHDESK_DOMAIN", "demo.freshdesk.com")
SLA_THRESHOLD_HOURS = int(os.getenv("SLA_BREACH_THRESHOLD_HOURS", "4"))

PRIORITY_MAP = {1: "Low", 2: "Medium", 3: "High", 4: "Urgent"}
STATUS_MAP = {2: "Open", 3: "Pending", 4: "Resolved", 5: "Closed"}


@dataclass
class Ticket:
    ticket_id: int
    subject: str
    priority: int
    status: int
    created_at: str
    requester_name: str
    group_name: Optional[str] = None
    tags: list = field(default_factory=list)

    @property
    def priority_label(self) -> str:
        return PRIORITY_MAP.get(self.priority, "Unknown")

    @property
    def status_label(self) -> str:
        return STATUS_MAP.get(self.status, "Unknown")

    @property
    def age_hours(self) -> float:
        created = datetime.fromisoformat(self.created_at.replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - created).total_seconds() / 3600

    @property
    def is_sla_breached(self) -> bool:
        if self.priority in (3, 4):  # High or Urgent
            return self.age_hours > SLA_THRESHOLD_HOURS
        return self.age_hours > SLA_THRESHOLD_HOURS * 2


def fetch_open_tickets(limit: int = 50) -> list[Ticket]:
    """Fetch open tickets from Freshdesk API."""
    url = f"https://{FRESHDESK_DOMAIN}/api/v2/tickets"
    params = {"status": 2, "per_page": limit, "include": "requester"}
    auth = (FRESHDESK_API_KEY, "X")

    try:
        resp = requests.get(url, params=params, auth=auth, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except requests.exceptions.RequestException:
        # Return mock data for demo/testing
        data = _mock_tickets()

    tickets = []
    for item in data:
        tickets.append(Ticket(
            ticket_id=item.get("id", 0),
            subject=item.get("subject", "No subject"),
            priority=item.get("priority", 1),
            status=item.get("status", 2),
            created_at=item.get("created_at", datetime.now(timezone.utc).isoformat()),
            requester_name=item.get("requester", {}).get("name", "Unknown"),
            group_name=item.get("group_id"),
            tags=item.get("tags", []),
        ))
    return tickets


def triage_tickets(tickets: list[Ticket]) -> dict:
    """
    Triage tickets by priority and SLA status.
    Returns a summary dict with categorised ticket lists.
    """
    urgent = [t for t in tickets if t.priority == 4]
    high = [t for t in tickets if t.priority == 3]
    sla_breached = [t for t in tickets if t.is_sla_breached]
    standard = [t for t in tickets if t.priority in (1, 2) and not t.is_sla_breached]

    return {
        "urgent": urgent,
        "high": high,
        "sla_breached": sla_breached,
        "standard": standard,
        "total": len(tickets),
    }


def print_triage_report(triage: dict) -> None:
    """Print a formatted triage report to stdout."""
    print("=" * 60)
    print("FRESHDESK TICKET TRIAGE REPORT")
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60)
    print(f"Total open tickets: {triage['total']}")
    print(f"  Urgent (P4):      {len(triage['urgent'])}")
    print(f"  High (P3):        {len(triage['high'])}")
    print(f"  SLA breached:     {len(triage['sla_breached'])}")
    print(f"  Standard:         {len(triage['standard'])}")
    print()

    if triage["urgent"]:
        print("--- URGENT TICKETS ---")
        for t in triage["urgent"]:
            breach = " [SLA BREACH]" if t.is_sla_breached else ""
            print(f"  #{t.ticket_id}: {t.subject[:50]} | {t.age_hours:.1f}h old{breach}")

    if triage["sla_breached"]:
        print("\n--- SLA BREACHED ---")
        for t in triage["sla_breached"]:
            print(f"  #{t.ticket_id} [{t.priority_label}]: {t.subject[:45]} | {t.age_hours:.1f}h")


def _mock_tickets() -> list[dict]:
    """Mock ticket data for local testing without API credentials."""
    now = datetime.now(timezone.utc)
    return [
        {"id": 1001, "subject": "Azure AD login failure - London HQ", "priority": 4, "status": 2,
         "created_at": (now - timedelta(hours=5)).isoformat(), "requester": {"name": "Alice Smith"}, "tags": ["azure-ad", "identity"]},
        {"id": 1002, "subject": "VPN disconnecting repeatedly - Italy office", "priority": 3, "status": 2,
         "created_at": (now - timedelta(hours=3)).isoformat(), "requester": {"name": "Marco Rossi"}, "tags": ["vpn", "network"]},
        {"id": 1003, "subject": "New employee onboarding - M365 setup", "priority": 2, "status": 2,
         "created_at": (now - timedelta(hours=1)).isoformat(), "requester": {"name": "HR Team"}, "tags": ["onboarding", "m365"]},
        {"id": 1004, "subject": "Laptop screen flickering - meeting room AV", "priority": 2, "status": 2,
         "created_at": (now - timedelta(hours=10)).isoformat(), "requester": {"name": "Bob Jones"}, "tags": ["hardware", "av"]},
        {"id": 1005, "subject": "Snowflake access request - Data team", "priority": 1, "status": 2,
         "created_at": (now - timedelta(minutes=30)).isoformat(), "requester": {"name": "Data Analyst"}, "tags": ["access", "snowflake"]},
    ]


if __name__ == "__main__":
    tickets = fetch_open_tickets()
    triage = triage_tickets(tickets)
    print_triage_report(triage)
