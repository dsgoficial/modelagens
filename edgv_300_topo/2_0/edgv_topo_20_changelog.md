# EDGV Topo 2.0 — Changelog de modelagem (1.4 → 2.0)

Mudanças no schema de dados entre EDGV Topo 1.4 e EDGV Topo 2.0. Apenas modelagem (tabelas, colunas, domínios, constraints).

## Convenção de revisão

Vale para toda revisão publicada depois da 1.0.0. O motor de versionamento do SAP 3.0 recusa revisão destrutiva sem roteiro, e quem publica a EDGV escreve o roteiro junto com a revisão.

1. **Uma versão, um master.** Mudou o master depois de publicado, troque `versao`: o motor recusa rótulo igual com modelo diferente (`label_reused`).
2. **Gere o roteiro** a partir dos dois masters: `python schema/scripts/gerar_roteiro.py --de <commit da versão anterior>:schema/master_file_topo_20.json --para schema/master_file_topo_20.json --autor <login>`. O gerador classifica cada diferença em aditiva ou destrutiva, imprime o resumo e grava `schema/migracoes/<de>_<para>.json` quando há passo destrutivo. Ele nunca sobrescreve um roteiro que já existe.
3. **Decida cada passo com `todo`.** Escreva a decisão (o destino de cada código, o motivo da perda, a disposição da classe, o renome confirmado ou trocado por `remove_field`) e apague o `todo`. O gerador deixa o campo da decisão de fora, então apagar só o `todo` não completa o roteiro.
4. **Complete o que o master não mostra.** A coluna que a extensão SQL acrescenta por laço não está no master (as nove de qualidade até a 1.0.0, as seis de autoria até a 0.19.0): o gerador só avisa que a extensão mudou, e o passo se escreve à mão. Dado existente que recebe valor diferente do DEFAULT (o `simb_ponto` da 0.16.0 recebeu 2) pede `add_field` com o `initial`. A autoridade é a simulação da publicação no SAP 3.0, que devolve `script_missing` com o esqueleto do que falta.
5. **Valide** com `python schema/scripts/gerar_roteiro.py --validar schema/migracoes/<de>_<para>.json --de <...> --para <...>` até sair "Roteiro completo.". O esquema é `schema/scripts/dsg-migration-1.schema.json`.
6. **Cite no changelog.** A seção da revisão fecha com a linha que o gerador imprime: `Roteiro: migracoes/<de>_<para>.json (N passos destrutivos)` ou `Roteiro: nenhum (aditiva)`.
7. **Publique as duas cópias no mesmo lançamento**: `schema/migracoes/` aqui e `edgv_300_topo/2_0/migracoes/` no repositório modelagens, de onde o servidor do SAP 3.0 lê o roteiro pela chave `MODELAGENS_DIR`. Roteiro publicado não se edita; a correção vai na revisão seguinte.

O `migracoes/0.19.0_0.20.0.json` é retroativo: a 0.20.0 saiu sem roteiro, e ele foi escrito em 2026-12-12 como prova do motor.

---

## 1. Novos atributos em tabelas existentes

### 1.1 Atributos com domínio (NOT NULL, DEFAULT 9999, FK)

#### `llp_limite_legal_l` (+1 coluna)

| Coluna | Tipo | FK | Descrição |
|--------|------|----|-----------|
| `em_litigio` | smallint | `dominios.booleano` | Fronteira disputada |


### 1.2 Atributos numéricos (nullable, sem FK)

#### `elemnat_ponto_cotado_p` (+1 coluna)

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `rank_zoom` | smallint | Rank de proeminência por grade para filtrar por zoom (1 = mais proeminente); calculado offline, à la `ordem_strahler` da drenagem |

#### `infra_elemento_viario_l` (+4 colunas)

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `carga_suport_maxima` | real | Tonelagem máxima suportada |
| `gabarito_vertical` | real | Altura livre em metros (túnel, passagem sob viaduto) |
| `largura` | real | Largura da plataforma/estrutura em metros |
| `vao_livre` | real | Comprimento do maior vão de ponte em metros |

#### `infra_via_deslocamento_l` (+4 colunas)

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `carga_suport_maxima` | real | Tonelagem máxima suportada (ponte/viaduto) |
| `gabarito_vertical` | real | Altura livre em metros (túnel, passagem sob viaduto) |
| `largura` | real | Largura da plataforma em metros |
| `vao_livre` | real | Comprimento do maior vão de ponte em metros |

#### `infra_ferrovia_l` (+4 colunas)

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `carga_suport_maxima` | real | Tonelagem máxima suportada (ponte/viaduto ferroviário) |
| `gabarito_vertical` | real | Altura livre em metros (túnel ferroviário) |
| `largura` | real | Largura da plataforma ferroviária em metros |
| `vao_livre` | real | Comprimento do maior vão de ponte em metros |

#### `elemnat_trecho_drenagem_l` (+2 colunas)

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `ordem_strahler` | smallint | Ordem de Strahler (hierarquia da rede de drenagem) |
| `largura` | real | Largura do curso d'água em metros |

#### `constr_edificacao_a`, `constr_edificacao_p`, `constr_deposito_a`, `constr_deposito_p` (+3 colunas cada)

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `altura` | real | Altura acima do solo em metros |
| `pavimentos` | smallint | Número de pavimentos |
| `endereco` | varchar(255) | Endereço textual livre |

#### `edicao_texto_generico_p`, `_l` (+2 colunas cada)

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `id_feicao_origem` | uuid | `id` da feição que originou o texto. Referência polimórfica (sem FK, nullable): a feição pode estar em qualquer tabela `edgv` e o texto livre pode não apontar para nenhuma |
| `classe_feicao_origem` | varchar(255) | Classe (tabela) da feição de origem; junto com `id_feicao_origem`, rastreia o texto genérico de volta à feição que o originou |

### 1.3 Atributos removidos

#### `elemnat_toponimo_fisiografico_natural_l` (−2 colunas)

| Coluna | Tipo | Motivo |
|--------|------|--------|
| `label_x` | real | Removidas — posicionamento de label tratado por edição cartográfica, não pelo modelo |
| `label_y` | real | Removidas — posicionamento de label tratado por edição cartográfica, não pelo modelo|

#### `cobter_area_edificada_a` (−1 coluna)

| Coluna | Tipo | Motivo |
|--------|------|--------|
| `nome` | varchar(255) | Removida — área edificada não é entidade nomeada |

### 1.3 Rev 0.13.0 (2026-07-10)

Aporte do cruzamento com a ET-EDGV SPU 4.0 (ver `analysis/comparativo_edgvspu40_topo20.md`). Traz o calado da hidrovia (parte do gap 3.0 A1), por valor de logística fluvial e mobilidade anfíbia. A navegabilidade não entra como atributo: um trecho hidroviário é, por definição, navegável (o `cod_iso` do limite legal está documentado na seção 2, na classe `llp_limite_legal_a`).

| Tabela | Coluna | Tipo | FK / domínio | Descrição |
|--------|--------|------|--------------|-----------|
| `infra_trecho_hidroviario_l` | `calado_max_seca` | real | — | Calado máximo na seca em metros (EDGV 3.0 `caladomaxseca`) |

### 1.4 Rev 0.16.0 (2026-08-04) — `simb_ponto` restaurado

A Topo 1.4 tinha `simb_ponto` em `infra_pista_pouso_l` e `infra_pista_pouso_a`. A coluna sumiu da Topo 2.0 sem entrada de remoção e sem justificativa: foi perda silenciosa, não decisão. Esta revisão a repõe com a mesma definição da 1.4.

| Tabela | Coluna | Tipo | FK / domínio | Descrição |
|--------|--------|------|--------------|-----------|
| `infra_pista_pouso_l` | `simb_ponto` | smallint | `dominios.booleano` | Desenhar a pista por símbolo de ponto, não pelo traçado real |
| `infra_pista_pouso_a` | `simb_ponto` | smallint | `dominios.booleano` | Idem, na pista de área |

`infra_pista_pouso_p` NÃO recebe a coluna: o ponto já é o próprio símbolo.

Por que importa: os estilos QML do `ferramentas_edicao` (`map/` e `mapEdition/`, produto topoMap) separam as regras da pista por `simb_ponto in (1)` e `simb_ponto in (2)`. Sem a coluna, nenhuma regra casa e a pista some da carta, sem erro visível. A auditoria de estilos já registrava o defeito (`docs/auditoria_estilos_topomap.md`, família B: campo citado que a classe não tem).

Regra de valor: `1` (Sim) troca o traçado pelo símbolo de ponto, decisão de edição folha a folha; `2` (Não) desenha o traçado real. O DEFAULT do modelo continua `9999`, como em toda coluna com FK de domínio, e `schema/scripts/atualiza_atributos_edicao.sql` grava `2` na carga, junto com `visivel` e `justificativa_txt`.

Propagação: crosswalk da Topo 1.4 volta a ser 1:1 (auto-map de nome); EDGV 3.0, MGCP, MUVD e as bases do IBGE, que não têm o atributo na origem, injetam o default `2`; os tiles não recebem a coluna (`COLUMNS_TO_DROP` em `schema/scripts/config.py`, junto de `simb_rot`).

### 1.5 Rev 0.17.0 (2026-09-19): limites por delimitador e centroide

O limite legal ganha o par delimitador e centroide (tabelas na seção 2), e o delimitador do limite especial ganha `tipo`. As duas classes passam a se construir como as demais áreas estruturadas, pelo algoritmo "Build Polygons From Center Points and Boundaries" do DSGTools, que poligoniza as linhas e dá a cada face o atributo do centroide contido nela.

| Tabela | Coluna | Tipo | FK / domínio | Descrição |
|--------|--------|------|--------------|-----------|
| `delimitador_limite_especial_l` | `tipo` | smallint | `dominios.tipo_limite_especial` | Regime cuja área a linha delimita |

O delimitador das outras classes não tem atributo, e o destas duas tem, porque a poligonização só funciona sobre uma partição plana e nenhum dos dois limites é partição simples.

- **O limite legal é hierárquico.** Cada trecho existe uma vez só em `delimitador_limite_legal_l`, no nível mais alto em que ocorre, de modo que a divisa estadual que é também municipal fica só como estadual. A UF se constrói com as linhas de `tipo IN (1, 2)` e o município com as de `tipo IN (1, 2, 3)`, e sem o `tipo` no delimitador não haveria filtro que separasse os níveis.
- **O limite especial se sobrepõe.** Unidade de conservação sobre terra indígena e APA sobre parque são sobreposição real, e a regra é preservá-la como feições distintas. Numa poligonização única a face comum recebe dois centroides de atributos diferentes, e o DSGTools a reprova ("Polygon with more than one center point with conflicting attributes", `layerHandler.py`). Com `tipo` no delimitador a construção roda por regime, cada rodada com o seu filtro, e a divisa comum a dois regimes entra uma vez em cada.

A sobreposição dentro de um mesmo `tipo`, como uma APA federal sobre uma APA estadual, continua sem construção por este caminho, pois o filtro não as separa, e esses casos seguem por polígono direto em `llp_limite_especial_a`.

A costa e as divisas entre mares moram em `delimitador_massa_dagua_l`, com o centroide em `centroide_massa_dagua_p` tipo 3 (Oceano), como já fazia o `gadm_ibge_to_edgv.py`, e entram na construção do limite legal como camada de restrição. Num banco que tenha também lago e rio em `delimitador_massa_dagua_l`, a restrição passa a ser o polígono já construído `cobter_massa_dagua_a` com `tipo = 3`, porque a linha de água interior partiria o município em faces sem centroide.

`llp_limite_legal_l` continua sendo a linha da carta, com os atributos de edição (`sobreposto`, `em_litigio`, `texto_edicao`), no papel que `edicao_limite_especial_l` tem para o limite especial. Os atributos que não entram na chave da face (`id`, `geocodigo`, `fontes`, metadados de produção) vão na lista "Fields to ignore" do algoritmo; do contrário cada centroide vira um conjunto de atributos próprio.

### 1.6 Rev 0.18.0 (2026-09-29): a linha que já existe marca o limite

O operador deixa de desenhar o limite por cima do rio, da margem, da via, da ferrovia ou da cerca. Ele corrige a linha que já existe no terreno e a marca como limite. Três atributos do domínio `booleano` entram nas cinco classes que delimitam os limites:

| Tabela | Colunas novas (smallint, NOT NULL, FK → `dominios.booleano`, DEFAULT 9999) |
|--------|------|
| `elemnat_trecho_drenagem_l` | `limite_legal`, `limite_especial`, `em_litigio` |
| `delimitador_massa_dagua_l` | `limite_legal`, `limite_especial`, `em_litigio` |
| `infra_via_deslocamento_l` | `limite_legal`, `limite_especial`, `em_litigio` |
| `infra_ferrovia_l` | `limite_legal`, `limite_especial`, `em_litigio` |
| `llp_delimitacao_fisica_l` | `limite_legal`, `limite_especial`, `em_litigio` |

Os delimitadores próprios ficam para a divisa que não é feição no terreno. `delimitador_limite_legal_l` perde o `tipo` e fica só com `em_litigio`, e `delimitador_limite_especial_l` perde o `tipo` que ganhou na 0.17.0 e fica sem atributo. `centroide_limite_legal_p` e `llp_limite_legal_a` ganham `codigo_uf` (varchar(20), nullable).

- **A marca é Sim ou Não, sem nível e sem regime.** O rio que é ao mesmo tempo fronteira, divisa estadual e divisa municipal, e ainda limite de uma unidade de conservação, recebe `limite_legal = 1` e `limite_especial = 1`, uma vez só.
- **O nível do limite legal sai do centroide.** Toda linha de limite legal delimita o município. A UF é a junção dos municípios pelo `codigo_uf` (código IBGE de 2 dígitos no Brasil, `GID_1` do GADM fora dele), com os atributos do centroide de UF que cai dentro dela, e o país é a junção das UFs pelo `cod_iso`. Por isso a UF não precisa de um centroide por município.
- **O limite especial se constrói por regime**, uma passada por `tipo` do centroide, com todo limite especial e todo limite legal como linha. O limite legal delimita sempre o especial, e o contrário nunca. Onde a linha de outro regime ou uma divisa corta a área, entra um centroide a mais, e a construção dissolve as faces vizinhas de centroides iguais. A sobreposição dentro do mesmo `tipo` continua fora deste caminho, como na 0.17.0.
- **A costa** é o `delimitador_massa_dagua_l` marcado com `limite_legal = 1`. Isso substitui a restrição por `cobter_massa_dagua_a` tipo 3 descrita na 0.17.0.
- **`geometria_aproximada` fica só no centroide.** `em_litigio` é do trecho e vai na linha.
- `llp_limite_legal_l` e `edicao_limite_especial_l` não mudam: são a linha da carta, derivada na passagem para a edição.

A junção por `codigo_uf` e a dissolução não existem no algoritmo do DSGTools, e a construção destas classes passa ao motor de topologia 1cgeo/dsg_topology, cujas regras também mudam nesta revisão (fora do DDL):
- a delimitação física passa a delimitar a área edificada, a vegetação e os limites;
- a área sem dados usa o delimitador próprio e as linhas marcadas como limite;
- o terreno sujeito a inundação é a vegetação filtrada por `sujeito_inundacao` = Sim no centroide.

### 1.7 Rev 0.19.0 (2026-09-30): o histórico passa ao DSG Versioning

A base contínua passa a ser versionada pelo DSG Versioning (1cgeo/dsg_versioning), e a extensão deixa de manter o que agora é fato do histórico. A razão é mecânica: trigger que grava usuário e relógio na linha faz dois clones divergirem mesmo quando editam campos diferentes, grava o integrador como autor na aplicação do merge, e a recomputação periódica da escala produz atualizações em massa sem edição humana. Decisão D019 do DSG Versioning.

| Grupo | Campos | Onde passa a morar |
|-------|--------|--------------------|
| Identidade e linhagem | `geocodigo`, divisão, fusão, migração, depreciação | DSG Versioning, num único evento por operação; o `geocodigo` continua na linha, protegido por `preserva_geocodigo()` |
| Autoria e datas de edição | `operador_criacao`, `data_criacao`, `operador_atualizacao`, `data_atualizacao` | Histórico do DSG Versioning; as colunas saem do modelo |
| Afirmações sobre o dado | `fontes`, acurácias, `validacao`, `confirmacao_*`, `data_confirmacao`, `status_ciclo_vida` | Colunas da linha, versionadas e mescladas como qualquer atributo |
| Valores calculados | `confiabilidade`, `escala_maxima_autoritativa` | Funções na leitura: `public.confiabilidade_feicao()` e `public.escala_maxima_autoritativa()` |

- **Saem** as colunas `operador_*`, `data_criacao`, `data_atualizacao`, `confiabilidade` e `escala_maxima_autoritativa`, o trigger `preenche_metadado()`, o trigger `computa_qualidade()`, a rotina `recomputa_escala_idade()`, a tabela `edgv.linhagem_feicao` e o valor 4 (Depreciado) de `dominios.status_ciclo_vida`.
- **Fica** `data_confirmacao`, agora informada por quem confirma: a data da verificação em campo pode ser anterior à edição, e nenhum trigger a preenche.
- **A idade da escala máxima autoritativa passa a contar da `data_confirmacao`**, e não da última edição. Todo limiar do Apêndice C.5 exige confirmação, e corrigir um nome não torna a informação mais atual. Sem `data_confirmacao` a feição não tem escala máxima.
- **`dominios.confiabilidade` fica** como tabela de códigos do valor calculado.
- `linha_derivacao()` deixa de tratar o status 4.
- `escala_minima_derivacao` e `completude_subfase` não mudam.

