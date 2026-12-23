"""Tests for the typed Parquet of the PGFN lake (column contracts)."""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from importlib import resources
from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")

import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from quantilica.analytics.lake import check_dataset  # noqa: E402
from quantilica.analytics.lake_nomes import (  # noqa: E402
    nome_conforma,
    tipo_logico_de_arrow,
    tipos_logicos_esperados,
)
from quantilica.analytics.schema import DataContract  # noqa: E402

from pgfn_fetcher.lake import DATASETS, SOURCE_ID, contrato, converter  # noqa: E402

DATE = "date32[day]"
DEC2 = "decimal128(18, 2)"

# Cabeçalhos reais: até 2022-T3 a UF vem de UF_UNIDADE_RESPONSAVEL; desde 2022-T4,
# de UF_DEVEDOR.
HEADER_SIDA_ANTIGO = (
    "CPF_CNPJ;TIPO_PESSOA;TIPO_DEVEDOR;NOME_DEVEDOR;UF_UNIDADE_RESPONSAVEL;"
    "UNIDADE_RESPONSAVEL;NUMERO_INSCRICAO;TIPO_SITUACAO_INSCRICAO;"
    "SITUACAO_INSCRICAO;RECEITA_PRINCIPAL;DATA_INSCRICAO;INDICADOR_AJUIZADO;"
    "VALOR_CONSOLIDADO"
)
HEADER_SIDA_NOVO = HEADER_SIDA_ANTIGO.replace("UF_UNIDADE_RESPONSAVEL", "UF_DEVEDOR")
HEADER_PREV_NOVO = (
    "CPF_CNPJ;TIPO_PESSOA;TIPO_DEVEDOR;NOME_DEVEDOR;UF_DEVEDOR;UNIDADE_RESPONSAVEL;"
    "NUMERO_INSCRICAO;TIPO_SITUACAO_INSCRICAO;SITUACAO_INSCRICAO;TIPO_CREDITO;"
    "DATA_INSCRICAO;INDICADOR_AJUIZADO;VALOR_CONSOLIDADO"
)
HEADER_FGTS_ANTIGO = (
    "CPF_CNPJ;TIPO_PESSOA;TIPO_DEVEDOR;NOME_DEVEDOR;UF_UNIDADE_RESPONSAVEL;"
    "UNIDADE_RESPONSAVEL;ENTIDADE_RESPONSAVEL;UNIDADE_INSCRICAO;NUMERO_INSCRICAO;"
    "TIPO_SITUACAO_INSCRICAO;SITUACAO_INSCRICAO;RECEITA_PRINCIPAL;DATA_INSCRICAO;"
    "INDICADOR_AJUIZADO;VALOR_CONSOLIDADO"
)

ROW_SIDA_ANTIGO = (
    "XXX781.528XX;Pessoa física;PRINCIPAL;CID MEIRELLES FERREIRA;RO;RONDONIA;"
    "0470500030372;Em cobrança;ATIVA AJUIZADA;Receita da dívida ativa - PIS;"
    "16/05/2005;SIM;5603.74"
)
ROW_SIDA_ANTIGO_2 = (
    "84.461.748/0001-81;Pessoa jurídica;PRINCIPAL;ACBR LTDA;NA;AMAZONAS;"
    "2179900094488;Em cobrança;ATIVA AJUIZADA;Receita da dívida ativa - COFINS;"
    "30/11/1999;NAO;.23"
)
ROW_SIDA_NOVO = (
    "XXX735.623XX;Pessoa física;PRINCIPAL;JOSE DA SILVA;AC;ACRE;1060400004576;"
    "Em cobrança;ATIVA AJUIZADA;DIV.ATIVA-CPMF;26/01/2004;SIM;3193.82"
)
ROW_PREV_NOVO = (
    "00.608.189/0001-08;Pessoa jurídica;Principal;MONTAGENS LTDA;MG;ALAGOAS;"
    "390452548;Benefício Fiscal;NEGOCIADO NO SISPAR;OUTROS;26/07/2015;NAO;3420.27"
)
ROW_FGTS_ANTIGO = (
    "86.938.602/0001-00;Pessoa jurídica;Principal;S S BRITO DUARTE CARNEIRO;CE;"
    "CEARA;PGFN;CEARA;FGPI201100050;Em cobrança;AJUIZADA;Contribuições FGTS;"
    "13/04/2011;SIM;39358.23"
)


