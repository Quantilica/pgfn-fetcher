---
dataset:
  id: previdenciario
  fonte: pgfn
  titulo: Dívida ativa previdenciária
  resumo: Inscrições em dívida ativa da União de natureza previdenciária, com situação, tipo de crédito e valor consolidado, em fotografias trimestrais.
  orgao: Procuradoria-Geral da Fazenda Nacional (PGFN)
  pagina_oficial: https://dadosabertos.pgfn.gov.br
  licenca: "Não informada pela fonte: o diretório de dados abertos da PGFN não traz licença nem termo de uso (conferido em 2026-11-09)."
  periodicidade: trimestral; cada arquivo é a fotografia do estoque no fim do trimestre
  cobertura: {inicio: 2020-01, fim: em-curso}
  unidade: uma inscrição em dívida ativa previdenciária de um devedor, numa fotografia trimestral
  granularidade: {espacial: "UF do devedor (até 2022-T3, UF da unidade responsável)", temporal: trimestre}
  formato_bruto: ZIP com vários CSVs, separador ponto e vírgula, Windows-1252, cabeçalho na primeira linha, valores com ponto decimal; até 2022-T3 um CSV por UF, desde 2022-T4 um CSV por região da PGFN
  lake: {estado: convertido, particoes: [ano, trimestre], chave: [ano, trimestre, cpf_cnpj_devedor, numero_inscricao], colunas: 16}
  unidades_de_medida:
    valor_consolidado: R$
  dados_pessoais:
    - {coluna: cpf_cnpj_devedor, categoria: "CPF mascarado (pessoa física) ou CNPJ (pessoa jurídica)"}
    - {coluna: cnpj_basico, categoria: "raiz do CNPJ (pessoa jurídica)"}
    - {coluna: nome_devedor, categoria: "nome de pessoa física ou razão social"}
    - {coluna: sigla_uf_devedor, categoria: "UF do devedor"}
    - {coluna: sigla_uf_unidade_responsavel, categoria: "UF da unidade da PGFN responsável"}
  eras:
    - {desde: 2022-10, mudanca: "a coluna UF_UNIDADE_RESPONSAVEL passa a se chamar UF_DEVEDOR e os CSVs passam de um por UF a um por região da PGFN"}
  revisado_em: 2026-11-09
  versao_fetcher: 0.2.2
---

# Dívida ativa previdenciária

## Resumo

Inscrições em dívida ativa da União de natureza previdenciária (contribuições à seguridade social), publicadas pela PGFN. Cada linha liga um devedor a uma inscrição, com a situação da cobrança, o tipo de crédito e o valor consolidado.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `pgfn/previdenciario` |
| Órgão | Procuradoria-Geral da Fazenda Nacional (PGFN) |
| Página oficial | https://dadosabertos.pgfn.gov.br |
| Licença | Não informada pela fonte: o diretório de dados abertos da PGFN não traz licença nem termo de uso (conferido em 2026-11-09). |
| Periodicidade | trimestral; cada arquivo é a fotografia do estoque no fim do trimestre |
| Cobertura | 2020-01 a em-curso |
| Unidade (uma linha) | uma inscrição em dívida ativa previdenciária de um devedor, numa fotografia trimestral |
| Granularidade | espacial: UF do devedor (até 2022-T3, UF da unidade responsável); temporal: trimestre |
| Formato bruto | ZIP com vários CSVs, separador ponto e vírgula, Windows-1252, cabeçalho na primeira linha, valores com ponto decimal; até 2022-T3 um CSV por UF, desde 2022-T4 um CSV por região da PGFN |
| Estado no lake | convertido |
| Partições | `ano`, `trimestre` |
| Chave | `ano`, `trimestre`, `cpf_cnpj_devedor`, `numero_inscricao` |
| Colunas | 16 |
| Unidades de medida | `valor_consolidado`: R$ |
| Dados pessoais | `cpf_cnpj_devedor` (CPF mascarado (pessoa física) ou CNPJ (pessoa jurídica)); `cnpj_basico` (raiz do CNPJ (pessoa jurídica)); `nome_devedor` (nome de pessoa física ou razão social); `sigla_uf_devedor` (UF do devedor); `sigla_uf_unidade_responsavel` (UF da unidade da PGFN responsável) |
| Eras | 2022-10: a coluna UF_UNIDADE_RESPONSAVEL passa a se chamar UF_DEVEDOR e os CSVs passam de um por UF a um por região da PGFN |
| Revisado em | 2026-11-09 |
| Versão do fetcher | 0.2.2 |

