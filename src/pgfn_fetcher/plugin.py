"""Typer plugin for quantilica-cli integration."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any, cast

from quantilica.cli.discovery import DiscoveryFailure, DiscoverySpec
from quantilica.cli.sdk import FetcherApp, make_resolve_groups
from quantilica.core.lazy_convert import lazy_lake_convert
from quantilica.core.registry import FetcherInfo
from quantilica.core.sync import FreshnessPolicy

from .catalog import (
    GROUP_ALIASES,
    GROUPS,
    group_failures,
    list_datasets,
)
from .storage import DataRepository

resolve_groups = make_resolve_groups(
    GROUPS, {alias: [canon] for alias, canon in GROUP_ALIASES.items()}
)


def path_builder(
    output_dir: Path, entry: dict[str, Any], last_modified: dt.date | None
) -> Path:
    """Build local storage path for a dataset entry."""
    return DataRepository(output_dir).path_for_entry(entry, last_modified=last_modified)


fetcher = FetcherApp(
    name="pgfn",
    help="Coletor e conversor Lake Hive de dados abertos da dívida ativa da PGFN",
    info=FetcherInfo(
        id="pgfn",
        nome="PGFN - Dívida Ativa da União e FGTS",
        orgao="Procuradoria-Geral da Fazenda Nacional (PGFN)",
        licenca=(
            "Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) "
            "e Decreto 8.777/2016"
        ),
        homepage="https://dadosabertos.pgfn.gov.br",
        cadencia="quarterly",
        dominio="fiscal",
    ),
    groups_dict=GROUPS,
    # O host anota listas, mas resolve alias de texto (``GROUP_ALIASES``).
    aliases_dict=cast(Any, GROUP_ALIASES),
    list_datasets=list_datasets,
    path_builder=path_builder,
    default_output=Path("/data/pgfn"),
    freshness_policy=FreshnessPolicy.HEAD_FALLBACK_GET,
)


def _falhas_de_descoberta(grupo: str) -> list[DiscoveryFailure]:
    """Falhas da última listagem do dataset, no formato do gancho do host.

    Trimestre cujo ZIP do dataset não está mais na listagem (mudou de nome, por
    exemplo): sem o gancho ele saía do catálogo e o ``sync`` saía 0.
    """
    return [
        DiscoveryFailure(
            group=f.dataset,
            item=f.item,
            error=f.error,
            url=f.url,
            error_class=f.error_class,
        )
        for f in group_failures(grupo)
    ]


def _erro_do_sync(falha: DiscoveryFailure) -> tuple[str, str]:
    """Um erro ``descoberta:<dataset>:<trimestre>`` por falha."""
    return f"descoberta:{falha.group}:{falha.item}", falha.error


fetcher.discovery_report(
    DiscoverySpec(
        failures=_falhas_de_descoberta,
        groups=lambda grupo: [GROUP_ALIASES.get(grupo, grupo)],
        error_for=_erro_do_sync,
    )
)


convert = lazy_lake_convert(
    "pgfn_fetcher",
    install_name="pgfn",
    doc="Converte arquivos brutos de pgfn para o lake Hive (Parquet).",
)


fetcher.command_convert(convert)
fetcher.command_pipeline(convert)


app = fetcher.app