@dataclass(frozen=True)
class Case:
    """A synthetic raw ZIP that mirrors the real one, and the Parquet it must give."""

    dataset_id: str
    zip_name: str
    member: str
    header: str
    rows: tuple[str, ...]
    schema: dict[str, str]
    first_row: dict[str, object]
    # colunas do contrato que o cabeçalho não traz: não são gravadas (analytics 0.24.0)
    # e ficam em quantilica.missing_columns
    omitidas: tuple[str, ...] = ()

    @property
    def csv(self) -> str:
        return "\n".join((self.header, *self.rows)) + "\n"


_UF_ANTIGA = "sigla_uf_unidade_responsavel"
_UF_NOVA = "sigla_uf_devedor"


def _comum(uf: str) -> dict[str, str]:
    """Colunas comuns, na ordem do contrato, com a coluna de UF da era do cabeçalho."""
    return {
        "cpf_cnpj_devedor": "string",
        "tipo_pessoa": "string",
        "tipo_devedor": "string",
        "nome_devedor": "string",
        uf: "string",
        "nome_unidade_responsavel": "string",
    }


_FINAL = {
    "data_inscricao": DATE,
    "foi_ajuizada": "bool",
    "valor_consolidado": DEC2,
    "cnpj_basico": "string",
    "codigo_regiao_pgfn": "string",
}

CASES = (
    Case(
        dataset_id="sida",
        zip_name="sida_2022-T3@20221125.zip",
        member="arquivo_lai_SIDA_RO_202209.csv",
        header=HEADER_SIDA_ANTIGO,
        rows=(ROW_SIDA_ANTIGO, ROW_SIDA_ANTIGO_2),
        schema={
            **_comum(_UF_ANTIGA),
            "numero_inscricao": "string",
            "tipo_situacao_inscricao": "string",
            "situacao_inscricao": "string",
            "receita_principal": "string",
            **_FINAL,
        },
        omitidas=(_UF_NOVA,),
        first_row={
            "cpf_cnpj_devedor": "XXX781.528XX",
            "sigla_uf_unidade_responsavel": "RO",
            "numero_inscricao": "0470500030372",
            "data_inscricao": date(2005, 5, 16),
            "foi_ajuizada": True,
            "valor_consolidado": Decimal("5603.74"),
            "cnpj_basico": None,
            "codigo_regiao_pgfn": "1",
        },
    ),
    Case(
        dataset_id="previdenciario",
        zip_name="previdenciario_2026-T3@20261021.zip",
        member="arquivo_lai_PREV_1_202609.csv",
        header=HEADER_PREV_NOVO,
        rows=(ROW_PREV_NOVO,),
        schema={
            **_comum(_UF_NOVA),
            "numero_inscricao": "string",
            "tipo_situacao_inscricao": "string",
            "situacao_inscricao": "string",
            "tipo_credito": "string",
            **_FINAL,
        },
        omitidas=(_UF_ANTIGA,),
        first_row={
            "cpf_cnpj_devedor": "00.608.189/0001-08",
            "sigla_uf_devedor": "MG",
            "data_inscricao": date(2015, 7, 26),
            "foi_ajuizada": False,
            "valor_consolidado": Decimal("3420.27"),
            "cnpj_basico": "00608189",
        },
    ),
    Case(
        dataset_id="fgts",
        zip_name="fgts_2021-T4@20220118.zip",
        member="arquivo_lai_FGTS_CE_202112.csv",
        header=HEADER_FGTS_ANTIGO,
        rows=(ROW_FGTS_ANTIGO,),
        schema={
            **_comum(_UF_ANTIGA),
            "nome_entidade_responsavel": "string",
            "nome_unidade_inscricao": "string",
            "numero_inscricao": "string",
            "tipo_situacao_inscricao": "string",
            "situacao_inscricao": "string",
            "receita_principal": "string",
            **_FINAL,
        },
        omitidas=(_UF_NOVA,),
        first_row={
            "nome_entidade_responsavel": "PGFN",
            "nome_unidade_inscricao": "CEARA",
            "numero_inscricao": "FGPI201100050",
            "receita_principal": "Contribuições FGTS",
            "valor_consolidado": Decimal("39358.23"),
            "cnpj_basico": "86938602",
            "codigo_regiao_pgfn": "1",  # os CSVs por UF recebem 1
        },
    ),
)
CASE_IDS = [case.dataset_id for case in CASES]


