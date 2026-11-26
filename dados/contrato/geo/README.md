# Dados geográficos do contrato: origem e licenças

Esta pasta guarda os GeoJSON dos mapas do Contrato nº 0548/ARTESP/2025. Há dois tipos de arquivo: dados do contrato e camadas externas de referência. Uma camada externa nunca corrige um dado do contrato.

## Dados do contrato

| Arquivo | Origem | Gerado por |
|---|---|---|
| `anexo-02-sistema-rodoviario.geojson` | Anexo 2 do contrato (coordenadas de início e fim) | `scripts/contrato_mapas.py` |
| `anexo-04-estrutura-tarifaria.geojson` | Anexo 4 do contrato (pórticos) | `scripts/contrato_mapas.py` |
| `anexo-07-bases-pmrv.geojson` | Anexo 7, item 3.2.1 ii (bases da Polícia Militar Rodoviária; coordenadas em texto na tabela) | `scripts/contrato_mapas.py` |

Esses arquivos têm só pontos, com as coordenadas escritas no contrato. Eles não têm segmentos de reta: o usuário revogou as retas em 2026-11-26. O traçado de um trecho devolvido vem do OSM (veja abaixo) e é acrescentado só no mapa.

Outros produtos (fora desta pasta): `dados/contrato/trechos-km.json` (menções de km, calibração e coordenadas calculadas), `dados/contrato/relatorio-calibracao-km.txt` e `dados/contrato/mapas-tabelas.json` (mapa que o conversor põe depois de cada tabela). Gerador: `scripts/contrato_km.py`, chamado por `scripts/contrato_mapas.py`.

O contrato é documento público (ARTESP).

## Camadas externas de referência

Gerador: `scripts/contrato_camadas_externas.py`. Relatório de comparação: `dados/contrato/relatorio-camadas-externas.md`. Cada arquivo traz, no campo `metadados`, a fonte, a data, a licença e a citação.

### DER-SP: `der-sre-recorte.geojson`

