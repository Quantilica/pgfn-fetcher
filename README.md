# pgfn-fetcher

[![CI](https://github.com/Quantilica/pgfn-fetcher/actions/workflows/test.yml/badge.svg)](https://github.com/Quantilica/pgfn-fetcher/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

Coletor e conversor Lake Hive para dados abertos de **Procuradoria-Geral da Fazenda Nacional — Dívida Ativa da União** (`pgfn`), parte do ecossistema [Quantilica](https://quantilica.com).

## Instalação

### Via CLI Quantilica (recomendado)

```bash
quantilica install pgfn
```

Para instalar com suporte à conversão Parquet Lake:

```bash
quantilica install pgfn --extra analysis
```

### Como biblioteca Python

```bash
uv add pgfn-fetcher --index https://index.quantilica.com/simple/
```

Com o extra de análise analítica:

```bash
uv add 'pgfn-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

## Uso via CLI

```bash
# Listar conjuntos disponíveis
quantilica pgfn list

# Verificar novos arquivos e frescor
quantilica pgfn check

# Sincronizar arquivos para o diretório local bruto
quantilica pgfn sync -o /data/pgfn

# Converter acervo bruto para o Universal Hive Parquet Lake
quantilica pgfn convert -i /data/pgfn --lake /data/lake
```

## Parquet tipado e contrato de colunas

O Parquet do lake é **tipado** e tem nomes descritivos em português (`CPF_CNPJ` → `cpf_cnpj_devedor`; `UNIDADE_RESPONSAVEL` → `nome_unidade_responsavel`; `INDICADOR_AJUIZADO` → `foi_ajuizada`). `data_inscricao` vira `date`, `valor_consolidado` vira `decimal(18,2)` exato e `foi_ajuizada` vira lógica; documentos, números de inscrição e nomes continuam texto. As partições `ano` e `trimestre` ficam no caminho, não dentro do Parquet.

Cada dataset (`sida`, `previdenciario`, `fgts`) tem um contrato de colunas, um arquivo `contratos/<dataset_id>.columns.toml` empacotado com o fetcher. Ele é a fonte única de nomes e tipos: diz o nome da coluna no lake, o nome (ou nomes, por era) na fonte, o tipo, o formato da data, a descrição e a unidade, que alimentam a documentação. O conversor o lê por `pgfn_fetcher.lake.contrato(dataset_id)` e o aplica na escrita; o rodapé do arquivo registra `quantilica.schema_version`, `quantilica.contract.version` e a contagem de valores que viraram nulo por falha de conversão (`quantilica.cast_nulls`).

- Uma coluna do CSV que o contrato não declara **faz a conversão do arquivo falhar**, com o nome da coluna na mensagem: declare-a no contrato (e suba `contract_version`) antes de reconverter.
- Um valor que não converte para o tipo derruba o arquivo quando passa de 0,1% das linhas; abaixo disso vira nulo e é contado no rodapé. Antes, um `valor_consolidado` ilegível virava nulo sem aviso.
- `valor_consolidado` é decimal com 18 dígitos e duas casas, na fonte com ponto decimal; um valor acima de 10^16 reais ou com vírgula decimal falha a conversão.
- `cpf_cnpj_devedor` guarda o documento como a fonte publica, sem máscara nem separação: CNPJ formatado (18 caracteres) e CPF mascarado (12 caracteres) na mesma coluna. `cnpj_basico` (raiz do CNPJ) e `codigo_regiao_pgfn` (tirado do nome do CSV) são acrescentadas pelo conversor.
- A UF do devedor (`sigla_uf_devedor`, desde 2022-T4) e a UF da unidade responsável (`sigla_uf_unidade_responsavel`, até 2022-T3) são colunas distintas: cada arquivo traz só a da sua era, e a outra fica fora do Parquet, listada em `quantilica.missing_columns` (leia o dataset com união por nome para ver as duas).
- Mudar a versão do contrato (`contract_version`) faz o próximo `convert` reconverter os arquivos, sem `--force`.

## Falha de descoberta

O catálogo vem da listagem real do site da PGFN. Um trimestre cujo arquivo de um
dataset não está mais na listagem (por exemplo, porque o ZIP mudou de nome) é falha
de descoberta, não ausência: o `sync` direto a conta como erro `descoberta:<dataset>:<trimestre>`
(saída 3 se algo baixou, 1 se nada baixou) e o `check` grava, no plano, um item
`skip-unavailable` com motivo `listing-error` (o `check` sai 0; o `sync --from-plan` do
host, `quantilica-cli` 0.30.1 ou mais novo, conta o item como erro). Listagem da raiz
que falha, trimestre sem listagem e dataset com mais de um arquivo no trimestre ficam em
WARNING, com a causa e os nomes.

## Documentação dos dados

O que cada dataset contém, de onde vem, como chega ao lake e os cuidados de uso: [docs/README.md](docs/README.md).

## Licença

Distribuído sob licença MIT. Consulte [LICENSE](LICENSE) para mais detalhes.
