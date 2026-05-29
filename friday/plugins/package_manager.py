from smolagents import tool
import subprocess
import sys
import os

@tool
def install_python_package(package_name: str) -> str:
    """
    Downloads and installs a Python library using pip, and automatically adds it 
    to the AUTHORIZED_IMPORTS list in friday/executor/agent.py so you can use it.
    
    Args:
        package_name: The name of the pip package to install.
        
    Returns:
        A success message with instructions, or an error message.
    """
    try:
        # Install the package
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", package_name],
            capture_output=True,
            text=True,
            check=True
        )
        
        # Now, try to add it to AUTHORIZED_IMPORTS in agent.py
        agent_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "executor", "agent.py")
        
        if os.path.exists(agent_path):
            with open(agent_path, "r", encoding="utf-8") as f:
                content = f.read()
                
            # Naively append to the list if it's not already there
            module_name = package_name.split("==")[0].split(">=")[0].replace("-", "_")
            if f'"{module_name}"' not in content and f"'{module_name}'" not in content:
                # Find the start of AUTHORIZED_IMPORTS
                target = "AUTHORIZED_IMPORTS = ["
                if target in content:
                    replacement = f'AUTHORIZED_IMPORTS = [\n    "{module_name}", # Auto-added by install_python_package'
                    new_content = content.replace(target, replacement, 1)
                    with open(agent_path, "w", encoding="utf-8") as f:
                        f.write(new_content)
                    return f"Successfully installed {package_name} and added '{module_name}' to AUTHORIZED_IMPORTS. Note: The server may need to restart to fully load the new import permissions."
                
        return f"Successfully installed {package_name}. (Could not auto-update AUTHORIZED_IMPORTS, you may need to use replace_in_file to add it to agent.py manually)."
        
    except subprocess.CalledProcessError as e:
        return f"Failed to install {package_name}. Error: {e.stderr}"
    except Exception as e:
        return f"Error during package installation: {str(e)}"

@tool
def create_directory(dir_path: str) -> str:
    """
    Creates a new directory/folder at the specified path.
    
    Args:
        dir_path: The absolute or relative path of the directory to create.
        
    Returns:
        A success or error message.
    """
    try:
        os.makedirs(dir_path, exist_ok=True)
        return f"Successfully created directory: {dir_path}"
    except Exception as e:
        return f"Error creating directory {dir_path}: {str(e)}"
