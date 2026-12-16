"""Regra de renomeação do bruto da PGFN (token do trimestre sem zero à esquerda)."""

from __future__ import annotations

import os
import re
import tomllib
from pathlib import Path

import pytest

from pgfn_fetcher.renomeacoes import SIDECAR, renomear

#: pasta ``pgfn`` do bruto real; sem ela o teste dos nomes reais é pulado.
RAW = Path(os.environ.get("PGFN_RAW_DIR", "dados-reais-indisponiveis"))
DATASETS = ("sida", "previdenciario", "fgts")


@pytest.mark.parametrize("dataset", DATASETS)
@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_trimestres_t01_a_t04_perdem_o_zero(dataset: str, n: int) -> None:
    assert (
        renomear(f"pgfn/{dataset}/{dataset}_2024-T0{n}@20241010.zip")
        == f"pgfn/{dataset}/{dataset}_2024-T{n}@20241010.zip"
    )


def test_so_o_token_do_trimestre_muda() -> None:
    # o zero do dia ou do mês no carimbo e a hora ficam como estão
    assert (
        renomear("pgfn/sida/sida_2020-T01@20210610.zip")
        == "pgfn/sida/sida_2020-T1@20210610.zip"
    )
    assert (
        renomear("pgfn/fgts/fgts_2026-T03@20261101T101500.zip")
        == "pgfn/fgts/fgts_2026-T3@20261101T101500.zip"
    )


def test_sem_carimbo_continua_sem() -> None:
    novo = renomear("pgfn/previdenciario/previdenciario_2023-T02.zip")
    assert novo == "pgfn/previdenciario/previdenciario_2023-T2.zip"


def test_slug_depois_do_token_e_mantido() -> None:
    assert (
        renomear("pgfn/sida/sida_2024-T01_regiao-1@20241010.zip")
        == "pgfn/sida/sida_2024-T1_regiao-1@20241010.zip"
    )


def test_sidecar_segue_o_arquivo() -> None:
    assert (
        renomear("pgfn/sida/sida_2022-T04@20230110.zip" + SIDECAR)
        == "pgfn/sida/sida_2022-T4@20230110.zip" + SIDECAR
    )
    # o sidecar do que já está na convenção não muda
    assert renomear("pgfn/sida/sida_2022-T4@20230110.zip" + SIDECAR) is None


@pytest.mark.parametrize(
    "caminho",
    [
        # já na convenção (idempotente)
        "pgfn/sida/sida_2024-T1@20241010.zip",
        "pgfn/previdenciario/previdenciario_2026-T3@20261101.zip",
        "pgfn/fgts/fgts_2024-T2_custom@20240331.zip",
        # nome sem trimestre
        "pgfn/sida/LEIAME.md",
        "pgfn/sida/sida@20241010.zip",
        # pasta que não é de dataset, ou outra fonte
        "pgfn/_documentacao/dicionario.md",
        "b3/sida/sida_2024-T01@20241010.zip",
        "bcb-microdados/scr/scr_2012@20260416.zip",
        # ano com menos de 4 dígitos não é nome da PGFN
        "pgfn/sida/sida_24-T01@20241010.zip",
        # sem pasta de dataset
        "pgfn/sida",
        "pgfn",
    ],
)
def test_idempotente_e_ignora_o_que_nao_e_do_pgfn(caminho: str) -> None:
    assert renomear(caminho) is None


@pytest.mark.parametrize(
    "caminho",
    [
        # trimestre fora de 1 a 4
        "pgfn/sida/sida_2024-T05@20241010.zip",
        "pgfn/sida/sida_2024-T00@20241010.zip",
        # prefixo diferente da pasta
        "pgfn/sida/fgts_2024-T01@20241010.zip",
        # carimbo malformado, extensão ausente
        "pgfn/sida/sida_2024-T01@2024.zip",
        "pgfn/sida/sida_2024-T01@20241010",
        # profundidade diferente de <dataset>/<arquivo>
        "pgfn/sida/2024/sida_2024-T01@20241010.zip",
        # sidecar de nome fora do padrão
        "pgfn/sida/outro_2024-T01.zip" + SIDECAR,
    ],
)
def test_token_antigo_fora_do_padrao_e_erro(caminho: str) -> None:
    with pytest.raises(ValueError, match="fora do padrão"):
        renomear(caminho)


def test_resolve_pelo_protocolo_do_core() -> None:
    renames = pytest.importorskip("quantilica.core.renames")
    got = renames.resolve(renomear, "pgfn/sida/sida_2024-T01@20241010.zip")
    assert got == renames.Renomeacao("pgfn/sida/sida_2024-T1@20241010.zip", "sida")
    assert renames.resolve(renomear, "pgfn/sida/sida_2024-T1@20241010.zip") is None


def test_ponto_de_entrada_declarado_no_pyproject() -> None:
    raiz = Path(__file__).resolve().parents[1]
    dados = tomllib.loads((raiz / "pyproject.toml").read_text(encoding="utf-8"))
    pontos = dados["project"]["entry-points"]["quantilica.renomeacoes"]
    assert pontos == {"pgfn": "pgfn_fetcher.renomeacoes:renomear"}


def test_regra_instalada_e_a_deste_pacote() -> None:
    renames = pytest.importorskip("quantilica.core.renames")
    regra = renames.load_rule("pgfn")
    if regra is None:
        pytest.skip("pacote instalado sem o ponto de entrada (ambiente antigo)")
    assert regra is renomear


@pytest.mark.skipif(
    not RAW.is_dir(),
    reason="defina PGFN_RAW_DIR com a pasta pgfn do bruto real",
)
def test_nomes_reais_do_bruto() -> None:
    """Só consulta os nomes (nada é renomeado): nenhum fora do padrão, o novo nome
    é válido e o sidecar acompanha o dado."""
    arquivos = sorted(p for p in RAW.rglob("*") if p.is_file())
    assert arquivos, "nenhum arquivo no bruto"
    novo_nome = re.compile(
        r"^(sida|previdenciario|fgts)_\d{4}-T[1-4]@\d{8}\.zip(\.manifest\.json)?$"
    )
    antigos = 0
    for p in arquivos:
        rel = p.relative_to(RAW.parent).as_posix()
        novo = renomear(rel)
        if novo is None:
            assert novo_nome.match(p.name), rel
            continue
        antigos += 1
        assert novo_nome.match(novo.rsplit("/", 1)[1]), (rel, novo)
        assert "-T0" in rel and "-T0" not in novo
        assert novo.split("/")[:2] == rel.split("/")[:2]
    assert antigos
