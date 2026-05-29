"""
FRIDAY Knowledge Tools -- Advanced NLP and specialized domains.

Capabilities:
  - Search academic papers (ArXiv)
  - Read PDF documents
  - Natural Language Processing (sentiment, subjectivity, noun phrases)
"""

from __future__ import annotations

from smolagents import tool


@tool
def search_academic_papers(query: str, max_results: int = 5) -> str:
    """
    Search Cornell's ArXiv database for academic research papers.
    Use this to find scientific, technical, medical, or academic literature.

    Args:
        query: Search query (e.g., "quantum computing", "au:einstein").
        max_results: Number of papers to return (default 5).

    Returns:
        A list of matching research papers with their abstracts, authors, and PDF URLs.
    """
    try:
        import arxiv

        client = arxiv.Client()
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.Relevance
        )

        results = []
        for paper in client.results(search):
            authors = ", ".join([a.name for a in paper.authors])
            results.append(
                f"Title: {paper.title}\n"
                f"Authors: {authors}\n"
                f"Published: {paper.published.strftime('%Y-%m-%d')}\n"
                f"URL: {paper.pdf_url}\n"
                f"Abstract: {paper.summary.replace(chr(10), ' ')}"
            )

        if not results:
            return f"No academic papers found for query: '{query}'"

        return f"ArXiv Research Papers for '{query}' ({len(results)} results):\n\n" + "\n\n---\n\n".join(results)

    except ImportError:
        return "Error: arxiv package not installed. Run: pip install arxiv"
    except Exception as e:
        return f"ArXiv search error: {e}"


@tool
def read_pdf_document(file_path: str, max_pages: int = -1) -> str:
    """
    Extract and read text from a local PDF document.
    Useful for reading downloaded research papers, reports, or books.

    Args:
        file_path: Absolute path to the PDF file.
        max_pages: Maximum number of pages to read (default -1 means all pages).

    Returns:
        Extracted text from the PDF document.
    """
    try:
        from PyPDF2 import PdfReader

        reader = PdfReader(file_path)
        num_pages = len(reader.pages)
        
        pages_to_read = num_pages if max_pages == -1 else min(max_pages, num_pages)
        
        extracted_text = []
        for i in range(pages_to_read):
            page = reader.pages[i]
            extracted_text.append(f"--- PAGE {i+1} ---\n" + page.extract_text())

        content = "\n\n".join(extracted_text)
        
        if len(content) > 30000:
            content = content[:30000] + "\n\n... (truncated, total length: " + str(len(content)) + ")"

        return f"PDF Content from {file_path} ({pages_to_read}/{num_pages} pages):\n\n{content}"

    except ImportError:
        return "Error: PyPDF2 package not installed. Run: pip install PyPDF2"
    except Exception as e:
        return f"PDF reading error: {e}"


@tool
def analyze_text_nlp(text: str) -> str:
    """
    Perform advanced Natural Language Processing on a block of text.
    Returns sentiment (polarity and subjectivity) and extracts key noun phrases.

    Args:
        text: The text to analyze.

    Returns:
        JSON string containing polarity (-1.0 to 1.0), subjectivity (0.0 to 1.0), and noun phrases.
    """
    try:
        from textblob import TextBlob
        import json
        
        # Ensure NLTK corpora are downloaded (silent)
        import nltk
        try:
            nltk.data.find('corpora/brown')
        except LookupError:
            nltk.download('brown', quiet=True)
        try:
            nltk.data.find('tokenizers/punkt')
        except LookupError:
            nltk.download('punkt_tab', quiet=True)
            nltk.download('punkt', quiet=True)

        blob = TextBlob(text)
        
        analysis = {
            "sentiment": {
                "polarity": round(blob.sentiment.polarity, 3),  # -1 (negative) to 1 (positive)
                "subjectivity": round(blob.sentiment.subjectivity, 3) # 0 (objective) to 1 (subjective)
            },
            "noun_phrases": list(blob.noun_phrases)[:15] # Top 15 noun phrases
        }
        
        return json.dumps(analysis, indent=2)

    except ImportError:
        return "Error: textblob package not installed. Run: pip install textblob nltk"
    except Exception as e:
        return f"NLP analysis error: {e}"
