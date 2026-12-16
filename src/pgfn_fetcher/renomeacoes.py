"""Regra de renomeação do bruto da PGFN (ponto de entrada ``quantilica.renomeacoes``).

A convenção do identificador define o token do trimestre sem zero à esquerda
(``AAAA-T1`` a ``AAAA-T4``). A coleta antiga gravava ``AAAA-T01`` a ``AAAA-T04``:

- ``<dataset>/<dataset>_AAAA-T0N@<carimbo>.zip`` ->
  ``<dataset>/<dataset>_AAAA-TN@<carimbo>.zip``, para ``sida``,
  ``previdenciario`` e ``fgts``;
- um ``slug`` depois do token (``..._AAAA-T0N_<slug>@...``) é mantido;
- o sidecar ``<arquivo>.manifest.json`` segue o arquivo.

Só o token do trimestre muda: a pasta, o prefixo, o carimbo ``@AAAAMMDD`` e a
extensão ficam como estão. A regra é idempotente: o nome que já está na convenção
não muda (``None``), e o que não é do bruto da PGFN não é tocado. Sob as pastas dos
datasets, um nome com o token antigo (``AAAA-T0``) que não segue o padrão conhecido
(ou numa profundidade diferente de ``<dataset>/<arquivo>``) é erro (``ValueError``):
renomear só parte dos arquivos deixaria o bruto fora da convenção.

A regra devolve só o caminho novo; o ``dataset_id`` é a pasta do dataset (segundo
segmento), que é o que o protocolo assume.
"""

from __future__ import annotations

import re

from .constants import PGFN_DATASETS, SOURCE_ID

SIDECAR = ".manifest.json"

#: pastas do bruto que guardam trimestres (o ``group`` de cada dataset).
PASTAS = tuple(meta["group"] for meta in PGFN_DATASETS.values())

_ANO = r"(?:19|20)\d{2}"
_TOKEN_ANTIGO = re.compile(rf"{_ANO}-T0")
_NOME_ANTIGO = re.compile(
    rf"^(?P<prefixo>[a-z0-9]+)_(?P<ano>{_ANO})-T0(?P<trimestre>[1-4])"
    r"(?P<slug>_[a-z0-9]+(?:-[a-z0-9]+)*)?"
    r"(?P<carimbo>@\d{8}(?:T\d{6})?)?(?P<ext>\.[A-Za-z0-9]+)$"
)


def renomear(caminho: str) -> str | None:
    """Caminho novo do arquivo do bruto da PGFN, ou ``None`` se não muda.

    Args:
        caminho: ``original_path`` relativo à raiz do bruto, por exemplo
            ``pgfn/sida/sida_2024-T01@20241010.zip``. O caminho do sidecar
            (``...zip.manifest.json``) vale também.

    Raises:
        ValueError: O arquivo está numa pasta de dataset e tem o token antigo
            do trimestre, mas o nome não segue o padrão conhecido.
    """
    if caminho.endswith(SIDECAR):
        novo = renomear(caminho[: -len(SIDECAR)])
        return None if novo is None else novo + SIDECAR
    partes = caminho.split("/")
    if len(partes) < 3 or partes[0] != SOURCE_ID or partes[1] not in PASTAS:
        return None
    pasta, nome = partes[1], partes[-1]
    if _TOKEN_ANTIGO.search(nome) is None:
        return None  # já na convenção, ou nome que não traz trimestre
    achado = _NOME_ANTIGO.match(nome) if len(partes) == 3 else None
    if achado is None or achado["prefixo"] != pasta:
        raise ValueError(
            f"Caminho fora do padrão em {pasta}/: {'/'.join(partes[1:])!r}"
        )
    novo_nome = (
        f"{pasta}_{achado['ano']}-T{achado['trimestre']}"
        f"{achado['slug'] or ''}{achado['carimbo'] or ''}{achado['ext']}"
    )
    return f"{SOURCE_ID}/{pasta}/{novo_nome}"
