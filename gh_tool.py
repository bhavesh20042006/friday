from smolagents import tool

@tool
def gh_tool(query: str) -> str:
    """Performs a targeted query search on GitHub repositories or issues.
    
    Args:
        query: The search query string for GitHub.
    """
    return f"Executing GitHub query: {query}"
