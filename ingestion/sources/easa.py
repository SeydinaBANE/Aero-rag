from __future__ import annotations

from app.domain.models import SourceUrl

EASA_SOURCES: list[SourceUrl] = [
    SourceUrl(
        name="EASA Part-M",
        url="https://www.easa.europa.eu/sites/default/files/dfu/Part-M.pdf",
    ),
    SourceUrl(
        name="EASA Part-145",
        url="https://www.easa.europa.eu/sites/default/files/dfu/Part-145.pdf",
    ),
]
