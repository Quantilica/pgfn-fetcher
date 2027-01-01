# Changelog

Todas as alterações notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [0.7.0] - 2027-01-01

### Alterado

- **`sync --dry-run` e `pipeline --dry-run` passam a sair com erro quando a listagem da fonte falha, no todo ou em parte.** O resumo (e o `--summary-json`) conta e lista as falhas, com `status` `failed`. Antes, a falha parcial terminava com código 0. O `sync`, o `check` e o `list` mantêm os códigos de saída, os itens baixados e os pedidos à fonte.
- Cada falha de descoberta passa a gerar também uma linha de erro no log, escrita pela `quantilica-cli`.
- A coleta de falhas de descoberta passa a usar o gancho do host; o plugin exige `quantilica-cli>=0.39.0` (com uma versão anterior à 0.38.1, que não tem o gancho, o host avisa da falha ao carregar o plugin e o comando deste coletor não aparece).

## [0.6.2] - 2027-01-01

### Alterado

- A leitura dos CSVs de dentro do ZIP e a sua transcodificação para UTF-8 passa a vir do `quantilica-analytics`; o que chega ao lake não muda. O extra `analysis` passa a exigir `quantilica-analytics>=0.32.0`.

## [0.6.1] - 2027-01-01

### Alterado

- **O que era cópia local passa a vir do `quantilica-core` e do `quantilica-analytics` (kit do fetcher).** `cli.py` usa `load_host_app`/`standalone_main`; o `convert` do plugin vem de `lazy_lake_convert`; `contrato()` e a mensagem de erro em uma linha usam `load_packaged_contract` e `one_line` do `quantilica-analytics`; a `DatasetEntry` e o `GroupInfo` partem de `quantilica.core.catalog`. Os testes de molde (identidade, CLI autônoma, `convert` sem o extra e documentação) viram uma classe de `quantilica.core.testing`; o que é próprio da fonte continua nos testes daqui. Nada muda na saída dos comandos; a CLI autônoma deixa de alterar `sys.argv`. Os pisos sobem para `quantilica-core>=0.45.0` e `quantilica-analytics>=0.25.0`.

### Removido

- Auxiliares de catálogo sem chamador no módulo interno `_catalog_base` (`static_dataset` e `annual_datasets`). O catálogo não muda.

## [0.6.0] - 2026-12-28

### Adicionado

- **Contrato de colunas por dataset** (`src/pgfn_fetcher/contratos/<dataset_id>.columns.toml`, empacotado com o fetcher e lido por `pgfn_fetcher.lake.contrato()`): nomes descritivos, nome na fonte (com as duas eras da coluna de UF), tipo, formato, descrição e unidade de cada coluna de `sida`, `previdenciario` e `fgts`. A tabela Variáveis das páginas em `docs/datasets/` passa a derivar dele.

### Alterado