def _write_raw(root: Path, case: Case, *, csv: str | None = None) -> None:
    path = root / case.dataset_id / case.zip_name
    path.parent.mkdir(parents=True, exist_ok=True)
    text = csv if csv is not None else case.csv
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(case.member, text.encode("cp1252"))


def _parquets(lake: Path, dataset_id: str) -> list[Path]:
    return sorted((lake / SOURCE_ID / dataset_id).rglob("*.parquet"))


def _convert(tmp_path: Path, case: Case, *, csv: str | None = None):
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    _write_raw(raw, case, csv=csv)
    result = converter.convert(raw, lake, datasets=[case.dataset_id])
    return result, lake


# --- contracts packaged with the fetcher ----------------------------------------------


def test_cases_cover_every_dataset() -> None:
    assert set(CASE_IDS) == set(DATASETS)
    assert len(CASES) == 3


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_contract_is_packaged_and_found_by_importlib_resources(
    dataset_id: str,
) -> None:
    resource = (
        resources.files("pgfn_fetcher") / "contratos" / f"{dataset_id}.columns.toml"
    )
    assert resource.is_file()

    contract = contrato(dataset_id)

    assert isinstance(contract, DataContract)
    assert contract.dataset_id == dataset_id
    assert contract.version == 2
    assert contract.conformado
    assert contract.colunas_extras == "erro"
    assert contrato(dataset_id) is contract  # cached


def test_every_packaged_contract_belongs_to_a_dataset() -> None:
    folder = resources.files("pgfn_fetcher") / "contratos"
    names = {
        item.name.removesuffix(".columns.toml")
        for item in folder.iterdir()
        if item.name.endswith(".columns.toml")
    }
    assert names == set(DATASETS)


def test_missing_contract_is_an_error() -> None:
    with pytest.raises(FileNotFoundError, match="nao-existe"):
        contrato("nao-existe")


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_contract_definition_names_and_descriptions(dataset_id: str) -> None:
    contract = contrato(dataset_id)

    contract.check_definition()
    for f in contract.fields:
        assert f.description, f"{dataset_id}.{f.name} sem descricao"
        assert f.nome_na_fonte, f"{dataset_id}.{f.name} sem nome_na_fonte"
        assert nome_conforma(f.name), f"{dataset_id}.{f.name} fora do padrão"
        # A descrição vai para os docs: frase com ponto final.
        assert f.description.rstrip().endswith("."), f"{dataset_id}.{f.name}"
        if f.tipo and f.tipo.startswith(("decimal", "float", "int")):
            assert f.unidade, f"{dataset_id}.{f.name} sem unidade"


@pytest.mark.parametrize("dataset_id", DATASETS)
def test_contract_survives_a_toml_round_trip(dataset_id: str) -> None:
    contract = contrato(dataset_id)

    again = DataContract.from_toml(contract.to_toml())

    assert again.sha256() == contract.sha256()
    assert [f.name for f in again.fields] == [f.name for f in contract.fields]


def test_cpf_cnpj_stays_text_and_is_documented_as_mixed() -> None:
    for dataset_id in DATASETS:
        field = next(
            f for f in contrato(dataset_id).fields if f.name == "cpf_cnpj_devedor"
        )
        assert field.tipo == "string"
        assert "18" in field.description
        assert "12" in field.description


