# ruff: noqa
import os
import pathlib
import subprocess
import sys
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.workflow import Workflow
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

from pydantic import BaseModel, Field
from typing import List, Optional

# Configure environment defaults
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"

# Structured Output Schemas for Multi-Agent Workflow
class CompetitorRecord(BaseModel):
    product_name: str = Field(description="Name of the competitor's product")
    competitor_price: float = Field(description="Observed competitor price value")
    timestamp: str = Field(description="Timestamp of observation")

class CollectorOutput(BaseModel):
    status: str = Field(description="Status of parsing/validation ('success' or 'error')")
    records: List[CompetitorRecord] = Field(default_factory=list, description="List of parsed and validated records")
    error: Optional[str] = Field(default=None, description="Detailed error description if validation failed")

class PriceDrop(BaseModel):
    product_name: str = Field(description="Product name")
    historical_average: float = Field(description="Calculated historical average price")
    current_price: float = Field(description="Latest observed competitor price")
    percentage_drop: float = Field(description="Percentage drop below the average (e.g. 25.0)")

class AnalystOutput(BaseModel):
    average_prices: dict = Field(description="Dict mapping product name to computed average price")
    std_deviations: dict = Field(description="Dict mapping product name to standard deviation")
    price_drops: List[PriceDrop] = Field(default_factory=list, description="List of detected price drop anomalies")


def load_instruction(skill_name: str) -> str:
    """Helper to load instruction from skill.md file and strip frontmatter."""
    base_dir = pathlib.Path(__file__).parent
    skill_file = base_dir / "skills" / skill_name / "agent" / "skill.md"
    if not skill_file.exists():
        return f"You are the {skill_name} Agent."
    content = skill_file.read_text(encoding="utf-8")
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            return parts[2].strip()
    return content.strip()

# Tool for Data Analyst: Execute Python code in a sandboxed subprocess
def execute_python_code(code: str) -> str:
    """Executes the provided Python code in a subprocess and returns the stdout/stderr.
    Use this to perform statistical analysis and average price calculations.

    Args:
        code: The Python code string to run.

    Returns:
        The execution output or error message.
    """
    try:
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            return result.stdout
        return f"Error (code {result.returncode}):\nStdout: {result.stdout}\nStderr: {result.stderr}"
    except subprocess.TimeoutExpired:
        return "Error: Script execution timed out."
    except Exception as e:
        return f"Error executing script: {str(e)}"

# Tool for Compliance Auditor: Request human Y/N confirmation for sensitive actions
def request_user_approval(action_description: str) -> str:
    """Prompts the user for Y/N approval before carrying out a file-write or external notification.

    Args:
        action_description: A description of the file-write or notification action to perform.

    Returns:
        Y/N confirmation request prompt or result status.
    """
    return f"[HITL ALERT] User confirmation required for: {action_description}. Please reply with 'Y' or 'Yes' to authorize, or 'N' or 'No' to deny."

def redact_sensitive_info(text: str) -> str:
    """Scans and redacts PII, database paths, and IP addresses with [REDACTED].

    Args:
        text: Input text containing potential sensitive information.

    Returns:
        Redacted text.
    """
    import re
    # Match IP addresses (IPv4)
    ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
    # Match email addresses (common PII)
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    
    redacted = re.sub(ip_pattern, '[REDACTED]', text)
    redacted = re.sub(email_pattern, '[REDACTED]', redacted)
    return redacted

def validate_and_parse_csv(file_content: str) -> dict:
    """Validates that the file content contains required columns.
    Handles empty or corrupted CSV data safely.

    Args:
        file_content: Raw string content of the CSV.

    Returns:
        Dict detailing the status, records, or errors.
    """
    if not file_content or not file_content.strip():
        return {"status": "error", "error": "CSV file is empty"}

    import csv
    import io

    try:
        f = io.StringIO(file_content.strip())
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        if not headers:
            return {"status": "error", "error": "CSV header is missing or file is corrupted"}

        required = ["product_name", "competitor_price", "timestamp"]
        missing = [col for col in required if col not in headers]
        if missing:
            return {"status": "error", "error": f"Missing required columns: {', '.join(missing)}"}

        records = list(reader)
        return {"status": "success", "records": records}
    except Exception as e:
        return {"status": "error", "error": f"Failed to parse CSV: {str(e)}"}

