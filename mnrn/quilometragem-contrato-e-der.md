# Quilometragem do Contrato × Malha do DER-SP

**Resumo**: Medição da posição do km declarado no contrato (Anexos 2 e 4) sobre o traçado do DER-SP. Na SP-270, o km do contrato fica 1,13 a 1,26 km acima do km do DER. As fontes não explicam a diferença.

**Fontes**: Anexo 2 e Anexo 4 do Contrato nº 0548/ARTESP/2025 (`raw/Lote 34 - Ecovias Raposo-Castelo.zip`; páginas geradas [[anexo-02-sistema-rodoviario]] e [[anexo-04-estrutura-tarifaria]]); DER-SP, conjunto "Sistema Rodoviário Estadual" (https://dadosabertos.sp.gov.br/dataset/sistema-rodoviario-estadual, CC-BY-4.0, arquivo de 2026-11-25, SHA-256 `c5f3e6e9504832c43ce38c16395b919598361260a60eb1b3bb3b1d71f8437034`). O arquivo do DER não está em `raw/`: toda afirmação que depende dele leva [verificar].

**Última atualização**: 2026-11-26

---

## O que foi medido e como

O script `scripts/contrato_camadas_externas.py` compara o contrato com o traçado do DER-SP. Ele não corrige nenhuma fonte (fonte: dados/contrato/relatorio-camadas-externas.md).

- **Posição do km**: o script interpola o km declarado no contrato ao longo do trecho do DER que contém esse km (fração do comprimento da geometria) (fonte: dados/contrato/relatorio-camadas-externas.md) [verificar].
- **d(km→coord)**: distância entre essa posição e a coordenada que o contrato informa para o ponto (fonte: dados/contrato/relatorio-camadas-externas.md).
- **d perp.**: distância entre a coordenada do contrato e a linha do DER (fonte: dados/contrato/relatorio-camadas-externas.md).
- **Δkm**: km do ponto do DER mais próximo da coordenada, menos o km declarado no contrato. Valor negativo significa que a coordenada do contrato cai, no DER, em um km menor que o declarado (fonte: dados/contrato/relatorio-camadas-externas.md).

Os pontos medidos são 13 pórticos do Anexo 4 e 6 pontos de início ou fim de trecho do Anexo 2. O trecho Cotia–Embu das Artes não tem km no contrato e não entra na medição (fonte: dados/contrato/relatorio-camadas-externas.md).

## Faixas de km: contrato × DER

| Rodovia | DER (Ecovias Raposo-Castelo) | Contrato (Anexo 2) |
|---|---|---|
| SP-270 | km 9,800–34,065 | km 10,940–34,065 |
| SP-280 | km 13,290–54,140 | km 13,29–54,14 |
| SP-029 | km 32,580–43,700 | km 32,58–43,70 |

(fonte: dados/contrato/relatorio-camadas-externas.md, seção 2; DER-SP [verificar])

O DER registra SP-270 km 8,8–9,8 como Prefeitura, fora da concessão (fonte: dados/contrato/relatorio-camadas-externas.md; DER-SP [verificar]).

## Tabela de medições

| Ponto | Rodovia | Km do contrato | d(km→coord) m | d perp. m | Δkm |
|---|---|---|---:|---:|---:|
| Pórtico P01 | SP-270 | 11,810 | 1092 | 8 | -1,135 |
| Pórtico P02 | SP-270 | 15,110 | 1180 | 1 | -1,179 |
| Pórtico P03 | SP-270 | 19,760 | 1275 | 54 | -1,261 |
| Pórtico P04 | SP-270 | 24,700 | 1191 | 23 | -1,217 |
| Pórtico P05 | SP-270 | 29,000 | 1068 | 19 | -1,221 |
| Pórtico P06 | SP-280 | 14,520 | 686 | 515 | 0,230 |
| Pórtico P07 (leste) | SP-280 | 20,545 | 185 | 13 | 0,295 |
| Pórtico P07 (oeste) | SP-280 | 18,920 | 107 | 81 | -0,060 |
| Pórtico P08 | SP-280 | 25,200 | 55 | 16 | -0,045 |
| Pórtico P09 | SP-280 | 29,180 | 1761 | 14 | -1,145 |
| Pórtico P10 | SP-280 | 33,420 | 992 | 52 | -1,194 |
| Pórtico P11 | SP-029 | 34,600 | 279 | 1 | 0,262 |
| Pórtico P12 | SP-029 | 40,655 | 761 | 4 | -0,810 |
| SP-270 – início | SP-270 | 10,940 | 1111 | 24 | -1,131 |
| SP-270 – fim | SP-270 | 34,065 | 331 | 9 | -0,337 |
| SP-029 – início | SP-029 | 32,580 | 94 | 94 | 0,000 |
| SP-029 – fim | SP-029 | 43,700 | 21 | 5 | -0,021 |
| SP-280 – início | SP-280 | 13,290 | 543 | 545 | 0,000 |
| SP-280 – fim | SP-280 | 54,140 | 6 | 6 | 0,000 |

(fonte: dados/contrato/relatorio-camadas-externas.md, seção 3; Anexos 2 e 4 do contrato; DER-SP [verificar])

## Mapa

<iframe src="assets/contrato/mapas/contrato-visao-geral.htm" width="100%" height="600px" frameborder="0"></iframe>

*Legenda*: as cores do contrato mostram os pontos e trechos dos Anexos 2 e 4. Os trechos devolvidos aos municípios usam o traçado do OpenStreetMap quando a rota calculada é aceita; os demais mostram só início e fim (o mapa não desenha retas). As camadas cinza são referência externa: o traçado do OpenStreetMap (© OpenStreetMap contributors, ODbL) vem ligado; o traçado do DER-SP (DER-SP, Dados Abertos, CC-BY-4.0) vem desligado por padrão e se liga no controle de camadas. Elas não corrigem o contrato.

Para o levantamento de todos os trechos em km do contrato sobre o traçado OSM, veja [[trechos-km-do-contrato]].

## Pontos de atenção ou lacunas

- **SP-270**: nos cinco pórticos P01 a P05, o km do contrato fica 1,13 a 1,26 km acima do km do DER (Δkm de -1,135 a -1,261), com a coordenada a 1 a 54 m do traçado do DER (fonte: dados/contrato/relatorio-camadas-externas.md) [verificar].
- **Início do lote**: o início da SP-270 no contrato (km 10,940) cai no km 9,81 do DER (Δkm -1,131). É o ponto onde o DER começa a concessão (km 9,8) (fonte: dados/contrato/relatorio-camadas-externas.md; Anexo 2) [verificar].
- **SP-280**: o deslocamento aparece em P09 (Δkm -1,145) e P10 (Δkm -1,194). P07 (leste), P07 (oeste) e P08 ficam entre -0,06 e 0,295 (fonte: dados/contrato/relatorio-camadas-externas.md) [verificar].
- **SP-029**: o deslocamento aparece em P12 (Δkm -0,810). P11 fica em 0,262 (fonte: dados/contrato/relatorio-camadas-externas.md) [verificar].
- **Longe do traçado**: P06 (515 m) e o início da SP-280 (545 m) ficam a mais de 500 m do traçado do DER (fonte: dados/contrato/relatorio-camadas-externas.md) [verificar].
- **Causa**: as fontes consultadas não explicam a diferença. Esta página não a deduz. A fonte correta não foi decidida [verificar com a ARTESP].

## Diagrama

```mermaid
flowchart LR
    A[Anexo 2 e Anexo 4: km e coordenadas] --> C[Medição: km no traçado do DER, distâncias, Δkm]
    B[DER-SP: Sistema Rodoviário Estadual] --> C
    C --> D[Ponto de atenção: SP-270 com km 1,13 a 1,26 acima do DER]
    C --> E[Ponto de atenção: P06 e início da SP-280 a mais de 500 m]
    D --> F[Causa não explicada pelas fontes: verificar com a ARTESP]
    E --> F
```

## Páginas relacionadas

- [[contrato-concessao-nova-raposo]]
- [[anexo-02-sistema-rodoviario]]
- [[anexo-04-estrutura-tarifaria]]
- [[estrutura-tarifaria]]
- [[trechos-km-do-contrato]]