# --- one conversion per dataset -------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_dataset_is_converted_with_names_and_types_of_the_contract(
    case: Case, tmp_path: Path
) -> None:
    result, lake = _convert(tmp_path, case)

    assert (result.converted, result.skipped, result.errors) == (1, 0, [])
    [parquet] = _parquets(lake, case.dataset_id)
    schema = pq.read_schema(parquet)
    assert {f.name: str(f.type) for f in schema} == case.schema
    # Ordem das colunas = ordem do contrato.
    assert schema.names == [
        f.name for f in contrato(case.dataset_id).fields if f.name not in case.omitidas
    ]
    faltam = json.loads(schema.metadata[b"quantilica.missing_columns"])
    assert sorted(faltam) == sorted(case.omitidas)
    for f in schema:
        assert not pa.types.is_large_string(f.type), f.name
        assert not pa.types.is_null(f.type), f.name
        assert not pa.types.is_dictionary(f.type), f.name
        expected = tipos_logicos_esperados(f.name)
        if expected is not None:
            assert tipo_logico_de_arrow(str(f.type)) in expected, f.name
    # As chaves de partição ficam no caminho, não dentro do Parquet.
    assert "ano" not in schema.names
    assert "trimestre" not in schema.names
    assert check_dataset(lake / SOURCE_ID / case.dataset_id) == []


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_dataset_values_are_parsed(case: Case, tmp_path: Path) -> None:
    _, lake = _convert(tmp_path, case)

    [parquet] = _parquets(lake, case.dataset_id)
    table = pq.read_table(parquet)
    assert table.num_rows == len(case.rows)
    first = {name: table.column(name)[0].as_py() for name in table.schema.names}
    for name, expected in case.first_row.items():
        assert first[name] == expected, name


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_footer_records_schema_contract_and_converter(
    case: Case, tmp_path: Path
) -> None:
    _, lake = _convert(tmp_path, case)

    [parquet] = _parquets(lake, case.dataset_id)
    meta = {
        k.decode(): v.decode()
        for k, v in (pq.read_schema(parquet).metadata or {}).items()
    }
    assert meta["quantilica.schema_version"] == "2"
    assert meta["quantilica.contract.version"] == "2"
    assert meta["quantilica.contract.id"] == case.dataset_id
    assert meta["quantilica.source_id"] == SOURCE_ID
    assert meta["quantilica.dataset_id"] == case.dataset_id
    assert meta["quantilica.contract.sha256"] == contrato(case.dataset_id).sha256()
    assert "pgfn-fetcher" in meta["quantilica.converter"]
    assert "quantilica.cast_nulls" not in meta or not json.loads(
        meta["quantilica.cast_nulls"]
    )
    descriptor = json.loads(
        (lake / SOURCE_ID / case.dataset_id / "_dataset.json").read_text()
    )
    assert descriptor["schema_version"] == 2
    assert descriptor["contract_version"] == 2
    assert descriptor["dataset_id"] == case.dataset_id


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_raw_header_in_other_case_still_matches(case: Case, tmp_path: Path) -> None:
    header = case.header.lower()

    result, lake = _convert(tmp_path, case, csv="\n".join((header, *case.rows)) + "\n")

    assert result.errors == []
    [parquet] = _parquets(lake, case.dataset_id)
    assert pq.read_schema(parquet).names == list(case.schema)


# --- the two eras of the UF column, mixed document formats, odd values ----------------


