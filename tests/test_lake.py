"""Tests for pgfn-fetcher lake converter."""

from __future__ import annotations

import zipfile
from decimal import Decimal
from pathlib import Path

import polars as pl
import pytest
from quantilica.analytics.lake import check_dataset
from quantilica.analytics.lake_comum import membros_csv, transcodificar_para_utf8

from pgfn_fetcher.lake import _is_data_csv, converter


def test_converter_metadata() -> None:
    assert converter.source_id == "pgfn"
    datasets = converter.datasets()
    assert "sida" in datasets
    assert "previdenciario" in datasets
    assert "fgts" in datasets


def test_converter_empty_dir(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    res = converter.convert(raw_dir, lake_dir)
    assert res.converted == 0
    assert not res.errors


def test_convert_pgfn_datasets(tmp_path: Path) -> None:
    """Test conversion of sida, previdenciario, and fgts ZIP files."""
    raw_dir = tmp_path / "raw"
    sida_dir = raw_dir / "sida"
    prev_dir = raw_dir / "previdenciario"
    fgts_dir = raw_dir / "fgts"
    sida_dir.mkdir(parents=True)
    prev_dir.mkdir(parents=True)
    fgts_dir.mkdir(parents=True)

    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    # 1. SIDA (cp1252, region 1)
    csv_sida = (
        "CPF_CNPJ;NOME_DEVEDOR;RECEITA_PRINCIPAL;VALOR_CONSOLIDADO\n"
        "12345678000195;EMPRESA ABC;IRPJ;50000.50\n"
        "XXX123.456XX;FULANO SILVA;MULTA;1500.00\n"
    )
    zip_sida = sida_dir / "sida_2024-T3@20261101.zip"
    with zipfile.ZipFile(zip_sida, "w") as zf:
        zf.writestr("arquivo_lai_SIDA_1_202409.csv", csv_sida.encode("cp1252"))

    # 2. Previdenciário (cp1252, region 2)
    csv_prev = (
        "CPF_CNPJ;NOME_DEVEDOR;TIPO_CREDITO;VALOR_CONSOLIDADO\n"
        "98765432000188;EMPRESA XYZ;PREVIDENCIARIO;25000.00\n"
    )
    zip_prev = prev_dir / "previdenciario_2024-T3@20261101.zip"
    with zipfile.ZipFile(zip_prev, "w") as zf:
        zf.writestr("arquivo_lai_PREV_2_202409.csv", csv_prev.encode("cp1252"))

    # 3. FGTS (cp1252, region NA)
    csv_fgts = (
        "CPF_CNPJ;NOME_DEVEDOR;ENTIDADE_RESPONSAVEL;VALOR_CONSOLIDADO\n"
        "11223344000155;EMPRESA FGTS;CAIXA;8000.00\n"
    )
    zip_fgts = fgts_dir / "fgts_2024-T3@20261101.zip"
    with zipfile.ZipFile(zip_fgts, "w") as zf:
        zf.writestr("arquivo_lai_FGTS_NA_202409.csv", csv_fgts.encode("cp1252"))

    res = converter.convert(raw_dir, lake_dir)
    assert res.converted == 3
    assert not res.errors

    # Verify SIDA
    ds_sida = lake_dir / "pgfn" / "sida"
    errors_sida = check_dataset(ds_sida)
    assert not errors_sida, f"check_dataset errors sida: {errors_sida}"
    (part_sida,) = list((ds_sida / "ano=2024" / "trimestre=3").glob("*.parquet"))
    df_sida = pl.read_parquet(part_sida)
    assert df_sida["cnpj_basico"].to_list() == ["12345678", None]
    assert df_sida["codigo_regiao_pgfn"].to_list() == ["1", "1"]
    assert df_sida["valor_consolidado"].to_list() == [
        Decimal("50000.50"),
        Decimal("1500.00"),
    ]

    # Verify Previdenciário
    ds_prev = lake_dir / "pgfn" / "previdenciario"
    errors_prev = check_dataset(ds_prev)
    assert not errors_prev, f"check_dataset errors prev: {errors_prev}"
    (part_prev,) = list((ds_prev / "ano=2024" / "trimestre=3").glob("*.parquet"))
    df_prev = pl.read_parquet(part_prev)
    assert df_prev["codigo_regiao_pgfn"][0] == "2"

    # Verify FGTS
    ds_fgts = lake_dir / "pgfn" / "fgts"
    errors_fgts = check_dataset(ds_fgts)
    assert not errors_fgts, f"check_dataset errors fgts: {errors_fgts}"
    (part_fgts,) = list((ds_fgts / "ano=2024" / "trimestre=3").glob("*.parquet"))
    df_fgts = pl.read_parquet(part_fgts)
    assert df_fgts["codigo_regiao_pgfn"][0] == "NA"


def test_convert_le_o_token_de_trimestre_sem_zero(tmp_path: Path) -> None:
    """O bruto ``AAAA-T1`` (nome novo) cai na partição do trimestre 1."""
    raw_dir = tmp_path / "raw"
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()
    csv_fgts = (
        "CPF_CNPJ;NOME_DEVEDOR;ENTIDADE_RESPONSAVEL;VALOR_CONSOLIDADO\n"
        "11223344000155;EMPRESA FGTS;CAIXA;8000.00\n"
    )
    destino = raw_dir / "fgts"
    destino.mkdir(parents=True)
    with zipfile.ZipFile(destino / "fgts_2024-T1@20241010.zip", "w") as zf:
        zf.writestr("arquivo_lai_FGTS_NA_202403.csv", csv_fgts.encode("cp1252"))

    res = converter.convert(raw_dir, lake_dir)
    assert res.converted == 1
    assert not res.errors
    ds = lake_dir / "pgfn" / "fgts"
    assert not check_dataset(ds)
    assert list((ds / "ano=2024" / "trimestre=1").glob("*.parquet"))


def test_extract_year_quarter_aceita_t1_e_t01() -> None:
    from pgfn_fetcher.lake import _extract_year_quarter

    assert _extract_year_quarter("/raw/pgfn/sida/sida_2024-T1@20241010.zip") == (
        2024,
        1,
    )
    assert _extract_year_quarter("/raw/pgfn/sida/sida_2024-T01@20241010.zip") == (
        2024,
        1,
    )
    assert _extract_year_quarter("sida_2020-T4@20210610.zip") == (2020, 4)


def _lake_rows(dataset_dir: Path) -> pl.DataFrame:
    parts = sorted(dataset_dir.rglob("*.parquet"))
    return pl.concat([pl.read_parquet(p) for p in parts], how="diagonal")


def _multi_member_zip(raw_dir: Path) -> Path:
    header = "CPF_CNPJ;NOME_DEVEDOR;RECEITA_PRINCIPAL;VALOR_CONSOLIDADO\n"
    zip_path = raw_dir / "sida_2024-T3@20261101.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        for regiao in (1, 2, 3):
            csv = (
                header
                + f"0234567800019{regiao};DEVEDOR AÇÃO {regiao};IRPJ;10.00\n"
                + f"***.456.789-**;PESSOA {regiao};MULTA;20.50\n"
            )
            zf.writestr(f"arquivo_lai_SIDA_{regiao}_202409.csv", csv.encode("cp1252"))
    return zip_path


def test_zip_multi_membro_preserva_todas_as_linhas(tmp_path: Path) -> None:
    """Regressao A1: membros do mesmo ZIP nao podem se pular entre si."""
    raw_dir = tmp_path / "raw" / "sida"
    raw_dir.mkdir(parents=True)
    _multi_member_zip(raw_dir)
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    res = converter.convert(tmp_path / "raw", lake_dir)
    assert not res.errors
    assert res.converted == 3
    assert res.skipped == 0

    ds = lake_dir / "pgfn" / "sida"
    assert not check_dataset(ds)
    df = _lake_rows(ds)
    assert df.height == 6
    assert sorted(df["codigo_regiao_pgfn"].unique().to_list()) == ["1", "2", "3"]
    # texto como texto: o zero a esquerda do CNPJ sobrevive e o cp1252 e decodificado
    assert "02345678000191" in df["cpf_cnpj_devedor"].to_list()
    assert "02345678" in df["cnpj_basico"].to_list()
    assert "DEVEDOR AÇÃO 2" in df["nome_devedor"].to_list()
    assert "�" not in "".join(df["nome_devedor"].to_list())
    assert float(df["valor_consolidado"].sum()) == 3 * 30.5

    # idempotente: segunda rodada pula os 3 membros e nao reconta como convertido
    res2 = converter.convert(tmp_path / "raw", lake_dir)
    assert not res2.errors
    assert (res2.converted, res2.skipped) == (0, 3)
    assert _lake_rows(ds).height == 6


def test_previdenciario_em_cp1252_preserva_os_acentos(tmp_path: Path) -> None:
    """Os ZIPs do previdenciario (2020-T1 a 2026-T3) vem em cp1252, nao em UTF-8."""
    raw_dir = tmp_path / "raw" / "previdenciario"
    raw_dir.mkdir(parents=True)
    csv = (
        "CPF_CNPJ;NOME_DEVEDOR;TIPO_PESSOA;SITUACAO_INSCRICAO;VALOR_CONSOLIDADO\n"
        "98765432000188;EMPRESA A\u00c7\u00c3O LTDA;Pessoa f\u00edsica;"
        "Em cobran\u00e7a;1.00\n"
    )
    with zipfile.ZipFile(raw_dir / "previdenciario_2024-T3@20261101.zip", "w") as zf:
        zf.writestr("arquivo_lai_PREV_1_202409.csv", csv.encode("cp1252"))
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    res = converter.convert(tmp_path / "raw", lake_dir)
    assert not res.errors
    assert res.converted == 1
    df = _lake_rows(lake_dir / "pgfn" / "previdenciario")
    assert df["nome_devedor"].to_list() == ["EMPRESA A\u00c7\u00c3O LTDA"]
    assert df["tipo_pessoa"].to_list() == ["Pessoa f\u00edsica"]
    assert df["situacao_inscricao"].to_list() == ["Em cobran\u00e7a"]


def test_transcodificacao_utf8_estrita_levanta_em_byte_invalido(tmp_path: Path) -> None:
    """Nenhum dataset usa UTF-8 hoje, mas a transcodificacao estrita continua valendo:
    byte invalido levanta erro, nunca vira U+FFFD."""
    src = tmp_path / "origem.csv"
    src.write_bytes(b"CPF_CNPJ;NOME_DEVEDOR\n98765432000189;A\xc7\xc3O\n")
    with src.open("rb") as fh, pytest.raises(UnicodeDecodeError):
        transcodificar_para_utf8(fh, tmp_path / "destino.csv", "utf-8")


def test_leitura_nao_carrega_o_membro_inteiro(tmp_path: Path, monkeypatch) -> None:
    """O membro e lido em blocos (zf.open), nunca com ZipFile.read."""

    def _proibido(self, *args, **kwargs):
        raise AssertionError("ZipFile.read carrega o membro inteiro na memoria")

    monkeypatch.setattr(zipfile.ZipFile, "read", _proibido)
    raw_dir = tmp_path / "raw" / "sida"
    raw_dir.mkdir(parents=True)
    _multi_member_zip(raw_dir)
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    res = converter.convert(tmp_path / "raw", lake_dir)
    assert not res.errors
    assert res.converted == 3


def test_periodo_nao_inferido_e_erro_e_nao_2020_t1(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw" / "sida"
    raw_dir.mkdir(parents=True)
    with zipfile.ZipFile(raw_dir / "sida_sem_periodo@20261101.zip", "w") as zf:
        zf.writestr("arquivo_lai_SIDA_1_x.csv", b"CPF_CNPJ;VALOR_CONSOLIDADO\n1;2\n")
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    res = converter.convert(tmp_path / "raw", lake_dir)
    assert res.converted == 0
    assert len(res.errors) == 1
    assert not list(lake_dir.rglob("*.parquet"))


def test_sida_2026_t3_cnpj_formatado_e_valor_com_ponto(tmp_path: Path) -> None:
    """Layout real do Dados_abertos_Sistema_SIDA.zip (2026-T3, sondado por Range):
    13 colunas, CPF_CNPJ com pontuacao, CPF mascarado, valor com ponto decimal,
    membros arquivo_lai_SIDA_<n>_202609.csv em cp1252."""
    header = (
        "CPF_CNPJ;TIPO_PESSOA;TIPO_DEVEDOR;NOME_DEVEDOR;UF_DEVEDOR;"
        "UNIDADE_RESPONSAVEL;NUMERO_INSCRICAO;TIPO_SITUACAO_INSCRICAO;"
        "SITUACAO_INSCRICAO;RECEITA_PRINCIPAL;DATA_INSCRICAO;INDICADOR_AJUIZADO;"
        "VALOR_CONSOLIDADO\n"
    )
    pf = (
        "XXX735.623XX;Pessoa física;PRINCIPAL;JOSE DA SILVA;AC;ACRE;1060400004576;"
        "Em cobrança;ATIVA AJUIZADA;DIV.ATIVA-CPMF;26/01/2004;SIM;3193.82\n"
    )
    pj = (
        "84.461.748/0001-81;Pessoa jurídica;PRINCIPAL;ACBR LTDA;SP;AMAZONAS;"
        "2179900094488;Em cobrança;ATIVA AJUIZADA;Receita da dívida ativa - PIS;"
        "30/11/1999;SIM;137954.52\n"
    )
    raw_dir = tmp_path / "raw" / "sida"
    raw_dir.mkdir(parents=True)
    with zipfile.ZipFile(raw_dir / "sida_2026-T3@20261021.zip", "w") as zf:
        for n in (1, 2):
            zf.writestr(
                f"arquivo_lai_SIDA_{n}_202609.csv", (header + pf + pj).encode("cp1252")
            )
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    res = converter.convert(tmp_path / "raw", lake_dir)
    assert not res.errors
    assert res.converted == 2
    df = _lake_rows(lake_dir / "pgfn" / "sida")
    assert df.height == 4
    pjs = df.filter(pl.col("cpf_cnpj_devedor") == "84.461.748/0001-81")
    assert pjs["cnpj_basico"].to_list() == ["84461748"] * 2
    assert (
        df.filter(pl.col("tipo_pessoa") == "Pessoa física")["cnpj_basico"].null_count()
        == 2
    )
    assert abs(float(df["valor_consolidado"].sum()) - 2 * (3193.82 + 137954.52)) < 1e-6
    assert "Receita da dívida ativa - PIS" in df["receita_principal"].to_list()


def test_membros_de_zip_filtram_sufixo_e_lixo(tmp_path: Path) -> None:
    """So `.csv` de dados entra; lixo de ZIP e `.csv.md5` ficam de fora."""

    zip_path = tmp_path / "x.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        for name in (
            "dados_01.csv",
            "SUB/Dados_02.CSV",
            "dados_01.csv.md5",
            "md5_dados.csv",
            "~$dados.csv",
            "__MACOSX/._dados_01.csv",
            "leia-me.txt",
        ):
            zf.writestr(name, "a;b\n1;2\n")
    assert membros_csv(zip_path, _is_data_csv) == ["dados_01.csv", "SUB/Dados_02.CSV"]


def test_zip_prev_menos1_e_prev1_nao_colidem(tmp_path: Path) -> None:
    """PREV_-1 e PREV_1 normalizam para a mesma chave: nenhuma linha pode sumir."""
    raw_dir = tmp_path / "raw" / "previdenciario"
    raw_dir.mkdir(parents=True)
    header = "CPF_CNPJ;NOME_DEVEDOR;TIPO_CREDITO;VALOR_CONSOLIDADO\n"
    pequeno = header + "11111111000191;UNICO;PREVIDENCIARIO;1.00\n"
    grande = header + "".join(
        f"2222222200019{i % 10};DEVEDOR {i};PREVIDENCIARIO;{i}.00\n"
        for i in range(1, 6)
    )
    zip_path = raw_dir / "previdenciario_2026-T3@20261101.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("arquivo_lai_PREV_-1_202609.csv", pequeno.encode("cp1252"))
        zf.writestr("arquivo_lai_PREV_1_202609.csv", grande.encode("cp1252"))
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    res = converter.convert(tmp_path / "raw", lake_dir)
    assert not res.errors
    assert res.converted == 2

    ds = lake_dir / "pgfn" / "previdenciario"
    assert not check_dataset(ds)
    assert _lake_rows(ds).height == 6

    # Segunda passada: tudo ja convertido, nada reescrito.
    res2 = converter.convert(tmp_path / "raw", lake_dir)
    assert res2.converted == 0
    assert res2.skipped == 2
    assert _lake_rows(ds).height == 6


def test_match_pgfn_dataset_desconhecido_nao_vira_sida() -> None:
    from pgfn_fetcher.lake import DATASET_DESCONHECIDO, _match_pgfn_dataset

    assert _match_pgfn_dataset("sida_2026-T03@20261101.zip") == "sida"
    assert _match_pgfn_dataset("Dados_abertos_Nao_Previdenciario.zip") == "sida"
    assert _match_pgfn_dataset("fgts_2026-T03@20261101.zip") == "fgts"
    assert _match_pgfn_dataset("outro_2026-T03@20261101.zip") == DATASET_DESCONHECIDO


def test_bruto_de_dataset_desconhecido_e_erro_e_nao_vai_para_o_sida(
    tmp_path: Path,
) -> None:
    raw_dir = tmp_path / "raw" / "outro"
    raw_dir.mkdir(parents=True)
    with zipfile.ZipFile(raw_dir / "outro_2026-T03@20261101.zip", "w") as zf:
        zf.writestr("arquivo_lai_X_1_202609.csv", b"CPF_CNPJ;VALOR_CONSOLIDADO\n1;2\n")
    # o sidecar do bruto desconhecido não gera um segundo erro
    (raw_dir / "outro_2026-T03@20261101.zip.manifest.json").write_text("{}")
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    res = converter.convert(tmp_path / "raw", lake_dir)
    assert res.converted == 0
    assert len(res.errors) == 1
    assert "outro_2026-T03@20261101.zip" in res.errors[0]
    assert "desconhecido" in res.errors[0]
    assert not list(lake_dir.rglob("*.parquet"))


def _prev_com_nome(nome: bytes) -> bytes:
    return (
        b"CPF_CNPJ;NOME_DEVEDOR;TIPO_PESSOA;SITUACAO_INSCRICAO;VALOR_CONSOLIDADO\n"
        b"98765432000188;" + nome + b";Pessoa f\xedsica;Em cobran\xe7a;1.00\n"
    )


def test_byte_indefinido_no_cp1252_passa_como_controle_c1(tmp_path: Path) -> None:
    """0x81, 0x8D, 0x8F, 0x90 e 0x9D nao existem no cp1252: viram o C1 de mesmo codigo
    pelo caminho real de leitura (a conversao), sem erro e sem U+FFFD."""
    for byte in (0x81, 0x8D, 0x8F, 0x90, 0x9D):
        raw_dir = tmp_path / f"raw{byte:x}" / "previdenciario"
        raw_dir.mkdir(parents=True)
        zip_path = raw_dir / "previdenciario_2024-T3@20261101.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr(
                "arquivo_lai_PREV_1_202409.csv",
                _prev_com_nome(b"A\x80" + bytes([byte])),
            )
        lake_dir = tmp_path / f"lake{byte:x}"
        lake_dir.mkdir()

        res = converter.convert(raw_dir.parent, lake_dir)
        assert not res.errors, (hex(byte), res.errors)
        assert res.converted == 1
        df = _lake_rows(lake_dir / "pgfn" / "previdenciario")
        assert df["nome_devedor"].to_list() == ["A€" + chr(byte)]


