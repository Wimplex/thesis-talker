import requests
from typing import Any, Dict, List

from src.harvesting.arxiv import _parse_atom_xml

_ARXIV_API_URL = "http://export.arxiv.org/api/query"


def search_arxiv(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """Search ArXiv by free-text keyword query, sorted by relevance."""
    params = {
        "search_query": f"all:{query}",
        "start": 0,
        "max_results": max_results,
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    response = requests.get(_ARXIV_API_URL, params=params, timeout=30)
    response.raise_for_status()
    return _parse_atom_xml(response.text)
