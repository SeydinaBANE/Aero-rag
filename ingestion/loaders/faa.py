from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path
from typing import Any

import httpx
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

FAA_SOURCES: list[dict[str, str]] = [
    {
        "name": "FAA AC 43.13-1B",
        "url": "https://rgl.faa.gov/Regulatory_and_Guidance_Library/rgAdvisoryCircular.nsf/0/74d293c0e1c9a15e86257f7b005210c5/$FILE/AC43.13-1B.pdf",
    },
    {
        "name": "FAA AC 120-92B SMS",
        "url": "https://rgl.faa.gov/Regulatory_and_Guidance_Library/rgAdvisoryCircular.nsf/0/AB80B18D1E52A65586257D03007A3A68/$FILE/AC120-92B.pdf",
    },
]


def load(source_override: list[dict[str, str]] | None = None) -> list[Any]:
    sources = source_override or FAA_SOURCES
    documents: list[Document] = []

    for source in sources:
        docs = _fetch_and_parse(source["url"], source["name"])
        documents.extend(docs)

    return documents


def _fetch_and_parse(url: str, name: str) -> list[Any]:
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp_path = Path(tmp.name)
        with httpx.Client(timeout=60, follow_redirects=True) as client:
            response = client.get(url)
            response.raise_for_status()
            tmp_path.write_bytes(response.content)

    loader = PyPDFLoader(str(tmp_path))
    pages = loader.load()
    tmp_path.unlink(missing_ok=True)

    for page in pages:
        page.metadata["source"] = name
        page.metadata["url"] = url
        page.metadata["content_hash"] = hashlib.sha256(page.page_content.encode()).hexdigest()

    return pages  # type: ignore[no-any-return]