## Origem e coleta

- O fetcher baixa `Dados_abertos_Previdenciario.zip` de cada pasta trimestral do diretório de dados abertos da PGFN.
- No bruto, o arquivo se chama `previdenciario/previdenciario_<ano>-T<NN>@AAAAMMDD.zip`, em que o sufixo é a data da coleta.
- Dentro do ZIP há CSVs `arquivo_lai_PREV_<UF ou região>_<AAAAMM>.csv`. O ZIP de 2022-T4 traz também uma pasta `nao-PREV/` sem arquivos de dados, que o fetcher ignora.
- Conferido em 2026-11-09 pela listagem do bruto: 27 trimestres, de 2020-T1 a 2026-T3.

## Conteúdo

- Uma linha por inscrição e devedor. Nas fotografias examinadas todos os devedores são `Principal` e o número de inscrição não se repete (2020-T1: 5.059.821 linhas; 2026-T3: 3.397.082 linhas nos CSVs e 2.696.362 no lake, veja os cuidados de uso).
- `tipo_credito` mostra, em 2026-T3, a classe do crédito: `OUTROS` em quase todas as linhas, e poucas de `CONTRIBUICAO NAO REPASSADA`, `AFERICAO INDIRETA`, `SOLIDARIEDADE`, `SUCUMBENCIA`, `ARREMATACAO`, `Não Informado` e `RECLAMATORIA TRABALHISTA - JUST.TRABALHO`.
- O conjunto previdenciário não tem as colunas `receita_principal`, `nome_entidade_responsavel` e `nome_unidade_inscricao` dos outros dois.

## Variáveis

