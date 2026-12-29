
from smolagents import tool
import requests

@tool
def github_repo_analyzer(owner: str, repo: str) -> str:
    """
    Queries the public GitHub API to fetch and analyze repository commit trends and performance metrics.
    
    Args:
        owner: The owner of the repository (e.g., 'psf').
        repo: The name of the repository (e.g., 'requests').
    """
    base_url = f"https://api.github.com/repos/{owner}/{repo}"
    headers = {"Accept": "application/vnd.github.v3+json"}
    
    try:
        # Get general info
        repo_resp = requests.get(base_url, headers=headers, timeout=10)
        if repo_resp.status_code != 200:
            return f"Error fetching repo info: {repo_resp.status_code} - {repo_resp.text}"
        
        repo_data = repo_resp.json()
        stars = repo_data.get("stargazers_count")
        forks = repo_data.get("forks_count")
        open_issues = repo_data.get("open_issues_count")
        description = repo_data.get("description")
        created_at = repo_data.get("created_at")
        
        # Get commit activity (last year)
        stats_url = f"{base_url}/stats/commit_activity"
        stats_resp = requests.get(stats_url, headers=headers, timeout=10)
        
        commit_summary = ""
        if stats_resp.status_code == 200:
            activity = stats_resp.json()
            if isinstance(activity, list) and len(activity) > 0:
                total_commits_year = sum(week['total'] for week in activity)
                recent_weeks = activity[-4:]
                recent_commits = sum(week['total'] for week in recent_weeks)
                commit_summary = f"Total commits (last year): {total_commits_year}. Recent 4 weeks: {recent_commits}."
            else:
                commit_summary = "No commit activity data found."
        elif stats_resp.status_code == 202:
            commit_summary = "Commit activity data is being compiled by GitHub. Please try again in a few moments."
        else:
            commit_summary = f"Commit activity data unavailable (Status: {stats_resp.status_code})."

        analysis = (
            f"Repository: {owner}/{repo}\n"
            f"Description: {description}\n"
            f"Created At: {created_at}\n"
            f"Metrics: {stars} stars, {forks} forks, {open_issues} open issues.\n"
            f"Trends: {commit_summary}"
        )
        return analysis
        
    except Exception as e:
        return f"An error occurred during analysis: {str(e)}"
