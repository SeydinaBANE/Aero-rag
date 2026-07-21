from __future__ import annotations

from app.domain.models import SourceUrl

FAA_SOURCES: list[SourceUrl] = [
    SourceUrl(
        name="FAA AC 43.13-1B",
        url="https://rgl.faa.gov/Regulatory_and_Guidance_Library/rgAdvisoryCircular.nsf/0/74d293c0e1c9a15e86257f7b005210c5/$FILE/AC43.13-1B.pdf",
    ),
    SourceUrl(
        name="FAA AC 120-92B SMS",
        url="https://rgl.faa.gov/Regulatory_and_Guidance_Library/rgAdvisoryCircular.nsf/0/AB80B18D1E52A65586257D03007A3A68/$FILE/AC120-92B.pdf",
    ),
]
