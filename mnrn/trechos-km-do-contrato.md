# Trechos em km do contrato sobre o traçado OSM

**Resumo**: Levantamento das menções de km de rodovia no texto do contrato e dos documentos ingeridos. São 30 trechos únicos (faixas de km) e 368 pontos únicos em km de SP-270, SP-280 e SP-029. A página mostra o km inicial e o final, as coordenadas com a sua precisão, o traçado sobre o OpenStreetMap, a margem de erro das posições calculadas e o link de cada menção.

**Fontes**: Contrato nº 0548/ARTESP/2025 (páginas geradas em `mnrn/contrato/`: [[anexo-02-sistema-rodoviario]], [[anexo-04-estrutura-tarifaria]], [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao]], [[apendice-i-adequacoes-geometricas]], as fichas do Apêndice A.1 e as tabelas dos Apêndices A.2 e E); traçado de referência: OpenStreetMap (© OpenStreetMap contributors, ODbL 1.0; consulta de 2026-11-26T16:26:07Z). Tabelas desta página geradas por `scripts/contrato_mapas.py` (dados em `dados/contrato/trechos-km.json`).

**Última atualização**: 2026-11-26

---

## Método e limites

- **Varredura**: o script lê as páginas de `mnrn/contrato/` (tabelas e texto) e acha faixas ("km 10,940 ao km 34,065", "entre o km X e o km Y", colunas "km início" e "km fim") e pontos ("km 21,820", "km 012+000m").
- **Rodovia**: vem da célula, da linha ou da mesma oração. Se a rodovia não aparece, a menção fica como "rodovia não indicada" e não é desenhada. Se a linha cita duas rodovias antes do km, a menção fica como "ambígua" e não é desenhada.
- **Precisão da coordenada**: conta as casas decimais escritas no contrato (graus decimais) ou a casa dos segundos (GMS). Alta precisão = 7 casas decimais ou mais; GMS com centésimos de segundo equivale a cerca de 5,6 casas. Nos arquivos de dados, a precisão vem do valor gravado (zeros finais não contam).
- **Heurística**: onde o contrato dá coordenadas, elas têm preferência. Trecho com coordenadas de início e fim: a rota OSM liga as duas coordenadas (pela linha da rodovia; nas ruas, pela rota já calculada) e a página mostra a distância contratual, a distância pela rota e a diferença. O problema está nas marcas só em km, sem coordenada: elas recebem posição calculada e margem de erro.
- **Traçado OSM**: uma linha contínua por rodovia, montada com as ways OSM `motorway` e `trunk` (sem ramos). Em pista dupla, a linha segue uma só pista: a de sentido igual ao do km crescente. Se só a outra pista forma um caminho contínuo, a linha usa essa pista e é invertida (fonte: dados/contrato/relatorio-calibracao-km.txt).
- **Km para coordenada**: interpolação linear por partes entre pontos de controle (pontos do contrato com km e coordenada). Fora da faixa dos pontos, 1 km vale 1.000 m a partir do ponto de controle mais próximo.
- **Ordem dos pontos de controle**: (0) correções do usuário marcadas para a calibração; (1) coordenadas de alta precisão dos Anexos 2 e 4; (2) coordenadas de alta precisão de outras fontes, se a fonte concordar com a base (resíduo mediano e MAD de até 150 m; cada ponto, resíduo de até 300 m); (3) coordenadas de menor precisão, só quando não há ponto de alta precisão a menos de 1 km em km. Todo ponto a mais de 300 m da linha, fora de ordem ou a menos de 50 m (em km) de outro ponto usado é descartado e registrado.
- **Origem da coordenada**: "contrato" é a coordenada escrita no contrato (na mesma linha ou na ficha do ponto). "calculada" vem da calibração: é uma estimativa, nunca uma coordenada do contrato, e leva [verificar]. "corrigida pelo usuário" vem de `dados/contrato/correcoes-km.json`.
- O OSM é editado por voluntários e muda a qualquer momento. Nenhum dado externo corrige o contrato (fonte: dados/contrato/geo/README.md).

## Margem de erro das posições calculadas

Uma marca só em km não tem coordenada. A posição calculada herda a discordância dos dois pontos de controle que cercam o km:

**margem (m) = | distância OSM entre os dois controles − 1.000 × diferença de km entre eles |**

- Se o contrato diz que os dois controles distam 3,980 km e a linha OSM mede 3.981 m entre eles, a margem é de 1 m.
- Se a linha OSM mede 4.559 m para 3,565 km, a margem é de 994 m: a régua estica ou encolhe, e o km calculado pode errar até esse valor.
- Fora da faixa dos controles (extrapolação), a margem é a do par de controles mais próximo.
- Num trecho só em km, a margem do trecho é a maior das margens das duas pontas.
- Nas marcas só em km desta página: margem máxima de 715 m e mediana de 2 m (266 posições) [verificar].
- No mapa, a faixa roxa translúcida sobre a linha OSM mostra a posição calculada ± a margem.

## Mapa de avaliação

Este mapa reúne, ao mesmo tempo, todas as coordenadas do contrato (por classe de precisão), os trechos com coordenadas de início e fim (rota OSM), os trechos e as marcas só em km (posições calculadas, com faixa de incerteza), o traçado OSM (ligado) e o traçado do DER-SP (desligado). Use o controle de camadas para ligar e desligar cada grupo.

<iframe src="assets/contrato/mapas/avaliacao-km.htm" width="100%" height="700px" frameborder="0"></iframe>

*Legenda*: verde = coordenadas do contrato com 7 casas decimais ou mais; laranja = menos de 7 casas; vermelho = trecho com coordenadas de início e fim (rota OSM); roxo = marca só em km, calculada (losango arrastável), trecho só em km (tracejado) e faixa de incerteza (translúcida); azul = posição corrigida pelo usuário; cinza = traçado OSM (© OpenStreetMap contributors, ODbL). Posições pelo km são calculadas [verificar].

## Como corrigir uma posição

1. Abra o mapa de avaliação acima.
2. Ligue a camada "Marcas só em km" no controle de camadas.
3. Arraste a marca roxa até a posição correta. Use o zoom para ajustar.
4. Leia o painel "Posição proposta": ele mostra lat e lon com 7 casas e o trecho JSON.
5. Clique em "copiar".
6. Abra o arquivo `dados/contrato/correcoes-km.json`.
7. Cole o trecho JSON dentro da lista, entre os colchetes, separado dos outros por vírgula.
8. Preencha `autor` e `nota`.
9. Troque `usar_na_calibracao` para `true` se a posição deve ajustar a régua km-coordenada. Mantenha `false` para só mostrar a posição.
10. Rode `uv run python -X utf8 scripts/contrato_mapas.py`.
11. Recarregue o mapa. A posição passa a ter a origem "corrigida pelo usuário" (marcador azul).

Formato de cada correção (campos): `id` (rodovia@km, como "SP-280@16.655"), `rodovia`, `km`, `lat`, `lon`, `autor`, `data` (AAAA-MM-DD), `nota`, `usar_na_calibracao` (true ou false). A correção vale para toda menção da mesma rodovia e do mesmo km.

Nenhuma correção registrada até agora (`dados/contrato/correcoes-km.json` está com a lista vazia).

## Trechos com coordenadas de início e fim

Rota OSM entre as duas coordenadas do contrato. "Distância contratual" é a extensão declarada ou, sem ela, a diferença de km. A diferença é a rota OSM menos a distância contratual [verificar].