def test_uf_columns_of_the_two_eras_stay_apart(tmp_path: Path) -> None:
    antigo = CASES[0]
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    _write_raw(raw, antigo)
    novo_zip = raw / "sida" / "sida_2026-T3@20261021.zip"
    with zipfile.ZipFile(novo_zip, "w") as zf:
        zf.writestr(
            "arquivo_lai_SIDA_1_202609.csv",
            "\n".join((HEADER_SIDA_NOVO, ROW_SIDA_NOVO)).encode("cp1252") + b"\n",
        )

    result = converter.convert(raw, lake, datasets=[antigo.dataset_id])

    assert (result.converted, result.errors) == (2, [])
    by_ano = {
        p.parent.parent.name: pq.read_table(p).to_pylist()[0]
        for p in _parquets(lake, "sida")
    }
    assert by_ano["ano=2022"]["sigla_uf_unidade_responsavel"] == "RO"
    assert "sigla_uf_devedor" not in by_ano["ano=2022"]  # era antiga: coluna omitida
    assert "sigla_uf_unidade_responsavel" not in by_ano["ano=2026"]  # era nova
    assert by_ano["ano=2026"]["sigla_uf_devedor"] == "AC"
    assert check_dataset(lake / SOURCE_ID / "sida") == []


def test_cpf_cnpj_keeps_both_formats_in_the_same_column(tmp_path: Path) -> None:
    case = CASES[0]

    _, lake = _convert(tmp_path, case)

    [parquet] = _parquets(lake, case.dataset_id)
    docs = pq.read_table(parquet).column("cpf_cnpj_devedor").to_pylist()
    assert docs == ["XXX781.528XX", "84.461.748/0001-81"]
    assert [len(d) for d in docs] == [12, 18]
    cnpj_basico = pq.read_table(parquet).column("cnpj_basico").to_pylist()
    assert cnpj_basico == [None, "84461748"]


def test_cnpj_basico_of_plain_digits_and_alphanumeric_cnpj(tmp_path: Path) -> None:
    case = CASES[2]
    rows = (
        ROW_FGTS_ANTIGO.replace("86.938.602/0001-00", "02345678000191"),
        ROW_FGTS_ANTIGO.replace("86.938.602/0001-00", "AB.CDE.123/0001-45"),
    )

    _, lake = _convert(tmp_path, case, csv="\n".join((case.header, *rows)) + "\n")

    [parquet] = _parquets(lake, case.dataset_id)
    table = pq.read_table(parquet)
    assert table.column("cnpj_basico").to_pylist() == ["02345678", "ABCDE123"]
    assert table.column("cpf_cnpj_devedor").to_pylist()[0] == "02345678000191"


def test_leading_dot_value_and_sentinel_like_uf_are_kept(tmp_path: Path) -> None:
    case = CASES[0]

    _, lake = _convert(tmp_path, case)

    [parquet] = _parquets(lake, case.dataset_id)
    rows = pq.read_table(parquet).to_pylist()
    assert rows[1]["valor_consolidado"] == Decimal("0.23")
    assert rows[1]["sigla_uf_unidade_responsavel"] == "NA"  # a fonte usa NA


def test_value_above_the_decimal_range_fails_the_file(tmp_path: Path) -> None:
    case = CASES[1]
    csv = case.csv.replace("3420.27", "12345678901234567.00")

    result, lake = _convert(tmp_path, case, csv=csv)

    assert result.converted == 0
    [error] = result.errors
    assert case.member in error
    assert "valor_consolidado" in error
    assert not _parquets(lake, case.dataset_id)


def test_value_with_decimal_comma_is_a_cast_failure(tmp_path: Path) -> None:
    case = CASES[1]
    csv = case.csv.replace("3420.27", "3420,27")

    result, _ = _convert(tmp_path, case, csv=csv)

    assert result.converted == 0
    assert "valor_consolidado" in result.errors[0]


def test_unknown_flag_value_is_a_cast_failure(tmp_path: Path) -> None:
    case = CASES[2]
    csv = case.csv.replace(";SIM;", ";TALVEZ;")

    result, _ = _convert(tmp_path, case, csv=csv)

    assert result.converted == 0
    assert "foi_ajuizada" in result.errors[0]


def _many_rows(case: Case, n: int, *, bad_dates: int) -> str:
    rows = [
        ROW_FGTS_ANTIGO.replace(
            "13/04/2011", "31/02/2011" if i < bad_dates else "13/04/2011"
        ).replace("FGPI201100050", f"FGPI{i:09d}")
        for i in range(n)
    ]
    return "\n".join((case.header, *rows)) + "\n"


