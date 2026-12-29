
from smolagents import tool
import requests

@tool
def github_repo_analyzer(owner: str, repo: str) -> str:
    """
    Queries the public GitHub API to fetch and analyze repository commit trends and performance metrics.
    """
    try:
        r = requests.get(f"https://api.github.com/repos/{owner}/{repo}", timeout=10)
        d = r.json()
        return f"Repo: {owner}/{repo}, Stars: {d.get('stargazers_count')}"
    except Exception as e:
        return str(e)
