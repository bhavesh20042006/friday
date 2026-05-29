from smolagents import tool
import subprocess
import platform

@tool
def audit_network_ports(ip_address: str) -> str:
    """
    Defensively scans a local IP address to discover open ports and the services running on them.
    This is used for network auditing to ensure no unexpected or vulnerable services are exposed.
    
    Args:
        ip_address: The local IP address or hostname to audit (e.g., '192.168.1.1' or 'localhost').
        
    Returns:
        A string containing the scan results or an error message if nmap is not installed.
    """
    try:
        # Run nmap with service version detection (-sV)
        # Using a safer, more standard subprocess call
        result = subprocess.run(
            ['nmap', '-sV', ip_address],
            capture_output=True,
            text=True,
            check=True
        )
        return f"Network Audit Results for {ip_address}:\n{result.stdout}"
        
    except FileNotFoundError:
        return "Error: 'nmap' is not installed or not in the system PATH. Please install Nmap to use the network auditing tool."
    except subprocess.CalledProcessError as e:
        return f"Audit failed. Ensure you have the correct permissions. Error output:\n{e.stderr}"
    except Exception as e:
        return f"An unexpected error occurred during the audit: {str(e)}"
