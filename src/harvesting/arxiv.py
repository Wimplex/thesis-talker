import re
import math
import time
import datetime as dt
from typing import Dict, Iterator, Any, List

import requests
from xml.etree import ElementTree as ET

from src.utils import get_logger


_ARXIV_API_URL = "http://export.arxiv.org/api/query"
_ARXIV_ABS_URL = "https://arxiv.org/abs/{arxiv_id}"
_ARXIV_HTML_URL = "https://arxiv.org/html/{arxiv_id}"

_XML_NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "opensearch": "http://a9.com/-/spec/opensearch/1.1/",
    "arxiv": "http://arxiv.org/schemas/atom",
}


def _yyyymmdd_hhmm(d: dt.datetime) -> str:
    return d.strftime("%Y%m%d%H%M")


def _safe_strip(s: str | None) -> str:
    return (s or "").strip()


def _parse_tag(entry: ET.Element, tag: str) -> str:
    return _safe_strip(entry.findtext(tag, namespaces=_XML_NAMESPACES))


def _parse_arxiv_id(id_url: str) -> str:
    if "/abs/" in id_url:
        arxiv_id = id_url.split("/abs/")[-1]
    arxiv_id_nover = arxiv_id.split("v")[0] if re.match(r".+v\d+$", arxiv_id) else arxiv_id

    return arxiv_id_nover


def _parse_atom_xml(atom_xml: str) -> List[Dict[str, Any]]:

    # Parse XML data and extract all entries
    root = ET.fromstring(atom_xml)
    entries = root.findall("atom:entry", _XML_NAMESPACES)

    # Iterate through entries and parse metadata
    metadata = []
    for entry in entries:
        metadata.append({
            "source": "arXiv",
            "title": _parse_tag(entry, "atom:title"),
            "url": _parse_tag(entry, "atom:id"),
            "summary": _parse_tag(entry, "atom:summary"),
            "arxiv_id": _parse_arxiv_id(_parse_tag(entry, "atom:id")),
            "published": _parse_tag(entry, "atom:published"),
            "DOI": _parse_tag(entry, "atom:doi")
        })

    return metadata


class ArxivAPIClient:
    def __init__(
        self,
        max_retries: int = 5,
        timeout: int = 60,
        polite_sleep_interval: float = 0.25
    ):
        self._max_retries = max_retries
        self._timeout = timeout
        self._polite_sleep_interval = polite_sleep_interval

        self._sess = requests.Session()
        self._logger = get_logger("arxiv-harverster", "./logs/arxiv-harvester.log")

    def _request(self, params: Dict[str, str]) -> str | None:
        for attempt in range(self._max_retries):
            try:
                response = self._sess.get(_ARXIV_API_URL, params=params, timeout=self._timeout)

                # Retrying with increasing backoff if got "Too many requests" status
                if response.status_code == 429:
                    backoff = (2 ** (attempt - 1)) + 0.5
                    time.sleep(backoff)
                    continue

                response.raise_for_status()
                time.sleep(self._polite_sleep_interval)

                return response.text

            except:
                if attempt == self._max_retries - 1:
                    raise RuntimeError("Max retries exceeded for ArXiv API")
                
                self._logger.warning(f"Retrying request with parameters: '{params}'.")
                backoff = (2 ** (attempt - 1)) + (0.1 * attempt)
                time.sleep(backoff)

            raise RuntimeError("Max retries exceeded for ArXiv API")

    def _build_search_query(
        self,
        category: str, 
        submission_date_start: dt.datetime, 
        submission_date_end: dt.datetime
    ) -> str:
        start = _yyyymmdd_hhmm(submission_date_start)
        end = _yyyymmdd_hhmm(submission_date_end)

        return f"cat:{category} AND submittedDate:[{start} TO {end}]"

    def iter_entries(
        self,
        category: str,
        submission_date_start: dt.datetime,
        submission_date_end: dt.datetime,
        page_size: int = 200,
        max_entries_cap: int = 20000,
        sort_by: str = "submittedDate",
        sort_order: str = "ascending",
    ) -> Iterator[Dict[str, Any]]:
        
        """
        Implements arXiv query pagination with category and submission date constraints.
        """

        query = self._build_search_query(category, submission_date_start, submission_date_end)

        num_pages = math.ceil(max_entries_cap / page_size)
        for page_idx in range(num_pages):
            params = {
                "search_query": query,
                "start": page_idx * page_size,
                "max_results": page_size,
                "sortBy": sort_by,
                "sortOrder": sort_order,
            }

            atom_xml_data = self._request(params)
            entries = _parse_atom_xml(atom_xml_data)
            for entry in entries:
                yield entry