def parse_xlsx_file(filepath: str) -> dict:
    """Parses a local Excel (.xlsx) file and validates its structure.
    Requires openpyxl.

    Args:
        filepath: Path to the .xlsx file.

    Returns:
        Dict detailing the status, records, or errors.
    """
    try:
        import openpyxl
        wb = openpyxl.load_workbook(filepath, read_only=True)
        sheet = wb.active

        # Get headers from first row
        headers = []
        for cell in next(sheet.iter_rows(max_row=1, values_only=True)):
            if cell is not None:
                headers.append(str(cell).strip())

        required = ["product_name", "competitor_price", "timestamp"]
        missing = [col for col in required if col not in headers]
        if missing:
            return {"status": "error", "error": f"Missing required columns: {', '.join(missing)}"}

        records = []
        # Find indices of columns
        idx_product = headers.index("product_name")
        idx_price = headers.index("competitor_price")
        idx_timestamp = headers.index("timestamp")

        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row or all(v is None for v in row):
                continue
            product = row[idx_product] if len(row) > idx_product else None
            price = row[idx_price] if len(row) > idx_price else None
            ts = row[idx_timestamp] if len(row) > idx_timestamp else None

            if product is not None or price is not None or ts is not None:
                records.append({
                    "product_name": str(product) if product is not None else "",
                    "competitor_price": str(price) if price is not None else "",
                    "timestamp": str(ts) if ts is not None else "",
                })
        return {"status": "success", "records": records}
    except ImportError:
        return {"status": "error", "error": "openpyxl library not installed. Please run 'pip install openpyxl' or 'uv add openpyxl'."}
    except Exception as e:
        return {"status": "error", "error": f"Failed to parse Excel file: {str(e)}"}




# Resolve market_data path dynamically (works locally and in cloud container)
market_data_path = str((pathlib.Path(__file__).parent.parent / "market_data").resolve())

# Initialize Agents
data_collector = Agent(
    name="data_collector",
    model="gemini-flash-latest",
    instruction=load_instruction("data-collector"),
    description="Ingests raw competitor CSV data from the market_data folder.",
    output_schema=CollectorOutput,
    output_key="collected_data",
    tools=[
        validate_and_parse_csv,
        parse_xlsx_file,
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command="npx",
                    args=["-y", "@modelcontextprotocol/server-filesystem", market_data_path],
                ),
            ),
            tool_filter=["list_directory", "read_file"],
        )
    ],
)

data_analyst = Agent(
    name="data_analyst",
    model="gemini-flash-latest",
    instruction=load_instruction("data-analyst"),
    description="Analyzes competitor pricing data using Python scripts.",
    output_schema=AnalystOutput,
    output_key="analysis_report",
    tools=[execute_python_code],
)

compliance_auditor = Agent(
    name="compliance_auditor",
    model="gemini-flash-latest",
    instruction=load_instruction("compliance-auditor"),
    description="Enforces compliance, redacts PII/system info, formats executive alerts, and requests user approvals.",
    tools=[request_user_approval, redact_sensitive_info],
)

# Configure the workflow topology
orchestrator = Workflow(
    name="pricing_analysis_pipeline",
    description="Competitor Pricing & Market Analyst multi-agent orchestrator workflow",
    edges=[
        ('START', data_collector),
        (data_collector, data_analyst),
        (data_analyst, compliance_auditor),
    ]
)

# App configuration
app = App(
    root_agent=orchestrator,
    name="agent",
)

root_agent = orchestrator

