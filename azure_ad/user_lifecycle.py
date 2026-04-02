"""
Azure AD User Lifecycle Manager — NextEnergy IT Ops POC
Automates employee onboarding and offboarding via Microsoft Graph API.
Covers: user creation, M365 license assignment, group membership, access revocation.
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
class NewEmployee:
    first_name: str
    last_name: str
    department: str
    job_title: str
    manager_upn: str
    site: str = "London"  # London or Italy
    m365_license_sku: str = "ENTERPRISEPACK"  # E3 by default


def get_access_token() -> Optional[str]:
    """Acquire OAuth2 token from Azure AD using client credentials flow."""
    url = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"
    data = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "scope": "https://graph.microsoft.com/.default",
    }
    try:
        resp = requests.post(url, data=data, timeout=10)
        resp.raise_for_status()
        return resp.json().get("access_token")
    except requests.exceptions.RequestException:
        return None  # Fall through to mock mode


def onboard_user(employee: NewEmployee, token: Optional[str] = None) -> dict:
    """
    Create a new Azure AD user and assign M365 license.
    Returns the created user object or a mock result if no token.
    """
    upn = f"{employee.first_name.lower()}.{employee.last_name.lower()}@nextenergygroup.com"

    user_payload = {
        "accountEnabled": True,
        "displayName": f"{employee.first_name} {employee.last_name}",
        "mailNickname": f"{employee.first_name.lower()}{employee.last_name.lower()}",
        "userPrincipalName": upn,
        "jobTitle": employee.job_title,
        "department": employee.department,
        "usageLocation": "GB" if employee.site == "London" else "IT",
        "passwordProfile": {
            "forceChangePasswordNextSignIn": True,
            "password": _generate_temp_password(),
        },
    }

    if not token:
        return {"status": "mock", "upn": upn, "display_name": user_payload["displayName"],
                "message": "Mock onboard — no Graph API credentials configured"}

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    resp = requests.post(f"{GRAPH_BASE}/users", json=user_payload, headers=headers, timeout=15)
    resp.raise_for_status()
    user = resp.json()

    # Assign M365 license
    _assign_license(user["id"], employee.m365_license_sku, token)

    return {"status": "created", "upn": upn, "user_id": user["id"]}


def offboard_user(upn: str, token: Optional[str] = None) -> dict:
    """
    Disable Azure AD account and revoke all sessions.
    Does NOT delete — per ITIL change management, deletion requires 30-day hold.
    """
    if not token:
        return {"status": "mock", "upn": upn,
                "message": "Mock offboard — account disabled, sessions revoked"}

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # Disable account
    resp = requests.patch(
        f"{GRAPH_BASE}/users/{upn}",
        json={"accountEnabled": False},
        headers=headers,
        timeout=10,
    )
    resp.raise_for_status()

    # Revoke sign-in sessions
    requests.post(f"{GRAPH_BASE}/users/{upn}/revokeSignInSessions",
                  headers=headers, timeout=10)

    return {"status": "disabled", "upn": upn,
            "message": "Account disabled and sessions revoked. Delete after 30-day hold."}


def _assign_license(user_id: str, sku_part_number: str, token: str) -> None:
    """Look up SKU ID by part number and assign to user."""
    headers = {"Authorization": f"Bearer {token}"}
    skus_resp = requests.get(f"{GRAPH_BASE}/subscribedSkus", headers=headers, timeout=10)
    skus = skus_resp.json().get("value", [])
    sku_id = next((s["skuId"] for s in skus if s["skuPartNumber"] == sku_part_number), None)
    if sku_id:
        requests.post(
            f"{GRAPH_BASE}/users/{user_id}/assignLicense",
            json={"addLicenses": [{"skuId": sku_id}], "removeLicenses": []},
            headers={**headers, "Content-Type": "application/json"},
            timeout=10,
        )


def _generate_temp_password() -> str:
    """Generate a compliant temporary password (demo only)."""
    import secrets, string
    chars = string.ascii_letters + string.digits + "!@#$"
    return "Temp" + "".join(secrets.choice(chars) for _ in range(8)) + "1!"


if __name__ == "__main__":
    token = get_access_token()
    employee = NewEmployee(
        first_name="Jane",
        last_name="Smith",
        department="Investment Management",
        job_title="Analyst",
        manager_upn="manager@nextenergygroup.com",
        site="London",
    )
    result = onboard_user(employee, token)
    print(f"Onboard result: {result}")

    result = offboard_user("jane.smith@nextenergygroup.com", token)
    print(f"Offboard result: {result}")
