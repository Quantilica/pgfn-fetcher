"""Shared types and helper constructors for pgfn-fetcher catalogs."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from quantilica.core import catalog
from quantilica.core.catalog import GroupInfo as GroupInfo


@dataclass(frozen=True)
class DatasetEntry(catalog.DatasetEntry):
    """Represents a single dataset entry to be downloaded."""

    source: str = "pgfn"


def quarterly_datasets(
    group: str,
    *,
    base_id: str,
    name_template: str,
    url_template: str,
    start_year: int,
    end_year: int | None = None,
    end_quarter: int | None = None,
    ext: str = "zip",
) -> list[DatasetEntry]:
    """Construct quarterly dataset entries.

    ``end_quarter`` limita os trimestres do ano final (útil para fontes que só
    publicam trimestre fechado, como a PGFN).
    """
    end = end_year or dt.date.today().year
    entries: list[DatasetEntry] = []
    for y in range(start_year, end + 1):
        max_q = 4
        if end_quarter is not None and y == end:
            max_q = end_quarter
        for q in range(1, max_q + 1):
            entries.append(
                DatasetEntry(
                    id=f"{base_id}_{y}-T{q}",
                    base_id=base_id,
                    name=name_template.format(year=y, quarter=q),
                    url=url_template.format(year=y, quarter=f"{q:02d}"),
                    ext=ext,
                    group=group,
                    year=y,
                    quarter=q,
                )
            )
    return entries
