
from smolagents import tool
import requests
import xml.etree

@tool
def fetch_arxiv_papers(category: str = "cs.AI", max_results: int = 5) -> list:
    """
    Fetches the latest research papers from arXiv for a given category.
    
    Args:
        category: The arXiv category to search in (e.g., 'cs.AI' for Artificial Intelligence, 'cs.LG' for Machine Learning).
        max_results: The maximum number of papers to return (default is 5).
    
    Returns:
        A list of dictionaries, each containing 'title', 'authors', 'summary', 'published', and 'link'.
    """
    base_url = "http://export.arxiv.org/api/query?"
    query = f"search_query=cat:{category}&sortBy=submittedDate&sortOrder=descending&max_results={max_results}"
    
    try:
        response = requests.get(base_url + query)
        response.raise_for_status()
        
        root = xml.etree.ElementTree.fromstring(response.content)
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        
        papers = []
        for entry in root.findall('atom:entry', ns):
            title = entry.find('atom:title', ns).text.strip().replace('\n', ' ')
            summary = entry.find('atom:summary', ns).text.strip().replace('\n', ' ')
            published = entry.find('atom:published', ns).text
            link = entry.find('atom:id', ns).text
            
            authors = [author.find('atom:name', ns).text for author in entry.findall('atom:author', ns)]
            
            papers.append({
                'title': title,
                'authors': authors,
                'summary': summary,
                'published': published,
                'link': link
            })
        return papers
    except Exception as e:
        return [f"Error fetching papers: {str(e)}"]