Banco existente na 0.18.0: aplique o incremento 0.19.0 da seção 8 e reaplique `edgv_topo_20_extension.sql`. O incremento recusa seguir se houver feição com status 4 ou linha em `edgv.linhagem_feicao`, e apaga a autoria e as datas gravadas: numa base viva, leve-as antes para a importação inicial do DSG Versioning.

---

### 1.8 Rev 0.20.0 (2026-09-30): o nível volta à linha, e mais três sobreposições viram atributo

Fecha as quatro sobreposições de linha que o operador ainda desenhava. Em cada uma, a feição que já existe carrega a outra como atributo, e a classe própria fica para o caso puro.

| Caso | Onde passa a morar | Classe que fica para o caso puro |
|------|--------------------|----------------------------------|
| Limite legal sobre drenagem, margem, via, ferrovia ou delimitação física | `limite_legal` com o domínio `tipo_limite_legal`: o nível mais alto da divisa (1 a 4), 97 Não aplicável quando não é limite | `delimitador_limite_legal_l`, que volta a ter `tipo` (1 a 4) e mantém `em_litigio` |
| Hidrovia sobre o eixo da drenagem | `elemnat_trecho_drenagem_l.hidrovia` (booleano), `nome_hidrovia`, `calado_max_seca` | `infra_trecho_hidroviario_l`, em água sem eixo de drenagem (mar, costa, lagoa); sai `situacao_fisica` |
| Via ou ferrovia sobre barragem ou dique | `tipo_elemento_viario` 601 Barragem e 602 Dique; nome em `nome_elemento_viario`, material em `material_construcao_elemento_viario`, que passa a aceitar 23 (Terra) | `infra_barragem_l` e `_a`, com `sobreposto_transportes` de edição |
| Corte ou aterro sob via ou ferrovia | `tipo_elemento_viario` 701 Corte e 702 Aterro | `infra_alteracao_fisiografica_antropica_l` (caixa de empréstimo, corte e aterro fora de via), com `sobreposto_transportes` de edição |

- **O nível do limite legal volta à linha.** A marca Sim ou Não da 0.18.0 obrigava a UF a ser a junção dos municípios pelo `codigo_uf`, e o símbolo da divisa a ser deduzido das faces. Com o nível na linha, a UF é a partição das linhas de nível 1 e 2, o município das de 1 a 3 e o país das de 1, e o rio que é fronteira, divisa estadual e municipal recebe 1, porque os níveis são aninhados. `codigo_uf` e `cod_iso` ficam no centroide para conferir o nível pelas faces dos dois lados e sugeri-lo na carga.
- **`limite_especial` e `em_litigio` não mudam** (booleano), e `delimitador_limite_especial_l` continua sem atributo.
- **A costa** é a margem com `limite_legal` = 1, que fecha país, UF e município; na passagem para a edição, o trecho com oceano do outro lado não se desenha como divisa.
- **A barragem sobre a via delimita a massa d'água.** No motor de topologia, a via e a ferrovia com 601 ou 602 entram nas classes que a barragem delimita (massa d'água, ilha, elemento hidrográfico, área sem dados).
- Na passagem para a edição, a barragem e a alteração fisiográfica saem do trecho marcado com `sobreposto_transportes` = Sim, e a hidrovia sai da drenagem marcada.
- `llp_limite_legal_l` e `_a` passam a aceitar `tipo` de 1 a 7 e `centroide_limite_legal_p` de 1 a 4: o 97 é só da marca na linha.
- As conversões do IBGE (BC25, BC100, BC250) e da Natural Earth deixam de gravar `situacao_fisica` na hidrovia. Levar uma hidrovia de origem para a drenagem pede conflação e não é feito pelos crosswalks.

O incremento não toca autoria, datas nem gatilhos, e aplica-se também sobre um banco ainda na 0.18.0.

### 1.9 Rev 0.20.1 (2026-11-27): erros de digitação nos domínios

Só texto: nenhum código, tabela, coluna ou restrição muda, e os crosswalks casam por código, então nenhuma conversão muda de resultado.

| Domínio | Código | Era | Passa a ser |
|---------|--------|-----|-------------|
| `tipo_edificacao` | 1022 | Ind - Industria de edição, ... | Ind - Indústria de edição, ... |
| `tipo_edificacao` | 1030 | Ind - Fabriação de máquinas ... | Ind - Fabricação de máquinas ... |
| `tipo_edificacao` | 1306 | Pub Civ - Produção ou pequisa pública | Pub Civ - Produção ou pesquisa pública |
| `tipo_edificacao` | 1309 | Pub Civ - Assembléia legislativa | Pub Civ - Assembleia legislativa |
| `tipo_edificacao` | 2430 | Aero - Serviço de Combate à incendios (SCI) | Aero - Serviço de Combate a incêndios (SCI) |
| `tipo_edificacao` | 3002 | Seg – Posto policia militar | Seg – Posto polícia militar |
| `tipo_elemento_hidrografico` | 18 | Recife contiguo | Recife contíguo |
| `tipo_ocupacao_solo` | 204 | Campo/Quadra de pólo | Campo/Quadra de polo |
| `tipo_ocupacao_solo` | 1609 | Estação de rádiosonda | Estação de radiossonda |
| `tipo_ocupacao_solo` | 1601 a 1614 (`filter`) | Ponto de estacão de medição de fenômenos | Ponto de estação de medição de fenômenos |
| `tipo_pto` | 2 | Referëncia de Nível – RN | Referência de Nível – RN |
| `referencial_grav` | 1 | Postdam 1930 | Potsdam 1930 |

Os mesmos erros seguem na Topo 1.4, de onde a 2.0 os herdou, e lá não foram corrigidos (o `estacão` do `filter` também na Topo 1.3 e no multiescala legados). A EDGV 3.0 grafa certo onde tem o valor ("Potsdam 1930", "Radiossonda - RS").

### 1.10 Rev 1.0.0 (2026-12-07, revista em 2026-12-12): a carta ortoimagem na Topo 2.0 e a qualidade fora da feição

A revisão 1.0.0 ainda não foi lançada, e reúne duas mudanças: a carta ortoimagem passa a ser feita na Topo 2.0 (2026-12-07) e o metadado de qualidade sai da feição para o SAP 3.0 (2026-12-12).

#### A carta ortoimagem passa a ser feita na Topo 2.0