def test_byte_definido_no_cp1252_continua_igual(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw" / "previdenciario"
    raw_dir.mkdir(parents=True)
    with zipfile.ZipFile(raw_dir / "previdenciario_2024-T3@20261101.zip", "w") as zf:
        zf.writestr("arquivo_lai_PREV_1_202409.csv", _prev_com_nome(b"A\xc7\xc3O \x80"))
    lake_dir = tmp_path / "lake"
    lake_dir.mkdir()

    res = converter.convert(raw_dir.parent, lake_dir)
    assert not res.errors, res.errors
    df = _lake_rows(lake_dir / "pgfn" / "previdenciario")
    assert df["nome_devedor"].to_list() == ["AÇÃO €"]


def test_convert_ignora_o_lixo_do_zip(tmp_path: Path) -> None:
    """``__MACOSX/``, ``~$`` e ``md5_*.csv`` não são dados, mesmo dentro do ZIP."""
    raw = tmp_path / "raw" / "fgts"
    raw.mkdir(parents=True)
    dados = (
        "CPF_CNPJ;NOME_DEVEDOR;ENTIDADE_RESPONSAVEL;VALOR_CONSOLIDADO\n"
        "11223344000155;EMPRESA FGTS;CAIXA;8000.00\n"
    ).encode("cp1252")
    with zipfile.ZipFile(raw / "fgts_2024-T3@20261101.zip", "w") as zf:
        zf.writestr("arquivo_lai_FGTS_NA_202409.csv", dados)
        zf.writestr("__MACOSX/._arquivo_lai_FGTS_NA_202409.csv", dados)
        zf.writestr("~$arquivo_lai_FGTS_2_202409.csv", dados)
        zf.writestr("md5_arquivo_lai_FGTS_3_202409.csv", dados)

    res = converter.convert(raw.parent, tmp_path / "lake")

    assert (res.converted, res.errors) == (1, [])
    (parte,) = (tmp_path / "lake").rglob("*.parquet")
    assert pl.read_parquet(parte).height == 1
