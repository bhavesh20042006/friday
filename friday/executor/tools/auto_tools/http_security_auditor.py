
import json
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
import requests
from smolagents import tool

@dataclass
class HeaderMetadata:
    name: str
    value: str
    description: str

@dataclass
class AuditResult:
    url: str
    status: str
    status_code: Optional[int] = None
    headers: Dict[str, str] = field(default_factory=dict)
    security_headers_present: List[str] = field(default_factory=list)
    security_headers_missing: List[str] = field(default_factory=list)
    analyzed_metadata: List[HeaderMetadata] = field(default_factory=list)
    error_type: Optional[str] = None
    error_message: Optional[str] = None

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(asdict(self), indent=indent)

CRITICAL_SECURITY_HEADERS = {
    "strict-transport-security": "Enforces secure (HTTP over SSL/TLS) connections to the server.",
    "content-security-policy": "Mitigates cross-site scripting (XSS) and data injection attacks.",
    "x-frame-options": "Protects against clickjacking by controlling iframe embedding.",
    "x-content-type-options": "Prevents MIME-sniffing attacks by enforcing declared content-types.",
    "referrer-policy": "Controls how referrer information is included with requests.",
    "permissions-policy": "Restricts browser features and APIs available to the page."
}

@tool
def audit_http_security_headers_tool(target_url: str, verify_ssl: bool = False) -> str:
    """Performs an automated synchronous HTTP header security audit on a target website and returns a structured vulnerability assessment JSON string.

    Args:
        target_url: The full URL of the target website (e.g., https://example.com)
        verify_ssl: Boolean flag for SSL verification (default False for robust testing)
    """
    result = AuditResult(url=target_url, status="pending")
    session = requests.Session()
    session.headers.update({"User-Agent": "FRIDAY-Security-Auditor/2.0 (Stark-Limitless-Protocol)"})
    
    try:
        response = session.get(target_url, allow_redirects=True, verify=verify_ssl, timeout=10)
        result.status_code = response.status_code
        result.headers = dict(response.headers)
        result.status = "success"

        lower_headers = {k.lower(): v for k, v in response.headers.items()}
        
        for header_name, description in CRITICAL_SECURITY_HEADERS.items():
            if header_name in lower_headers:
                result.security_headers_present.append(header_name)
                result.analyzed_metadata.append(
                    HeaderMetadata(
                        name=header_name,
                        value=lower_headers[header_name],
                        description=description
                    )
                )
            else:
                result.security_headers_missing.append(header_name)

    except requests.exceptions.SSLError as ssl_err:
        result.status = "error"
        result.error_type = "SSLError"
        result.error_message = str(ssl_err)
    except requests.exceptions.Timeout as time_err:
        result.status = "error"
        result.error_type = "Timeout"
        result.error_message = str(time_err)
    except requests.exceptions.RequestException as req_err:
        result.status = "error"
        result.error_type = "RequestException"
        result.error_message = str(req_err)
    finally:
        session.close()

    return result.to_json(indent=2)
