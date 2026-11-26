# Relatório das camadas externas de referência (DER-SP e OpenStreetMap)

Gerado por `scripts/contrato_camadas_externas.py` em 2026-11-26. Escopo: avaliar e prototipar camadas de traçado externas nos mapas do contrato. Nenhum dado externo corrige um dado do contrato.

## 1. Fontes e licenças

- **DER-SP, Sistema Rodoviário Estadual** (https://dadosabertos.sp.gov.br/dataset/sistema-rodoviario-estadual): arquivo `Sistema Rodoviário Estadual.zip`, data do arquivo 2026-11-25, registros atualizados até 2026-10-06, SHA-256 `c5f3e6e9504832c43ce38c16395b919598361260a60eb1b3bb3b1d71f8437034`. Licença CC-BY-4.0. Fonte: DER-SP – Departamento de Estradas de Rodagem do Estado de São Paulo, Dados Abertos (dadosabertos.sp.gov.br). 4794 trechos lidos.
- **OpenStreetMap** via Overpass API: consulta de 2026-11-26T16:26:07Z (base OSM de 2026-11-26T16:24:25Z). Licença ODbL 1.0; atribuição "© OpenStreetMap contributors" com link para https://www.openstreetmap.org/copyright.

## 2. Divergências DER × contrato (faixas de km)

| Rodovia | DER: Ecovias Raposo-Castelo | Trechos | Contrato (Anexo 2) | Diferença |
|---|---|---|---|---|
| SP-270 | km 9,800–34,065 | 7 | km 10,940–34,065 | início DER km 9,800 × contrato km 10,940 (DER 1,140 km mais longo no começo) |
| SP-280 | km 13,290–54,140 | 11 | km 13,29–54,14 | nenhuma |
| SP-029 | km 32,580–43,700 | 7 | km 32,58–43,70 | nenhuma |

- Datas do contrato no DER (Ecovias Raposo-Castelo): 2025-03-30 a 2055-03-30. A data de assinatura e o prazo no contrato não foram conferidos aqui [verificar].
- O DER traz SP-270 km 8,8–9,8 como Prefeitura (fora da concessão) e SP-270 km 34,065 em diante como Rota Sorocabana, o que confere com o fim do lote no contrato (km 34,065).
- O **trecho Cotia–Embu das Artes** (Anexo 2) não existe como linha no DER: o contrato o inclui só depois do projeto funcional de ligação com a BR-116; o DER ainda não o registra. Não há `ref` nem nome no contrato para buscá-lo no OSM.
- O Anexo 2 cita SP-280 km 13,29 a 26,66 em uma tabela de casos (Caso 2 – Castello Branco), enquanto o Sistema Remanescente e o DER trazem km 13,29 a 54,14. As páginas do contrato tratam o trecho 26,66–54,14 de modo separado [verificar a razão no Anexo 2].

## 3. Referência linear: km no traçado do DER × coordenada do contrato

Método: o ponto do km é interpolado ao longo do trecho do DER que contém o km (fração do comprimento da geometria). **d(km→coord)** é a distância em metros entre essa posição e a coordenada do contrato. **d perp.** é a distância da coordenada do contrato à linha do DER. **Δkm** é o km do ponto do DER mais próximo da coordenada menos o km declarado. Não se corrige nenhuma fonte.

| Ponto | Tipo | Rodovia | Km declarado | d(km→coord) m | d perp. m | Δkm |
|---|---|---|---|---:|---:|---:|
| Pórtico P01 | pórtico | SP-270 | 11,810 | 1092 | 8 | -1,135 |
| Pórtico P02 | pórtico | SP-270 | 15,110 | 1180 | 1 | -1,179 |
| Pórtico P03 | pórtico | SP-270 | 19,760 | 1275 | 54 | -1,261 |
| Pórtico P04 | pórtico | SP-270 | 24,700 | 1191 | 23 | -1,217 |
| Pórtico P05 | pórtico | SP-270 | 29,000 | 1068 | 19 | -1,221 |
| Pórtico P06 | pórtico | SP-280 | 14,520 | 686 | 515 | 0,230 |
| Pórtico P07 (leste) | pórtico | SP-280 | 20,545 | 185 | 13 | 0,295 |
| Pórtico P07 (oeste) | pórtico | SP-280 | 18,920 | 107 | 81 | -0,060 |
| Pórtico P08 | pórtico | SP-280 | 25,200 | 55 | 16 | -0,045 |
| Pórtico P09 | pórtico | SP-280 | 29,180 | 1761 | 14 | -1,145 |
| Pórtico P10 | pórtico | SP-280 | 33,420 | 992 | 52 | -1,194 |
| Pórtico P11 | pórtico | SP-029 | 34,600 | 279 | 1 | 0,262 |
| Pórtico P12 | pórtico | SP-029 | 40,655 | 761 | 4 | -0,810 |
| SP-270 – início | Anexo 2 | SP-270 | 10,940 | 1111 | 24 | -1,131 |
| SP-270 – fim | Anexo 2 | SP-270 | 34,065 | 331 | 9 | -0,337 |
| SP-029 – início | Anexo 2 | SP-029 | 32,580 | 94 | 94 | 0,000 |
| SP-029 – fim | Anexo 2 | SP-029 | 43,700 | 21 | 5 | -0,021 |
| Trecho Cotia – Embu das Artes – início | Anexo 2 | Trecho Cotia – Embu das Artes | sem km | – | – | – |
| SP-280 – início | Anexo 2 | SP-280 | 13,290 | 543 | 545 | 0,000 |
| SP-280 – fim | Anexo 2 | SP-280 | 54,140 | 6 | 6 | 0,000 |

- pórtico: 13 pontos, d(km→coord) mediana 992 m, máxima 1761 m; d perp. mediana 16 m, máxima 515 m.
- Anexo 2: 6 pontos, d(km→coord) mediana 213 m, máxima 1111 m; d perp. mediana 16 m, máxima 545 m.

Leitura por rodovia (só pontos com d perp. ≤ 100 m, isto é, coordenadas que estão sobre o traçado do DER):

- SP-270: pórticos sobre o traçado, Δkm de -1,261 a -1,135 (P01 -1,13, P02 -1,18, P03 -1,26, P04 -1,22, P05 -1,22).
- SP-280: pórticos sobre o traçado, Δkm de -1,194 a 0,295 (P07 (leste) 0,29, P07 (oeste) -0,06, P08 -0,05, P09 -1,15, P10 -1,19).
- SP-029: pórticos sobre o traçado, Δkm de -0,810 a 0,262 (P11 0,26, P12 -0,81).
- Coordenadas do contrato a mais de 100 m do traçado do DER: Pórtico P06 (515 m); SP-280 – início (545 m).
- Δkm negativo: a coordenada do contrato fica, no DER, em um km menor que o km declarado no contrato (a quilometragem dos dois não coincide, ou as coordenadas de pórticos/pontos são aproximadas). A fonte certa não é decidida aqui [verificar com a ARTESP].

## 4. OpenStreetMap: rodovias

| ref | nome | geometrias (ways) |
|---|---|---:|
| SP-029 | – | 10 |
| SP-029 | Avenida Presidente Getúlio Vargas | 6 |
| SP-029 | Avenida Professor Vernon Krieble | 3 |
| SP-029 | Avenida Rubem Caramez | 6 |
| SP-029 | Complexo Viário Alvaro Pedroso | 3 |
| SP-029 | Rodovia Coronel PM Nelson Tranchesi | 47 |
| SP-029 | Rodovia Engenheiro Rene Benedito da Silva | 3 |
| SP-029 | Rua José Michelloti | 3 |
| SP-029 | Rua José Michelotti | 1 |
| SP-029 | Rua João de Abreu | 1 |
| SP-029 | Rua Professor Dimarães Antônio Sandei | 6 |
| SP-029 | Viaduto José dos Santos Novaes | 6 |
| SP-029;SP-274 | – | 3 |
| SP-029;SP-274 | Avenida Cesário de Abreu | 1 |
| SP-029;SP-274 | Avenida Feres Nascif Chaluppe | 5 |
| SP-029;SP-274 | Corredor Oeste Metropolitano | 1 |
| SP-029;SP-274 | Rotatoria da Cohab | 1 |
| SP-029;SP-274 | Rotatória da Cohab | 3 |
| SP-029;SP-274 | Rua João de Abreu | 2 |
| SP-029;SP-274 | SP-029 | 1 |
| SP-270 | – | 9 |
| SP-270 | Avenida Roberto de Mattos | 10 |
| SP-270 | Rodovia Raposo Tavares | 10 |
| SP-270 | Rua Benedito Marchi Filho | 2 |
| SP-270 | Rua Ângelo Meneguesso | 1 |
| SP-270;BR-272 | – | 1 |
| SP-270;BR-272 | Complexo Viário Álvaro Pedroso | 2 |
| SP-270;BR-272 | Rodovia Raposo Tavares | 220 |
| SP-270;BR-272 | Rua Doutor Brasílio Machado | 1 |
| SP-270;BR-272 | Viaduto Octávio dos Santos | 2 |
| SP-270;SP-274;BR-272 | Rodovia Raposo Tavares | 1 |
| SP-280 | Complexo Viário Heróis de 1932 | 1 |
| SP-280;BR-374 | Avenida Marginal Tietê | 1 |
| SP-280;BR-374 | Complexo Viário Heróis de 1932 | 1 |
| SP-280;BR-374 | Marginal Tietê Central | 1 |
| SP-280;BR-374 | Ponte Guilherme de Almeida | 2 |
| SP-280;BR-374 | Rodovia Presidente Castelo Branco | 90 |

## 5. OpenStreetMap: ruas dos trechos devolvidos aos municípios

Consulta em 2026-11-26T13:56:20Z: vias dentro de 350 m da reta de cada trecho (2550 ways). Menor caminho entre os nós mais próximos, com preferência para vias de nome compatível. Critério de aceite: comprimento OSM entre 80% e 120% da extensão declarada (sem extensão: até 1,5× a reta) e nome compatível em parte do caminho.

| Trecho | Ext. declarada (m) | Reta (m) | Comprimento OSM (m) | Nome OSM (maiores partes) | Nome casado | Resultado | Motivo |
|---|---:|---:|---:|---|---:|---|---|
| Ponte sobre o Rio Tietê (av. Da Consolação) | 350 | 310 | 304 | Viaduto Piracema, Avenida Piracema, (sem nome) | 0% | recusado | nenhum trecho do caminho com nome compatível |
| Rua da Minha | 200 | 195 | 203 | Rua Esmeralda, (sem nome) | 0% | recusado | nenhum trecho do caminho com nome compatível |
| R. Esmeralda | 966 | 961 | 947 | Rua Esmeralda | 100% | aceito | comprimento e nome dentro dos critérios |
| Alameda Tuca | 670 | 656 | 667 | Alameda Tuca | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Copersúcar | 107 | 99 | 109 | Rua Doutor Ladislau Reti | 0% | recusado | nenhum trecho do caminho com nome compatível |
| R. Maria do Rosário | 104 | 68 | – | – | – | recusado | início e fim caem no mesmo nó OSM |
| Avenida Marginal | 973 | 862 | 1020 | Avenida Marginal, Rodovia Raposo Tavares, Avenida Dona Cherubina Viana | 87% | aceito | comprimento e nome dentro dos critérios |
| Rua Jaime Cunha | 201 | 204 | 206 | Marginal Raposo Tavares | 0% | recusado | nenhum trecho do caminho com nome compatível |
| Rua Perucaia | 310 | 306 | 254 | Rua Perucaia | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Martinho Claro | 815 | 773 | 812 | Rua Martinho Claro | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Emmanuel Guedes | 370 | 359 | 373 | Rua Emmanuel Guedes | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Esplanada | 95 | 91 | 97 | Rua Esplanada | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Antônio Mariani | 683 | 319 | 338 | Rua Antônio Mariani | 100% | recusado | comprimento 49% da extensão declarada (fora de 80–120%) |
| Rua Hugo Carolini | 643 | 640 | 641 | Rua Hugo Carotini | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Prof. Maximo Ribeiro Nunes | 1174 | 1157 | 1173 | Rua Professor Máximo Ribeiro Nunes | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Benedito Branco de Abreu | 299 | 296 | 290 | Rua Benedito Branco de Abreu | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Bernardo dos Santos | 601 | 581 | 597 | Rua Bernardo dos Santos | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Noronha Santos | 216 | 221 | 251 | (sem nome), Marginal Raposo Tavares, Rua Noronha Santos | 19% | aceito | comprimento e nome dentro dos critérios |
| Av. Valeriano Sousa | 220 | 219 | 194 | Rua Valeriano de Souza | 100% | aceito | comprimento e nome dentro dos critérios |
| R. Camélia Morano | 314 | 311 | 279 | Rua Carmélia Morano | 100% | aceito | comprimento e nome dentro dos critérios |
| Cachoeira Poraquê | 508 | 510 | 530 | (sem nome) | 0% | recusado | nenhum trecho do caminho com nome compatível |
| Rua Sylvio Lagreca | 1262 | 1127 | 1239 | Avenida Marginal, Rua Sylvio Lagreca, (sem nome) | 31% | aceito | comprimento e nome dentro dos critérios |
| Viaduto Procurador Silvio de Ulhoa Cintra | 862 | 814 | 858 | (sem nome) | 0% | recusado | nenhum trecho do caminho com nome compatível |
| Avenida Luciano Laurana | 687 | 668 | 694 | Marginal Raposo Tavares | 0% | recusado | nenhum trecho do caminho com nome compatível |
| Rua José Cerqueira Bastos | 123 | 124 | 128 | Rua José Cerqueira Bastos | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Azem Abdalla Azem | 733 | 764 | 881 | Rua Azém Abdalla Azém, Rodovia Raposo Tavares, Avenida Comendador Alberto Bonfiglioli | 86% | recusado | comprimento 120% da extensão declarada (fora de 80–120%) |
| Rua Ari Aps | 1042 | 1011 | 986 | Rua Ari Aps | 100% | aceito | comprimento e nome dentro dos critérios |
| Av Francisco Morato | – | 941 | 1025 | Avenida Professor Francisco Morato, Avenida Eusébio Matoso, Ponte Eusébio Matoso | 42% | aceito | comprimento e nome dentro dos critérios |
| Avenida Escola Politécnica | – | 270 | – | – | – | recusado | sem caminho conectado entre os nós |
| Marginal Pinheiros | – | 758 | 745 | Marginal Pinheiros (Expressa) | 100% | aceito | comprimento e nome dentro dos critérios |
| Praca Oliveira Penteado | – | 181 | 150 | Praça Oliveira Penteado | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Alvarenga | – | 370 | 349 | Rua Alvarenga | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Reação | – | 358 | 291 | Rua Reação | 100% | aceito | comprimento e nome dentro dos critérios |
| Rua Sapetuba | – | 552 | 459 | Rua Sapetuba | 100% | aceito | comprimento e nome dentro dos critérios |

Aceitos: 23 de 34 trechos distintos (a tabela do Anexo 2 tem 35 linhas; "Marginal Pinheiros" aparece duas vezes, com as mesmas coordenadas, e é tratada uma vez). Aceite por nome em parte do caminho é fraco quando a coluna "Nome casado" é baixa (por exemplo, Rua Noronha Santos 19%): o caminho cumpre os critérios do pedido, mas pede conferência visual.