- Fonte: DER-SP, conjunto "Sistema Rodoviário Estadual" (shapefile), https://dadosabertos.sp.gov.br/dataset/sistema-rodoviario-estadual.
- Licença: CC-BY-4.0 (https://creativecommons.org/licenses/by/4.0/).
- Obrigação: citar a fonte e indicar as alterações.
- Citação: "Fonte: DER-SP – Departamento de Estradas de Rodagem do Estado de São Paulo, Dados Abertos (dadosabertos.sp.gov.br)."
- Alterações feitas: recorte por caixa (lat -23,75 a -23,40; lon -47,10 a -46,65), conversão de EPSG:5880 para EPSG:4326, simplificação de 5 m e seleção de colunas. O shapefile original não é copiado para este repositório. O SHA-256 do ZIP lido está nos metadados.
- Todo mapa que usa a camada traz a citação no rodapé.

### OpenStreetMap: `osm-rodovias.geojson` e `osm-ruas-devolvidos.geojson`

- Fonte: OpenStreetMap, consultado pela Overpass API (https://overpass-api.de/api/interpreter). A consulta e a data estão nos metadados e no cache.
- Licença: Open Database License (ODbL) 1.0 (https://opendatacommons.org/licenses/odbl/1-0/).
- Atribuição obrigatória: "© OpenStreetMap contributors", com link para https://www.openstreetmap.org/copyright. Todo mapa que usa a camada mostra essa atribuição.
- Base de dados derivada: os dois arquivos contêm dados extraídos e simplificados do OSM (traçado das rodovias e caminhos calculados sobre a rede viária do OSM). Eles são uma base derivada e continuam sob a ODbL.
  - Quem redistribuir esses arquivos deve manter a ODbL, a atribuição e a indicação de que o dado vem do OSM.
  - Os arquivos do contrato (Anexos 2 e 4) são outra obra. Eles não ficam sob a ODbL por estarem no mesmo mapa. Eles só são exibidos junto ao OSM, como "obra coletiva" no sentido da ODbL (a camada do contrato não contém dado do OSM).
  - Os mapas `.htm` embutem a camada OSM: trate cada `.htm` como contendo base derivada do OSM, com atribuição visível.
- Não use esses arquivos como fonte oficial de traçado. O OSM é editado por voluntários e muda a qualquer momento.

### Referência linear km para coordenada (`scripts/contrato_km.py`)

- Entrada: `cache/overpass-rodovias.json.gz` (ways OSM `motorway` e `trunk` com ref SP-270, SP-280 ou SP-029; caixa de consulta com oeste em lon -47,20).
- Linha: uma por rodovia, contínua, seguindo uma só pista (a de sentido igual ao do km crescente; se só a outra forma caminho contínuo, a linha é invertida). O relatório diz qual pista valeu em cada rodovia.
- Pontos de controle: pontos do contrato com km e coordenada, por ordem de prioridade: (0) correções do usuário com `usar_na_calibracao: true`; (1) coordenadas de alta precisão (>= 7 casas decimais em graus) dos Anexos 2 e 4; (2) alta precisão de outras fontes (Apêndices A.1, A.2, B, E), se a fonte concordar com a base (resíduo mediano e MAD de até 150 m; cada ponto até 300 m); (3) menor precisão (< 7 casas; GMS com segundos), só quando não há ponto de alta precisão a menos de 1 km em km. Interpolação linear por partes; fora da faixa, 1 km = 1.000 m.
- Precisão da coordenada: casas decimais escritas no contrato (graus decimais) ou casa dos segundos (GMS; centésimos de segundo equivalem a cerca de 5,6 casas). Nos arquivos `*-pontos.json`, a precisão vem do valor gravado (zeros finais não contam). Alta precisão = equivalente a 7 casas ou mais.
- Margem de erro de um km sem coordenada: |distância OSM entre os dois controles que cercam o km − 1.000 × diferença de km|. Fora da faixa dos controles, vale a do par mais próximo.
- Par de controles em atenção: discordância acima de 300 m ou acima de 10% da diferença de km.
- Coordenada obtida assim é "calculada", nunca "do contrato". O resultado leva [verificar] e é derivado do OSM (ODbL): os mapas `trechos-km.htm` e `*-trechos.htm` embutem o traçado OSM e mostram a atribuição.

### Cache das consultas: `cache/`

- `overpass-rodovias.json.gz` (refeito em 2026-11-26 com a caixa mais larga a oeste; use `--refresh-rodovias` para refazer só ele) e `overpass-devolvidos.json.gz`: resposta bruta da Overpass API, com a consulta e a data (campos `consulta`, `data_consulta`, `osm_base`). Também são dados OSM sob a ODbL.
- O script usa o cache e não acessa a rede. Para atualizar, rode com `--refresh` (poucas consultas, com pausa; User-Agent genérico `mnrn-wiki-mapas/0.1`).

## Correções do usuário: `dados/contrato/correcoes-km.json`

Arquivo com uma lista JSON (vazia no início). Cada item:

```
{"id": "SP-280@16.655", "rodovia": "SP-280", "km": 16.655, "lat": -23.5200000, "lon": -46.7810000,
 "autor": "nome", "data": "2026-11-26", "nota": "texto livre", "usar_na_calibracao": false}
```

- `id`: rodovia@km (informativo; a correção vale para toda menção da mesma rodovia e do mesmo km, com 3 casas).
- `usar_na_calibracao`: `true` faz a correção entrar como ponto de controle de maior prioridade; `false` só mostra a posição.
- A origem passa a ser "corrigida pelo usuário" (diferente de "contrato" e "calculada"). Aceita também `{"correcoes": [...]}`.
- O mapa `avaliacao-km.htm` gera o trecho JSON ao arrastar uma marca só em km (botão "copiar").

## Mapa de avaliação: `mnrn/assets/contrato/mapas/avaliacao-km.htm`

Reúne todas as coordenadas do contrato (por classe de precisão; inclui os `*-pontos.json`), os trechos com coordenadas de início e fim (rota OSM), os trechos e as marcas só em km (posições calculadas, com faixa de incerteza), o OSM (ligado) e o DER-SP (desligado). Clique no mapa: lat/lon (7 casas) e km calculado mais próximo. Arquivo grande (alguns MB) por causa dos milhares de pontos.

## Camadas nos mapas

- OSM das rodovias: ligado, em cinza, sob o contrato. DER-SP: no controle de camadas, desligado por padrão.
- Trechos devolvidos com traçado OSM aceito: linha OSM na camada do contrato (popup: "traçado: OpenStreetMap (ODbL), rota calculada entre as coordenadas do contrato" e o percentual de nome casado). Sem traçado aceito: só início e fim.

## Como regerar

```
uv run python -X utf8 scripts/contrato_mapas.py                       # GeoJSON do contrato, km, mapas, página de análise
uv run python -X utf8 scripts/contrato_camadas_externas.py [--zip CAMINHO.zip] [--refresh | --refresh-rodovias]
uv run python -X utf8 scripts/contrato_mapas.py                       # embute as camadas externas nos .htm
uv run python -X utf8 scripts/contrato_para_md.py anexo-02 anexo-04 anexo-07 apendice-i   # iframes e títulos das imagens
```