A fonte não publica dicionário. As descrições abaixo vêm dos nomes das colunas e dos valores observados em 2020-T1, 2022-T4 (só o cabeçalho) e 2026-T3.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `cpf_cnpj_devedor` | `CPF_CNPJ` | texto | CPF ou CNPJ do devedor, como a fonte publica, sem máscara nem separação no lake: o CNPJ vem formatado (99.999.999/9999-99, 18 caracteres) e o CPF vem mascarado (XXX999.999XX, 12 caracteres), de modo que a coluna mistura os dois formatos. Para a raiz do CNPJ use cnpj_basico. | — | 2020-T1 a 2026-T3 |
| `tipo_pessoa` | `TIPO_PESSOA` | texto | Natureza do devedor: Pessoa física ou Pessoa jurídica. | — | 2020-T1 a 2026-T3 |
| `tipo_devedor` | `TIPO_DEVEDOR` | texto | Papel do devedor na inscrição; nas fotografias publicadas todos são Principal. | — | 2020-T1 a 2026-T3 |
| `nome_devedor` | `NOME_DEVEDOR` | texto | Nome da pessoa física ou razão social da pessoa jurídica, como a fonte publica. | — | 2020-T1 a 2026-T3 |
| `sigla_uf_unidade_responsavel` | `UF_UNIDADE_RESPONSAVEL` | texto | UF da unidade responsável pela inscrição, só nos trimestres até 2022-T3 (nula nos demais); a fonte usa NA quando não há UF. | — | 2020-T1 a 2022-T3 |
| `sigla_uf_devedor` | `UF_DEVEDOR` | texto | UF do devedor, só nos trimestres desde 2022-T4 (nula nos anteriores); a fonte usa Si quando não há informação. Não é a UF da unidade responsável. | — | 2022-T4 a 2026-T3 |
| `nome_unidade_responsavel` | `UNIDADE_RESPONSAVEL` | texto | Nome da unidade responsável pela inscrição, como a fonte publica (em geral o nome de uma UF ou uma região da PGFN, como 3ª REGIÃO). | — | 2020-T1 a 2026-T3 |
| `numero_inscricao` | `NUMERO_INSCRICAO` | texto | Número da inscrição em dívida ativa, como texto para preservar zeros à esquerda e prefixos de letras. | — | 2020-T1 a 2026-T3 |
| `tipo_situacao_inscricao` | `TIPO_SITUACAO_INSCRICAO` | texto | Grupo da situação da inscrição (por exemplo, Em cobrança, Benefício Fiscal, Garantia). | — | 2020-T1 a 2026-T3 |
| `situacao_inscricao` | `SITUACAO_INSCRICAO` | texto | Situação detalhada da inscrição (por exemplo, INSCRITA, AJUIZADA, ATIVA AJUIZADA); a lista muda entre trimestres. | — | 2020-T1 a 2026-T3 |
| `tipo_credito` | `TIPO_CREDITO` | texto | Tipo do crédito previdenciário da inscrição, como a fonte publica. | — | 2020-T1 a 2026-T3 |
| `data_inscricao` | `DATA_INSCRICAO` | data | Data da inscrição em dívida ativa. | — | 2020-T1 a 2026-T3 |
| `foi_ajuizada` | `INDICADOR_AJUIZADO` | lógico | Indica se a cobrança da inscrição foi ajuizada (SIM) ou não (NAO). | — | 2020-T1 a 2026-T3 |
| `valor_consolidado` | `VALOR_CONSOLIDADO` | decimal | Valor consolidado da inscrição na data da fotografia, em reais, com duas casas decimais. | R$ | 2020-T1 a 2026-T3 |
| `cnpj_basico` | `cnpj_basico` | texto | Raiz de oito dígitos do CNPJ, derivada de cpf_cnpj_devedor pelo conversor (não existe no arquivo da fonte); nula para pessoa física, cujo CPF vem mascarado. | — | 2020-T1 a 2026-T3 |
| `codigo_regiao_pgfn` | `codigo_regiao_pgfn` | texto | Código tirado do nome do CSV dentro do ZIP da fonte (não existe no conteúdo do arquivo): número da região da PGFN (1 a 6), -9 ou NA. Não é confiável como região: nos CSVs por UF anteriores a 2022-T4 quase todos recebem 1. | — | 2020-T1 a 2026-T3 |

## No lake

- Dataset `pgfn/previdenciario`, particionado por `ano` e `trimestre`; um Parquet por CSV do ZIP.
- O Parquet é tipado e os nomes das colunas vêm do contrato de colunas do fetcher (`contratos/previdenciario.columns.toml`), que também guarda o nome de cada coluna na fonte. `data_inscricao` é `date`, `valor_consolidado` é `decimal(18,2)` (exato, com ponto decimal na fonte), `foi_ajuizada` é lógica (`SIM`/`NAO`) e o resto é texto. Uma coluna nova na fonte faz a conversão do arquivo falhar até o contrato declará-la; um valor que não converte derruba o arquivo quando passa de 0,1% das linhas.
- `cpf_cnpj_devedor` fica como a fonte publica, sem máscara nem separação: o CNPJ vem formatado (`99.999.999/9999-99`, 18 caracteres) e o CPF mascarado (`XXX999.999XX`, 12 caracteres), na mesma coluna.
- O texto é decodificado de Windows-1252 para UTF-8; os poucos bytes que o Windows-1252 deixa indefinidos viram o caractere de controle de mesmo código, sem perda.
- Cada arquivo traz as duas colunas de UF; a que não existe na era do arquivo não é gravada e fica em `quantilica.missing_columns` no rodapé.
- `cnpj_basico` é acrescentada: os oito primeiros caracteres do CNPJ, quando o documento tem 14 posições depois de tirar a pontuação; CPF mascarado fica sem ela.
- `codigo_regiao_pgfn` é acrescentada a partir do nome do CSV.
- CSVs só com cabeçalho são ignorados.
- Nomes das versões anteriores do lake (texto): `cpf_cnpj` → `cpf_cnpj_devedor`, `uf_unidade_responsavel` → `sigla_uf_unidade_responsavel`, `uf_devedor` → `sigla_uf_devedor`, `unidade_responsavel` → `nome_unidade_responsavel`, `indicador_ajuizado` → `foi_ajuizada`, `regiao_pgfn` → `codigo_regiao_pgfn`. As demais colunas mantêm o nome, e `valor_consolidado` era `double`, `data_inscricao` e `indicador_ajuizado` eram texto.

