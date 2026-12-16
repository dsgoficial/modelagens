# EDGV 3.0 Topo 1.4: changelog

A Topo 1.4 é o perfil topográfico de produção que antecede a EDGV Topo 2.0 (que vive no SAP 3.0, `1cgeo/controle_acervo`, pasta `modelo/edgv_topo_20/`, desde 2026-12-16) e segue em uso na transição do ferramental. Este arquivo começa na 1.4.7. O histórico anterior está no `git log` desta pasta.

O `edgv_300_topo_14.sql` NÃO se regenera do master: ele tem um CHECK de `llp_localidade_a.tipo` (1 a 4) feito à mão na 1.4.6, que o `mastergen.py` não produz. Mudança de texto entra pelos dois arquivos, por troca literal.

## 1.4.7 (2026-11-28): erros de digitação nos domínios

Só texto: nenhum código, tabela, coluna ou restrição muda. São os mesmos erros que a Topo 2.0 herdou daqui e corrigiu na 0.20.1, mais cinco que a 2.0 já escrevia certo.

| Domínio | Código | Era | Passa a ser |
|---------|--------|-----|-------------|
| `tipo_area_uso_especifico` | 6 | Área relacinada a edificação de ensino | Área relacionada a edificação de ensino |
| `tipo_area_uso_especifico` | 19 | ... a ruinas de valor histórico | ... a ruínas de valor histórico |
| `tipo_edificacao` | 1022 | Ind - Industria de edição, ... | Ind - Indústria de edição, ... |
| `tipo_edificacao` | 1030 | Ind - Fabriação de máquinas ... | Ind - Fabricação de máquinas ... |
| `tipo_edificacao` | 1306 | Pub Civ - Produção ou pequisa pública | Pub Civ - Produção ou pesquisa pública |
| `tipo_edificacao` | 1309 | Pub Civ - Assembléia legislativa | Pub Civ - Assembleia legislativa |
| `tipo_edificacao` | 1401, 1402 (valor e `filter`) | Habitacão indigena ... | Habitação indígena ... |
| `tipo_edificacao` | 2430 | Aero - Serviço de Combate à incendios (SCI) | Aero - Serviço de Combate a incêndios (SCI) |
| `tipo_edificacao` | 2601 (valor e `filter`) | Posto de combustivel | Posto de combustível |
| `tipo_edificacao` | 3002 | Seg – Posto policia militar | Seg – Posto polícia militar |
| `tipo_elemento_hidrografico` | 18 | Recife contiguo | Recife contíguo |
| `tipo_ocupacao_solo` | 204 | Campo/Quadra de pólo | Campo/Quadra de polo |
| `tipo_ocupacao_solo` | 1609 | Estação de rádiosonda | Estação de radiossonda |
| `tipo_ocupacao_solo` | 1601 a 1614 (`filter`) | Ponto de estacão de medição de fenômenos | Ponto de estação de medição de fenômenos |
| `tipo_pto` | 2 | Referëncia de Nível – RN | Referência de Nível – RN |
| `referencial_grav` | 1 | Postdam 1930 | Potsdam 1930 |

Banco existente na 1.4.6:

```sql
SET client_encoding TO 'UTF8';  -- o texto tem acento: sem isto o psql no Windows grava em dobro
UPDATE dominios.referencial_grav SET code_name = 'Potsdam 1930 (1)' WHERE code = 1;
UPDATE dominios.tipo_area_uso_especifico SET code_name = 'Área relacionada a edificação de ensino (6)' WHERE code = 6;
UPDATE dominios.tipo_area_uso_especifico SET code_name = 'Área relacionada a ruínas de valor histórico (19)' WHERE code = 19;
UPDATE dominios.tipo_edificacao SET code_name = 'Ind - Indústria de edição, impressão e reprodução de gravações (1022)' WHERE code = 1022;
UPDATE dominios.tipo_edificacao SET code_name = 'Ind - Fabricação de máquinas de escritório e equipamentos de informática (1030)' WHERE code = 1030;
UPDATE dominios.tipo_edificacao SET code_name = 'Pub Civ - Produção ou pesquisa pública (1306)' WHERE code = 1306;
UPDATE dominios.tipo_edificacao SET code_name = 'Pub Civ - Assembleia legislativa (1309)' WHERE code = 1309;
UPDATE dominios.tipo_edificacao SET code_name = 'Habitação indígena isolada (1401)', filter = 'Habitação indígena' WHERE code = 1401;
UPDATE dominios.tipo_edificacao SET code_name = 'Habitação indígena coletiva (1402)', filter = 'Habitação indígena' WHERE code = 1402;
UPDATE dominios.tipo_edificacao SET code_name = 'Aero - Serviço de Combate a incêndios (SCI) (2430)' WHERE code = 2430;
UPDATE dominios.tipo_edificacao SET code_name = 'Posto de combustível (2601)', filter = 'Posto de combustível' WHERE code = 2601;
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
UPDATE public.db_metadata SET dbimplversion = '1.4.7';
ALTER TABLE public.db_metadata ALTER COLUMN dbimplversion SET DEFAULT '1.4.7';
```
