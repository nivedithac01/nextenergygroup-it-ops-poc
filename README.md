# NextEnergy IT Ops Monitor

A Python-based IT operations toolkit demonstrating first/second-line support automation capabilities aligned with NextEnergy Group's tech stack: Freshdesk ITSM, Azure AD, M365, and multi-site infrastructure monitoring.

## Overview

This toolkit automates key IT support workflows at a solar energy asset management company:
- **Freshdesk ticket intelligence** — auto-triage, SLA monitoring, and escalation detection
- **Azure AD identity management** — user lifecycle automation (onboard/offboard), license reporting
- **M365 health monitoring** — service health checks and alert aggregation
- **Network asset inventory** — endpoint compliance and patch status dashboard
- **Power BI SLA reporting** — CSV export for management reporting

## Architecture

```
nextenergygroup-it-ops-poc/
├── freshdesk/
│   ├── ticket_monitor.py       # Freshdesk API ticket triage & SLA alerts
│   └── sla_reporter.py         # SLA breach detection and CSV export
├── azure_ad/
│   ├── user_lifecycle.py       # Onboard/offboard automation via Graph API
│   └── license_auditor.py      # M365 license usage reporting
├── network/
│   ├── asset_inventory.py      # Endpoint asset tracking (WAN/LAN/Wi-Fi)
│   └── patch_status.py         # Patch compliance monitoring
├── reporting/
│   └── dashboard_export.py     # Power BI-ready CSV generation
├── tests/
│   ├── test_ticket_monitor.py
│   ├── test_user_lifecycle.py
│   ├── test_asset_inventory.py
│   └── test_sla_reporter.py
├── .env.example
├── requirements.txt
└── README.md
```

## Key Features

- **Freshdesk API integration**: poll open tickets, detect SLA breaches, auto-assign by priority
- **Azure AD Graph API**: automate user creation/deletion with M365 license assignment
- **Multi-site support**: asset inventory across London HQ and Italy office endpoints
- **ITIL-aligned workflows**: incident management, change request tracking, knowledge base updates
- **Sustainability reporting**: track IT asset lifecycle to support ESG reporting goals

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Fill in FRESHDESK_API_KEY, AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET
python freshdesk/ticket_monitor.py
```

## Running Tests

```bash
pytest tests/ -v
```

## Tech Stack

- Python 3.11 · Freshdesk REST API · Microsoft Graph API (Azure AD + M365)
- pandas · requests · pytest · python-dotenv · tabulate

## Skills Demonstrated

| NextEnergy JD Requirement | Implementation |
|---|---|
| ITSM (Freshdesk) | `freshdesk/ticket_monitor.py` — API polling, SLA alerts |
| Azure AD / Active Directory | `azure_ad/user_lifecycle.py` — Graph API onboard/offboard |
| M365 administration | `azure_ad/license_auditor.py` — license usage reporting |
| Asset management | `network/asset_inventory.py` — endpoint tracking |
| Patch management | `network/patch_status.py` — compliance monitoring |
| Multi-site support | Config supports London + Italy office endpoints |
| SLA monitoring | `freshdesk/sla_reporter.py` + Power BI CSV export |
| ITIL practices | Incident, change, and problem management workflows |
