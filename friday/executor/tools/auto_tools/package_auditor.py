import importlib.metadata
import datetime
from smolagents import tool

@tool
def audit_package_versions() -> str:
    """Audits installed Python packages in the current environment and compiles a version report.

    Returns:
        str: A formatted report string containing package names and their installed versions.
    """
    installed_packages = sorted([(d.metadata['Name'], d.version) for d in importlib.metadata.distributions()])
    timestamp = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    report_lines = [f"--- Python Package Audit Report [{timestamp}] ---"]
    for name, version in installed_packages:
        report_lines.append(f"{name}: {version}")
    
    return "\n".join(report_lines)
