"""Tests for Azure AD user lifecycle management."""

import pytest
from azure_ad.user_lifecycle import NewEmployee, onboard_user, offboard_user, _generate_temp_password


class TestNewEmployee:
    def test_employee_defaults(self):
        emp = NewEmployee(
            first_name="Jane", last_name="Smith",
            department="Finance", job_title="Analyst",
            manager_upn="mgr@test.com"
        )
        assert emp.site == "London"
        assert emp.m365_license_sku == "ENTERPRISEPACK"

    def test_employee_italy_site(self):
        emp = NewEmployee(
            first_name="Marco", last_name="Rossi",
            department="Operations", job_title="Engineer",
            manager_upn="mgr@test.com", site="Italy"
        )
        assert emp.site == "Italy"


class TestOnboardUser:
    def test_onboard_returns_mock_without_token(self):
        emp = NewEmployee("Test", "User", "IT", "Analyst", "mgr@test.com")
        result = onboard_user(emp, token=None)
        assert result["status"] == "mock"
        assert "test.user@nextenergygroup.com" in result["upn"]

    def test_onboard_generates_correct_upn(self):
        emp = NewEmployee("Alice", "Smith", "Finance", "CFO", "ceo@test.com")
        result = onboard_user(emp, token=None)
        assert result["upn"] == "alice.smith@nextenergygroup.com"

    def test_onboard_upn_lowercase(self):
        emp = NewEmployee("JOHN", "DOE", "Sales", "Manager", "mgr@test.com")
        result = onboard_user(emp, token=None)
        assert result["upn"] == "john.doe@nextenergygroup.com"


class TestOffboardUser:
    def test_offboard_returns_mock_without_token(self):
        result = offboard_user("jane.smith@nextenergygroup.com", token=None)
        assert result["status"] == "mock"
        assert "jane.smith" in result["upn"]

    def test_offboard_message_mentions_disabled(self):
        result = offboard_user("test.user@nextenergygroup.com", token=None)
        assert "disabled" in result["message"].lower() or "offboard" in result["message"].lower()


class TestGenerateTempPassword:
    def test_password_length(self):
        pwd = _generate_temp_password()
        assert len(pwd) >= 12

    def test_password_starts_with_temp(self):
        pwd = _generate_temp_password()
        assert pwd.startswith("Temp")

    def test_password_contains_digit(self):
        pwd = _generate_temp_password()
        assert any(c.isdigit() for c in pwd)

    def test_passwords_are_unique(self):
        pwds = {_generate_temp_password() for _ in range(10)}
        assert len(pwds) > 1  # Should not all be the same