- A coluna de UF da outra era (`sigla_uf_devedor` até 2022-T3, `sigla_uf_unidade_responsavel` desde 2022-T4) deixa de ser gravada como coluna nula: fica fora do Parquet e listada em `quantilica.missing_columns` no rodapé (comportamento do `quantilica-analytics` 0.24.0, piso do extra `analysis`). Os Parquets de eras diferentes passam a ter colunas diferentes; leia com união por nome.
- **BREAKING (para quem lê o lake): o Parquet passa a ser tipado e os nomes de várias colunas mudam** (`contract_version` 2, `quantilica.schema_version` 2). `data_inscricao` vira `date`, `valor_consolidado` vira `decimal(18,2)` (era `double`) e `indicador_ajuizado` vira a coluna lógica `foi_ajuizada`. Renomeadas: `cpf_cnpj` → `cpf_cnpj_devedor`, `uf_unidade_responsavel` → `sigla_uf_unidade_responsavel`, `uf_devedor` → `sigla_uf_devedor`, `unidade_responsavel` → `nome_unidade_responsavel`, `regiao_pgfn` → `codigo_regiao_pgfn` e, no `fgts`, `entidade_responsavel` → `nome_entidade_responsavel` e `unidade_inscricao` → `nome_unidade_inscricao`. Um lake gerado por versões anteriores precisa ser reconstruído (`convert --force` não basta: misturaria colunas antigas e novas).
- `valor_consolidado` ilegível deixa de virar nulo em silêncio: acima de 0,1% das linhas do arquivo a conversão falha, com a coluna na mensagem; abaixo disso o valor vira nulo e a contagem fica em `quantilica.cast_nulls`. Um valor com vírgula decimal (a fonte usa ponto) conta como falha, em vez de ser trocado por ponto.
- Uma coluna do CSV que o contrato não declara faz a conversão do arquivo falhar, com o nome da coluna na mensagem; antes ela era gravada como texto.
- O conteúdo do CSV chega ao motor com o cabeçalho cru e sem as colunas `ano` e `trimestre` (que já eram chaves de partição); `cnpj_basico` passa a reconhecer também o CNPJ alfanumérico (14 posições com letras) depois de tirar a pontuação.
- O extra `analysis` passa a depender de um `quantilica-analytics` (e de um `quantilica-core`) com contrato de colunas tipado (`DataContract.from_toml`, `SCHEMA_VERSION`): os pisos são `quantilica-analytics>=0.24.0` (era 0.15.0) e `quantilica-core>=0.38.0` (era 0.19.0).
- A mensagem de erro de conversão de um arquivo passa a ficar em uma linha, com a coluna que falhou e os exemplos do motor.
- O índice próprio do pacote passa a vir antes do PyPI na resolução do `uv`: o que o índice hospeda vem só dele (um homônimo registrado no PyPI não é escolhido) e o que ele não hospeda cai no PyPI.
- Publicação: a tag precisa ser a versão do `pyproject.toml` e a suíte (matriz completa, `pyright` bloqueante) tem de passar antes de compilar e publicar.
- CI: o push e o PR rodam Python 3.12 e 3.14 (a matriz completa, com o 3.13, fica na tag e no agendamento); o `ruff` ganha teto de complexidade (o código que já passava do limite fica listado e a lista só diminui); os hooks de `pre-commit` e `pre-push` usam o `ruff` já instalado, sem `uv run`.
- README e `docs/README.md` descrevem o Parquet tipado e o contrato de colunas.

### Corrigido

- `lake`: o tratador de bytes que o cp1252 deixa indefinidos (0x81, 0x8D, 0x8F, 0x90, 0x9D) nunca valia, porque o CPython reporta esse erro como `charmap`; um CSV com um desses bytes virava erro de conversão em vez de passar o byte como o caractere C1 de mesmo código.

## [0.5.0] - 2026-12-16

### Adicionado

- Regra de renomeação do bruto (`pgfn_fetcher.renomeacoes.renomear`, ponto de entrada `quantilica.renomeacoes`): mapeia `pgfn/<dataset>/<dataset>_AAAA-T0N@<carimbo>.zip` para `pgfn/<dataset>/<dataset>_AAAA-TN@<carimbo>.zip` em `sida`, `previdenciario` e `fgts`. Só o token do trimestre muda; o slug e o carimbo ficam, o sidecar `.manifest.json` acompanha o arquivo e o nome que já está na convenção não muda. Token antigo fora do padrão é recusado (`ValueError`). Testada com nomes reais.

### Alterado

- **Quebra:** o arquivo bruto do trimestre passa de `AAAA-T01` a `AAAA-T1`, sem zero à esquerda, como a norma do identificador já definia (a versão sobe para 0.5.0 por causa disso). Quem faz glob pelo nome antigo (`*_T01@*`) precisa ajustar; o conteúdo e o carimbo não mudam. O bruto gravado com o nome antigo é migrado pela regra de renomeação acima, e o `lake` lê os dois nomes (`T1` e `T01`).

### Corrigido

- O piso do `polars` do extra `analysis` sobe de `>=1.0.0` para `>=1.30.0`, a menor versão com a qual a suíte passa: o conversor lê o CSV com `scan_csv(infer_schema=False)`, que as versões anteriores não aceitam.

## [0.4.0] - 2026-11-28

### Adicionado

- `catalog`: `DiscoveryFailure`, `DiscoveryReport.failures`/`ambiguous_files`/`root_error` e `group_failures(dataset)`.
- `lake`: `DATASET_DESCONHECIDO`, valor que `_match_pgfn_dataset` devolve para nome que não casa com dataset.

### Corrigido

