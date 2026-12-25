"""Catálogo trimestral sem ano final fixo: a virada para 2027 (e 2028).

Congela o relógio do módulo ``catalog`` (a função não recebe a data) e prova que o
catálogo aritmético acompanha o último trimestre fechado quando o ano vira. A PGFN só
publica trimestre fechado, então em 01/01/2027 o T4 de 2026 passa a ser esperado e,
em 01/04/2027, entra o T1 de 2027. Sem rede.
"""

from __future__ import annotations

import datetime as dt
import types

import pytest

from pgfn_fetcher import catalog
from pgfn_fetcher.constants import PGFN_DATASETS, PGFN_START_YEAR

D = dt.date


def _congela(monkeypatch: pytest.MonkeyPatch, hoje: dt.date) -> None:
    class _Hoje(dt.date):
        @classmethod
        def today(cls) -> _Hoje:
            return cls(hoje.year, hoje.month, hoje.day)

    monkeypatch.setattr(catalog, "dt", types.SimpleNamespace(date=_Hoje))


def _trimestres(monkeypatch: pytest.MonkeyPatch, hoje: dt.date, ds: str):
    _congela(monkeypatch, hoje)
    entradas = catalog._build_quarterly_entries_for_dataset(ds, PGFN_DATASETS[ds])
    return [(e.year, e.quarter) for e in entradas]


@pytest.mark.parametrize("ds", sorted(PGFN_DATASETS))
@pytest.mark.parametrize(
    ("hoje", "ultimo"),
    [
        (D(2026, 12, 23), (2026, 3)),
        (D(2026, 12, 31), (2026, 3)),
        (D(2027, 1, 1), (2026, 4)),
        (D(2027, 1, 15), (2026, 4)),
        (D(2027, 3, 31), (2026, 4)),
        (D(2027, 4, 1), (2027, 1)),
        (D(2028, 1, 1), (2027, 4)),
        (D(2028, 2, 1), (2027, 4)),
    ],
)
def test_catalogo_vai_ate_o_ultimo_trimestre_fechado(
    monkeypatch: pytest.MonkeyPatch, ds: str, hoje: dt.date, ultimo: tuple[int, int]
) -> None:
    trimestres = _trimestres(monkeypatch, hoje, ds)
    assert trimestres[0] == (PGFN_START_YEAR, 1)
    assert trimestres[-1] == ultimo
    # sem buracos nem repetições: um por trimestre, em ordem
    esperado = [
        (a, q) for a in range(PGFN_START_YEAR, ultimo[0] + 1) for q in range(1, 5)
    ]
    assert trimestres == esperado[: esperado.index(ultimo) + 1]


def test_trimestre_novo_usa_o_padrao_de_url_e_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _congela(monkeypatch, D(2027, 1, 15))
    meta = PGFN_DATASETS["previdenciario"]
    novo = catalog._build_quarterly_entries_for_dataset("previdenciario", meta)[-1]
    assert novo.id == "previdenciario_2026-T4"
    assert novo.url.endswith("/2026_trimestre_04/Dados_abertos_Previdenciario.zip")
    assert novo.group == "previdenciario"


def test_catalogo_aritmetico_do_fallback_tambem_acompanha_a_virada(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Raiz da PGFN fora do ar: ``discover_entries`` cai no catálogo aritmético."""

    class _ClienteSemRaiz:
        def discover_trimesters(self) -> list[str]:
            raise OSError("raiz fora do ar")

    _congela(monkeypatch, D(2027, 1, 15))
    relatorio = catalog.discover_entries(_ClienteSemRaiz())  # type: ignore[arg-type]
    assert relatorio.root_failed
    for ds in PGFN_DATASETS:
        assert relatorio.entries[ds][-1].id == f"{ds}_2026-T4"