A EDGV Orto 3.0 deixa de existir como modelagem (decisão do Chefe da DGEO, 2026-12-07). O CDGV da ortoimagem e a carta ortoimagem passam a usar a Topo 2.0, em linhas de produção próprias, e o corte do produto (via federal e estadual, drenagem e massa d'água com nome e o resto) é aplicado na conversão para o banco de edição, pelo mapa `conversao_pg-edgv-topo20_pg-edgv-topo20-carta-orto.json` do repositório de modelagens. Os nove exclusivos da Orto 3.0 já tinham equivalente na Topo 2.0, separados por `tipo` (`llp_localidade`, `llp_limite_especial`, `edicao_limite_especial_l`), menos dois itens de edição, que entram agora:

- **Nova tabela `edicao_articulacao_imagem_a`** (seção 2): a articulação das imagens que compõem o mosaico da carta, criada à mão na edição. Oito atributos de texto, os mesmos da Orto 2.5 e da 3.0.
- **`cor_buffer` (varchar) e `tamanho_buffer` (real) em `edicao_texto_generico_p` e `_l`**: as ferramentas de rótulo do Ferramentas de Edição (branch `qgis4`) abortam sem eles no produto "Carta Ortoimagem", e os estilos de impressão da carta orto leem `cor_buffer`. Nulos e sem domínio; a carta topográfica não os usa.

#### A qualidade sai da feição (2026-12-12)

A feição passa a ter só geometria, atributos temáticos e `geocodigo` (decisão do Chefe da DGEO, 2026-12-12). O metadado de qualidade passa a ser atestado pela conclusão da atividade no SAP 3.0 (1cgeo/controle_acervo), conforme a configuração da subfase, e não digitado pelo operador; a fonte e a acurácia vêm do insumo da UT ou da carga. O SAP guarda os eventos de qualidade de cada feição pelo `geocodigo` e calcula o estado.

| O que sai | Onde passa a morar |
|-----------|--------------------|
| Colunas `fontes`, `status_ciclo_vida`, `validacao`, `confirmacao_geometria`, `confirmacao_atributos`, `acuracia_planimetrica`, `acuracia_altimetrica`, `data_confirmacao`, `escala_minima_derivacao`, com as FKs | Estado da feição no schema `qualidade` do SAP 3.0; o que a carga de fonte externa sabe vai para `edgv.carga_fonte` e `edgv.proveniencia_feicao` |
| Domínios `status_ciclo_vida`, `tipo_validacao`, `confirmacao_geometria`, `confirmacao_atributos`, `metodo_aquisicao`, `confiabilidade` | Os de nível migram para o SAP 3.0; `metodo_aquisicao` fica só como documentação dos crosswalks |
| Funções `nivel_confirmacao()`, `confiabilidade_feicao()`, `escala_maxima_autoritativa()`, `linha_derivacao()`, `celula_publicavel_inde()` | Schema `qualidade` do SAP 3.0 |
| Tabela `edgv.completude_subfase` da extensão | Classe `aux_completude_subfase_a` do master (abaixo) |

- **Fica `geocodigo`**, com `preserva_geocodigo()`: é a chave com que o SAP liga os eventos à feição.
- **Entram na extensão duas tabelas auxiliares sem geometria**, que não são classe da base e que o SAP lê na importação:
  - `edgv.carga_fonte`: uma linha por carga de fonte externa (`id` UUID gerado no cliente, `nome`, `fonte`, `data_referencia`, `escala_denominador`, `acuracia_planimetrica`, `acuracia_altimetrica`, `validacao`, `confirmacao_geometria`, `confirmacao_atributos`, `licenca`). Os níveis são SMALLINT sem FK, porque o domínio mora no SAP, e nulo quer dizer que a carga não afirma.
  - `edgv.proveniencia_feicao`: uma linha por feição carregada (`classe`, `geocodigo`, `carga_id`, `id_externo`, `atributos_originais` JSONB), PK (`classe`, `geocodigo`, `carga_id`), FK para a carga adiável até o fim da transação.
- **Nova classe `aux_completude_subfase_a`** (polígono da moldura da MI 1:25.000, `mi_25k`, `subfase`, `nivel_completude` com o domínio `nivel_completude`, que ganha o 9999 de todo domínio do master). O `UNIQUE (mi_25k, subfase)` fica na extensão, como `aux_completude_subfase_a_uk`. Saem `data_verificacao` e `operador`, que são fato do histórico, como na 0.19.0. A classe ganha `geocodigo` pelo laço da extensão, como toda classe com geometria.
- **Os carregadores e crosswalks** deixam de gravar `fontes` e as constantes de qualidade na feição. Cada carga grava uma linha em `carga_fonte` e uma em `proveniencia_feicao` por feição (o id na fonte e os atributos originais), e as constantes de qualidade das 19 regras da BC25 passam a ser campos da carga (`metadados.carga` do crosswalk). Como `explode_geom()` divide a multiparte e dá a cada parte um `geocodigo` novo, os carregadores dividem a geometria antes de inserir e ligam a proveniência pelo `geocodigo` devolvido. O tradutor do FME grava a proveniência num arquivo ao lado (`carregar_proveniencia.py` a leva ao banco), e o conversor de modelagens troca o bloco `quality_metadata` pelo `proveniencia`.
- **A reconciliação** da carga do IBGE conta `count(DISTINCT id_externo)` em `edgv.proveniencia_feicao`, e não mais `fontes->id_externo`.
- **Os tiles** deixam de calcular e exportar `confiabilidade`.

#### Incremento

Incremento sobre um banco 0.20.x (a 1.0.0 é a primeira versão estável, e o número salta de 0.21 para 1.0 por decisão do Chefe da DGEO, 2026-12-07). O bloco inteiro, com a saída da qualidade, está na seção 8; abaixo, a parte da carta ortoimagem:

```sql
CREATE TABLE edgv.edicao_articulacao_imagem_a(
	 id uuid NOT NULL DEFAULT uuid_generate_v4(),
	 nome_sensor varchar(255),
	 nome_abrev_sensor varchar(255),
	 data varchar(255),
	 tipo varchar(255),
	 plataforma varchar(255),
	 resolucao varchar(255),
	 bandas varchar(255),
	 nivel_produto varchar(255),
	 observacao varchar(255),
	 geom geometry(MultiPolygon, 4674),
	 CONSTRAINT edicao_articulacao_imagem_a_pk PRIMARY KEY (id)
	 WITH (FILLFACTOR = 80)
);
CREATE INDEX edicao_articulacao_imagem_a_geom ON edgv.edicao_articulacao_imagem_a USING gist (geom);
ALTER TABLE edgv.edicao_articulacao_imagem_a OWNER TO postgres;

ALTER TABLE edgv.edicao_texto_generico_p ADD COLUMN cor_buffer varchar(255), ADD COLUMN tamanho_buffer real;
ALTER TABLE edgv.edicao_texto_generico_l ADD COLUMN cor_buffer varchar(255), ADD COLUMN tamanho_buffer real;

UPDATE public.db_metadata SET dbimplversion = '1.0.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '1.0.0';
```

Depois do incremento, rode de novo a extensão (`edgv_topo_20_extension.sql`): o `geocodigo` e os gatilhos percorrem as tabelas de `geometry_columns` e pegam as tabelas novas, e a seção 8 cria `carga_fonte`, `proveniencia_feicao` e o `UNIQUE` da completude. O incremento apaga as colunas de qualidade gravadas: numa base viva, leve-as antes para a importação do SAP 3.0.

### 1.11 Rev 1.1.0 (2026-12-16): o modelo é só o DDL, sem extensão SQL

A extensão `edgv_topo_20_extension.sql` deixa de existir (decisão do Chefe da DGEO, 2026-12-16). Numa base contínua versionada e editada pelo serviço do SAP 3.0, gatilho que altera a linha faria o estado gravado divergir do conferido, e o que a extensão guardava fora da feição é controle de produção, que mora no SAP. O banco da Topo 2.0 passa a ser só o `edgv_topo_20.sql` gerado do master.

| O que sai | Onde passa a morar |
|-----------|--------------------|
| Gatilho `a_explode_geom` e função `explode_geom()` | O SAP 3.0 divide a geometria multiparte na carga e na edição, com o metadado de qualidade e a linhagem de cada parte corretos |
| Gatilho `b_preserva_geocodigo` e função `preserva_geocodigo()` | A identidade é guardada pelo versionamento (o `geocodigo` é o `dsg_id`, imutável pela guarda do adaptador) |
| Laço que acrescentava `geocodigo` | O próprio DDL: a chave `nome_identidade` do master faz o `mastergen.py` gerar `geocodigo uuid NOT NULL DEFAULT uuid_generate_v4() UNIQUE` logo depois do `id`, em toda classe. O nome da restrição (`<tabela>_geocodigo_key`) é o mesmo |
| `public.layer_styles` e função `estilo()` | `qgis.layer_styles` do banco do SAP 3.0; no clone em GeoPackage, a tabela nativa do QGIS |
| `public.sap_local` | Tabela `sap_campo` dentro do GeoPackage de campo (SAP Operador 4.5.0) |
| `public.aux_track_p` e a visão materializada `public.aux_track_l` | `campo.track` e `campo.track_ponto` do SAP 3.0 |
| `edgv.carga_fonte` e `edgv.proveniencia_feicao` | `qualidade.carga` e `qualidade.proveniencia_feicao` do SAP 3.0, gravadas pela carga que o próprio SAP faz. Não há mais carregador de fora do SAP gravando no banco |
| Classe `aux_completude_subfase_a`, o `UNIQUE (mi_25k, subfase)` e o domínio `nivel_completude` | Completude por MI e subfase no SAP 3.0, que já tem o domínio (`qualidade.nivel_completude`) e a regra de publicação |

- **Nova classe `aux_grid_revisao_a`** (polígono; `rank`, `visited`, `atividade_id`, `unidade_trabalho_id`, `etapa_id`): a grade de revisão, que era `public.aux_grid_revisao_a` da extensão. No `public` e sem `geocodigo` ela nunca entrava no repositório versionado, e o SAP Operador a procura como classe do clone da atividade, filtrada por unidade de trabalho e etapa. Sai `data_atualizacao`, fato do histórico, como na 0.19.0.
- **`hstore`** não é mais pedido pelo modelo: só o `explode_geom()` o usava.

Roteiro: migracoes/1.0.0_1.1.0.json (1 passos destrutivos)

#### Incremento

Incremento sobre um banco 1.0.0 (só há bases de teste da Topo 2.0, e as linhas da completude não migram):

```sql
DO $$DECLARE r record;
BEGIN
    FOR r IN SELECT f_table_name FROM public.geometry_columns WHERE f_table_schema = 'edgv'
    LOOP
        EXECUTE 'DROP TRIGGER IF EXISTS a_explode_geom ON edgv.' || quote_ident(r.f_table_name);
        EXECUTE 'DROP TRIGGER IF EXISTS b_preserva_geocodigo ON edgv.' || quote_ident(r.f_table_name);
    END LOOP;
END$$;
DROP FUNCTION IF EXISTS public.explode_geom();
DROP FUNCTION IF EXISTS public.preserva_geocodigo();
DROP FUNCTION IF EXISTS public.estilo();
DROP EXTENSION IF EXISTS hstore;

DROP TABLE IF EXISTS public.layer_styles;
DROP TABLE IF EXISTS public.sap_local;
DROP MATERIALIZED VIEW IF EXISTS public.aux_track_l;
DROP TABLE IF EXISTS public.aux_track_p;
DROP TABLE IF EXISTS public.aux_grid_revisao_a;
DROP TABLE IF EXISTS edgv.proveniencia_feicao;
DROP TABLE IF EXISTS edgv.carga_fonte;
DROP TABLE IF EXISTS edgv.aux_completude_subfase_a;
DROP TABLE IF EXISTS dominios.nivel_completude;

CREATE TABLE edgv.aux_grid_revisao_a(
	 id uuid NOT NULL DEFAULT uuid_generate_v4(),
	 geocodigo uuid NOT NULL DEFAULT uuid_generate_v4() UNIQUE,
	 rank integer,
	 visited boolean,
	 atividade_id integer,
	 unidade_trabalho_id integer,
	 etapa_id integer,
	 observacao varchar(255),
	 geom geometry(MultiPolygon, 4674),
	 CONSTRAINT aux_grid_revisao_a_pk PRIMARY KEY (id)
	 WITH (FILLFACTOR = 80)
);
CREATE INDEX aux_grid_revisao_a_geom ON edgv.aux_grid_revisao_a USING gist (geom);
ALTER TABLE edgv.aux_grid_revisao_a OWNER TO postgres;

UPDATE public.db_metadata SET dbimplversion = '1.1.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '1.1.0';
```

No banco 1.0.0 o `geocodigo` é a última coluna (a extensão o acrescentava depois da geometria) e no 1.1.0 vem logo depois do `id`; o nome, o tipo, o DEFAULT e a restrição são os mesmos.

## 2. Novas tabelas

### `aux_elemento_viario_p`

Classe AUXILIAR (não cartográfica, categoria `aux`) que absorve a obra de arte viária que a fonte modelou como PONTO.

Na Topo 2.0, `infra_elemento_viario` é LINHA por decisão consciente de modelagem. A consequência, descoberta ao converter o IBGE BC250 em 2026-07-19, é que toda ponte, viaduto, túnel e travessia que uma fonte externa modela como ponto **se perde na conversão**: só na BC250 são 12.890 feições. Esta classe é o estágio intermediário e a fila de trabalho, não um destino final: o lugar definitivo da obra de arte continua sendo os campos inline (`tipo_elemento_viario`, `nome_elemento_viario`, `posicao_pista_elemento_viario`, `material_construcao_elemento_viario`) do trecho de `infra_via_deslocamento` que ela cruza.

O campo `absorvido` é o que impede a classe de virar depósito permanente: nasce falso e a rotina de transferência o marca verdadeiro; o que permanecer falso é fila visível, não perda silenciosa.

Não exige domínio novo: reusa `tipo_elemento_viario`, `material_construcao`, `posicao_pista` e `booleano`.

| Coluna | Tipo | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT uuid_generate_v4() |
| `tipo` | smallint | NOT NULL, FK → `dominios.tipo_elemento_viario`, DEFAULT 9999 |
| `nome` | varchar(255) | nullable |
| `material_construcao` | smallint | nullable, FK → `dominios.material_construcao` |
| `posicao_pista` | smallint | nullable, FK → `dominios.posicao_pista` |
| `absorvido` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 |
| `observacao` | varchar(255) | nullable |
| `geom` | MultiPoint, 4674 | índice GiST |

#### Lacunas do domínio `tipo_elemento_viario` observadas na conversão (2026-07-19)

Registradas aqui como achado, NÃO como mudança aplicada:

- **Não há código genérico de PONTE.** O domínio só oferece 201 móvel, 202 pênsil, 203 fixa, 204 estaiada e 205 flutuante. Uma fonte que diz apenas "ponte", sem o subtipo, não tem código próprio. **CONVENÇÃO ADOTADA (decisão do chefe, 2026-07-19): ponte genérica recebe 203 Ponte fixa**, por ser o caso largamente predominante, em vez de cair em 9999. Vale para toda conversão de fonte externa, não só para a BC250. O domínio segue sem código genérico; se a DSG quiser um, esta convenção é o argumento pronto.
- **Passagem de nível não existe no domínio e NÃO será acrescentada** (decisão do chefe, 2026-07-19): não é feição de interesse. As 1.441 feições de `tra_passagem_nivel_p` da BC250 permanecem sem destino, por decisão e não por esquecimento.

> Rev 2026-07-19: criada a pedido do chefe da DGEO, ao converter o IBGE BC250 para a Topo 2.0. Registrado no changelog que a passagem de nível (`tra_passagem_nivel_p` da BC250, 1.441 feições) permanece SEM destino por decisão: não é feição de interesse, e por isso o domínio `tipo_elemento_viario` NÃO foi estendido.

### `aux_pista_pouso_p`

Classe AUXILIAR (categoria `aux`) que absorve a pista de pouso que a fonte modelou como PONTO.

Mesmo padrão, mesma causa e mesma data que `aux_elemento_viario_p`: na Topo 2.0 a pista de pouso é linha ou área, e o CHECK de `infra_pista_pouso_p` só admite `tipo=11` (Heliponto), único tipo que faz sentido como ponto. Ao converter o IBGE BC250 em 2026-07-19 apareceram **2.128 pistas de pouso e 1 pista de taxiamento modeladas como ponto** (os 1.343 helipontos entram direto na classe cartográfica). Sem esta classe, some a posição de 2.129 aeródromos, que numa carta militar é justamente o dado operacional.

Guarda `largura` e `extensao`, que a origem traz e a classe cartográfica não tem: são eles que permitirão, adiante, desenhar a pista como linha ou área em vez de só marcar o ponto. Como na irmã, `absorvido` nasce falso e impede que a classe vire depósito permanente: o que ficar falso é fila visível.

Não exige domínio novo: reusa `tipo_pista_pouso`, `revestimento`, `uso_pista`, `situacao_fisica` e `booleano`.

| Coluna | Tipo | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT uuid_generate_v4() |
| `tipo` | smallint | NOT NULL, FK → `dominios.tipo_pista_pouso`, DEFAULT 9999 |
| `nome` | varchar(255) | nullable |
| `revestimento` | smallint | nullable, FK → `dominios.revestimento` |
| `uso_pista` | smallint | nullable, FK → `dominios.uso_pista` |
| `situacao_fisica` | smallint | nullable, FK → `dominios.situacao_fisica` |
| `altitude` | real | nullable |
| `largura` | real | nullable |
| `extensao` | real | nullable |
| `absorvido` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 |
| `observacao` | varchar(255) | nullable |
| `geom` | MultiPoint, 4674 | índice GiST |

> Rev 2026-07-19: criada a pedido do chefe da DGEO, ao converter o IBGE BC250. É a **terceira** ocorrência do mesmo padrão numa só conversão (elemento viário, praia, pista de pouso): a fonte externa modela como ponto o que a Topo 2.0 só admite como linha ou área. Vale registrar como sinal sobre o modelo, não como três acidentes.

#### Partição de tipo por primitiva: achado da conversão BC250 (2026-07-19)

Registrado como achado, NÃO como mudança aplicada. A Topo 2.0 restringe por CHECK quais códigos de `tipo` valem em cada primitiva de uma mesma classe, e a partição nem sempre coincide com o que fontes externas produzem:

- `elemnat_toponimo_fisiografico_natural_l` só admite 1 (Serra), 2 (Morro) e 12 (Praia); `_p` admite todos os outros **menos** 1. Ou seja, topônimo de serra só existe como linha e não como ponto.
- `elemnat_elemento_fisiografico_p` não admite 13 (Falésia).

Na BC250 isso barrou 806 feições com nome próprio (725 serras pontuais, 78 chapadas/planaltos/maciços/cabos lineares, 3 falésias pontuais). **Decisão do chefe (2026-07-19):** converter mesmo assim, com `tipo=9999` e o valor original da fonte gravado em `observacao`, preservando o topônimo e deixando a pendência legível, em vez de criar mais classes auxiliares ou descartar.

### `llp_localidade_a`

Polígono de localidades (mesmo schema de `llp_localidade_p`, com geometria MultiPolygon).

| Coluna | Tipo | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT uuid_generate_v4() |
| `nome` | varchar(255) | nullable |
| `tipo` | smallint | NOT NULL, FK → `dominios.tipo_localidade`, DEFAULT 9999 |
| `populacao` | integer | nullable |
| `texto_edicao` | varchar(255) | nullable |
| `label_x` | real | nullable |
| `label_y` | real | nullable |
| `justificativa_txt` | smallint | NOT NULL, FK → `dominios.justificativa`, DEFAULT 9999 |
| `visivel` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 |
| `observacao` | varchar(255) | nullable |
| `geom` | MultiPolygon, 4674 | índice GiST |

### `llp_delimitacao_fisica_l`

Delimitações físicas — cercas e muros.

| Coluna | Tipo | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT uuid_generate_v4() |
| `tipo` | smallint | NOT NULL, FK → `dominios.tipo_delimitacao_fisica`, DEFAULT 9999 |
| `material_construcao` | smallint | NOT NULL, FK → `dominios.material_construcao`, DEFAULT 9999 |
| `visivel` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 |
| `limite_legal` | smallint | NOT NULL, FK → `dominios.tipo_limite_legal`, CHECK 1 a 4 e 97, DEFAULT 9999 (rev 0.18.0; nível desde a 0.20.0) |
| `limite_especial` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 (rev 0.18.0) |
| `em_litigio` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 (rev 0.18.0) |
| `observacao` | varchar(255) | nullable |
| `geom` | MultiLinestring, 4674 | índice GiST |

### `llp_limite_legal_a`

Polígonos de limites político-administrativos unificados: país, UF, município e distrito. Absorve dados de `lml_pais_a`, `lml_unidade_federacao_a`, `lml_municipio_a` e `lml_distrito_a` da EDGV 3.0.

| Coluna | Tipo | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT uuid_generate_v4() |
| `nome` | varchar(255) | nullable |
| `tipo` | smallint | NOT NULL, FK → `dominios.tipo_limite_legal`, DEFAULT 9999 |
| `sigla` | varchar(10) | nullable (ex: "BR", "SP") |
| `geocodigo_ibge` | varchar(15) | nullable (código IBGE: UF 2 dígitos, município 7, distrito 9) |
| `cod_iso` | varchar(3) | nullable (ISO 3166-1 alpha-3 do país; cobertura América do Sul; adicionado na rev 0.13.0, antes sobrecarregado em `sigla`) |
| `codigo_uf` | varchar(20) | nullable (chave da UF: a própria na UF, a que contém no município; rev 0.18.0) |
| `geometria_aproximada` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 |
| `observacao` | varchar(255) | nullable |
| `geom` | MultiPolygon, 4674 | índice GiST |

### `delimitador_limite_legal_l`

Linha de construção do limite legal (rev 0.17.0) onde a divisa não é feição no terreno. O `tipo` guarda o nível mais alto da divisa; saiu na 0.18.0 e voltou na 0.20.0 (seções 1.6 e 1.8).

| Coluna | Tipo | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT uuid_generate_v4() |
| `tipo` | smallint | NOT NULL, FK → `dominios.tipo_limite_legal`, CHECK 1 a 4, DEFAULT 9999 (rev 0.20.0) |
| `em_litigio` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 (rev 0.18.0) |
| `observacao` | varchar(255) | nullable |
| `geom` | MultiLinestring, 4674 | índice GiST |

### `centroide_limite_legal_p`

Ponto que carrega os atributos do polígono de limite legal (rev 0.17.0), um por parte de multipolígono, pois a poligonização devolve cada ilha e cada exclave como face própria. As colunas são as de `llp_limite_legal_a` sem as de edição, e o polígono construído as recebe do centroide.

| Coluna | Tipo | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT uuid_generate_v4() |
| `nome` | varchar(255) | nullable |
| `tipo` | smallint | NOT NULL, FK → `dominios.tipo_limite_legal`, DEFAULT 9999 |
| `geometria_aproximada` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 |
| `sigla` | varchar(10) | nullable |
| `geocodigo_ibge` | varchar(15) | nullable |
| `cod_iso` | varchar(3) | nullable |
| `codigo_uf` | varchar(20) | nullable (rev 0.18.0) |
| `populacao` | integer | nullable |
| `observacao` | varchar(255) | nullable |
| `geom` | MultiPoint, 4674 | índice GiST |

### `elemnat_curva_batimetrica_l`

Curvas batimétricas (profundidade subaquática). Espelha `elemnat_curva_nivel_l`. Origem: EDGV 3.0.

| Coluna | Tipo | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT uuid_generate_v4() |
| `profundidade` | integer | nullable |
| `indice` | smallint | NOT NULL, FK → `dominios.indice`, DEFAULT 9999 |
| `geometria_aproximada` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 |
| `visivel` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 |
| `texto_edicao` | varchar(255) | nullable |
| `observacao` | varchar(255) | nullable |
| `geom` | MultiLinestring, 4674 | índice GiST |

### `elemnat_ponto_cotado_batimetrico_p`

Pontos cotados batimétricos (profundidade). Espelha `elemnat_ponto_cotado_p`. Origem: EDGV 3.0.

| Coluna | Tipo | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT uuid_generate_v4() |
| `profundidade` | real | nullable |
| `geometria_aproximada` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 |
| `visivel` | smallint | NOT NULL, FK → `dominios.booleano`, DEFAULT 9999 |
| `texto_edicao` | varchar(255) | nullable |
| `observacao` | varchar(255) | nullable |
| `geom` | MultiPoint, 4674 | índice GiST |

### `edicao_articulacao_imagem_a`

Rev 1.0.0 (seção 1.10). Classe de edição (categoria `edicao`) da carta ortoimagem: o polígono de cada imagem do mosaico, com os dados que a legenda de articulação imprime. Origem: EDGV Orto 2.5 e 3.0, sem mudança.

| Coluna | Tipo | Constraints |
|--------|------|-------------|
| `id` | uuid | PK, DEFAULT uuid_generate_v4() |
| `nome_sensor` | varchar(255) | nullable |
| `nome_abrev_sensor` | varchar(255) | nullable |
| `data` | varchar(255) | nullable |
| `tipo` | varchar(255) | nullable |
| `plataforma` | varchar(255) | nullable |
| `resolucao` | varchar(255) | nullable |
| `bandas` | varchar(255) | nullable |
| `nivel_produto` | varchar(255) | nullable |
| `observacao` | varchar(255) | nullable |
| `geom` | MultiPolygon, 4674 | índice GiST |

---

> **Impacto nos estilos.** Toda remoção ou mudança de primitiva desta seção
> precisa ser conferida contra os estilos do plugin [[ferramentas-edicao]], que
> vivem em OUTRO repositório (`dsgoficial/ferramentas_edicao`) e não acompanham
> este changelog automaticamente. O método de conferência e o histórico dos
> defeitos encontrados estão na seção 9 deste changelog, que vale
> para os dois produtos.

## 3. Tabelas removidas

### `infra_travessia_hidroviaria_p`

A travessia hidroviária passa a ser **linha-only** no Topo 2.0: a travessia é o percurso entre as margens, não um ponto. O domínio `tipo_travessia` (Balsa=1, Bote transportador=2) permanece inalterado, em `infra_travessia_hidroviaria_l`.

| Tabela | Motivo | Migração |
|--------|--------|----------|
| `infra_travessia_hidroviaria_p` | Classe linha-only — percurso margem a margem | Redigitalizar os pontos como linhas em `infra_travessia_hidroviaria_l` (mesmos atributos) antes do DROP |

---

## 4. Novos domínios

### `dominios.tipo_delimitacao_fisica`

| Código | Valor |
|--------|-------|
| 1 | Cerca |
| 2 | Muro |
| 9999 | A SER PREENCHIDO |

---

## 5. Novos valores em domínios existentes

### `dominios.tipo_limite_legal` (+5)

| Código | Valor |
|--------|-------|
| 3 | Limite Municipal |
| 4 | Limite Distrital |
| 5 | Mar Territorial (12 MN) |
| 6 | Zona Contígua (24 MN) |
| 7 | Zona Econômica Exclusiva (200 MN) |


### `dominios.tipo_via_deslocamento` (+2)

| Código | Valor |
|--------|-------|
| 0 | Desconhecido |
| 7 | Alça de acesso / Rotatória |

### `dominios.tipo_veg` (+5)

| Código | Valor |
|--------|-------|
| 1101 | Neve/Gelo |
| 1005 | Terreno exposto - crosta salina |
| 1200 | Vegetação arbustiva |
| 195 | Cult - Irrigação desconhecida |
| 198 | Cult - Pastagem cultivada |

> Rev 2026-07-12: adicionado o código 195 `Cult - Irrigação desconhecida` (valor_filtro Vegetação Cultivada), alvo do subtype `crop` do Overture land_cover no mapeamento Overture -> EDGV Topo 2.0.

> Rev 2026-07-19: adicionado o código 198 `Cult - Pastagem cultivada` (valor_filtro Vegetação Cultivada). A pastagem era a única cobertura sem destino próprio no `tipo_veg`: caía em 901 Campo, apagando a distinção entre campo natural e pasto plantado, que é justamente a maior confusão dos classificadores e a maior classe antrópica do país. Entra no bloco `Cult` porque é vegetação plantada, o que dá round-trip limpo para a EDGV 3.0 (`veg_cultivada` + `cultivo_predominante`=24 Pastagem cultivada). Pasto natural sob manejo continua em 901. Alvo do MapBiomas 15 e do OSM `landuse=meadow`.

### `dominios.tipo_elemento_fisiografico` (+2)

| Código | Valor |
|--------|-------|
| 24 | Vulcão |
| 25 | Cratera |


### `dominios.tipo_elemento_viario` (+1)

| Código | Valor |
|--------|-------|
| 205 | Ponte flutuante |

### `dominios.tipo_ocupacao_solo` (+4, filter = 'Área verde pública')

| Código | Valor |
|--------|-------|
| 1401 | Praça |
| 1402 | Largo |
| 1403 | Jardim público |
| 1404 | Parque urbano |

### `dominios.tipo_ocupacao_solo` (+1, filter = 'Cemitério')

| Código | Valor |
|--------|-------|
| 100 | Cemitério - Desconhecido |

> Rev 0.15.0 (2026-07-22): adicionado o código 100 `Cemitério - Desconhecido`. O grupo Cemitério tinha oito códigos (101 a 108), TODOS discriminando tradição religiosa ou forma construtiva, e nenhum para o caso em que a existência do cemitério é certa e o tipo não. O 108 `Comum - Outras religiões` não serve: ele afirma uma religião específica que não as três nomeadas, não a ausência de informação. O código escolhido é o slot **x00**, que é o que o próprio modelo já usa para o genérico ou desconhecido de um grupo (`300 Duto – Desconhecido`, `1000 Terreno exposto - desconhecido`, `1400 Plataforma - Desconhecido`), e não o 109, que quebraria essa convenção. Motivação de campo: na carga das seis folhas do protótipo Topo 2.0 o OSM quase nunca publica `religion`, e foi preciso adotar 104 (Comum - Cristã) como default, assumindo um fato provável e não verificado. Vale para `constr_ocupacao_solo_a` e `_p`, as mesmas primitivas dos demais cemitérios.

### `dominios.tipo_elemento_infraestrutura` (+6, filter = 'Trecho de comunicação')

| Código | Valor |
|--------|-------|
| 1101 | Trecho de comunicação - Sinal de TV |
| 1102 | Trecho de comunicação - Dados |
| 1103 | Trecho de comunicação - Telefônica |
| 1104 | Trecho de comunicação - Cabo submarino |
| 1105 | Trecho de comunicação - Fibra óptica terrestre |
| 1198 | Trecho de comunicação - Outros |

### `dominios.tipo_edificacao` (+7)

| Código | Valor | Filtro |
|--------|-------|--------|
| 106 | Com - Datacenter | Edificação de comunicação |
| 107 | Com - Estação de aterrissagem de cabos | Edificação de comunicação |
| 2214 | Rod - Rodoviária | Edificação rodoviária |
| 2503 | Port - Base naval | Edificação portuária |
| 2504 | Port - Terminal de contêineres | Edificação portuária |
| 2505 | Port - Terminal de granéis | Edificação portuária |
| 3009 | Seg - Polícia Federal | Edificação de segurança pública |
| 2102 | Ssoc – Equipamento público de proteção social | Edificação de desenvolvimento social |
| 2602 | Comb - Estação de compressão de gás | Infraestrutura de combustíveis |
| 2603 | Comb - Polo de processamento de gás | Infraestrutura de combustíveis |
| 2604 | Comb - Terminal de GNL/regaseificação | Infraestrutura de combustíveis |
| 2605 | Comb - Base de distribuição de combustíveis | Infraestrutura de combustíveis |
| 3010 | Seg - Defesa Civil | Edificação de segurança pública |
| 3011 | Seg - Perícia forense | Edificação de segurança pública |
| 3012 | Seg - Unidade socioeducativa | Edificação de segurança pública |

### `dominios.tipo_elemento_energia` (+2)

| Código | Valor |
|--------|-------|
| 410 | Estação geradora – Nuclear |
| 411 | Estação geradora – Biomassa |

### `dominios.tipo_trecho_duto` (+2)

| Código | Valor |
|--------|-------|
| 311 | Duto – Gás de transporte |
| 312 | Duto – Gás de distribuição |

### `dominios.tipo_localidade` (+3)

| Código | Valor |
|--------|-------|
| 9 | Aldeia indígena |
| 10 | Comunidade quilombola |
| 11 | Bairro |

> Rev 0.14.0 (2026-07-11): adicionado o código 11 `Bairro` (subdivisão intraurbana), alvo do subtype `neighborhood` do Overture divisions no mapeamento Overture -> EDGV Topo 2.0 (ver analysis/overture_referencia_e_mapeamento_topo20.md).

### `dominios.tipo_limite_especial` (+2)

| Código | Valor |
|--------|-------|
| 3 | Território quilombola |
| 4 | Assentamento rural |

> Rev 0.15.0 (2026-07-19): adicionado o código 4 `Assentamento rural`, alvo das 6.444 feições de assentamento de reforma agrária do Acervo Fundiário do INCRA, que não tinham destino no modelo. O código 4 foi escolhido por adjacência semântica, e não por ser o próximo livre: 2, 3 e 4 formam o bloco dos territórios de destinação fundiária especial (terra indígena, quilombola, assentamento), imediatamente antes do 5 (unidade de conservação genérica) e do bloco contíguo 24 a 35 das categorias do SNUC. Mesmo critério que guiou a inclusão do código 3. Justificativa de conteúdo: assentamento é regime fundiário criado por ato federal, com restrição de alienação, e numa carta militar informa população, acesso e potencial de conflito de terra. Ressalva registrada: destoa das demais entradas por ser projeto de política agrária, não território étnico nem área protegida nem área militar.

### `dominios.tipo_alteracao_fisiografica` (+1)

| Código | Valor |
|--------|-------|
| 24 | Caixa de empréstimo |

### `dominios.posicao_relativa` (+1)

| Código | Valor |
|--------|-------|
| 0 | Desconhecido |

Adicionado para permitir preenchimento neutro quando fonte externa (OSM, Overture) não traz a posição relativa da feição (trecho_duto, ferrovia etc.).

---

## 6. CHECK constraints alterados

### 6.1 Expandidos

| Tabela | Coluna | Valores adicionados |
|--------|--------|---------------------|
| `infra_elemento_infraestrutura_l` | `tipo` | 1101, 1102, 1103, 1104, 1105, 1198 |
| `infra_elemento_viario_l` | `tipo` | 205 |
| `infra_ferrovia_l` | `tipo_elemento_viario` | 205 |
| `infra_via_deslocamento_l` | `tipo_elemento_viario` | 205 |
| `constr_ocupacao_solo_a` | `tipo` | 1401, 1402, 1403, 1404 |
| `constr_ocupacao_solo_a` | `tipo` | 100 (Cemitério - Desconhecido) |
| `constr_ocupacao_solo_p` | `tipo` | 100 (Cemitério - Desconhecido) |
| `elemnat_elemento_hidrografico_l` | `tipo` | 18 (Recife contíguo) |
| `infra_via_deslocamento_l` | `revestimento` | 0 (Desconhecido) — permite fallback neutro para dados externos |
| `infra_ferrovia_l` | `posicao_relativa` | 0 (Desconhecido) |
| `infra_via_deslocamento_l` | `administracao` | 3 (Municipal), 6 (Particular) — exclusão acidental no CHECK original; rodovias municipais e vicinais particulares agora permitidas |
| `elemnat_elemento_fisiografico_a` | `tipo` | 24, 25 (Vulcão, Cratera) |
| `elemnat_elemento_fisiografico_p` | `tipo` | 24, 25 (Vulcão, Cratera) |

### 6.2 Removidos

| Tabela | Coluna | Motivo |
|--------|--------|--------|
| `constr_deposito_a` / `_p` | `material_construcao` | CHECK removido — FK para domínio já garante integridade |
| `infra_via_deslocamento_l` | `jurisdicao` | CHECK removido — FK para domínio já garante integridade |

### 6.3 Correções de CHECKs com valores duplicados

Bug originado em `mastergen.py`: o gerador anexa `9999` aos valores do CHECK sem verificar se já está presente, produzindo duplicatas. Impacto funcional zero (ANY em array), mas inconsistência na DDL. O SQL versionado foi deduplado à mão; o gerador, porém, ainda reintroduz as duplicatas ao regenerar (o SQL da 0.11.0 foi aplicado preservando essa dedup). Corrigir o `mastergen.py` é pendência à parte.

| Tabela | Coluna | Antes | Depois |
|--------|--------|-------|--------|
| `constr_edificacao_p` | `material_construcao` | `{0,1,2,3,4,5,97,98,9999,9999}` | `{0,1,2,3,4,5,97,98,9999}` |
| `infra_barragem_a` | `material_construcao` | `{0,1,2,3,4,5,23,9999,9999}` | `{0,1,2,3,4,5,23,9999}` |
| `infra_pista_pouso_l` | `revestimento` | `9999` duplicado | dedup |
| `infra_pista_pouso_p` | `revestimento` | `9999` triplicado | dedup |

### 6.4 FKs alteradas

| Tabela | Coluna | FK antes | FK depois | Motivo |
|--------|--------|----------|-----------|--------|
| `infra_via_deslocamento_l` | `canteiro_divisorio` | `dominios.booleano` {1,2,9999} | `dominios.auxiliar` {0,1,2,9999} | Permite valor 0 (Desconhecido) quando fonte externa não informa presença de canteiro |

---

## 7. Metadados

| Campo | 1.4 | 2.0 |
|-------|-----|-----|
| `edgvversion` | EDGV 3.0 Topo | EDGV Topo 2.0 |
| `dbimplversion` | 1.4.4 | 1.0.0 |

> Rev 2026-07-26: `dbimplversion` corrigido para 0.15.0. A tabela dizia 0.14.0
> enquanto o `edgv_topo_20.sql` já gravava 0.15.0 desde as revisões do cemitério
> genérico (código 100) e do assentamento rural (tipo 4).

### 7.1 Propagação para os tiles e estilos (auditoria de 2026-07-26)

Auditoria de propagação: cada item das seções 1–6 conferido contra
`edgv_topo_20_tile_spec.yaml`, `scripts/01_export_geojson.py` e os dois estilos
MapLibre. Cinco mudanças de modelo tinham parado antes do tile, e foram
corrigidas na mesma data:

| Mudança de modelo | Onde parou | Correção |
|---|---|---|
| `tipo_ocupacao_solo` 100 Cemitério - Desconhecido (0.15.0) | caso `cemiterio` era `tipo BETWEEN 101 AND 108`; o 100 caía no fallback | faixa passa a `100 AND 108` (e o fallback a excluí-la) |
| `tipo_localidade` 11 Bairro (0.14.0) | sem caso nas `zoom_rules` **e** sem regra em `RANK_LOCALIDADE_RULES` — sem rank, nenhuma camada de rótulo casava | caso `bairro` (z13) + rank 12 + camada `label-localidade-bairro` |
| `tipo_trecho_duto` 311/312 Gás de transporte/distribuição | o estilo casava `tipo_texto` por string literal, com o texto errado (`"Gás - Transporte"` ≠ `"Gás de transporte"`) | cor passa a sair do `caso`, que as `zoom_rules` já resolvem por código |
| `elemnat_ponto_cotado_batimetrico_p` e `elemnat_curva_batimetrica_l` | as camadas liam `cota`; as tabelas batimétricas têm `profundidade` — texto vazio, e na cor marrom de terreno | camadas próprias `ponto-cotado-batimetrico` e `curva-batimetrica-label`, na cor batimétrica |
| `tipo_limite_especial` 3 Território quilombola e 4 Assentamento rural | o `match` do fill só nomeava terra indígena e área militar; o resto caía no verde de unidade de conservação | caso `assentamento_rural` + cores próprias para o bloco 2-3-4 (destinação fundiária) |

Propagaram corretamente, sem ação necessária: todas as tabelas novas da seção 2
(inclusive as auxiliares `aux_*`, corretamente FORA do tile_spec), a remoção de
`infra_travessia_hidroviaria_p`, e os domínios `tipo_limite_legal` (+5),
`tipo_via_deslocamento` (0 e 7), `tipo_elemento_viario` (205),
`tipo_elemento_energia` (410/411), `tipo_elemento_infraestrutura` (1101–1198),
`tipo_ocupacao_solo` (1401–1404), `tipo_alteracao_fisiografica` (24),
`posicao_relativa` (0) e os 14 códigos novos de `tipo_edificacao`.

Sem cobertura por decisão, não por esquecimento: os 5 códigos novos de
`tipo_veg` (1101, 1005, 1200, 195, 198) não têm `caso` porque a camada
`vegetacao` não tem `zoom_rules` desde a decisão de 2026-07-12 sobre o
`land_cover` do Overture. Estão no modelo e no tileset, apenas não classificados
nem estilizados.

---

## 8. DDL de migração (1.4 → 2.0)

```sql
-- ===========================================
-- Novos atributos em tabelas existentes
-- ===========================================

-- llp_limite_legal_l: em_litigio, maritimo (NOT NULL, FK booleano)
ALTER TABLE edgv.llp_limite_legal_l ADD COLUMN em_litigio smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.llp_limite_legal_l ADD COLUMN maritimo smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.llp_limite_legal_l
    ADD CONSTRAINT llp_limite_legal_l_em_litigio_fk
    FOREIGN KEY (em_litigio) REFERENCES dominios.booleano (code);
ALTER TABLE edgv.llp_limite_legal_l
    ADD CONSTRAINT llp_limite_legal_l_maritimo_fk
    FOREIGN KEY (maritimo) REFERENCES dominios.booleano (code);

-- elemnat_ponto_cotado_p: rank_zoom (rank de proeminencia para filtrar por zoom; nullable, calculado offline)
ALTER TABLE edgv.elemnat_ponto_cotado_p ADD COLUMN rank_zoom smallint;

-- cobter_area_edificada_a: remocao de nome (area edificada nao e entidade nomeada)
ALTER TABLE edgv.cobter_area_edificada_a DROP COLUMN nome;

-- Novos valores de dominio (0.10.0)
INSERT INTO dominios.tipo_veg (code, code_name, filter) VALUES (1101, 'Neve/Gelo (1101)', 'Neve e Gelo');
INSERT INTO dominios.tipo_via_deslocamento (code, code_name) VALUES (0, 'Desconhecido (0)');

-- infra_elemento_viario_l: carga_suport_maxima, gabarito_vertical, largura, vao_livre
ALTER TABLE edgv.infra_elemento_viario_l ADD COLUMN carga_suport_maxima real;
ALTER TABLE edgv.infra_elemento_viario_l ADD COLUMN gabarito_vertical real;
ALTER TABLE edgv.infra_elemento_viario_l ADD COLUMN largura real;
ALTER TABLE edgv.infra_elemento_viario_l ADD COLUMN vao_livre real;

-- infra_via_deslocamento_l: carga_suport_maxima, gabarito_vertical, largura, vao_livre
ALTER TABLE edgv.infra_via_deslocamento_l ADD COLUMN carga_suport_maxima real;
ALTER TABLE edgv.infra_via_deslocamento_l ADD COLUMN gabarito_vertical real;
ALTER TABLE edgv.infra_via_deslocamento_l ADD COLUMN largura real;
ALTER TABLE edgv.infra_via_deslocamento_l ADD COLUMN vao_livre real;

-- infra_ferrovia_l: carga_suport_maxima, gabarito_vertical, largura, vao_livre
ALTER TABLE edgv.infra_ferrovia_l ADD COLUMN carga_suport_maxima real;
ALTER TABLE edgv.infra_ferrovia_l ADD COLUMN gabarito_vertical real;
ALTER TABLE edgv.infra_ferrovia_l ADD COLUMN largura real;
ALTER TABLE edgv.infra_ferrovia_l ADD COLUMN vao_livre real;

-- elemnat_trecho_drenagem_l: ordem_strahler, largura
ALTER TABLE edgv.elemnat_trecho_drenagem_l ADD COLUMN ordem_strahler smallint;
ALTER TABLE edgv.elemnat_trecho_drenagem_l ADD COLUMN largura real;

-- constr_edificacao_a/p, constr_deposito_a/p: altura, pavimentos, endereco
ALTER TABLE edgv.constr_edificacao_a ADD COLUMN altura real;
ALTER TABLE edgv.constr_edificacao_a ADD COLUMN pavimentos smallint;
ALTER TABLE edgv.constr_edificacao_a ADD COLUMN endereco varchar(255);
ALTER TABLE edgv.constr_edificacao_p ADD COLUMN altura real;
ALTER TABLE edgv.constr_edificacao_p ADD COLUMN pavimentos smallint;
ALTER TABLE edgv.constr_edificacao_p ADD COLUMN endereco varchar(255);
ALTER TABLE edgv.constr_deposito_a ADD COLUMN altura real;
ALTER TABLE edgv.constr_deposito_a ADD COLUMN pavimentos smallint;
ALTER TABLE edgv.constr_deposito_a ADD COLUMN endereco varchar(255);
ALTER TABLE edgv.constr_deposito_p ADD COLUMN altura real;
ALTER TABLE edgv.constr_deposito_p ADD COLUMN pavimentos smallint;
ALTER TABLE edgv.constr_deposito_p ADD COLUMN endereco varchar(255);

-- edicao_texto_generico_p/_l: id_feicao_origem, classe_feicao_origem (referência polimórfica à feição de origem)
ALTER TABLE edgv.edicao_texto_generico_p ADD COLUMN id_feicao_origem uuid;
ALTER TABLE edgv.edicao_texto_generico_p ADD COLUMN classe_feicao_origem varchar(255);
ALTER TABLE edgv.edicao_texto_generico_l ADD COLUMN id_feicao_origem uuid;
ALTER TABLE edgv.edicao_texto_generico_l ADD COLUMN classe_feicao_origem varchar(255);

-- elemnat_toponimo_fisiografico_natural_l: remover label_x, label_y
ALTER TABLE edgv.elemnat_toponimo_fisiografico_natural_l DROP COLUMN label_x;
ALTER TABLE edgv.elemnat_toponimo_fisiografico_natural_l DROP COLUMN label_y;

-- ===========================================
-- Novos domínios
-- ===========================================

CREATE TABLE dominios.tipo_delimitacao_fisica (
    code smallint NOT NULL,
    code_name text NOT NULL,
    CONSTRAINT tipo_delimitacao_fisica_pk PRIMARY KEY (code)
);
INSERT INTO dominios.tipo_delimitacao_fisica (code, code_name) VALUES
    (1, 'Cerca (1)'),
    (2, 'Muro (2)'),
    (9999, 'A SER PREENCHIDO (9999)');

-- ===========================================
-- Novos valores em domínios existentes
-- ===========================================

INSERT INTO dominios.tipo_limite_legal (code, code_name) VALUES
    (3, 'Limite Municipal (3)'),
    (4, 'Limite Distrital (4)');

INSERT INTO dominios.tipo_via_deslocamento (code, code_name) VALUES
    (7, 'Alça de acesso / Rotatória (7)');

INSERT INTO dominios.tipo_elemento_viario (code, code_name, filter) VALUES
    (205, 'Ponte flutuante (205)', 'Ponte');

INSERT INTO dominios.tipo_ocupacao_solo (code, code_name, filter) VALUES
    (1401, 'Praça (1401)', 'Área verde pública'),
    (1402, 'Largo (1402)', 'Área verde pública'),
    (1403, 'Jardim público (1403)', 'Área verde pública'),
    (1404, 'Parque urbano (1404)', 'Área verde pública');

INSERT INTO dominios.tipo_ocupacao_solo (code, code_name, filter) VALUES
    (100, 'Cemitério - Desconhecido (100)', 'Cemitério');

INSERT INTO dominios.tipo_elemento_infraestrutura (code, code_name, filter) VALUES
    (1101, 'Trecho de comunicação - Sinal de TV (1101)', 'Trecho de comunicação'),
    (1102, 'Trecho de comunicação - Dados (1102)', 'Trecho de comunicação'),
    (1103, 'Trecho de comunicação - Telefônica (1103)', 'Trecho de comunicação'),
    (1104, 'Trecho de comunicação - Cabo submarino (1104)', 'Trecho de comunicação'),
    (1105, 'Trecho de comunicação - Fibra óptica terrestre (1105)', 'Trecho de comunicação'),
    (1198, 'Trecho de comunicação - Outros (1198)', 'Trecho de comunicação');

INSERT INTO dominios.tipo_edificacao (code, code_name, filter) VALUES
    (106, 'Com - Datacenter (106)', 'Edificação de comunicação'),
    (107, 'Com - Estação de aterrissagem de cabos (107)', 'Edificação de comunicação'),
    (2214, 'Rod - Rodoviária (2214)', 'Edificação rodoviária'),
    (2503, 'Port - Base naval (2503)', 'Edificação portuária'),
    (2504, 'Port - Terminal de contêineres (2504)', 'Edificação portuária'),
    (2505, 'Port - Terminal de granéis (2505)', 'Edificação portuária'),
    (3009, 'Seg - Polícia Federal (3009)', 'Edificação de segurança pública');

INSERT INTO dominios.tipo_elemento_energia (code, code_name, filter) VALUES
    (410, 'Estação geradora – Nuclear (410)', 'Estação geradora de energia'),
    (411, 'Estação geradora – Biomassa (411)', 'Estação geradora de energia');

INSERT INTO dominios.tipo_trecho_duto (code, code_name, filter) VALUES
    (311, 'Duto – Gás de transporte (311)', 'Duto'),
    (312, 'Duto – Gás de distribuição (312)', 'Duto');

INSERT INTO dominios.tipo_localidade (code, code_name) VALUES
    (9, 'Aldeia indígena (9)'),
    (10, 'Comunidade quilombola (10)'),
    (11, 'Bairro (11)');

INSERT INTO dominios.tipo_limite_especial (code, code_name) VALUES
    (3, 'Território quilombola (3)'),
    (4, 'Assentamento rural (4)');

INSERT INTO dominios.tipo_alteracao_fisiografica (code, code_name) VALUES
    (24, 'Caixa de empréstimo (24)');

-- ===========================================
-- Novas tabelas
-- ===========================================

CREATE TABLE edgv.llp_localidade_a (
    id uuid NOT NULL DEFAULT uuid_generate_v4(),
    nome varchar(255),
    tipo smallint NOT NULL DEFAULT 9999,
    populacao integer,
    texto_edicao varchar(255),
    label_x real,
    label_y real,
    justificativa_txt smallint NOT NULL DEFAULT 9999,
    visivel smallint NOT NULL DEFAULT 9999,
    observacao varchar(255),
    geom geometry(MultiPolygon, 4674),
    CONSTRAINT llp_localidade_a_pk PRIMARY KEY (id) WITH (FILLFACTOR = 80)
);
CREATE INDEX llp_localidade_a_geom ON edgv.llp_localidade_a USING gist (geom);
ALTER TABLE edgv.llp_localidade_a ADD CONSTRAINT llp_localidade_a_tipo_fk
    FOREIGN KEY (tipo) REFERENCES dominios.tipo_localidade (code);
ALTER TABLE edgv.llp_localidade_a ADD CONSTRAINT llp_localidade_a_justificativa_txt_fk
    FOREIGN KEY (justificativa_txt) REFERENCES dominios.justificativa (code);
ALTER TABLE edgv.llp_localidade_a ADD CONSTRAINT llp_localidade_a_visivel_fk
    FOREIGN KEY (visivel) REFERENCES dominios.booleano (code);

CREATE TABLE edgv.llp_delimitacao_fisica_l (
    id uuid NOT NULL DEFAULT uuid_generate_v4(),
    tipo smallint NOT NULL DEFAULT 9999,
    material_construcao smallint NOT NULL DEFAULT 9999,
    visivel smallint NOT NULL DEFAULT 9999,
    observacao varchar(255),
    geom geometry(MultiLinestring, 4674),
    CONSTRAINT llp_delimitacao_fisica_l_pk PRIMARY KEY (id) WITH (FILLFACTOR = 80)
);
CREATE INDEX llp_delimitacao_fisica_l_geom ON edgv.llp_delimitacao_fisica_l USING gist (geom);
ALTER TABLE edgv.llp_delimitacao_fisica_l ADD CONSTRAINT llp_delimitacao_fisica_l_tipo_fk
    FOREIGN KEY (tipo) REFERENCES dominios.tipo_delimitacao_fisica (code);
ALTER TABLE edgv.llp_delimitacao_fisica_l ADD CONSTRAINT llp_delimitacao_fisica_l_material_construcao_fk
    FOREIGN KEY (material_construcao) REFERENCES dominios.material_construcao (code);
ALTER TABLE edgv.llp_delimitacao_fisica_l ADD CONSTRAINT llp_delimitacao_fisica_l_visivel_fk
    FOREIGN KEY (visivel) REFERENCES dominios.booleano (code);
ALTER TABLE edgv.llp_delimitacao_fisica_l
    ADD CONSTRAINT llp_delimitacao_fisica_l_material_construcao_check
    CHECK (material_construcao = ANY(ARRAY[0, 1, 2, 3, 4, 5, 9, 23, 98, 9999]::SMALLINT[]));

CREATE TABLE edgv.llp_limite_legal_a (
    id uuid NOT NULL DEFAULT uuid_generate_v4(),
    nome varchar(255),
    tipo smallint NOT NULL DEFAULT 9999,
    sigla varchar(10),
    geocodigo_ibge varchar(15),
    populacao integer,
    geometria_aproximada smallint NOT NULL DEFAULT 9999,
    observacao varchar(255),
    geom geometry(MultiPolygon, 4674),
    CONSTRAINT llp_limite_legal_a_pk PRIMARY KEY (id) WITH (FILLFACTOR = 80)
);
CREATE INDEX llp_limite_legal_a_geom ON edgv.llp_limite_legal_a USING gist (geom);
ALTER TABLE edgv.llp_limite_legal_a ADD CONSTRAINT llp_limite_legal_a_tipo_fk
    FOREIGN KEY (tipo) REFERENCES dominios.tipo_limite_legal (code);
ALTER TABLE edgv.llp_limite_legal_a ADD CONSTRAINT llp_limite_legal_a_geometria_aproximada_fk
    FOREIGN KEY (geometria_aproximada) REFERENCES dominios.booleano (code);

CREATE TABLE edgv.elemnat_curva_batimetrica_l (
    id uuid NOT NULL DEFAULT uuid_generate_v4(),
    profundidade integer,
    indice smallint NOT NULL DEFAULT 9999,
    geometria_aproximada smallint NOT NULL DEFAULT 9999,
    visivel smallint NOT NULL DEFAULT 9999,
    texto_edicao varchar(255),
    observacao varchar(255),
    geom geometry(MultiLinestring, 4674),
    CONSTRAINT elemnat_curva_batimetrica_l_pk PRIMARY KEY (id) WITH (FILLFACTOR = 80)
);
CREATE INDEX elemnat_curva_batimetrica_l_geom ON edgv.elemnat_curva_batimetrica_l USING gist (geom);
ALTER TABLE edgv.elemnat_curva_batimetrica_l ADD CONSTRAINT elemnat_curva_batimetrica_l_indice_fk
    FOREIGN KEY (indice) REFERENCES dominios.indice (code);
ALTER TABLE edgv.elemnat_curva_batimetrica_l ADD CONSTRAINT elemnat_curva_batimetrica_l_geometria_aproximada_fk
    FOREIGN KEY (geometria_aproximada) REFERENCES dominios.booleano (code);
ALTER TABLE edgv.elemnat_curva_batimetrica_l ADD CONSTRAINT elemnat_curva_batimetrica_l_visivel_fk
    FOREIGN KEY (visivel) REFERENCES dominios.booleano (code);

CREATE TABLE edgv.elemnat_ponto_cotado_batimetrico_p (
    id uuid NOT NULL DEFAULT uuid_generate_v4(),
    profundidade real,
    geometria_aproximada smallint NOT NULL DEFAULT 9999,
    visivel smallint NOT NULL DEFAULT 9999,
    texto_edicao varchar(255),
    observacao varchar(255),
    geom geometry(MultiPoint, 4674),
    CONSTRAINT elemnat_ponto_cotado_batimetrico_p_pk PRIMARY KEY (id) WITH (FILLFACTOR = 80)
);
CREATE INDEX elemnat_ponto_cotado_batimetrico_p_geom ON edgv.elemnat_ponto_cotado_batimetrico_p USING gist (geom);
ALTER TABLE edgv.elemnat_ponto_cotado_batimetrico_p ADD CONSTRAINT elemnat_ponto_cotado_batimetrico_p_geometria_aproximada_fk
    FOREIGN KEY (geometria_aproximada) REFERENCES dominios.booleano (code);
ALTER TABLE edgv.elemnat_ponto_cotado_batimetrico_p ADD CONSTRAINT elemnat_ponto_cotado_batimetrico_p_visivel_fk
    FOREIGN KEY (visivel) REFERENCES dominios.booleano (code);

-- ===========================================
-- CHECK constraints expandidos
-- ===========================================

ALTER TABLE edgv.infra_elemento_infraestrutura_l
    DROP CONSTRAINT infra_elemento_infraestrutura_l_tipo_check;
ALTER TABLE edgv.infra_elemento_infraestrutura_l
    ADD CONSTRAINT infra_elemento_infraestrutura_l_tipo_check
    CHECK (tipo = ANY(ARRAY[607, 608, 609, 701, 801, 901, 1001,
        1101, 1102, 1103, 1104, 1105, 1198,
        1501, 1601, 1938, 1939, 1940, 1941, 1942, 1943, 1944,
        2001, 2098, 9999]::SMALLINT[]));

ALTER TABLE edgv.infra_elemento_viario_l
    DROP CONSTRAINT infra_elemento_viario_l_tipo_check;
ALTER TABLE edgv.infra_elemento_viario_l
    ADD CONSTRAINT infra_elemento_viario_l_tipo_check
    CHECK (tipo = ANY(ARRAY[101, 102, 201, 202, 203, 204, 205,
        301, 302, 401, 402, 501, 9999]::SMALLINT[]));

ALTER TABLE edgv.infra_ferrovia_l
    DROP CONSTRAINT infra_ferrovia_l_tipo_elemento_viario_check;
ALTER TABLE edgv.infra_ferrovia_l
    ADD CONSTRAINT infra_ferrovia_l_tipo_elemento_viario_check
    CHECK (tipo_elemento_viario = ANY(ARRAY[101, 102, 201, 202, 203, 204, 205,
        301, 302, 97, 9999]::SMALLINT[]));

ALTER TABLE edgv.infra_via_deslocamento_l
    DROP CONSTRAINT infra_via_deslocamento_l_tipo_elemento_viario_check;
ALTER TABLE edgv.infra_via_deslocamento_l
    ADD CONSTRAINT infra_via_deslocamento_l_tipo_elemento_viario_check
    CHECK (tipo_elemento_viario = ANY(ARRAY[101, 102, 201, 202, 203, 204, 205,
        301, 302, 401, 402, 97, 9999]::SMALLINT[]));

-- ===========================================
-- Correções de constraints
-- ===========================================

-- infra_pista_pouso_l: remover 9999 duplicado do CHECK de revestimento
ALTER TABLE edgv.infra_pista_pouso_l
    DROP CONSTRAINT infra_pista_pouso_l_revestimento_check;
ALTER TABLE edgv.infra_pista_pouso_l
    ADD CONSTRAINT infra_pista_pouso_l_revestimento_check
    CHECK (revestimento = ANY(ARRAY[0, 1, 2, 3, 9999]::SMALLINT[]));

-- infra_pista_pouso_p: remover 9999 triplicado do CHECK de revestimento
ALTER TABLE edgv.infra_pista_pouso_p
    DROP CONSTRAINT infra_pista_pouso_p_revestimento_check;
ALTER TABLE edgv.infra_pista_pouso_p
    ADD CONSTRAINT infra_pista_pouso_p_revestimento_check
    CHECK (revestimento = ANY(ARRAY[0, 1, 2, 3, 9999]::SMALLINT[]));

-- constr_ocupacao_solo_a: expandir CHECK para tipo (+1401-1404)
ALTER TABLE edgv.constr_ocupacao_solo_a
    DROP CONSTRAINT constr_ocupacao_solo_a_tipo_check;
ALTER TABLE edgv.constr_ocupacao_solo_a
    ADD CONSTRAINT constr_ocupacao_solo_a_tipo_check
    CHECK (tipo = ANY(ARRAY[101, 102, 103, 104, 105, 106, 107, 108,
        201, 202, 203, 204, 205, 206, 207, 298,
        404, 405, 406, 409, 414, 415, 416,
        501, 601, 701,
        801, 802, 804, 803, 805, 806,
        901, 1001, 1201, 1202,
        1401, 1402, 1403, 1404,
        9999]::SMALLINT[]));

-- elemnat_elemento_hidrografico_l: expandir CHECK para tipo (+18)
ALTER TABLE edgv.elemnat_elemento_hidrografico_l
    DROP CONSTRAINT elemnat_elemento_hidrografico_l_tipo_check;
ALTER TABLE edgv.elemnat_elemento_hidrografico_l
    ADD CONSTRAINT elemnat_elemento_hidrografico_l_tipo_check
    CHECK (tipo = ANY(ARRAY[6, 9, 10, 11, 12, 18, 9999]::SMALLINT[]));

-- constr_deposito_a/p: remover CHECK de material_construcao (FK já garante integridade)
ALTER TABLE edgv.constr_deposito_a
    DROP CONSTRAINT constr_deposito_a_material_construcao_check;
ALTER TABLE edgv.constr_deposito_p
    DROP CONSTRAINT constr_deposito_p_material_construcao_check;

-- infra_via_deslocamento_l: remover CHECK de jurisdicao (FK já garante integridade)
ALTER TABLE edgv.infra_via_deslocamento_l
    DROP CONSTRAINT infra_via_deslocamento_l_jurisdicao_check;

-- dominios.posicao_relativa: adicionar 0 (Desconhecido) para fallback de dados externos
INSERT INTO dominios.posicao_relativa (code, code_name) VALUES (0, 'Desconhecido (0)')
    ON CONFLICT DO NOTHING;

-- infra_ferrovia_l.posicao_relativa: incluir 0 no CHECK
ALTER TABLE edgv.infra_ferrovia_l
    DROP CONSTRAINT infra_ferrovia_l_posicao_relativa_check;
ALTER TABLE edgv.infra_ferrovia_l
    ADD CONSTRAINT infra_ferrovia_l_posicao_relativa_check
    CHECK (posicao_relativa = ANY(ARRAY[0, 2, 3, 6, 9999]::SMALLINT[]));

-- infra_via_deslocamento_l.revestimento: incluir 0 no CHECK
ALTER TABLE edgv.infra_via_deslocamento_l
    DROP CONSTRAINT infra_via_deslocamento_l_revestimento_check;
ALTER TABLE edgv.infra_via_deslocamento_l
    ADD CONSTRAINT infra_via_deslocamento_l_revestimento_check
    CHECK (revestimento = ANY(ARRAY[0, 1, 2, 3, 4, 9999]::SMALLINT[]));

-- infra_via_deslocamento_l.administracao: incluir 3 (Municipal) e 6 (Particular), antes excluídos por bug
ALTER TABLE edgv.infra_via_deslocamento_l
    DROP CONSTRAINT infra_via_deslocamento_l_administracao_check;
ALTER TABLE edgv.infra_via_deslocamento_l
    ADD CONSTRAINT infra_via_deslocamento_l_administracao_check
    CHECK (administracao = ANY(ARRAY[0, 1, 2, 3, 6, 7, 9999]::SMALLINT[]));

-- infra_via_deslocamento_l.canteiro_divisorio: trocar FK booleano -> auxiliar (permite 0 = Desconhecido)
ALTER TABLE edgv.infra_via_deslocamento_l
    DROP CONSTRAINT infra_via_deslocamento_l_canteiro_divisorio_fk;
ALTER TABLE edgv.infra_via_deslocamento_l
    ADD CONSTRAINT infra_via_deslocamento_l_canteiro_divisorio_fk
    FOREIGN KEY (canteiro_divisorio) REFERENCES dominios.auxiliar (code);

-- Dedup de CHECKs com 9999 duplicado (bug em mastergen.py, já corrigido)
ALTER TABLE edgv.constr_edificacao_p
    DROP CONSTRAINT constr_edificacao_p_material_construcao_check;
ALTER TABLE edgv.constr_edificacao_p
    ADD CONSTRAINT constr_edificacao_p_material_construcao_check
    CHECK (material_construcao = ANY(ARRAY[0, 1, 2, 3, 4, 5, 97, 98, 9999]::SMALLINT[]));

ALTER TABLE edgv.infra_barragem_a
    DROP CONSTRAINT infra_barragem_a_material_construcao_check;
ALTER TABLE edgv.infra_barragem_a
    ADD CONSTRAINT infra_barragem_a_material_construcao_check
    CHECK (material_construcao = ANY(ARRAY[0, 1, 2, 3, 4, 5, 23, 9999]::SMALLINT[]));

-- Typo em domínio
UPDATE dominios.tipo_area_uso_especifico
    SET code_name = 'Área relacionada a edificação de ensino (6)'
    WHERE code = 6;

-- ===========================================
-- Tabelas removidas
-- ===========================================

-- infra_travessia_hidroviaria_p: classe passa a ser linha-only no Topo 2.0.
-- Travessias ponto devem ser redigitalizadas como linha (margem a margem)
-- em infra_travessia_hidroviaria_l ANTES do DROP. Backup opcional:
-- CREATE TABLE backup.infra_travessia_hidroviaria_p AS
--     SELECT * FROM edgv.infra_travessia_hidroviaria_p;
DROP TABLE IF EXISTS edgv.infra_travessia_hidroviaria_p;

-- ===========================================
-- Versão
-- ===========================================
ALTER TABLE public.db_metadata DROP CONSTRAINT edgvversioncheck;
UPDATE public.db_metadata SET edgvversion = 'EDGV Topo 2.0', dbimplversion = '0.9.1';
ALTER TABLE public.db_metadata ALTER COLUMN edgvversion SET DEFAULT 'EDGV Topo 2.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.9.1';
ALTER TABLE public.db_metadata
    ADD CONSTRAINT edgvversioncheck CHECK (edgvversion = 'EDGV Topo 2.0');

-- ===========================================
-- Incremento 0.11.0: cobertura continental America do Sul
-- (vulcao/cratera, crosta salina/salar, vegetacao arbustiva)
-- ===========================================
INSERT INTO dominios.tipo_elemento_fisiografico (code, code_name) VALUES
    (24, 'Vulcão (24)'),
    (25, 'Cratera (25)');
INSERT INTO dominios.tipo_veg (code, code_name, filter) VALUES
    (195, 'Cult - Irrigação desconhecida (195)', 'Vegetação Cultivada'),
    (1005, 'Terreno exposto - crosta salina (1005)', 'Terreno Exposto'),
    (1200, 'Vegetação arbustiva (1200)', 'Vegetação Arbustiva');

ALTER TABLE edgv.elemnat_elemento_fisiografico_a DROP CONSTRAINT elemnat_elemento_fisiografico_a_tipo_check;
ALTER TABLE edgv.elemnat_elemento_fisiografico_a ADD CONSTRAINT elemnat_elemento_fisiografico_a_tipo_check
    CHECK (tipo = ANY(ARRAY[15, 16, 21, 22, 23, 24, 25, 9999]::SMALLINT[]));
ALTER TABLE edgv.elemnat_elemento_fisiografico_p DROP CONSTRAINT elemnat_elemento_fisiografico_p_tipo_check;
ALTER TABLE edgv.elemnat_elemento_fisiografico_p ADD CONSTRAINT elemnat_elemento_fisiografico_p_tipo_check
    CHECK (tipo = ANY(ARRAY[15, 16, 19, 20, 21, 22, 24, 25, 9999]::SMALLINT[]));

UPDATE public.db_metadata SET dbimplversion = '0.11.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.11.0';

-- ===========================================
-- Incremento 0.12.0: codigos B1-B5 do stress test GeoSwarm
-- (defesa civil, pericia forense, socioeducativo, nos de gas, SUAS)
-- constr_edificacao nao tem CHECK de tipo (so FK) -- basta o INSERT no dominio
-- ===========================================
INSERT INTO dominios.tipo_edificacao (code, code_name, filter) VALUES
    (2102, 'Ssoc – Equipamento público de proteção social (2102)', 'Edificação de desenvolvimento social'),
    (2602, 'Comb - Estação de compressão de gás (2602)', 'Infraestrutura de combustíveis'),
    (2603, 'Comb - Polo de processamento de gás (2603)', 'Infraestrutura de combustíveis'),
    (2604, 'Comb - Terminal de GNL/regaseificação (2604)', 'Infraestrutura de combustíveis'),
    (2605, 'Comb - Base de distribuição de combustíveis (2605)', 'Infraestrutura de combustíveis'),
    (3010, 'Seg - Defesa Civil (3010)', 'Edificação de segurança pública'),
    (3011, 'Seg - Perícia forense (3011)', 'Edificação de segurança pública'),
    (3012, 'Seg - Unidade socioeducativa (3012)', 'Edificação de segurança pública');

UPDATE public.db_metadata SET dbimplversion = '0.12.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.12.0';

-- ===========================================
-- Incremento 0.13.0: cruzamento com a ET-EDGV SPU 4.0
-- (limites maritimos como tipo; calado da hidrovia; ISO do pais)
-- ===========================================

-- 1) Limite maritimo vira tipo; remove o booleano `maritimo`
INSERT INTO dominios.tipo_limite_legal (code, code_name) VALUES
    (5, 'Mar Territorial (12 MN) (5)'),
    (6, 'Zona Contígua (24 MN) (6)'),
    (7, 'Zona Econômica Exclusiva (200 MN) (7)');

ALTER TABLE edgv.llp_limite_legal_l DROP CONSTRAINT IF EXISTS llp_limite_legal_l_maritimo_fk;
ALTER TABLE edgv.llp_limite_legal_l DROP COLUMN IF EXISTS maritimo;

-- 2) Calado da hidrovia (parte do gap 3.0 A1; navegabilidade nao entra, e redundante)
ALTER TABLE edgv.infra_trecho_hidroviario_l ADD COLUMN calado_max_seca real;

-- 3) Codigo ISO 3166-1 alpha-3 do pais
ALTER TABLE edgv.llp_limite_legal_a ADD COLUMN cod_iso varchar(3);

UPDATE public.db_metadata SET dbimplversion = '0.13.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.13.0';

-- ===========================================
-- Incremento 0.14.0 (modelo 2026-07-11, tiles 2026-07-12)
-- Modelo: tipo_localidade 11 (Bairro), alvo do subtype neighborhood do Overture.
-- Tiles (sem DDL de modelo): rotulo de toda feicao vem de texto_edicao (derivado
-- `rotulo`) e a camada derivada rotulo_area carrega os rotulos de poligono.
-- ===========================================
INSERT INTO dominios.tipo_localidade (code, code_name) VALUES
    (11, 'Bairro (11)');

UPDATE public.db_metadata SET dbimplversion = '0.14.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.14.0';

-- ===========================================
-- Incremento 0.15.0 (2026-07-19 / 2026-07-22)
-- Cemiterio generico e assentamento rural. O `edgv_topo_20.sql` ja nascia em
-- 0.15.0; este incremento estava faltando para quem migra de uma base 0.14.0.
-- ===========================================

-- 1) Cemiterio - Desconhecido: o grupo tinha 101-108, todos declarando tradicao
-- religiosa ou forma construtiva, e nenhum para "e cemiterio, o tipo nao se
-- sabe". Slot x00, a convencao do modelo para o generico de um grupo.
INSERT INTO dominios.tipo_ocupacao_solo (code, code_name, filter) VALUES
    (100, 'Cemitério - Desconhecido (100)', 'Cemitério');

-- constr_ocupacao_solo_a / _p TEM CHECK de tipo: precisa recriar com o 100
ALTER TABLE edgv.constr_ocupacao_solo_a DROP CONSTRAINT IF EXISTS constr_ocupacao_solo_a_tipo_check;
ALTER TABLE edgv.constr_ocupacao_solo_a
     ADD CONSTRAINT constr_ocupacao_solo_a_tipo_check
     CHECK (tipo = ANY(ARRAY[100 :: SMALLINT, 101 :: SMALLINT, 102 :: SMALLINT, 103 :: SMALLINT, 104 :: SMALLINT, 105 :: SMALLINT, 106 :: SMALLINT, 107 :: SMALLINT, 108 :: SMALLINT, 201 :: SMALLINT, 202 :: SMALLINT, 203 :: SMALLINT, 204 :: SMALLINT, 205 :: SMALLINT, 206 :: SMALLINT, 207 :: SMALLINT, 298 :: SMALLINT, 404 :: SMALLINT, 405 :: SMALLINT, 406 :: SMALLINT, 409 :: SMALLINT, 414 :: SMALLINT, 415 :: SMALLINT, 416 :: SMALLINT, 501 :: SMALLINT, 601 :: SMALLINT, 701 :: SMALLINT, 801 :: SMALLINT, 802 :: SMALLINT, 804 :: SMALLINT, 803 :: SMALLINT, 805 :: SMALLINT, 806 :: SMALLINT, 901 :: SMALLINT, 1001 :: SMALLINT, 1201 :: SMALLINT, 1202 :: SMALLINT, 1401 :: SMALLINT, 1402 :: SMALLINT, 1403 :: SMALLINT, 1404 :: SMALLINT, 9999 :: SMALLINT]));

ALTER TABLE edgv.constr_ocupacao_solo_p DROP CONSTRAINT IF EXISTS constr_ocupacao_solo_p_tipo_check;
ALTER TABLE edgv.constr_ocupacao_solo_p
     ADD CONSTRAINT constr_ocupacao_solo_p_tipo_check
     CHECK (tipo = ANY(ARRAY[100 :: SMALLINT, 101 :: SMALLINT, 102 :: SMALLINT, 103 :: SMALLINT, 104 :: SMALLINT, 105 :: SMALLINT, 106 :: SMALLINT, 107 :: SMALLINT, 108 :: SMALLINT, 201 :: SMALLINT, 202 :: SMALLINT, 203 :: SMALLINT, 204 :: SMALLINT, 205 :: SMALLINT, 206 :: SMALLINT, 207 :: SMALLINT, 298 :: SMALLINT, 701 :: SMALLINT, 801 :: SMALLINT, 802 :: SMALLINT, 804 :: SMALLINT, 803 :: SMALLINT, 805 :: SMALLINT, 806 :: SMALLINT, 1101 :: SMALLINT, 1201 :: SMALLINT, 1202 :: SMALLINT, 1601 :: SMALLINT, 1602 :: SMALLINT, 1603 :: SMALLINT, 1604 :: SMALLINT, 1605 :: SMALLINT, 1606 :: SMALLINT, 1607 :: SMALLINT, 1608 :: SMALLINT, 1609 :: SMALLINT, 1610 :: SMALLINT, 1611 :: SMALLINT, 1612 :: SMALLINT, 1613 :: SMALLINT, 1614 :: SMALLINT, 9999 :: SMALLINT]));

-- 2) Assentamento rural: alvo das 6.444 feicoes do Acervo Fundiario do INCRA.
-- llp_limite_especial_a nao tem CHECK de tipo (so FK) -- basta o INSERT.
INSERT INTO dominios.tipo_limite_especial (code, code_name) VALUES
    (4, 'Assentamento rural (4)');

UPDATE public.db_metadata SET dbimplversion = '0.15.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.15.0';

-- ===========================================
-- Incremento 0.16.0 (2026-08-04)
-- simb_ponto de volta em infra_pista_pouso_l e _a. A coluna existia na Topo 1.4
-- e sumiu da 2.0 sem entrada de remocao. Os QML do ferramentas_edicao filtram
-- por ela; sem a coluna a pista nao desenha.
-- ===========================================

ALTER TABLE edgv.infra_pista_pouso_l ADD COLUMN IF NOT EXISTS simb_ponto smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.infra_pista_pouso_a ADD COLUMN IF NOT EXISTS simb_ponto smallint NOT NULL DEFAULT 9999;

ALTER TABLE edgv.infra_pista_pouso_l
    ADD CONSTRAINT infra_pista_pouso_l_simb_ponto_fk
    FOREIGN KEY (simb_ponto) REFERENCES dominios.booleano (code);
ALTER TABLE edgv.infra_pista_pouso_a
    ADD CONSTRAINT infra_pista_pouso_a_simb_ponto_fk
    FOREIGN KEY (simb_ponto) REFERENCES dominios.booleano (code);

-- Base ja carregada: 2 (Nao) desenha a pista pelo tracado real. O 1 (Sim), que
-- troca o tracado pelo simbolo de ponto, e decisao de edicao folha a folha.
UPDATE edgv.infra_pista_pouso_l SET simb_ponto = 2 WHERE simb_ponto = 9999;
UPDATE edgv.infra_pista_pouso_a SET simb_ponto = 2 WHERE simb_ponto = 9999;

UPDATE public.db_metadata SET dbimplversion = '0.16.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.16.0';

-- ===========================================
-- Incremento 0.17.0 (2026-09-19)
-- Limite legal por delimitador e centroide, e tipo no delimitador do limite
-- especial, para construir por nivel (legal) e por regime (especial).
-- ===========================================

ALTER TABLE edgv.delimitador_limite_especial_l ADD COLUMN IF NOT EXISTS tipo smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.delimitador_limite_especial_l
    ADD CONSTRAINT delimitador_limite_especial_l_tipo_fk
    FOREIGN KEY (tipo) REFERENCES dominios.tipo_limite_especial (code) MATCH FULL;

CREATE TABLE edgv.delimitador_limite_legal_l(
	 id uuid NOT NULL DEFAULT uuid_generate_v4(),
	 tipo smallint NOT NULL DEFAULT 9999,
	 observacao varchar(255),
	 geom geometry(MultiLinestring, 4674),
	 CONSTRAINT delimitador_limite_legal_l_pk PRIMARY KEY (id) WITH (FILLFACTOR = 80),
	 CONSTRAINT delimitador_limite_legal_l_tipo_fk FOREIGN KEY (tipo)
	 REFERENCES dominios.tipo_limite_legal (code) MATCH FULL
);
CREATE INDEX delimitador_limite_legal_l_geom ON edgv.delimitador_limite_legal_l USING gist (geom);

CREATE TABLE edgv.centroide_limite_legal_p(
	 id uuid NOT NULL DEFAULT uuid_generate_v4(),
	 nome varchar(255),
	 tipo smallint NOT NULL DEFAULT 9999,
	 geometria_aproximada smallint NOT NULL DEFAULT 9999,
	 sigla varchar(10),
	 geocodigo_ibge varchar(15),
	 cod_iso varchar(3),
	 populacao integer,
	 observacao varchar(255),
	 geom geometry(MultiPoint, 4674),
	 CONSTRAINT centroide_limite_legal_p_pk PRIMARY KEY (id) WITH (FILLFACTOR = 80),
	 CONSTRAINT centroide_limite_legal_p_tipo_fk FOREIGN KEY (tipo)
	 REFERENCES dominios.tipo_limite_legal (code) MATCH FULL,
	 CONSTRAINT centroide_limite_legal_p_geometria_aproximada_fk FOREIGN KEY (geometria_aproximada)
	 REFERENCES dominios.booleano (code) MATCH FULL
);
CREATE INDEX centroide_limite_legal_p_geom ON edgv.centroide_limite_legal_p USING gist (geom);

-- As duas tabelas novas recebem colunas de qualidade, gatilhos e metadados de
-- producao reaplicando edgv_topo_20_extension.sql, cujos lacos percorrem
-- geometry_columns e sao idempotentes.

UPDATE public.db_metadata SET dbimplversion = '0.17.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.17.0';

-- ===========================================
-- Incremento 0.18.0 (2026-09-29)
-- A linha natural marca o limite (limite_legal, limite_especial, em_litigio),
-- os delimitadores de limite perdem o tipo e o centroide ganha codigo_uf.
-- ATENCAO: o DROP de tipo apaga o nivel das divisas. Numa base viva, prove
-- antes que a UF juntada pelo codigo_uf iguala a UF construida pelo tipo.
-- ===========================================

ALTER TABLE edgv.elemnat_trecho_drenagem_l ADD COLUMN IF NOT EXISTS limite_legal smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.elemnat_trecho_drenagem_l
    ADD CONSTRAINT elemnat_trecho_drenagem_l_limite_legal_fk
    FOREIGN KEY (limite_legal) REFERENCES dominios.booleano (code) MATCH FULL;
ALTER TABLE edgv.elemnat_trecho_drenagem_l ADD COLUMN IF NOT EXISTS limite_especial smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.elemnat_trecho_drenagem_l
    ADD CONSTRAINT elemnat_trecho_drenagem_l_limite_especial_fk
    FOREIGN KEY (limite_especial) REFERENCES dominios.booleano (code) MATCH FULL;
ALTER TABLE edgv.elemnat_trecho_drenagem_l ADD COLUMN IF NOT EXISTS em_litigio smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.elemnat_trecho_drenagem_l
    ADD CONSTRAINT elemnat_trecho_drenagem_l_em_litigio_fk
    FOREIGN KEY (em_litigio) REFERENCES dominios.booleano (code) MATCH FULL;

ALTER TABLE edgv.delimitador_massa_dagua_l ADD COLUMN IF NOT EXISTS limite_legal smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.delimitador_massa_dagua_l
    ADD CONSTRAINT delimitador_massa_dagua_l_limite_legal_fk
    FOREIGN KEY (limite_legal) REFERENCES dominios.booleano (code) MATCH FULL;
ALTER TABLE edgv.delimitador_massa_dagua_l ADD COLUMN IF NOT EXISTS limite_especial smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.delimitador_massa_dagua_l
    ADD CONSTRAINT delimitador_massa_dagua_l_limite_especial_fk
    FOREIGN KEY (limite_especial) REFERENCES dominios.booleano (code) MATCH FULL;
ALTER TABLE edgv.delimitador_massa_dagua_l ADD COLUMN IF NOT EXISTS em_litigio smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.delimitador_massa_dagua_l
    ADD CONSTRAINT delimitador_massa_dagua_l_em_litigio_fk
    FOREIGN KEY (em_litigio) REFERENCES dominios.booleano (code) MATCH FULL;

ALTER TABLE edgv.infra_via_deslocamento_l ADD COLUMN IF NOT EXISTS limite_legal smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.infra_via_deslocamento_l
    ADD CONSTRAINT infra_via_deslocamento_l_limite_legal_fk
    FOREIGN KEY (limite_legal) REFERENCES dominios.booleano (code) MATCH FULL;
ALTER TABLE edgv.infra_via_deslocamento_l ADD COLUMN IF NOT EXISTS limite_especial smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.infra_via_deslocamento_l
    ADD CONSTRAINT infra_via_deslocamento_l_limite_especial_fk
    FOREIGN KEY (limite_especial) REFERENCES dominios.booleano (code) MATCH FULL;
ALTER TABLE edgv.infra_via_deslocamento_l ADD COLUMN IF NOT EXISTS em_litigio smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.infra_via_deslocamento_l
    ADD CONSTRAINT infra_via_deslocamento_l_em_litigio_fk
    FOREIGN KEY (em_litigio) REFERENCES dominios.booleano (code) MATCH FULL;

ALTER TABLE edgv.infra_ferrovia_l ADD COLUMN IF NOT EXISTS limite_legal smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.infra_ferrovia_l
    ADD CONSTRAINT infra_ferrovia_l_limite_legal_fk
    FOREIGN KEY (limite_legal) REFERENCES dominios.booleano (code) MATCH FULL;
ALTER TABLE edgv.infra_ferrovia_l ADD COLUMN IF NOT EXISTS limite_especial smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.infra_ferrovia_l
    ADD CONSTRAINT infra_ferrovia_l_limite_especial_fk
    FOREIGN KEY (limite_especial) REFERENCES dominios.booleano (code) MATCH FULL;
ALTER TABLE edgv.infra_ferrovia_l ADD COLUMN IF NOT EXISTS em_litigio smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.infra_ferrovia_l
    ADD CONSTRAINT infra_ferrovia_l_em_litigio_fk
    FOREIGN KEY (em_litigio) REFERENCES dominios.booleano (code) MATCH FULL;

ALTER TABLE edgv.llp_delimitacao_fisica_l ADD COLUMN IF NOT EXISTS limite_legal smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.llp_delimitacao_fisica_l
    ADD CONSTRAINT llp_delimitacao_fisica_l_limite_legal_fk
    FOREIGN KEY (limite_legal) REFERENCES dominios.booleano (code) MATCH FULL;
ALTER TABLE edgv.llp_delimitacao_fisica_l ADD COLUMN IF NOT EXISTS limite_especial smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.llp_delimitacao_fisica_l
    ADD CONSTRAINT llp_delimitacao_fisica_l_limite_especial_fk
    FOREIGN KEY (limite_especial) REFERENCES dominios.booleano (code) MATCH FULL;
ALTER TABLE edgv.llp_delimitacao_fisica_l ADD COLUMN IF NOT EXISTS em_litigio smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.llp_delimitacao_fisica_l
    ADD CONSTRAINT llp_delimitacao_fisica_l_em_litigio_fk
    FOREIGN KEY (em_litigio) REFERENCES dominios.booleano (code) MATCH FULL;

ALTER TABLE edgv.delimitador_limite_legal_l DROP CONSTRAINT IF EXISTS delimitador_limite_legal_l_tipo_fk;
ALTER TABLE edgv.delimitador_limite_legal_l DROP COLUMN IF EXISTS tipo;
ALTER TABLE edgv.delimitador_limite_legal_l ADD COLUMN IF NOT EXISTS em_litigio smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.delimitador_limite_legal_l
    ADD CONSTRAINT delimitador_limite_legal_l_em_litigio_fk
    FOREIGN KEY (em_litigio) REFERENCES dominios.booleano (code) MATCH FULL;

ALTER TABLE edgv.delimitador_limite_especial_l DROP CONSTRAINT IF EXISTS delimitador_limite_especial_l_tipo_fk;
ALTER TABLE edgv.delimitador_limite_especial_l DROP COLUMN IF EXISTS tipo;

ALTER TABLE edgv.centroide_limite_legal_p ADD COLUMN IF NOT EXISTS codigo_uf varchar(20);
ALTER TABLE edgv.llp_limite_legal_a ADD COLUMN IF NOT EXISTS codigo_uf varchar(20);

UPDATE public.db_metadata SET dbimplversion = '0.18.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.18.0';

-- ===========================================
-- Incremento 0.19.0 (2026-09-30)
-- Autoria, datas de edição, linhagem e depreciação passam ao histórico do
-- DSG Versioning (seção 1.7); confiabilidade e escala máxima autoritativa
-- passam a ser calculadas na leitura. Depois deste bloco, reaplique
-- edgv_topo_20_extension.sql.
-- ATENCAO: o DROP das colunas operador_*, data_criacao e data_atualizacao
-- apaga a autoria e as datas gravadas. Numa base viva, exporte-as antes para
-- a importação inicial do DSG Versioning.
-- ===========================================

DO $$DECLARE r record; n bigint;
BEGIN
    IF to_regclass('edgv.linhagem_feicao') IS NOT NULL THEN
        EXECUTE 'SELECT count(*) FROM edgv.linhagem_feicao' INTO n;
        IF n > 0 THEN
            RAISE EXCEPTION 'edgv.linhagem_feicao tem % linhas: registre a linhagem no DSG Versioning antes', n;
        END IF;
    END IF;
    FOR r IN SELECT table_name AS f_table_name FROM information_schema.columns
             WHERE table_schema = 'edgv' AND column_name = 'status_ciclo_vida' LOOP
        EXECUTE format('SELECT count(*) FROM edgv.%I WHERE status_ciclo_vida = 4', r.f_table_name) INTO n;
        IF n > 0 THEN
            RAISE EXCEPTION 'edgv.% tem % feicoes depreciadas: registre a depreciacao no DSG Versioning antes', r.f_table_name, n;
        END IF;
    END LOOP;
END$$;

DO $$DECLARE r record;
BEGIN
    FOR r IN SELECT f_table_name FROM public.geometry_columns WHERE f_table_schema = 'edgv' LOOP
        EXECUTE format('DROP TRIGGER IF EXISTS b_preenche_metadado ON edgv.%I', r.f_table_name);
        EXECUTE format('DROP TRIGGER IF EXISTS c_computa_qualidade ON edgv.%I', r.f_table_name);
        EXECUTE format('ALTER TABLE edgv.%I'
            ' DROP COLUMN IF EXISTS operador_criacao, DROP COLUMN IF EXISTS data_criacao,'
            ' DROP COLUMN IF EXISTS operador_atualizacao, DROP COLUMN IF EXISTS data_atualizacao,'
            ' DROP COLUMN IF EXISTS confiabilidade, DROP COLUMN IF EXISTS escala_maxima_autoritativa',
            r.f_table_name);
    END LOOP;
END$$;

DROP FUNCTION IF EXISTS public.preenche_metadado();
DROP FUNCTION IF EXISTS public.computa_qualidade();
DROP FUNCTION IF EXISTS public.recomputa_escala_idade();
DROP TABLE IF EXISTS edgv.linhagem_feicao;
DELETE FROM dominios.status_ciclo_vida WHERE code = 4;

UPDATE public.db_metadata SET dbimplversion = '0.19.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.19.0';

-- ===========================================
-- Incremento 0.20.0 (2026-09-30)
-- Nível do limite legal de volta à linha (tipo no delimitador, limite_legal
-- com o domínio tipo_limite_legal), hidrovia na drenagem, barragem, dique,
-- corte e aterro em tipo_elemento_viario. Não toca autoria, datas nem
-- gatilhos: aplica-se também sobre um banco ainda na 0.18.0.
-- ===========================================

INSERT INTO dominios.tipo_elemento_viario (code, code_name, filter) VALUES
    (601, 'Barragem (601)', 'Barragem'), (602, 'Dique (602)', 'Barragem'),
    (701, 'Corte (701)', 'Alteração fisiográfica'), (702, 'Aterro (702)', 'Alteração fisiográfica');
INSERT INTO dominios.tipo_limite_legal (code, code_name) VALUES (97, 'Não aplicável (97)');

ALTER TABLE edgv.infra_via_deslocamento_l DROP CONSTRAINT IF EXISTS infra_via_deslocamento_l_tipo_elemento_viario_check;
ALTER TABLE edgv.infra_via_deslocamento_l
	 ADD CONSTRAINT infra_via_deslocamento_l_tipo_elemento_viario_check 
	 CHECK (tipo_elemento_viario = ANY(ARRAY[101 :: SMALLINT, 102 :: SMALLINT, 201 :: SMALLINT, 202 :: SMALLINT, 203 :: SMALLINT, 204 :: SMALLINT, 205 :: SMALLINT, 301 :: SMALLINT, 302 :: SMALLINT, 401 :: SMALLINT, 402 :: SMALLINT, 601 :: SMALLINT, 602 :: SMALLINT, 701 :: SMALLINT, 702 :: SMALLINT, 97 :: SMALLINT, 9999 :: SMALLINT]));
ALTER TABLE edgv.infra_via_deslocamento_l DROP CONSTRAINT IF EXISTS infra_via_deslocamento_l_material_construcao_ele_f3bda3e2_check;
ALTER TABLE edgv.infra_via_deslocamento_l
	 ADD CONSTRAINT infra_via_deslocamento_l_material_construcao_ele_f3bda3e2_check 
	 CHECK (material_construcao_elemento_viario = ANY(ARRAY[0 :: SMALLINT, 1 :: SMALLINT, 2 :: SMALLINT, 3 :: SMALLINT, 4 :: SMALLINT, 5 :: SMALLINT, 23 :: SMALLINT, 97 :: SMALLINT, 98 :: SMALLINT, 9999 :: SMALLINT]));
ALTER TABLE edgv.infra_ferrovia_l DROP CONSTRAINT IF EXISTS infra_ferrovia_l_tipo_elemento_viario_check;
ALTER TABLE edgv.infra_ferrovia_l
	 ADD CONSTRAINT infra_ferrovia_l_tipo_elemento_viario_check 
	 CHECK (tipo_elemento_viario = ANY(ARRAY[101 :: SMALLINT, 102 :: SMALLINT, 201 :: SMALLINT, 202 :: SMALLINT, 203 :: SMALLINT, 204 :: SMALLINT, 205 :: SMALLINT, 301 :: SMALLINT, 302 :: SMALLINT, 601 :: SMALLINT, 602 :: SMALLINT, 701 :: SMALLINT, 702 :: SMALLINT, 97 :: SMALLINT, 9999 :: SMALLINT]));
ALTER TABLE edgv.infra_ferrovia_l DROP CONSTRAINT IF EXISTS infra_ferrovia_l_material_construcao_elemento_viario_check;
ALTER TABLE edgv.infra_ferrovia_l
	 ADD CONSTRAINT infra_ferrovia_l_material_construcao_elemento_viario_check 
	 CHECK (material_construcao_elemento_viario = ANY(ARRAY[0 :: SMALLINT, 1 :: SMALLINT, 2 :: SMALLINT, 3 :: SMALLINT, 4 :: SMALLINT, 5 :: SMALLINT, 23 :: SMALLINT, 97 :: SMALLINT, 98 :: SMALLINT, 9999 :: SMALLINT]));

ALTER TABLE edgv.elemnat_trecho_drenagem_l DROP CONSTRAINT IF EXISTS elemnat_trecho_drenagem_l_limite_legal_fk;
ALTER TABLE edgv.elemnat_trecho_drenagem_l ADD CONSTRAINT elemnat_trecho_drenagem_l_limite_legal_fk FOREIGN KEY (limite_legal) REFERENCES dominios.tipo_limite_legal (code) MATCH FULL;
ALTER TABLE edgv.elemnat_trecho_drenagem_l
	 ADD CONSTRAINT elemnat_trecho_drenagem_l_limite_legal_check 
	 CHECK (limite_legal = ANY(ARRAY[1 :: SMALLINT, 2 :: SMALLINT, 3 :: SMALLINT, 4 :: SMALLINT, 97 :: SMALLINT, 9999 :: SMALLINT]));
ALTER TABLE edgv.infra_via_deslocamento_l DROP CONSTRAINT IF EXISTS infra_via_deslocamento_l_limite_legal_fk;
ALTER TABLE edgv.infra_via_deslocamento_l ADD CONSTRAINT infra_via_deslocamento_l_limite_legal_fk FOREIGN KEY (limite_legal) REFERENCES dominios.tipo_limite_legal (code) MATCH FULL;
ALTER TABLE edgv.infra_via_deslocamento_l
	 ADD CONSTRAINT infra_via_deslocamento_l_limite_legal_check 
	 CHECK (limite_legal = ANY(ARRAY[1 :: SMALLINT, 2 :: SMALLINT, 3 :: SMALLINT, 4 :: SMALLINT, 97 :: SMALLINT, 9999 :: SMALLINT]));
ALTER TABLE edgv.infra_ferrovia_l DROP CONSTRAINT IF EXISTS infra_ferrovia_l_limite_legal_fk;
ALTER TABLE edgv.infra_ferrovia_l ADD CONSTRAINT infra_ferrovia_l_limite_legal_fk FOREIGN KEY (limite_legal) REFERENCES dominios.tipo_limite_legal (code) MATCH FULL;
ALTER TABLE edgv.infra_ferrovia_l
	 ADD CONSTRAINT infra_ferrovia_l_limite_legal_check 
	 CHECK (limite_legal = ANY(ARRAY[1 :: SMALLINT, 2 :: SMALLINT, 3 :: SMALLINT, 4 :: SMALLINT, 97 :: SMALLINT, 9999 :: SMALLINT]));
ALTER TABLE edgv.llp_delimitacao_fisica_l DROP CONSTRAINT IF EXISTS llp_delimitacao_fisica_l_limite_legal_fk;
ALTER TABLE edgv.llp_delimitacao_fisica_l ADD CONSTRAINT llp_delimitacao_fisica_l_limite_legal_fk FOREIGN KEY (limite_legal) REFERENCES dominios.tipo_limite_legal (code) MATCH FULL;
ALTER TABLE edgv.llp_delimitacao_fisica_l
	 ADD CONSTRAINT llp_delimitacao_fisica_l_limite_legal_check 
	 CHECK (limite_legal = ANY(ARRAY[1 :: SMALLINT, 2 :: SMALLINT, 3 :: SMALLINT, 4 :: SMALLINT, 97 :: SMALLINT, 9999 :: SMALLINT]));
ALTER TABLE edgv.delimitador_massa_dagua_l DROP CONSTRAINT IF EXISTS delimitador_massa_dagua_l_limite_legal_fk;
ALTER TABLE edgv.delimitador_massa_dagua_l ADD CONSTRAINT delimitador_massa_dagua_l_limite_legal_fk FOREIGN KEY (limite_legal) REFERENCES dominios.tipo_limite_legal (code) MATCH FULL;
ALTER TABLE edgv.delimitador_massa_dagua_l
	 ADD CONSTRAINT delimitador_massa_dagua_l_limite_legal_check 
	 CHECK (limite_legal = ANY(ARRAY[1 :: SMALLINT, 2 :: SMALLINT, 3 :: SMALLINT, 4 :: SMALLINT, 97 :: SMALLINT, 9999 :: SMALLINT]));

ALTER TABLE edgv.llp_limite_legal_l DROP CONSTRAINT IF EXISTS llp_limite_legal_l_tipo_check;
ALTER TABLE edgv.llp_limite_legal_l
	 ADD CONSTRAINT llp_limite_legal_l_tipo_check 
	 CHECK (tipo = ANY(ARRAY[1 :: SMALLINT, 2 :: SMALLINT, 3 :: SMALLINT, 4 :: SMALLINT, 5 :: SMALLINT, 6 :: SMALLINT, 7 :: SMALLINT, 9999 :: SMALLINT]));
ALTER TABLE edgv.llp_limite_legal_a DROP CONSTRAINT IF EXISTS llp_limite_legal_a_tipo_check;
ALTER TABLE edgv.llp_limite_legal_a
	 ADD CONSTRAINT llp_limite_legal_a_tipo_check 
	 CHECK (tipo = ANY(ARRAY[1 :: SMALLINT, 2 :: SMALLINT, 3 :: SMALLINT, 4 :: SMALLINT, 5 :: SMALLINT, 6 :: SMALLINT, 7 :: SMALLINT, 9999 :: SMALLINT]));
ALTER TABLE edgv.centroide_limite_legal_p DROP CONSTRAINT IF EXISTS centroide_limite_legal_p_tipo_check;
ALTER TABLE edgv.centroide_limite_legal_p
	 ADD CONSTRAINT centroide_limite_legal_p_tipo_check 
	 CHECK (tipo = ANY(ARRAY[1 :: SMALLINT, 2 :: SMALLINT, 3 :: SMALLINT, 4 :: SMALLINT, 9999 :: SMALLINT]));

ALTER TABLE edgv.delimitador_limite_legal_l ADD COLUMN IF NOT EXISTS tipo smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.delimitador_limite_legal_l ADD CONSTRAINT delimitador_limite_legal_l_tipo_fk FOREIGN KEY (tipo) REFERENCES dominios.tipo_limite_legal (code) MATCH FULL;
ALTER TABLE edgv.delimitador_limite_legal_l
	 ADD CONSTRAINT delimitador_limite_legal_l_tipo_check 
	 CHECK (tipo = ANY(ARRAY[1 :: SMALLINT, 2 :: SMALLINT, 3 :: SMALLINT, 4 :: SMALLINT, 9999 :: SMALLINT]));

ALTER TABLE edgv.elemnat_trecho_drenagem_l ADD COLUMN IF NOT EXISTS hidrovia smallint NOT NULL DEFAULT 9999;
ALTER TABLE edgv.elemnat_trecho_drenagem_l ADD CONSTRAINT elemnat_trecho_drenagem_l_hidrovia_fk FOREIGN KEY (hidrovia) REFERENCES dominios.booleano (code) MATCH FULL;
ALTER TABLE edgv.elemnat_trecho_drenagem_l ADD COLUMN IF NOT EXISTS nome_hidrovia varchar(255);
ALTER TABLE edgv.elemnat_trecho_drenagem_l ADD COLUMN IF NOT EXISTS calado_max_seca real;

ALTER TABLE edgv.infra_trecho_hidroviario_l DROP CONSTRAINT IF EXISTS infra_trecho_hidroviario_l_situacao_fisica_fk;
ALTER TABLE edgv.infra_trecho_hidroviario_l DROP COLUMN IF EXISTS situacao_fisica;

UPDATE public.db_metadata SET dbimplversion = '0.20.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.20.0';

-- ===========================================
-- Incremento 0.20.1 (2026-11-27)
-- Erros de digitação nos domínios (seção 1.9). Só texto.
-- ===========================================
SET client_encoding TO 'UTF8';  -- o texto tem acento: sem isto o psql no Windows grava em dobro
UPDATE dominios.referencial_grav SET code_name = 'Potsdam 1930 (1)' WHERE code = 1;
UPDATE dominios.tipo_edificacao SET code_name = 'Ind - Indústria de edição, impressão e reprodução de gravações (1022)' WHERE code = 1022;
UPDATE dominios.tipo_edificacao SET code_name = 'Ind - Fabricação de máquinas de escritório e equipamentos de informática (1030)' WHERE code = 1030;
UPDATE dominios.tipo_edificacao SET code_name = 'Pub Civ - Produção ou pesquisa pública (1306)' WHERE code = 1306;
UPDATE dominios.tipo_edificacao SET code_name = 'Pub Civ - Assembleia legislativa (1309)' WHERE code = 1309;
UPDATE dominios.tipo_edificacao SET code_name = 'Aero - Serviço de Combate a incêndios (SCI) (2430)' WHERE code = 2430;
UPDATE dominios.tipo_edificacao SET code_name = 'Seg – Posto polícia militar (3002)' WHERE code = 3002;
UPDATE dominios.tipo_elemento_hidrografico SET code_name = 'Recife contíguo (18)' WHERE code = 18;
UPDATE dominios.tipo_ocupacao_solo SET code_name = 'Campo/Quadra de polo (204)' WHERE code = 204;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1601;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1602;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1603;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1604;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1605;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1606;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1607;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1608;
UPDATE dominios.tipo_ocupacao_solo SET code_name = 'Estação de radiossonda (1609)', filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1609;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1610;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1611;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1612;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1613;
UPDATE dominios.tipo_ocupacao_solo SET filter = 'Ponto de estação de medição de fenômenos' WHERE code = 1614;
UPDATE dominios.tipo_pto SET code_name = 'Referência de Nível – RN (2)' WHERE code = 2;

UPDATE public.db_metadata SET dbimplversion = '0.20.1';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '0.20.1';

-- ===========================================
-- Incremento 1.0.0 (2026-12-07, revisto em 2026-12-12)
-- A carta ortoimagem passa à Topo 2.0 (seção 1.10): tabela
-- edicao_articulacao_imagem_a e o buffer do texto genérico. A qualidade sai
-- da feição para o SAP 3.0, e a completude vira a classe
-- aux_completude_subfase_a. Depois deste bloco, reaplique
-- edgv_topo_20_extension.sql: ela dá o geocodigo às tabelas novas e cria
-- edgv.carga_fonte, edgv.proveniencia_feicao e o UNIQUE da completude.
-- ATENÇÃO: o DROP das colunas de qualidade e da edgv.completude_subfase apaga
-- o que estiver gravado nelas. Numa base viva, exporte-as antes para a
-- importação do SAP 3.0.
-- ===========================================
CREATE TABLE edgv.edicao_articulacao_imagem_a(
	 id uuid NOT NULL DEFAULT uuid_generate_v4(),
	 nome_sensor varchar(255),
	 nome_abrev_sensor varchar(255),
	 data varchar(255),
	 tipo varchar(255),
	 plataforma varchar(255),
	 resolucao varchar(255),
	 bandas varchar(255),
	 nivel_produto varchar(255),
	 observacao varchar(255),
	 geom geometry(MultiPolygon, 4674),
	 CONSTRAINT edicao_articulacao_imagem_a_pk PRIMARY KEY (id)
	 WITH (FILLFACTOR = 80)
);
CREATE INDEX edicao_articulacao_imagem_a_geom ON edgv.edicao_articulacao_imagem_a USING gist (geom);
ALTER TABLE edgv.edicao_articulacao_imagem_a OWNER TO postgres;

ALTER TABLE edgv.edicao_texto_generico_p ADD COLUMN cor_buffer varchar(255), ADD COLUMN tamanho_buffer real;
ALTER TABLE edgv.edicao_texto_generico_l ADD COLUMN cor_buffer varchar(255), ADD COLUMN tamanho_buffer real;

-- Qualidade fora da feição: as nove colunas (com elas saem as FKs e os
-- índices), as cinco funções e os domínios que só elas usavam.
DO $$DECLARE r record;
BEGIN
    FOR r IN SELECT f_table_name FROM public.geometry_columns WHERE f_table_schema = 'edgv' LOOP
        EXECUTE format('ALTER TABLE edgv.%I'
            ' DROP COLUMN IF EXISTS fontes, DROP COLUMN IF EXISTS status_ciclo_vida,'
            ' DROP COLUMN IF EXISTS validacao, DROP COLUMN IF EXISTS confirmacao_geometria,'
            ' DROP COLUMN IF EXISTS confirmacao_atributos, DROP COLUMN IF EXISTS acuracia_planimetrica,'
            ' DROP COLUMN IF EXISTS acuracia_altimetrica, DROP COLUMN IF EXISTS data_confirmacao,'
            ' DROP COLUMN IF EXISTS escala_minima_derivacao',
            r.f_table_name);
    END LOOP;
END$$;

DROP FUNCTION IF EXISTS public.celula_publicavel_inde(smallint, integer);
DROP FUNCTION IF EXISTS public.linha_derivacao(smallint, integer);
DROP FUNCTION IF EXISTS public.escala_maxima_autoritativa(smallint, smallint, smallint, smallint, real, date, date);
DROP FUNCTION IF EXISTS public.confiabilidade_feicao(smallint, smallint, smallint, real);
DROP FUNCTION IF EXISTS public.nivel_confirmacao(text);

DROP TABLE IF EXISTS dominios.status_ciclo_vida;
DROP TABLE IF EXISTS dominios.tipo_validacao;
DROP TABLE IF EXISTS dominios.confirmacao_geometria;
DROP TABLE IF EXISTS dominios.confirmacao_atributos;
DROP TABLE IF EXISTS dominios.metodo_aquisicao;
DROP TABLE IF EXISTS dominios.confiabilidade;

-- A completude vira classe do master. O domínio fica, com o 9999.
DROP TABLE IF EXISTS edgv.completude_subfase;

CREATE TABLE IF NOT EXISTS dominios.nivel_completude (
	 code smallint NOT NULL,
	 code_name text NOT NULL,
	 CONSTRAINT nivel_completude_pk PRIMARY KEY (code)
);
INSERT INTO dominios.nivel_completude (code,code_name) VALUES
	(1,'Não verificada (1)'),
	(2,'Ausência confirmada (2)'),
	(3,'Verificada 1:250.000 (3)'),
	(4,'Verificada 1:100.000 (4)'),
	(5,'Verificada 1:50.000 (5)'),
	(6,'Verificada 1:25.000 (6)'),
	(9999,'A SER PREENCHIDO (9999)')
ON CONFLICT DO NOTHING;
ALTER TABLE dominios.nivel_completude OWNER TO postgres;

CREATE TABLE edgv.aux_completude_subfase_a(
	 id uuid NOT NULL DEFAULT uuid_generate_v4(),
	 mi_25k varchar(20) NOT NULL,
	 subfase varchar(60) NOT NULL,
	 nivel_completude smallint NOT NULL,
	 observacao varchar(255),
	 geom geometry(MultiPolygon, 4674),
	 CONSTRAINT aux_completude_subfase_a_pk PRIMARY KEY (id)
	 WITH (FILLFACTOR = 80)
);
CREATE INDEX aux_completude_subfase_a_geom ON edgv.aux_completude_subfase_a USING gist (geom);
ALTER TABLE edgv.aux_completude_subfase_a OWNER TO postgres;
ALTER TABLE edgv.aux_completude_subfase_a
	 ADD CONSTRAINT aux_completude_subfase_a_nivel_completude_fk FOREIGN KEY (nivel_completude)
	 REFERENCES dominios.nivel_completude (code) MATCH FULL
	 ON UPDATE NO ACTION ON DELETE NO ACTION;
ALTER TABLE edgv.aux_completude_subfase_a ALTER COLUMN nivel_completude SET DEFAULT 9999;

UPDATE public.db_metadata SET dbimplversion = '1.0.0';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '1.0.0';
```

## 9. Impacto nos ESTILOS do plugin Ferramentas de Edição (2026-07-22)

Um changelog de modelo diz o que mudou no dado; esta seção diz **o que quebra no
`.qml`** e como tratar. Vale para os dois produtos do plugin, a carta topográfica
(`topoMap/2_0`) e a carta ortoimagem (`orthoMap/3_0`), que desde a rev 1.0.0
(seção 1.10) leem o mesmo modelo, a Topo 2.0. Até 2026-12-07 esta seção vivia
numa cópia do changelog da EDGV Orto 3.0, apagada junto com a modelagem.

Os estilos vivem em `dsgoficial/ferramentas_edicao`, branch `qgis4`, sob
`modules/mapBuilder/resources/products/<produto>/<versao>/styles/`, em três
pastas: `map/` (a carta), `mapEdition/` (a edição) e `elevationDiagram/` (o
diagrama de elevação). Contagem em 2026-07-22: **141 `.qml` no `topoMap/2_0`** e
**97 no `orthoMap/3_0`**.

### 9.1 Como se acha o que está quebrado

Não pelo changelog, que é prosa sobre o modelo, e sim **cruzando cada `.qml` com
o `master_file`**: para cada estilo, a tabela alvo é o nome do arquivo, e os
campos citados saem de quatro lugares do QML (o `attr` do renderer categorizado,
o `filter` das regras, o `expression` das propriedades dirigidas por dado e o
`fieldName` da rotulagem). Varrer por aspas pega nome de PROPRIEDADE do QML
(`color`, `size`, `offset`) e afoga o sinal; o alvo tem de ser explícito.

Três famílias de defeito aparecem, e elas se tratam de forma diferente.

### 9.2 Família A: camada pedida que o modelo não tem

**Esta é a família grave, e ela não está no `.qml` e sim no `camadas.json`**, que
é a lista do que o plugin PEDE ao banco. Um `.qml` órfão é cosmético; uma camada
pedida que não existe é falha de carga.

Medido em 2026-07-22: **8 de 80 camadas no `topoMap/2_0` e 5 de 52 no
`orthoMap/3_0`** não existiam no modelo.

| Camada pedida | Por quê |
|---|---|
| `infra_obstaculo_terrestre_p/l/a` | classe **removida** do modelo em 2026-07-08 (commit `4df156a`) |
| `infra_travessia_hidroviaria_p` | virou **linha-only**: a travessia é o percurso entre as margens, não um ponto |
| `infra_elemento_viario_p` | não existe como ponto no modelo |
| `edicao_simb_hidrografia_p/l` | classe auxiliar que nunca existiu |
| `infra_alteracao_fisiografica_antropica_a` | a classe é **só linha** |
| `elemnat_ponto_cotado_batimetrico_p`, `elemnat_curva_batimetrica_l` | **só no Orto**: existem na Topo 2.0 e NÃO no Orto 3.0 |

Corrigido em `dsgoficial/ferramentas_edicao`, branch `qgis4`, commit `bce62fc7`.

**Achado que explica a família inteira:** o `infra_obstaculo_terrestre` era classe
NOVA na 2.0 e foi removida antes da versão estável; o changelog está correto ao
não mencioná-la (a entrada saiu junto com a classe). O plugin, porém, foi
construído durante a janela em que ela existia. O commit de remoção diz que
atualizou os estilos, e atualizou os do repo do MODELO (tiles); o plugin é outro
repositório e ficou para trás.

**Falso positivo a não tratar:** `llp_localidade_p_250.qml` é variante de ESCALA
(1:250.000) da mesma classe, não classe própria. Qualquer varredura automática vai
sinalizá-lo; o sufixo `_250` é convenção do plugin.

**Não tratar sem tocar código:** `aux_grid_revisao_a.qml` parece órfão, mas o
`orderEditLayersAndAddStyle.py:270` ordena essa camada. Os dois modelos têm
`aux_revisao`, não `aux_grid_revisao`: o defeito é o NOME NO CÓDIGO, e renomear
passa do escopo "corrigir estilo".

### 9.3 Família B: campo citado que a classe não tem

O estilo referencia coluna que a classe perdeu (ou nunca teve). **Sintoma na
carta: o rótulo some ou a regra nunca casa, sem erro visível.**

| Estilo | Campo citado | Diagnóstico |
|---|---|---|
| `map/elemnat_ponto_cotado_batimetrico_p.qml` e `mapEdition/` | `label_x`, `label_y`, `ancora_horizontal`, `ancora_vertical` | estilo **copiado do `elemnat_ponto_cotado_p`**, que tem esses campos; o batimétrico só tem `profundidade`, `geometria_aproximada`, `visivel` e `texto_edicao` |
| `map/infra_pista_pouso_a.qml` e `_l.qml` (e `mapEdition/`) | `simb_ponto` | ~~campo que **não existe em classe nenhuma** do modelo~~ **RESOLVIDO em 2026-08-04:** o estilo estava certo e o modelo errado. A coluna existia na Topo 1.4 e a Topo 2.0 a perdeu em silêncio; voltou na rev 0.16.0 da Topo 2.0, em `infra_pista_pouso_l` e `_a` |
| `map/elemnat_elemento_fisiografico_l.qml` | `espacamento`, `tamanho_txt` | `espacamento` é campo do `edicao_texto_generico`, que o plugin preenche; a classe fisiográfica não o tem |
| `elevationDiagram/*.qml` (4) | `rotular_carta_mini`, `simbolizar_carta_mini` | campos da **carta mini**, produto distinto; dívida herdada de outro estilo |

**Falso positivo a não tratar:** `auxiliary_storage_labeling_positionx/y` é
armazenamento auxiliar do próprio QGIS, não coluna do modelo.

### 9.4 Família C: valor de domínio que o modelo não tem

O filtro cita um código que o domínio nunca teve ou deixou de ter. **É o sintoma
mais traiçoeiro: a regra simplesmente não casa e a feição não desenha**, sem erro.

| Estilo | Filtro | Domínio real |
|---|---|---|
| `map/elemnat_elemento_fisiografico_l.qml` | `tipo` = 1, 2, 12 | `tipo_elemento_fisiografico` começa em **8** (Escarpa); 1, 2 e 12 não existem |
| `infra_mobilidade_urbana_l.qml` (`map/` e `mapEdition/`) | `tipo` = 2 | `tipo_mobilidade_urbana` tem **um** código: 1 (Calçadão / Rua pedestre) |

**`infra_mobilidade_urbana_l`: corrigido.** A regra `tipo = 2` tinha label
**"Ciclovia"**, e o domínio `tipo_mobilidade_urbana` tem UM código (1, Calçadão /
Rua pedestre) na Topo 1.4 **e** na 2.0. O código 2 nunca existiu: a regra era um
desejo, não um mapeamento, e a feição nunca desenhou. Removida junto com o
símbolo tracejado que só ela usava, o que alinha o estilo à decisão do chefe de
2026-07-22 (ciclovia não entra na carta). Commit `bce62fc7`.

**`elemnat_elemento_fisiografico_l`: NÃO corrigido, por ser desenho e não
remapeamento.** O arquivo é **cópia 98,6% idêntica** do
`elemnat_toponimo_fisiografico_natural_l.qml`, e os códigos 1, 2 e 12 que ele
filtra são **Serra, Morro e Praia** de `tipo_toponimo_fisiografico` — outro
domínio. Foi aplicado à classe errada. Os tipos que valem para a LINHA em
`tipo_elemento_fisiografico` são **8 Escarpa, 13 Falésia, 14 Talude e 18 Falha**,
pela partição por primitiva do master file. Reescrever exige decidir que SÍMBOLO
cada um recebe, o que é desenho cartográfico e não conversão mecânica de código.

### 9.5 A regra que fecha esta seção

Toda mudança de domínio ou de coluna neste changelog (seções 1 a 7 e o changelog
da Topo 2.0) tem de responder a **três perguntas** antes de fechar:

1. algum `.qml` filtra por um código que saiu do domínio?
2. algum `.qml` cita coluna que a classe perdeu?
3. alguma classe mudou de primitiva, deixando `.qml` órfão?

O cruzamento é barato e mecânico. Sem ele, a mudança de modelo passa nos testes
do banco e quebra silenciosamente na carta, que é onde ninguém está olhando.