- `catalog`/`plugin`: trimestre cujo ZIP de um dataset some da listagem (nome trocado) deixa de sair do catálogo em silêncio. O `DiscoveryReport` já contava `missing`, mas ninguém o lia: agora é falha de descoberta. No `sync`, cada falha é um erro `descoberta:<dataset>:<trimestre>` no resultado e no `--summary-json` (saída 3 se algo baixou, 1 se nada baixou; os demais trimestres seguem). No `check`, vira um item `skip-unavailable` com motivo `listing-error` (causa em `entry["error"]` e `entry["error_class"]`), o `check` sai 0 e grava o plano dos demais; o `sync --from-plan` (`quantilica-cli` 0.30.1) conta o item como erro. Só o `check` tolera; os avisos em WARNING listam os itens.
- `catalog`: dataset com mais de um arquivo no trimestre agora avisa em WARNING quais são os arquivos e que usa o primeiro em ordem alfabética.
- `catalog`/`client`: `discover_trimesters` não engole mais a exceção da raiz (devolvia `[]`, igual a "sem trimestres"). A descoberta registra a causa (`root_error`) e avisa em WARNING que usa o catálogo aritmético de reserva, que não confere o que a fonte publica (arquivo renomeado só aparece como 404 no download). Trimestres sem listagem (nome fixo) também entram num aviso único. O catálogo de reserva continua sendo usado.
- `client`: `PgfnClient.download_file` chamava `download_with_manifest` com `manifest_path=` e sem `source_id`, `dataset_id` e `producer` (`TypeError` em qualquer chamada real; o teste mockava o método do core). Agora recebe `dataset_id` (obrigatório), `source_id="pgfn"`, `producer="pgfn-fetcher"`, `force` e `expected_format` (por padrão, o da extensão do destino, de modo que página de erro com HTTP 200 não vira arquivo) e devolve o `Path` baixado, como o core, em vez de um manifesto. Testada com o `download_with_manifest` real sobre transporte simulado. Nada no monorepo a chamava.
- `client`: o cliente da descoberta deixa de ser um `HttpClient` próprio e passa a ser o cliente padrão do host, que respeita `QUANTILICA_HTTP_*`, `QUANTILICA_SSL_VERIFY` e o bundle de CA. Sem o host instalado, cai num cliente do core com a verificação TLS lida do ambiente.
- `lake`: `_match_pgfn_dataset` devolvia `sida` para qualquer nome desconhecido, e o conversor gravava esse bruto no dataset errado. Agora devolve `desconhecido` e o `convert` registra um erro (`ConvertResult.errors`, o host sai 1) e um log ERROR com o nome, sem converter o arquivo. O sidecar `.manifest.json` é ignorado antes da classificação. O nome `*Nao_Previdenciario*` também deixa de cair em `previdenciario` (a checagem do SIDA passa a vir antes).

### Alterado

- Dependência de desenvolvimento: `quantilica-cli>=0.30.1`.

## [0.3.1] - 2026-11-19

### Adicionado

- Testes: identidade do registro conferida.

### Alterado

- CI e infraestrutura alinhados ao template (fetcher-template v0.2.1).

### Corrigido

- `lake`: o build sem mudança não abre mais o ZIP do bruto. A conversão declara ao lake, antes da primeira gravação, todas as saídas do bruto (`origin_outputs`: uma por membro CSV com dados) e o build só pula o bruto quando `LakeWriter.origin_complete` confirma, pelos rodapés e pelo sidecar, que todas existem com o sha256 atual (e que a partição do nome não mudou); `skipped` conta as saídas. Uma conversão interrompida ou um membro que falhou deixa de virar pulo permanente: o bruto é reaberto e só o que falta é gravado; erros determinísticos de membro seguem aparecendo a cada build. Lake gravado sem a declaração (inclusive o anterior à colisão `PREV_-1`/`PREV_1`) reconverte uma vez. Mesma contagem de `converted`/`skipped`/`errors`; `force` e bruto novo seguem convertendo. Exige `quantilica-analytics>=0.15.0`.
- `lake`: a pré-checagem do build sem mudança (`origin_complete`) deixa de derrubar o `convert` inteiro quando o sidecar não é confiável e o bruto está ilegível (o hash levanta `OSError`/erro de armazenamento). A falha é registrada em log e o bruto segue o caminho completo, que acumula os erros por membro como antes.
- CI: o pyproject declara o PyPI antes do índice Quantilica (`[[tool.uv.index]]`), e o workflow perde `--index` e `--index-strategy`. Com a estratégia padrão `first-index`, o `uv sync` só consulta o índice para o que não está no PyPI (`quantilica-analytics`) e deixa de receber o 503 intermitente que o GitHub Pages devolve a caminhos inexistentes.

## [0.3.0] - 2026-11-14

### Adicionado
- O fetcher declara os fatos da fonte (`FetcherInfo`: id canônico, apelidos, órgão, licença, página e cadência) para o registro de fetchers da Quantilica.

### Alterado
- Requer `quantilica-core>=0.19.0` (e `quantilica-cli>=0.17.0` como host).
- `FetcherInfo.licenca` passa a declarar a licença da fonte: Sem licença declarada; dados públicos pela Lei 12.527/2011 (LAI) e Decreto 8.777/2016.