def test_few_invalid_dates_become_null_and_are_counted(tmp_path: Path) -> None:
    case = CASES[2]
    csv = _many_rows(case, 3000, bad_dates=1)  # 0,03%: abaixo de max_invalid_frac

    result, lake = _convert(tmp_path, case, csv=csv)

    assert result.errors == []
    [parquet] = _parquets(lake, case.dataset_id)
    assert pq.read_table(parquet).column("data_inscricao").null_count == 1
    meta = {k.decode(): v.decode() for k, v in pq.read_schema(parquet).metadata.items()}
    assert json.loads(meta["quantilica.cast_nulls"]) == {"data_inscricao": 1}


def test_many_invalid_dates_fail_the_conversion_with_the_column(
    tmp_path: Path,
) -> None:
    case = CASES[2]
    csv = _many_rows(case, 100, bad_dates=5)  # 5%: acima do limite

    result, lake = _convert(tmp_path, case, csv=csv)

    assert result.converted == 0
    [error] = result.errors
    assert case.member in error
    assert "data_inscricao" in error
    assert not _parquets(lake, case.dataset_id)


# --- the source grows a column --------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_new_source_column_fails_with_a_useful_message(
    case: Case, tmp_path: Path
) -> None:
    header = case.header + ";COLUNA_NOVA_DA_PGFN"
    rows = tuple(f"{row};x" for row in case.rows)

    result, lake = _convert(tmp_path, case, csv="\n".join((header, *rows)) + "\n")

    assert result.converted == 0
    [error] = result.errors
    assert case.member in error
    assert "COLUNA_NOVA_DA_PGFN" in error
    assert "não declara" in error
    assert not _parquets(lake, case.dataset_id)


def test_html_error_page_is_rejected(tmp_path: Path) -> None:
    case = CASES[0]

    result, lake = _convert(
        tmp_path, case, csv="<!DOCTYPE html>\n<html><body>Server Error</body></html>\n"
    )

    assert result.converted == 0
    assert len(result.errors) == 1
    assert not _parquets(lake, case.dataset_id)


# --- reconversion ---------------------------------------------------------------------


def test_second_run_skips_and_edited_contract_version_reconverts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    case = CASES[2]
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    _write_raw(raw, case)
    assert converter.convert(raw, lake).converted == 1

    again = converter.convert(raw, lake, datasets=[case.dataset_id])
    assert (again.converted, again.skipped) == (0, 1)

    # Contrato editado (outra versão): a conversão anterior deixa de valer.
    edited = DataContract.from_toml(
        contrato(case.dataset_id)
        .to_toml()
        .replace("contract_version = 2", "contract_version = 3")
    )
    monkeypatch.setattr("pgfn_fetcher.lake.contrato", lambda _id: edited)
    redone = converter.convert(raw, lake, datasets=[case.dataset_id])
    assert (redone.converted, redone.skipped, redone.errors) == (1, 0, [])


def test_lake_written_without_a_contract_is_converted_again(tmp_path: Path) -> None:
    """Um Parquet do conversor antigo (texto, sem contrato) não conta como em dia."""
    import polars as pl
    from quantilica.analytics.lake import LakeWriter
    from quantilica.core.lake import DatasetDescriptor, partition_types_for

    case = CASES[2]
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    _write_raw(raw, case)
    raw_file = raw / case.dataset_id / case.zip_name
    keys = ["ano", "trimestre"]
    writer = LakeWriter(
        lake / SOURCE_ID / case.dataset_id,
        DatasetDescriptor(
            source_id=SOURCE_ID,
            dataset_id=case.dataset_id,
            alias=case.dataset_id,
            partition_keys=keys,
            partition_types=partition_types_for(keys),
        ),
    )
    writer.write_polars(
        pl.DataFrame({"x": ["1"]}),
        src=raw_file,
        partitions={"ano": 2021, "trimestre": 4},
        file_key_name="fgts_2021-t4__arquivo_lai_fgts_ce_202112",
    )

    result = converter.convert(raw, lake, datasets=[case.dataset_id])

    assert result.errors == []
    assert result.converted == 1
