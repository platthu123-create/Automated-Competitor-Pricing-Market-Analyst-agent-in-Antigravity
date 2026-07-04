import pytest
from unittest.mock import MagicMock
from agent.agent import (
    redact_sensitive_info,
    validate_and_parse_csv,
    parse_xlsx_file,
    execute_python_code,
    request_user_approval,
)

# ==========================================
# 1. Compliance Auditor: Redaction Tests
# ==========================================

def test_redact_sensitive_info_ip_address():
    """Ensure compliance auditor helper redacts IPv4 addresses successfully."""
    input_text = "Analysis completed on server 192.168.1.100 and db host 10.0.0.1."
    expected = "Analysis completed on server [REDACTED] and db host [REDACTED]."
    assert redact_sensitive_info(input_text) == expected

def test_redact_sensitive_info_email():
    """Ensure compliance auditor helper redacts PII like emails successfully."""
    input_text = "Send warnings to admin@competitor.com or supervisor@firm.com."
    expected = "Send warnings to [REDACTED] or [REDACTED]."
    assert redact_sensitive_info(input_text) == expected

def test_redact_sensitive_info_no_sensitive_data():
    """Ensure compliance auditor helper leaves clean text unmodified."""
    input_text = "Calculated average price is $120.00 and standard deviation is 5.2."
    assert redact_sensitive_info(input_text) == input_text


# ==========================================
# 2. Data Collector: CSV Validation Tests
# ==========================================

def test_validate_and_parse_csv_empty_file():
    """Ensure data collector handles completely empty or missing CSV data gracefully."""
    empty_content = ""
    result = validate_and_parse_csv(empty_content)
    assert result["status"] == "error"
    assert "empty" in result["error"]

def test_validate_and_parse_csv_whitespace_only():
    """Ensure data collector handles whitespace-only CSV files gracefully."""
    whitespace_content = "   \n   \n"
    result = validate_and_parse_csv(whitespace_content)
    assert result["status"] == "error"
    assert "empty" in result["error"]

def test_validate_and_parse_csv_missing_columns():
    """Ensure data collector rejects CSV when mandatory columns are missing."""
    invalid_content = "product_name,competitor_price\nLaptop,1200\n"
    result = validate_and_parse_csv(invalid_content)
    assert result["status"] == "error"
    assert "Missing required columns" in result["error"]
    assert "timestamp" in result["error"]

def test_validate_and_parse_csv_valid():
    """Ensure data collector parses valid CSV successfully."""
    valid_content = "product_name,competitor_price,timestamp\nLaptop,1200,2026-07-04T12:00:00Z\n"
    result = validate_and_parse_csv(valid_content)
    assert result["status"] == "success"
    assert len(result["records"]) == 1
    assert result["records"][0]["product_name"] == "Laptop"
    assert result["records"][0]["competitor_price"] == "1200"


# ==========================================
# 3. Agent Tool Integration Tests
# ==========================================

def test_execute_python_code():
    """Ensure the Python script tool executes Python code successfully and captures output."""
    code = "print(10 + 20)"
    result = execute_python_code(code)
    assert result.strip() == "30"

def test_request_user_approval():
    """Ensure compliance auditor approval tool returns the correct HITL alert string."""
    description = "Write raw analysis to /reports/summary.md"
    result = request_user_approval(description)
    assert "[HITL ALERT]" in result
    assert description in result

def test_parse_xlsx_file_missing():
    """Ensure excel parser fails gracefully if file does not exist."""
    result = parse_xlsx_file("nonexistent.xlsx")
    assert result["status"] == "error"
    assert "Failed to parse Excel file" in result["error"] or "openpyxl" in result["error"]

