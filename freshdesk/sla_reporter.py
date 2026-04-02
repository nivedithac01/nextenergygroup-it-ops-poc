"""
SLA Reporter — NextEnergy IT Ops POC
Generates SLA compliance reports from Freshdesk ticket data,
exporting CSV for Power BI dashboard ingestion.
"""

import csv
import io
from datetime import datetime, timezone
from typing import Optional

from freshdesk.ticket_monitor import Ticket, fetch_open_tickets, triage_tickets


def compute_sla_compliance(tickets: list[Ticket]) -> dict:
    """
    Compute SLA compliance metrics by priority.
    Returns compliance percentages and breach counts.
    """
    metrics = {}
    for priority_id, priority_label in [(3, "High"), (4, "Urgent"), (1, "Low"), (2, "Medium")]:
        group = [t for t in tickets if t.priority == priority_id]
        if not group:
            continue
        breached = [t for t in group if t.is_sla_breached]
        compliance_pct = round((1 - len(breached) / len(group)) * 100, 1)
        metrics[priority_label] = {
            "total": len(group),
            "breached": len(breached),
            "compliant": len(group) - len(breached),
            "compliance_pct": compliance_pct,
        }
    return metrics


def export_sla_csv(tickets: list[Ticket], output_path: Optional[str] = None) -> str:
    """
    Export ticket SLA data as CSV string (or write to file).
    Suitable for direct ingestion into Power BI.
    """
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=[
        "ticket_id", "subject", "priority", "status", "age_hours",
        "sla_breached", "requester", "created_at"
    ])
    writer.writeheader()

    for t in tickets:
        writer.writerow({
            "ticket_id": t.ticket_id,
            "subject": t.subject[:80],
            "priority": t.priority_label,
            "status": t.status_label,
            "age_hours": round(t.age_hours, 2),
            "sla_breached": t.is_sla_breached,
            "requester": t.requester_name,
            "created_at": t.created_at,
        })

    csv_content = buffer.getvalue()

    if output_path:
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            f.write(csv_content)
        print(f"SLA report exported to: {output_path}")

    return csv_content


def print_sla_summary(metrics: dict) -> None:
    """Print SLA compliance summary table."""
    print("\nSLA COMPLIANCE SUMMARY")
    print(f"{'Priority':<10} {'Total':>6} {'Breached':>9} {'Compliant':>10} {'SLA %':>7}")
    print("-" * 45)
    for priority, m in sorted(metrics.items(), key=lambda x: -x[1]["total"]):
        print(f"{priority:<10} {m['total']:>6} {m['breached']:>9} {m['compliant']:>10} {m['compliance_pct']:>6}%")


if __name__ == "__main__":
    tickets = fetch_open_tickets()
    metrics = compute_sla_compliance(tickets)
    print_sla_summary(metrics)
    export_sla_csv(tickets, output_path="sla_report.csv")