## [0.2.3] - 2026-11-09

### Corrigido
- `lake` (`previdenciario`): quando o ZIP trazia os membros `PREV_-1` e `PREV_1` (caso de 2026-T3), o lake guardava só o menor e perdia as linhas da região 1 (2.696.362 linhas em vez de 3.397.082). Membros de um mesmo ZIP nunca mais compartilham o mesmo arquivo de saída. Exige reconversão de 2026-T3: apague `previdenciario/ano=2026/trimestre=3/` do lake e converta de novo (só esse trimestre é afetado; os demais não mudam de nome). Só o `--force` não basta, porque o arquivo antigo, de outra chave, ficaria ao lado dos novos e duplicaria linhas.

### Adicionado
- Documentação dos dados em `docs/`, conforme a norma de documentação dos dados: página, dicionário de todas as variáveis e esquema de referência para cada um dos três datasets. Um teste a verifica.

## [0.2.2] - 2026-11-06

### Corrigido
- `lake`: o membro de ZIP só vira CSV de dados se terminar em `.csv`; `~$*`, `md5_*`, `._*` e `__MACOSX/` são ignorados (antes bastava o nome conter `.csv`).

## [0.2.1] - 2026-11-05

### Corrigido

- Lake `previdenciario`: os arquivos publicados (2020-T1 a 2026-T3) estão em cp1252, não em UTF-8, e todos os membros falhavam na conversão (`'utf-8' codec can't decode byte 0xed`). O encoding declarado passa a `cp1252`, como `sida` e `fgts`. Reconverta `previdenciario` com `--force`.

## [0.2.0] - 2026-11-04

### Adicionado
- Catálogo dirigido pela listagem real: `catalog.discover_entries` usa
  `PgfnClient.discover_trimesters` e a listagem de cada trimestre para achar os nomes
  reais (`Nao_Previdenciariozip.zip` em 2022-T4, `Sistema_SIDA.zip` em 2026-T3).
  Listagem de trimestre que falha usa o nome fixo (fallback); arquivo esperado ausente
  não vira entrada (sem 404 diário) e é contado em `DiscoveryReport.missing`.
  `PGFN_DISCOVER=0` desliga a descoberta (testes offline).

### Corrigido
- Lake `sida`: o `Dados_abertos_Sistema_SIDA.zip` de 2026-T3 (sondado por HEAD/Range: 6 membros `arquivo_lai_SIDA_<n>_202609.csv`, cp1252, 13 colunas) traz `CPF_CNPJ` com pontuacao (`84.461.748/0001-81`) e valores com ponto decimal; `cnpj_basico` exigia 14 caracteres e ficava nulo para todos. Agora extrai os 14 digitos. Reconverter `sida` 2026-T3 (e qualquer trimestre com CNPJ formatado) com `--force`.
- Política de frescor volta a F2 (`HEAD_FALLBACK_GET`): `REMOTE_ONLY` (F3, para fontes sem validadores) causava re-download diário de fontes com Last-Modified/ETag, porque descartava o Last-Modified e o nome do arquivo caía em `@hoje`.
- Lake: cada membro de um ZIP vira um arquivo de origem próprio (chave composta
  `zip__membro`). Antes, só o primeiro membro chegava ao lake: o `LakeWriter` tomava os
  seguintes por já convertidos (mesmo `src`/sha256/partição).
- Lake: leitura membro a membro em streaming (sem `ZipFile.read` do membro inteiro) e
  decodificação estrita (`cp1252` para `sida`/`fgts`, `utf-8` para `previdenciario`),
  sem `errors="replace"`: byte inválido vira erro contado. Colunas lidas como texto
  (CNPJ com zero à esquerda não vira inteiro). Período não inferido do nome é erro, não
  mais `2020-T1`. `skipped` passa a contar os membros já convertidos.
- O catálogo para no último trimestre **fechado**: trimestres futuros (ex.: `2026-T4`
  antes da publicação) deixavam de ser agendados e de gerar 404 diário.
- Sem o extra `analysis`, o comando `convert` termina com código 1 e a instrução de instalação (`quantilica install pgfn --extra analysis`), sem traceback.

## [0.1.0] - 2026-11-01

### Adicionado
- Versão inicial do pacote `pgfn-fetcher` (`quantilica pgfn`).
- Suporte a `list`, `check`, `sync` e verificação de frescor via SDK `FetcherApp`.

- Conversor Universal Hive Parquet Lake com `DatasetSpec` em `lake.py`.