## Cuidados de uso

- **Lake de 2026-T3 gerado pela versão 0.2.2 ou anterior perde linhas.** O ZIP de 2026-T3 traz os CSVs `PREV_-1` (1 linha) e `PREV_1` (700.720 linhas). Até a versão 0.2.2 os dois viravam o mesmo arquivo Parquet e o de uma linha sobrescrevia o outro (a região 1 inteira sumia): o lake tinha 2.696.362 linhas, e os CSVs têm 3.397.082 (conferido em 2026-11-09). A partir da versão 0.2.3 cada CSV do ZIP tem seu próprio arquivo. Para corrigir um lake antigo, apague `previdenciario/ano=2026/trimestre=3/` e converta de novo; só `--force` não basta, porque o arquivo antigo ficaria ao lado dos novos e duplicaria linhas.
- **Fotografias, não fluxo.** Cada trimestre é o estoque inteiro; compare estoques entre trimestres e não some trimestres.
- **Data de preenchimento.** `data_inscricao` vale `01/01/1000` em 7.350 linhas de 2020-T1 e 2.719 de 2026-T3, provavelmente por ausência da data; a fonte não explica.
- **`codigo_regiao_pgfn` não é confiável como região.** Os arquivos por UF (2020-T1) recebem todos o valor `1`; desde 2022-T4 o valor é o número do CSV. Em 2026-T3 aparece o valor `-1`, que a fonte não explica.
- **Duas colunas de UF**, conforme a era (`sigla_uf_unidade_responsavel` até 2022-T3 e `sigla_uf_devedor` desde 2022-T4; veja `sida`); não as una sem decidir o significado.
- **CPF e CNPJ na mesma coluna.** `cpf_cnpj_devedor` mistura o CNPJ formatado (18 caracteres) e o CPF mascarado (12 caracteres).
- **Pessoa física:** o nome do devedor vem completo mesmo com o CPF mascarado; trate-o como dado pessoal.
- **Valores por pessoa jurídica** estão no CNPJ completo; use `cnpj_basico` para agrupar por empresa.

## Exemplos

Valor consolidado por tipo de crédito e situação (grupo), em R$ milhões, no trimestre de 2020-T1, que não sofre a perda de linhas de 2026-T3:

```python
import duckdb

duckdb.sql("""
    SELECT tipo_credito, tipo_situacao_inscricao,
           count(*) AS inscricoes,
           round(sum(valor_consolidado) / 1e6, 1) AS valor_mi
    FROM read_parquet('lake/pgfn/previdenciario/**/*.parquet', hive_partitioning = true, union_by_name = true)
    WHERE ano = 2020 AND trimestre = 1
    GROUP BY ALL
    ORDER BY valor_mi DESC
""").show()
```

## Referências

- Diretório de dados abertos da PGFN: https://dadosabertos.pgfn.gov.br