| Rodovia | Km inicial | Km final | Coordenada inicial (origem; precisão) | Coordenada final (origem; precisão) | Distância contratual (km) | Rota OSM (km) | Diferença (m; %) | Onde é mencionado |
|---|---:|---:|---|---|---:|---:|---:|---|
| SP-270 | 10,940 | 34,065 | -23.5731583, -46.7112500 (contrato; GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão)<br>calculada: -23.5729920, -46.7113583 [verificar] | -23.6023472, -46.9284472 (contrato; GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão)<br>calculada: -23.6032873, -46.9189382 [verificar] | 23,125 (diferença de km) | 24,088 | +963 m; 4,2% | [[anexo-02-sistema-rodoviario#^pg3\|Anexo 2, pg. 3]]; [[anexo-02-sistema-rodoviario#^pg21\|Anexo 2, pg. 21]] (Informações Gerais); [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg31\|Anexo 7, pg. 31]]; [[ata-esclarecimentos-3-lote-nova-raposo#^pg30\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 30]] |
| SP-280 | 13,290 | 54,140 | -23.5204500, -46.7479250 (contrato; GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão) | -23.4393472, -47.1071972 (contrato; GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão)<br>calculada: -23.4392760, -47.1072546 [verificar] | 40,850 (diferença de km) | 40,213 | -637 m; -1,6% | [[anexo-02-sistema-rodoviario#^pg4\|Anexo 2, pg. 4]]; [[apendice-i-adequacoes-geometricas#^pg5\|Apêndice I, pg. 5]] (SP-280) |
| SP-029 | 32,580 | 43,700 | -23.5182472, -46.9288639 (contrato; GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão)<br>calculada: -23.5189295, -46.9286117 [verificar] | -23.6029556, -46.9184944 (contrato; GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão)<br>calculada: -23.6029554, -46.9184894 [verificar] | 11,120 (diferença de km) | 12,144 | +1024 m; 9,2% | [[anexo-02-sistema-rodoviario#^pg3\|Anexo 2, pg. 3]]; [[anexo-02-sistema-rodoviario#^pg21\|Anexo 2, pg. 21]] (Informações Gerais); [[ata-esclarecimentos-3-lote-nova-raposo#^pg63\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 63]]; [[ata-esclarecimentos-3-lote-nova-raposo#^q475\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 70]] |

As ruas dos trechos devolvidos aos municípios (Anexo 2, seção 6) também têm coordenadas de início e fim; a rota OSM delas e a diferença para a extensão declarada estão nos popups do mapa de avaliação.

## Trechos só em km

Sem coordenada no contrato para uma ou para as duas pontas. A margem do trecho é a maior das margens das pontas calculadas. "Medida no OSM" é a extensão ao longo da linha OSM [verificar].

| Rodovia | Km inicial | Km final | Coordenada inicial (origem) | Coordenada final (origem) | Extensão declarada (km) | Medida no OSM (km) | Margem do trecho (± m) | Onde é mencionado |
|---|---:|---:|---|---|---:|---:|---:|---|
| SP-270 | 10,940 | 14,050 | -23.5729920, -46.7113583 (calculada ± 1 m) [verificar] | -23.5846977, -46.7380212 (calculada ± 1 m) [verificar] | 3,110 | 3,104 | ± 1 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P01); [[apendice-i-adequacoes-geometricas#^pg5\|Apêndice I, pg. 5]] (SP-270) |
| SP-270 | 14,050 | 17,650 | -23.5846977, -46.7380212 (calculada ± 1 m) [verificar] | -23.5829564, -46.7721363 (calculada ± 2 m) [verificar] | 3,600 | 3,587 | ± 2 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P02) |
| SP-270 | 14,050 | 22,120 | -23.5846977, -46.7380212 (calculada ± 1 m) [verificar] | -23.5908459, -46.8128094 (calculada ± 0 m) [verificar] | 8,070 | 8,046 | ± 1 | [[apendice-i-adequacoes-geometricas#^pg5\|Apêndice I, pg. 5]] |
| SP-270 | 17,650 | 21,830 | -23.5829564, -46.7721363 (calculada ± 2 m) [verificar] | -23.5920483, -46.8103084 (calculada ± 4 m) [verificar] | 4,180 | 4,171 | ± 4 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P03) |
| SP-270 | 21,830 | 27,590 | -23.5920483, -46.8103084 (calculada ± 4 m) [verificar] | -23.5968537, -46.8596432 (calculada ± 1 m) [verificar] | 5,760 | 5,756 | ± 4 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P04) |
| SP-270 | 22,120 | 34,060 | -23.5908459, -46.8128094 (calculada ± 0 m) [verificar] | -23.6032823, -46.9188908 (calculada ± 2 m) [verificar] | 11,950 | 11,931 | ± 2 | [[apendice-i-adequacoes-geometricas#^pg5\|Apêndice I, pg. 5]] |
| SP-270 | 27,590 | 34,065 | -23.5968537, -46.8596432 (calculada ± 1 m) [verificar] | -23.6032873, -46.9189382 (calculada ± 2 m) [verificar] | 6,475 | 6,469 | ± 2 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P05) |
| SP-270 | 31,000 | 34,000 | -23.5988982, -46.8894899 (calculada ± 2 m) [verificar] | -23.6032219, -46.9183122 (calculada ± 3 m) [verificar] | - | 3,002 | ± 3 | [[ata-esclarecimentos-1-lote-nova-raposo#^q146\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 48]]; [[ata-esclarecimentos-1-lote-nova-raposo#^q147\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 48]] |
| SP-270 | 42,600 | 43,700 | -23.6132505, -46.9959393 (calculada ± 0 m) [verificar] | -23.6112437, -47.0061107 (calculada ± 0 m) [verificar] | - | 1,100 | ± 0 | [[ata-esclarecimentos-3-lote-nova-raposo#^r515\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 87]] |
| SP-280 | 13,290 | 16,140 | fora da linha OSM (calculada) [verificar] | -23.5203981, -46.7760042 (calculada ± 1 m) [verificar] | 2,850 | 2,212 (parcial) | ± 71 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P06) |
| SP-280 | 13,290 | 26,660 | fora da linha OSM (calculada) [verificar] | -23.5049056, -46.8767369 (calculada ± 2 m) [verificar] | - | 12,736 (parcial) | ± 71 | [[anexo-02-sistema-rodoviario#^pg21\|Anexo 2, pg. 21]] (Informações Gerais) |
| SP-280 | 13,290 | 32,250 | fora da linha OSM (calculada) [verificar] | -23.5167344, -46.9293941 (calculada ± 2 m) [verificar] | - | 18,328 (parcial) | ± 71 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (Osasco); [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (Barueri) |
| SP-280 | 13,700 | 26,640 | fora da linha OSM (calculada) [verificar] | -23.5049030, -46.8765382 (calculada ± 2 m) [verificar] | - | 12,716 (parcial) | ± 71 | [[ata-esclarecimentos-3-lote-nova-raposo#^pg68\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 68]] |
| SP-280 | 16,140 | 20,990 | -23.5203981, -46.7760042 (calculada ± 1 m) [verificar] | -23.5087731, -46.8214712 (calculada ± 2 m) [verificar] | 4,850 | 4,851 | ± 2 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P07) |
| SP-280 | 20,474 | 24,365 | -23.5094422, -46.8164863 (calculada ± 1 m) [verificar] | -23.5052598, -46.8543051 (calculada ± 0 m) [verificar] | - | 3,892 | ± 1 | [[ata-esclarecimentos-1-lote-nova-raposo#^q11\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 6]] |
| SP-280 | 20,990 | 26,660 | -23.5087731, -46.8214712 (calculada ± 2 m) [verificar] | -23.5049056, -46.8767369 (calculada ± 2 m) [verificar] | 5,665 | 5,672 | ± 2 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P08) |
| SP-280 | 26,660 | 32,250 | -23.5049056, -46.8767369 (calculada ± 2 m) [verificar] | -23.5167344, -46.9293941 (calculada ± 2 m) [verificar] | 5,590 | 5,592 | ± 2 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P09) |
| SP-280 | 32,250 | 54,140 | -23.5167344, -46.9293941 (calculada ± 2 m) [verificar] | -23.4392760, -47.1072546 (calculada ± 1 m) [verificar] | 21,890 | 21,890 | ± 2 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (Itapevi); [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P10); [[ata-esclarecimentos-3-lote-nova-raposo#^r353\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 34]] |
| SP-280 | 39,200 | 41,500 | -23.4941519, -46.9856756 (calculada ± 2 m) [verificar] | -23.4775737, -46.9991775 (calculada ± 2 m) [verificar] | - | 2,304 | ± 2 | [[ata-esclarecimentos-3-lote-nova-raposo#^pg21\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 21]] |
| SP-029 | 32,580 | 35,200 | -23.5189295, -46.9286117 (calculada ± 596 m) [verificar] | -23.5376152, -46.9369891 (calculada ± 286 m) [verificar] | - | 3,188 | ± 596 | [[ata-esclarecimentos-3-lote-nova-raposo#^r308\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 19]] |
| SP-029 | 32,580 | 38,600 | -23.5189295, -46.9286117 (calculada ± 596 m) [verificar] | -23.5573227, -46.9338820 (calculada ± 286 m) [verificar] | 6,023 | 6,427 | ± 596 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P11); [[ata-esclarecimentos-3-lote-nova-raposo#^pg67\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 67]] |
| SP-029 | 32,580 | 40,780 | -23.5189295, -46.9286117 (calculada ± 596 m) [verificar] | -23.5735310, -46.9244727 (calculada ± 715 m) [verificar] | 8,200 | 8,539 | ± 715 | [[apendice-i-adequacoes-geometricas#^pg5\|Apêndice I, pg. 5]] (SP-029 (2)) |
| SP-029 | 32,580 | 44,410 | -23.5189295, -46.9286117 (calculada ± 596 m) [verificar] | fora da linha OSM (calculada) [verificar] | - | 12,162 (parcial) | ± 715 | [[ata-esclarecimentos-1-lote-nova-raposo#^pg2\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 2]] |
| SP-029 | 37,700 | 43,700 | -23.5510924, -46.9379810 (calculada ± 286 m) [verificar] | -23.6029554, -46.9184894 (calculada ± 715 m) [verificar] | - | 6,575 | ± 715 | [[ata-esclarecimentos-3-lote-nova-raposo#^r308\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 19]] |
| SP-029 | 38,600 | 43,700 | -23.5573227, -46.9338820 (calculada ± 286 m) [verificar] | -23.6029554, -46.9184894 (calculada ± 715 m) [verificar] | 5,100 | 5,717 | ± 715 | [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] (P12); [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^i3-2-20-b\|Anexo 7, pg. 30]] |
| SP-029 | 40,780 | 44,410 | -23.5735310, -46.9244727 (calculada ± 715 m) [verificar] | fora da linha OSM (calculada) [verificar] | 3,630 | 3,623 (parcial) | ± 715 | [[apendice-i-adequacoes-geometricas#^pg5\|Apêndice I, pg. 5]] |
| SP-029 | 42,600 | 43,700 | -23.5921366, -46.9206301 (calculada ± 715 m) [verificar] | -23.6029554, -46.9184894 (calculada ± 715 m) [verificar] | - | 1,358 | ± 715 | [[ata-esclarecimentos-3-lote-nova-raposo#^r346\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 32]]; [[ata-esclarecimentos-3-lote-nova-raposo#^r515\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 87]] |

(fonte: documentos do contrato nas páginas indicadas; calibração em dados/contrato/relatorio-calibracao-km.txt)

### Faixas sem rodovia resolvida (não desenhadas)

| Onde | Texto literal | Motivo |
|---|---|---|
| [[anexo-04-estrutura-tarifaria#^pg6\|Anexo 4, pg. 6]] | P13 · Trecho Cotia – Embu das Artes · 0 · 16,5 · 16,5 · 16,5 · 16,5 | trecho/rodovia sem traçado de referência (Trecho Cotia – Embu das Artes) |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg31\|Anexo 7, pg. 31]] | - No trecho do km 42,6 ao km 43,7 a duplicação do trecho poderá ser substituída por trecho greenfield d | rodovia não indicada |
| [[apendice-a1-oae-sp-280#^pg252\|Apêndice A.1, pg. 252]] | - km 013+000 ao km 078+000 | rodovia não indicada |
| [[apendice-c-fichas-relativas-aos-indicadores-de-desempenho#^pg7\|Apêndice C, pg. 7]] | do segmento a ser avaliado/fiscalizado para cálculo do ICCP entre os km 1 e 2 de uma via: | rodovia não indicada |
| [[apendice-c-fichas-relativas-aos-indicadores-de-desempenho#^pg11\|Apêndice C, pg. 11]] | do segmento a ser avaliado/fiscalizado para cálculo do ICSP entre os km 1 e 2 de uma via: | rodovia não indicada |
| [[apendice-c-fichas-relativas-aos-indicadores-de-desempenho#^pg15\|Apêndice C, pg. 15]] | do segmento a ser avaliado/fiscalizado para cálculo do ICSPP entre os km 1 e 2 de uma via: | rodovia não indicada |
| [[apendice-c-fichas-relativas-aos-indicadores-de-desempenho#^pg37\|Apêndice C, pg. 37]] | do segmento a ser avaliado/fiscalizado para cálculo do IICSH entre os km 1 e km 2 de uma via: | rodovia não indicada |
| [[apendice-i-adequacoes-geometricas#^pg5\|Apêndice I, pg. 5]] | Trecho Cotia – Embu das Artes (2) · 0,00 · 9,73 · 9,73 · 60 | trecho/rodovia sem traçado de referência (Trecho Cotia – Embu das Artes (2)) |
| [[apendice-i-adequacoes-geometricas#^pg5\|Apêndice I, pg. 5]] | 9,73 · 13,33 · 3,60 · 50 | trecho/rodovia sem traçado de referência (Trecho Cotia – Embu das Artes (2)) |
| [[apendice-i-adequacoes-geometricas#^pg5\|Apêndice I, pg. 5]] | 13,33 · 15,53 · 2,20 · 60 | trecho/rodovia sem traçado de referência (Trecho Cotia – Embu das Artes (2)) |
| [[ata-esclarecimentos-1-lote-nova-raposo#^q3\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 2]] | que são indicados os segmentos D152:I171), indica-se que o trecho do km 32,41 ao km 34,07, tal como indicado n | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^pg2\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 2]] | anto, na secção do MEF ‘Sistema Rodoviário’ indica um trecho dupla do km 32,58 ao km 38,6 e um segundo trecho  | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^pg2\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 2]] | um trecho dupla do km 32,58 ao km 38,6 e um segundo trecho simples do km 38,6 ao km 43,70. Confirmar que é est | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^pg2\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 2]] | não ao km 34,07) e indica 40,845 km de novas ciclovias na SP-280, do km 13,29 ao km 54,135. Confirmar quais os | rodovia ambígua: SP-270 e SP-280; não desenhado |
| [[ata-esclarecimentos-1-lote-nova-raposo#^q12\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 6]] | cessionário, por estar dentro dos limites da concessão nessa rodovia (km 10,4 ao 34,065). Está correto? | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^q52\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 15]] | a de Domínio atual, entende-se que a área urbana de Itapevi, entre os km 35,2 e km 38,84, não integram a faixa | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^q52\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 15]] | Faixa de Domínio 1.xslx). Entende-se que o segmento urbano de Cotia (km 0 ao km 2 aproximadamente) também não  | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^q147\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 48]] | atualmente há 2 (duas) faixas de rolamento e um acostamento. Entre os km 10,94 até o 31, foi estabelecida a am | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg15\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 15]] | a região, portanto este paralelo à esta linha de transmissão, entre o km 25+900 a 26+150 não terá ciclofaixa.  | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | (ii) Passagem inferior: km 23,75, km 26,15 e km 30,87 e trevo: km 24,08. Existe a indicação de dois dispositiv | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^r345\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 31]] | está parcialmente correto. Conforme apresenta o Anexo 7, no trecho do km 42,6 ao km 43,7 a duplicação do trech | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg70\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 70]] | inalização vertical do DER demarcando fim do trecho sob jurisdição no km 35 e km 39. | rodovia não indicada |

## Menções pontuais em km

Abaixo estão 43 pontos únicos fora das fichas. Os outros 325 pontos estão nas fichas e tabelas de dados (Apêndices A.1, A.2 e E); o resumo deles vem depois. A lista completa está em `dados/contrato/trechos-km.json`.

| Rodovia | Km | Coordenada (origem; precisão ou margem) | Onde é mencionado |
|---|---:|---|---|
| SP-270 | 11,810 | -23.5757432, -46.7191546 (contrato; 7 casas, alta precisão)<br>calculada: -23.5758153, -46.7191615 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P01) |
| SP-270 | 15,110 | -23.5860703, -46.7480622 (contrato; 7 casas, alta precisão)<br>calculada: -23.5860415, -46.7480773 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P02) |
| SP-270 | 16,600 | -23.5855154, -46.7624100 (calculada ± 3 m) [verificar] | [[ata-esclarecimentos-3-lote-nova-raposo#^q338\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] |
| SP-270 | 19,760 | -23.5876541, -46.7914292 (contrato; 7 casas, alta precisão)<br>calculada: -23.5872302, -46.7917124 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P03) |
| SP-270 | 21,830 | -23.5920483, -46.8103084 (calculada ± 4 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q79\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 23]] |
| SP-270 | 22,980 | -23.5913554, -46.8198815 (calculada ± 1 m) [verificar] | [[ata-esclarecimentos-3-lote-nova-raposo#^q348\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 32]] |
| SP-270 | 24,700 | -23.5921020, -46.8353318 (contrato; 7 casas, alta precisão)<br>calculada: -23.5923451, -46.8351854 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P04) |
| SP-270 | 26,150 | -23.6000047, -46.8463180 (calculada ± 2 m) [verificar] | [[ata-esclarecimentos-3-lote-nova-raposo#^q298\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 15]] |
| SP-270 | 29,000 | -23.5952178, -46.8729510 (contrato; 7 casas, alta precisão)<br>calculada: -23.5951333, -46.8729281 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P05) |
| SP-270 | 31,000 | -23.6001770, -46.9016330 (contrato; 6 casas, menor precisão)<br>calculada: -23.5988982, -46.8894899 [verificar] | [[apendice-a1-oae-sp-270#^pg164\|Apêndice A.1, pg. 164]]; [[apendice-a1-oae-sp-270#^f165\|Apêndice A.1, pg. 164]]; [[ata-esclarecimentos-1-lote-nova-raposo#^q146\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 48]] |
| SP-270 | 33,400 | -23.6025351, -46.9125280 (calculada ± 0 m) [verificar] | [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg31\|Anexo 7, pg. 31]]; [[ata-esclarecimentos-3-lote-nova-raposo#^r345\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 31]] |
| SP-270 | 34,000 | -23.6032219, -46.9183122 (calculada ± 3 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q12\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 6]]; [[ata-esclarecimentos-1-lote-nova-raposo#^q146\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 48]] |
| SP-270 | 34,015 | -23.6032370, -46.9184637 (calculada ± 2 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q148\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 48]] |
| SP-270 | 34,070 | -23.6032923, -46.9189857 (calculada ± 2 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^pg2\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 2]]; [[ata-esclarecimentos-1-lote-nova-raposo#^q73\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 21]] |
| SP-270 | 35,070 | -23.6023426, -46.9285325 (calculada ± 0 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q3\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 2]]; [[ata-esclarecimentos-1-lote-nova-raposo#^pg2\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 2]] |
| SP-280 | 14,520 | -23.5230435, -46.7613117 (contrato; 7 casas, alta precisão)<br>calculada: -23.5224975, -46.7611073 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P06) |
| SP-280 | 16,000 | -23.5204747, -46.7746316 (calculada ± 1 m) [verificar] | [[anexo-02-sistema-rodoviario#^pg8\|Anexo 2, pg. 8]] |
| SP-280 | 16,655 | -23.5196825, -46.7809820 (calculada ± 0 m) [verificar] | [[anexo-04-estrutura-tarifaria#^i4-4-2-ii\|Anexo 4, pg. 6]]; [[ata-esclarecimentos-3-lote-nova-raposo#^q471\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 69]]; [[ata-esclarecimentos-4-lote-nova-raposo#^pg8\|4ª Ata de Esclarecimentos (perguntas 567 a 616) – texto integral, pg. 8]] |
| SP-280 | 18,920 | -23.5118200, -46.8014390 (contrato; 6 casas, menor precisão)<br>calculada: -23.5122563, -46.8015705 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P07 – Osasco); [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P07 (oeste)) |
| SP-280 | 18,990 | -23.5120420, -46.8022002 (calculada ± 2 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q56\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 16]] |
| SP-280 | 20,545 | -23.5097250, -46.8171980 (contrato; 6 casas, menor precisão)<br>calculada: -23.5093508, -46.8171720 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P07 – Barueri); [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P07 (leste)) |
| SP-280 | 22,750 | -23.5066096, -46.8385565 (calculada ± 3 m) [verificar] | [[anexo-02-sistema-rodoviario#^pg11\|Anexo 2, pg. 11]] |
| SP-280 | 23,550 | -23.5059785, -46.8463599 (calculada ± 2 m) [verificar] | [[anexo-02-sistema-rodoviario#^pg12\|Anexo 2, pg. 12]] |
| SP-280 | 24,000 | -23.5055573, -46.8507422 (calculada ± 1 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q13\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 6]] |
| SP-280 | 24,300 | -23.5053120, -46.8536685 (calculada ± 0 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q74\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 21]] |
| SP-280 | 25,200 | -23.5046144, -46.8624619 (contrato; 7 casas, alta precisão)<br>calculada: -23.5045852, -46.8624613 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P08) |
| SP-280 | 26,000 | -23.5047574, -46.8702737 (calculada ± 4 m) [verificar] | [[anexo-02-sistema-rodoviario#^pg13\|Anexo 2, pg. 13]] |
| SP-280 | 29,180 | -23.5072716, -46.9012250 (contrato; 7 casas, alta precisão)<br>calculada: -23.5072064, -46.9012474 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P09) |
| SP-280 | 33,420 | -23.5180830, -46.9408910 (contrato; 6 casas, menor precisão)<br>calculada: -23.5180618, -46.9407611 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P10 – Itapevi); [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P10) |
| SP-280 | 38,500 | -23.4998717, -46.9827930 (calculada ± 2 m) [verificar] | [[apendice-a1-oae-sp-280#^pg468\|Apêndice A.1, pg. 468]]; [[apendice-a1-oae-sp-280#^f469\|Apêndice A.1, pg. 468]]; [[ata-esclarecimentos-1-lote-nova-raposo#^q76\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 22]] |
| SP-280 | 40,000 | -23.4882086, -46.9901172 (calculada ± 0 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q75\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 22]] |
| SP-280 | 41,000 | -23.4808736, -46.9958451 (calculada ± 1 m) [verificar] | [[ata-esclarecimentos-2-lote-nova-raposo#^r187\|2ª Ata de Esclarecimentos (perguntas 152 a 261) – texto integral, pg. 14]] |
| SP-280 | 41,500 | -23.4775737, -46.9991775 (calculada ± 2 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q53\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 15]] |
| SP-280 | 41,700 | -23.4764832, -47.0007505 (calculada ± 2 m) [verificar] | [[ata-esclarecimentos-3-lote-nova-raposo#^q353\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 34]] |
| SP-280 | 44,220 | -23.4674386, -47.0231308 (calculada ± 1 m) [verificar] | [[ata-esclarecimentos-3-lote-nova-raposo#^q353\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 34]] |
| SP-280 | 51,200 | -23.4360320, -47.0818510 (contrato; 6 casas, menor precisão)<br>calculada: -23.4361575, -47.0788929 [verificar] | [[apendice-a1-oac-sp-280-parte-2#^pg1369\|Apêndice A.1, pg. 1369]]; [[apendice-a1-oac-sp-280-parte-2#^f1370\|Apêndice A.1, pg. 1369]]; [[ata-esclarecimentos-3-lote-nova-raposo#^q512\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 86]] |
| SP-029 | 33,400 | -23.5222403, -46.9363806 (calculada ± 596 m) [verificar] | [[ata-esclarecimentos-3-lote-nova-raposo#^r515\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 87]] |
| SP-029 | 34,600 | -23.5346393, -46.9386974 (contrato; 7 casas, alta precisão)<br>calculada: -23.5346910, -46.9386393 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P11) |
| SP-029 | 37,730 | -23.5512534, -46.9377623 (calculada ± 286 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q78\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 22]] |
| SP-029 | 38,600 | -23.5573227, -46.9338820 (calculada ± 286 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q86\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 25]] |
| SP-029 | 39,850 | -23.5660618, -46.9277584 (calculada ± 286 m) [verificar] | [[ata-esclarecimentos-1-lote-nova-raposo#^q86\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 25]] |
| SP-029 | 40,655 | -23.5722139, -46.9248290 (contrato; 7 casas, alta precisão)<br>calculada: -23.5722171, -46.9248575 [verificar] | [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] (P12) |
| SP-029 | 43,700 | -23.6029554, -46.9184894 (calculada ± 715 m) [verificar] | [[ata-esclarecimentos-3-lote-nova-raposo#^q345\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 31]]; [[ata-esclarecimentos-3-lote-nova-raposo#^r345\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 31]] |

### Menções pontuais sem rodovia resolvida (não desenhadas)

| Onde | Km | Texto literal | Motivo |
|---|---:|---|---|
| [[anexo-02-sistema-rodoviario#^pg5\|Anexo 2, pg. 5]] | 284,000 | 2.1.3.1 Entroncamento da Estrada Maria Imaculada com o km 284 da BR-116 | rodovia citada (BR-116) fora de SP-270, SP-280 e SP-029 |
| [[anexo-02-sistema-rodoviario#^pg6\|Anexo 2, pg. 6]] | 21,820 | 2.1.3.2 Entroncamento da SP-270 com a SP-021 - km 21,820 | rodovia ambígua: SP-021 e SP-270; não desenhado |
| [[anexo-02-sistema-rodoviario#^pg7\|Anexo 2, pg. 7]] | 13,300 | 2.1.3.3 Entroncamento da SP-280 com a BR-116 - km 13,300 | rodovia ambígua: BR-116 e SP-280; não desenhado |
| [[anexo-02-sistema-rodoviario#^pg9\|Anexo 2, pg. 9]] | 17,380 | 2.1.3.5 Entroncamento da SP-280 com a SP-021 - km 17,380 | rodovia ambígua: SP-021 e SP-280; não desenhado |
| [[anexo-02-sistema-rodoviario#^pg10\|Anexo 2, pg. 10]] | 21,000 | 2.1.3.6 Entroncamento da SP-280 com a SP-021 - km 21,000 | rodovia ambígua: SP-021 e SP-280; não desenhado |
| [[anexo-02-sistema-rodoviario#^pg14\|Anexo 2, pg. 14]] | 32,245 | 2.1.3.10 Entroncamento entre a SP-280 e a SP-029 - km 32,245 | rodovia ambígua: SP-029 e SP-280; não desenhado |
| [[anexo-04-estrutura-tarifaria#^pg2\|Anexo 4, pg. 2]] | 4,600 | P13 · Trecho Cotia – Embu das Artes · Bidirecional · 4,600 · (1) · (1) | trecho/rodovia sem traçado de referência (Trecho Cotia – Embu das Artes) |
| [[ata-esclarecimentos-1-lote-nova-raposo#^q3\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 2]] | 34,070 | 35,07. Confirmar se se trata de um erro e se termina efetivamente ao km 34,07. | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^pg2\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 2]] | 43,700 | do km 38,6 ao km 43,70. Confirmar que é este o caso e que termina ao km 43,70. | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^pg16\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 16]] | 18,990 | Ref.: EVTEA – Desativação BSO km 18+990 | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^q72\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 21]] | 12,900 | intervenção nesta passarela OU que se trata da passarela indica como km 12,9. | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^q73\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 21]] | 34,000 | la no projeto funcional. Favor confirmar que trata-se da passarela no km 34 + 330. | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^pg22\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 22]] | 40,300 | cionalmente, confirmar se a passarela indicada é a que se encontra no km 40+300 do projeto constante | rodovia não indicada |
| [[ata-esclarecimentos-1-lote-nova-raposo#^pg22\|1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral, pg. 22]] | 38,850 | dicionalmente, confirmar se a passarela indica é a que se encontra no km 38+850 do projeto constante | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | 23,750 | (ii) Passagem inferior: km 23,75, km 26,15 e km 30,87 e trevo: km 24,08. Existe a indicação de dois  | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | 24,080 | (ii) Passagem inferior: km 23,75, km 26,15 e km 30,87 e trevo: km 24,08. Existe a indicação de dois  | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | 23,750 | dispositivos em kms muito próximos, por exemplo, passagem Inferior do km 23,75 e Trevo no km 24,08. | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | 24,080 | muito próximos, por exemplo, passagem Inferior do km 23,75 e Trevo no km 24,08. | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | 16,600 | (a) O dispositivo Parclo do km 16,60 trata da reconstrução do dispositivo da SP-270 com a R. José Fi | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | 23,750 | ilva devido às implantações das faixas adicionais, (b) Dispositivo do km 23,75: Considerando a impla | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | 22,980 | s, (b) Dispositivo do km 23,75: Considerando a implantação da alça no km 22,98, a CONCESSIONÁRIA pod | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | 24,080 | erior do Contrato, ou a incorporação dos movimentos no dispositivo do km 24,08. | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | 26,150 | (c) Dispositivo do km 26,15: A CONCESSIONÁRIA poderá solicitar alteração da localização do dispos | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | 30,870 | (d) Dispositivo do km 30,87: deve ser prevista melhoria no dispositivo dada a sua necessidade de | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg29\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 29]] | 24,080 | (e) Dispositivo do km 24,08: deve ser realizada a reconstrução do dispositivo considerando as ade | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg31\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 31]] | 10,940 | o Anexo 21 (EVTEA - Soluções na chegada à São Paulo - bairro Butantã (km 10.94) - Objeto de Convênio | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^q353\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 34]] | 54,140 | 21), informa apenas que é faixa adicional em pista dupla e termina no km 54,14. Por gentileza esclar | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg68\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 68]] | 1,200 | segmento de 1km composto por 5 valores individuais de 200m de: 1,00 m/km 1,20 m/km 1,10 m/km 1,50 m/ | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg68\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 68]] | 1,100 | e 1km composto por 5 valores individuais de 200m de: 1,00 m/km 1,20 m/km 1,10 m/km 1,50 m/km e 1,00  | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg68\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 68]] | 1,500 | osto por 5 valores individuais de 200m de: 1,00 m/km 1,20 m/km 1,10 m/km 1,50 m/km e 1,00 m/km, que  | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^q471\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 69]] | 18,920 | . Porém, no item 1.2, a praça de Osasco é indicada como localizada no km 18,92. Entende-se que o cor | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg84\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 84]] | 183,860 | – Rota Sorocabana, tendo a ARTESP respondido que “Os acostamentos do km 183,86 km ao km 211,82 da SP | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg84\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 84]] | 211,820 | na, tendo a ARTESP respondido que “Os acostamentos do km 183,86 km ao km 211,82 da SP-079 devem poss | rodovia citada (SP-079) fora de SP-270, SP-280 e SP-029 |
| [[ata-esclarecimentos-3-lote-nova-raposo#^q512\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 86]] | 51,000 | com o funcional, Anexo 12, o dispositivo mais próximo que temos é no km 51 e o funcional indica demo | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg86\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 86]] | 51,200 | mar que as obras previstas no Anexo 21 de reconstrução do diamante do km 51+200 são as apresentadas  | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg86\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 86]] | 32,410 | • Anexo 21 indica término no km 32,41; | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg86\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 86]] | 34,065 | • Anexo 7 indica término no km 34,065 • Anexo 12 (Funcional) indica término no km 32,21. | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg86\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 86]] | 32,210 | indica término no km 34,065 • Anexo 12 (Funcional) indica término no km 32,21. | rodovia não indicada |
| [[ata-esclarecimentos-3-lote-nova-raposo#^pg86\|3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral, pg. 86]] | 32,210 | Entende-se que o final da faixa adicional deve ser considerado no km 32,21. Pede-se confirmar ou ret | rodovia não indicada |
| [[ata-esclarecimentos-4-lote-nova-raposo#^pg7\|4ª Ata de Esclarecimentos (perguntas 567 a 616) – texto integral, pg. 7]] | 32,410 | no Anexo 21, a obra de faixa adicional existente deveria terminar no km 32,41 e não no km 34,065 (fi | rodovia não indicada |
| [[ata-esclarecimentos-4-lote-nova-raposo#^pg7\|4ª Ata de Esclarecimentos (perguntas 567 a 616) – texto integral, pg. 7]] | 34,065 | ra de faixa adicional existente deveria terminar no km 32,41 e não no km 34,065 (final do TCP da pra | rodovia não indicada |
| [[contrato-administracao-contas-assinado#^pg3\|Contrato, pg. 3]] | 28,500 | AS RAPOSO-CASTELO S.A., sociedade com sede na Rodovia dos Imigrantes, km 28,5, sala 4, bairro Alvare | rodovia não indicada |
| [[contrato-relator-independente#^pg12\|Contrato, pg. 12]] | 28,500 | Assinatura guiada: Ativado Rodovia dos Imigrantes, SN, KM 28,5, 1º e 2º Selo com Envelopeld (ID do e | rodovia não indicada |
| [[contrato-relator-independente#^pg92\|Contrato, pg. 92]] | 28,500 | Serviços, Rodovias grupocompliancedecorodovias.com.br dos Imigrantes, km 28,5 s/n, cep 09845-000, Sã | rodovia não indicada |

### Fichas e tabelas de dados (Apêndices A.1, A.2 e E)

| Documento | Menções com rodovia | Menções sem rodovia |
|---|---:|---:|
| [[apendice-a1-oac-cotia-embu]] | 0 | 6 |
| [[apendice-a1-oac-sp-029]] | 10 | 0 |
| [[apendice-a1-oac-sp-270]] | 8 | 0 |
| [[apendice-a1-oac-sp-280-parte-1]] | 204 | 1 |
| [[apendice-a1-oac-sp-280-parte-2]] | 222 | 1 |
| [[apendice-a1-oae-cotia-embu]] | 0 | 6 |
| [[apendice-a1-oae-sp-029]] | 10 | 0 |
| [[apendice-a1-oae-sp-270]] | 96 | 0 |
| [[apendice-a1-oae-sp-280]] | 136 | 6 |
| [[apendice-b-passivos]] | 42 | 2 |

(fonte: páginas geradas dos apêndices; os pontos dos Apêndices A.2 e E vêm dos arquivos de dados em `dados/contrato/tabelas/`)

## Precisão e calibração

| Rodovia | Pontos do contrato com km e coordenada | Com alta precisão (≥ 7 casas) | Controles usados | Pares consecutivos | Pares em atenção | Discordância máxima (m) | Discordância mediana (m) |
|---|---:|---:|---:|---:|---:|---:|---:|
| SP-270 | 1316 | 1258 | 307 | 306 | 2 | 16 | 1.2 |
| SP-280 | 1158 | 943 | 290 | 289 | 6 | 71 | 1.3 |
| SP-029 | 995 | 950 | 4 | 3 | 2 | 715 | 595.9 |

### SP-270

- Linha OSM: 60,696 km. Critério: pista no sentido do tráfego igual ao do km crescente (linha percorrida como no OSM); 2 caminho(s) completo(s) candidato(s); 1316 ponto(s) de controle a até 300 m.
- Pontos de controle: 1316 no total; 307 usados; 1009 descartados.

| Fonte e classe de precisão | Pontos a até 300 m da linha | Resíduo mediano (m) | MAD (m) | Fonte admitida | Pontos usados |
|---|---:|---:|---:|---|---:|
| apendice-a2-sp-270 – alta precisão | 1235 | -1 | 3 | sim | 300 |
| apendice-e-acessos – alta precisão | 18 | -1 | 3 | sim | 2 |
| anexo-02-sistema-rodoviario – menor precisão | 2 | +495 | 501 | sim (base, sem teste) | 0 |
| apendice-a1-oac-sp-270 – menor precisão | 4 | +1275 | 35 | não | 0 |
| apendice-a1-oae-sp-270 – menor precisão | 48 | +1253 | 12 | não | 0 |
| apendice-a2-sp-270 – menor precisão | 1 | +2 | 0 | sim | 0 |
| apendice-b-passivos – menor precisão | 3 | -1 | 1 | sim | 0 |

Pontos de controle dos Anexos 2 e 4 e descartes:

| Ponto | Km declarado | Posição na linha (m) | Distância à linha (m) | Precisão | Situação |
|---|---:|---:|---:|---|---|
| A2 SP-270 início | 10,940 | 8 | 21 | GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão | descartado: há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 10,985; ele prevalece |
| A4 Pórtico P01 | 11,810 | 885 | 8 | 7 casas, alta precisão | usado (alta precisão) |
| A4 Pórtico P02 | 15,110 | 4177 | 4 | 7 casas, alta precisão | usado (alta precisão) |
| A4 Pórtico P03 | 19,760 | 8801 | 55 | 7 casas, alta precisão | usado (alta precisão) |
| A4 Pórtico P04 | 24,700 | 13747 | 31 | 7 casas, alta precisão | usado (alta precisão) |
| A4 Pórtico P05 | 29,000 | 18040 | 10 | 7 casas, alta precisão | usado (alta precisão) |
| A2 SP-270 fim | 34,065 | 24096 | 2 | GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão | descartado: há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 34,095; ele prevalece |

Pares consecutivos de controles usados em que um dos pontos é dos Anexos 2 e 4 (a lista completa está no relatório):

| De (km) | Até (km) | Diferença de km | Distância no OSM (m) | Razão | Discordância (m; %) |
|---:|---:|---:|---:|---:|---:|
| 11,725 | 11,810 | 0,085 | 90 | 1,059 | 5; 5.9% |
| 11,810 | 11,870 | 0,060 | 56 | 0,925 | 4; 7.5% |
| 15,045 | 15,110 | 0,065 | 66 | 1,008 | 0; 0.8% |
| 15,110 | 15,200 | 0,090 | 85 | 0,946 | 5; 5.4% |
| 19,690 | 19,760 | 0,070 | 57 | 0,810 | 13; 19.0% |
| 19,760 | 19,820 | 0,060 | 76 | 1,260 | 16; 26.0% |
| 24,650 | 24,700 | 0,050 | 50 | 0,996 | 0; 0.4% |
| 24,700 | 24,815 | 0,115 | 116 | 1,004 | 0; 0.4% |
| 28,930 | 29,000 | 0,070 | 71 | 1,020 | 1; 2.0% |
| 29,000 | 29,050 | 0,050 | 50 | 0,998 | 0; 0.2% |

(fonte: dados/contrato/relatorio-calibracao-km.txt; Anexos 2 e 4 do contrato; OSM)

### SP-280

- Linha OSM: 50,530 km. Critério: pista no sentido do tráfego igual ao do km crescente (linha percorrida como no OSM); 2 caminho(s) completo(s) candidato(s); 1133 ponto(s) de controle a até 300 m.
- Pontos de controle: 1158 no total; 290 usados; 868 descartados.

| Fonte e classe de precisão | Pontos a até 300 m da linha | Resíduo mediano (m) | MAD (m) | Fonte admitida | Pontos usados |
|---|---:|---:|---:|---|---:|
| apendice-a2-sp-280 – alta precisão | 899 | -15 | 14 | sim | 277 |
| apendice-e-acessos – alta precisão | 17 | -6 | 4 | sim | 10 |
| anexo-02-sistema-rodoviario – menor precisão | 1 | -5 | 0 | sim (base, sem teste) | 0 |
| anexo-04-estrutura-tarifaria – menor precisão | 3 | +5 | 8 | sim (base, sem teste) | 0 |
| apendice-a1-oac-sp-280-parte-1 – menor precisão | 101 | +309 | 17 | não | 0 |
| apendice-a1-oac-sp-280-parte-2 – menor precisão | 108 | +308 | 17 | não | 0 |
| apendice-b-passivos – menor precisão | 1 | +1 | 0 | sim | 0 |

Pontos de controle dos Anexos 2 e 4 e descartes:

| Ponto | Km declarado | Posição na linha (m) | Distância à linha (m) | Precisão | Situação |
|---|---:|---:|---:|---|---|
| A2 SP-280 início | 13,290 | 0 | 852 | GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão | descartado: a 852 m da linha OSM (limite 300 m) |
| A4 Pórtico P06 | 14,520 | 656 | 64 | 7 casas, alta precisão | usado (alta precisão) |
| A4 Pórtico P07 (oeste) | 18,920 | 4996 | 50 | 6 casas, menor precisão | descartado: há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 18,875; ele prevalece |
| A4 Pórtico P07 (leste) | 20,545 | 6616 | 41 | 6 casas, menor precisão | descartado: há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 20,620; ele prevalece |
| A4 Pórtico P08 | 25,200 | 11277 | 3 | 7 casas, alta precisão | usado (alta precisão) |
| A4 Pórtico P09 | 29,180 | 15258 | 8 | 7 casas, alta precisão | usado (alta precisão) |
| A4 Pórtico P10 | 33,420 | 19512 | 0 | 6 casas, menor precisão | descartado: há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 33,390; ele prevalece |
| A2 SP-280 fim | 54,140 | 40213 | 9 | GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão | descartado: há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 53,340; ele prevalece |

Pares consecutivos de controles usados em que um dos pontos é dos Anexos 2 e 4 (a lista completa está no relatório):

| De (km) | Até (km) | Diferença de km | Distância no OSM (m) | Razão | Discordância (m; %) |
|---:|---:|---:|---:|---:|---:|
| 14,405 | 14,520 | 0,115 | 176 | 1,533 | 61; 53.3% |
| 14,520 | 14,620 | 0,100 | 38 | 0,375 | 62; 62.5% |
| 25,140 | 25,200 | 0,060 | 63 | 1,057 | 3; 5.7% |
| 25,200 | 25,265 | 0,065 | 62 | 0,962 | 2; 3.9% |
| 28,185 | 29,180 | 0,995 | 997 | 1,002 | 2; 0.2% |
| 29,180 | 29,575 | 0,395 | 396 | 1,002 | 1; 0.2% |

(fonte: dados/contrato/relatorio-calibracao-km.txt; Anexos 2 e 4 do contrato; OSM)

### SP-029

- Linha OSM: 12,162 km. Critério: só a pista no sentido do km decrescente forma caminho contínuo no OSM; a linha foi invertida para o km crescer ao longo dela; 1 caminho(s) completo(s) candidato(s); 982 ponto(s) de controle a até 300 m.
- Pontos de controle: 995 no total; 4 usados; 991 descartados.

| Fonte e classe de precisão | Pontos a até 300 m da linha | Resíduo mediano (m) | MAD (m) | Fonte admitida | Pontos usados |
|---|---:|---:|---:|---|---:|
| apendice-a2-sp-029 – alta precisão | 785 | -364 | 155 | não | 0 |
| apendice-e-acessos – alta precisão | 151 | -419 | 159 | não | 0 |
| anexo-02-sistema-rodoviario – menor precisão | 2 | +59 | 655 | sim (base, sem teste) | 2 |
| apendice-a1-oac-sp-029 – menor precisão | 6 | -126 | 297 | não | 0 |
| apendice-a1-oae-sp-029 – menor precisão | 3 | -52 | 240 | não | 0 |
| apendice-a2-sp-029 – menor precisão | 14 | -375 | 166 | não | 0 |
| apendice-b-passivos – menor precisão | 17 | -497 | 214 | não | 0 |
| apendice-e-acessos – menor precisão | 2 | -805 | 230 | não | 0 |

Pontos de controle dos Anexos 2 e 4 e descartes:

| Ponto | Km declarado | Posição na linha (m) | Distância à linha (m) | Precisão | Situação |
|---|---:|---:|---:|---|---|
| A2 SP-029 início | 32,580 | 0 | 80 | GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão | usado (secundária (usada porque não há ponto de alta precisão a menos de 1 km)) |
| A4 Pórtico P11 | 34,600 | 2616 | 8 | 7 casas, alta precisão | usado (alta precisão) |
| A4 Pórtico P12 | 40,655 | 8385 | 3 | 7 casas, alta precisão | usado (alta precisão) |
| A2 SP-029 fim | 43,700 | 12144 | 0 | GMS, 2 casa(s) no segundo (≈5,6 casas), menor precisão | usado (secundária (usada porque não há ponto de alta precisão a menos de 1 km)) |

Pares consecutivos de controles usados em que um dos pontos é dos Anexos 2 e 4 (a lista completa está no relatório):

| De (km) | Até (km) | Diferença de km | Distância no OSM (m) | Razão | Discordância (m; %) |
|---:|---:|---:|---:|---:|---:|
| 32,580 | 34,600 | 2,020 | 2616 | 1,295 | 596; 29.5% |
| 34,600 | 40,655 | 6,055 | 5769 | 0,953 | 286; 4.7% |
| 40,655 | 43,700 | 3,045 | 3760 | 1,235 | 715; 23.5% |

(fonte: dados/contrato/relatorio-calibracao-km.txt; Anexos 2 e 4 do contrato; OSM)

## Pontos de atenção ou lacunas

**Pares consecutivos de controles em que a diferença de km e a distância OSM diferem em mais de 10% ou mais de 300 m** [verificar]:

| Rodovia | De (km) | Até (km) | Pontos | Diferença de km (m) | Distância OSM (m) | Discordância (m; %) |
|---|---:|---:|---|---:|---:|---:|
| SP-270 | 19,690 | 19,760 | apendice-a2-sp-270 a2-p43-29 → A4 Pórtico P03 | 70 | 57 | 13; 19.0% |
| SP-270 | 19,760 | 19,820 | A4 Pórtico P03 → apendice-a2-sp-270 a2-p43-38 | 60 | 76 | 16; 26.0% |
| SP-280 | 13,855 | 13,955 | apendice-a2-sp-280 a2-p71-05 → apendice-a2-sp-280 a2-p71-12 | 100 | 29 | 71; 70.8% |
| SP-280 | 14,070 | 14,125 | apendice-a2-sp-280 a2-p71-15 → apendice-a2-sp-280 a2-p92-19 | 55 | 18 | 37; 67.6% |
| SP-280 | 14,125 | 14,180 | apendice-a2-sp-280 a2-p92-19 → apendice-a2-sp-280 a2-p74-28 | 55 | 92 | 37; 68.0% |
| SP-280 | 14,405 | 14,520 | apendice-a2-sp-280 a2-p71-23 → A4 Pórtico P06 | 115 | 176 | 61; 53.3% |
| SP-280 | 14,520 | 14,620 | A4 Pórtico P06 → apendice-a2-sp-280 a2-p71-28 | 100 | 38 | 62; 62.5% |
| SP-280 | 15,435 | 15,510 | apendice-a2-sp-280 a2-p91-32 → apendice-a2-sp-280 a2-p91-30 | 75 | 83 | 8; 10.7% |
| SP-029 | 32,580 | 34,600 | A2 SP-029 início → A4 Pórtico P11 | 2020 | 2616 | 596; 29.5% |
| SP-029 | 40,655 | 43,700 | A4 Pórtico P12 → A2 SP-029 fim | 3045 | 3760 | 715; 23.5% |

São 10 pares. Pares com menos de 150 m entre os pontos podem acusar mais de 10% só por ruído de 10 a 70 m na coordenada.

- **Conferência SP-280, P08 × P09**: o contrato dá km 25,200 e km 29,180 (diferença de 3,980 km). As coordenadas ficam a 3,964 km em linha reta e a 3,981 km pela linha OSM, uma discordância de 1 m. Esse par não é discordante (fonte: Anexo 4, pg. 2; OSM) [verificar].
- **SP-270, apendice-a1-oac-sp-270 – menor precisão**: 4 pontos têm resíduo mediano de +1275 m (MAD 35 m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].
- **SP-270, apendice-a1-oae-sp-270 – menor precisão**: 48 pontos têm resíduo mediano de +1253 m (MAD 12 m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].
- **SP-270, A2 SP-270 início** (km 10,940): descartado da calibração (há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 10,985; ele prevalece) [verificar].
- **SP-270, A2 SP-270 fim** (km 34,065): descartado da calibração (há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 34,095; ele prevalece) [verificar].
- **SP-280, apendice-a1-oac-sp-280-parte-1 – menor precisão**: 101 pontos têm resíduo mediano de +309 m (MAD 17 m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].
- **SP-280, apendice-a1-oac-sp-280-parte-2 – menor precisão**: 108 pontos têm resíduo mediano de +308 m (MAD 17 m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].
- **SP-280, A2 SP-280 início** (km 13,290): descartado da calibração (a 852 m da linha OSM (limite 300 m)) [verificar].
- **SP-280, A4 Pórtico P07 (oeste)** (km 18,920): descartado da calibração (há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 18,875; ele prevalece) [verificar].
- **SP-280, A4 Pórtico P07 (leste)** (km 20,545): descartado da calibração (há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 20,620; ele prevalece) [verificar].
- **SP-280, A4 Pórtico P10** (km 33,420): descartado da calibração (há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 33,390; ele prevalece) [verificar].
- **SP-280, A2 SP-280 fim** (km 54,140): descartado da calibração (há ponto de alta precisão (≥ 7 casas) a menos de 1 km, no km 53,340; ele prevalece) [verificar].
- **SP-029, apendice-a2-sp-029 – alta precisão**: 785 pontos têm resíduo mediano de -364 m (MAD 155 m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].
- **SP-029, apendice-e-acessos – alta precisão**: 151 pontos têm resíduo mediano de -419 m (MAD 159 m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].
- **SP-029, apendice-a1-oac-sp-029 – menor precisão**: 6 pontos têm resíduo mediano de -126 m (MAD 297 m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].
- **SP-029, apendice-a1-oae-sp-029 – menor precisão**: 3 pontos têm resíduo mediano de -52 m (MAD 240 m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].
- **SP-029, apendice-a2-sp-029 – menor precisão**: 14 pontos têm resíduo mediano de -375 m (MAD 166 m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].
- **SP-029, apendice-b-passivos – menor precisão**: 17 pontos têm resíduo mediano de -497 m (MAD 214 m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].
- **SP-029, apendice-e-acessos – menor precisão**: 2 pontos têm resíduo mediano de -805 m (MAD 230 m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].
- Trechos que passam da ponta da linha OSM aparecem como parciais (por exemplo, o início da SP-280 e o fim da faixa do Apêndice I na SP-029) [verificar].
- Esta página não explica a causa de nenhuma diferença. Veja também [[quilometragem-contrato-e-der]], que compara o km do contrato com o DER-SP.

## Mapas junto das tabelas

O conversor põe um mapa logo depois de cada tabela com faixas de km:

- [[anexo-02-sistema-rodoviario#^pg21|Anexo 2 – Sistema Rodoviário, pg. 21]]: `anexo-02-sistema-rodoviario-t3-trechos.htm`
- [[anexo-04-estrutura-tarifaria#^pg6|Anexo 4 – Estrutura Tarifária, pg. 6]]: `anexo-04-estrutura-tarifaria-t3-trechos.htm`
- [[anexo-04-estrutura-tarifaria#^pg6|Anexo 4 – Estrutura Tarifária, pg. 6]]: `anexo-04-estrutura-tarifaria-t4-trechos.htm`
- [[apendice-i-adequacoes-geometricas#^pg5|apendice-i-adequacoes-geometricas, pg. 5]]: `apendice-i-adequacoes-geometricas-t1-trechos.htm`

## Páginas relacionadas

- [[quilometragem-contrato-e-der]]
- [[contrato-concessao-nova-raposo]]
- [[anexo-02-sistema-rodoviario]]
- [[anexo-04-estrutura-tarifaria]]
- [[apendice-i-adequacoes-geometricas]]
