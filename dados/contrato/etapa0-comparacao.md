# Etapa 0: comparação do zip local com a cópia da ARTESP

**Data**: 2026-11-25.

**Script**: `scripts/contrato_checksums.py` (SHA-256 de cada arquivo, lido em fluxo, sem extrair o zip).

**Saídas**: `dados/contrato/checksums.csv` (um hash por arquivo) e `dados/contrato/pacote-artesp.json` (hash do RAR e metadados do CKAN).

## Origens comparadas

- Zip local: `raw/Lote 34 - Ecovias Raposo-Castelo.zip`, pasta `Lote 34 - Contrato, Anexos e Apêndices/`.
- ARTESP: RAR "Ecovias Raposo Castello - Contrato, anexos e apêndices" (103.507.015 bytes, `last_modified` 2025-10-10T18:13), extraído no projeto `mnrn_dados_abertos`.

## Resultado

| Situação | Qtd. | Arquivos |
|---|---|---|
| Iguais (SHA-256) | 32 | Todos os PDFs presentes nas duas origens, incluindo o contrato principal |
| Diferentes | 2 | `Anexo 14 - Plano de Investimentos.xlsx`, `Anexo 21 - EVTE.xlsx` |
| Só no zip | 1 | `Apêndice A.1 - CADASTRO DE OAE E OAC.pdf` (426,8 MB) |
| Só na ARTESP | 5 | `Anexo LC-01`, `ANEXO LC-02`, `Carta - Designação de Unidade Técnica`, `Declaração de Atualização Cadastral`, `Declaração de Ciência e Concordância` |

Os 23 desenhos do Anexo 12 (subpasta) estão só no zip. O plano já exclui esses desenhos.

## Detalhe das planilhas diferentes

As abas, as células e as fórmulas são idênticas (`xl/worksheets`, `sharedStrings`, `workbook` com o mesmo CRC). Mudam só metadados de armazenamento do SharePoint:

- `docProps/custom.xml`: `ContentTypeId` diferente (zip: `0x010100C1537F…`; ARTESP: `0x010100B06A34…`);
- `customXml/item1.xml`, `item3.xml` e `itemProps`;
- só no Anexo 14 da ARTESP: membro `[trash]/0000.dat` (lixeira interna do Excel), que explica os 2.902 bytes a mais.

Conclusão: as duas cópias vieram de bibliotecas SharePoint diferentes. O conteúdo é o mesmo.

### Averiguação do Anexo 14 (2026-11-25, a pedido do usuário)

O RAR foi baixado de novo do CKAN em 2026-11-25. O SHA-256 do RAR é igual ao da cópia do projeto `mnrn_dados_abertos` (`7d7fea9d…`). A versão "nova" do Anexo 14 é, portanto, a mesma já comparada.

| Propriedade (`docProps/core.xml` e `app.xml`) | Zip local | RAR da ARTESP |
|---|---|---|
| Criado por | Theodora de Alencastro Guimaraes | igual |
| Última edição por | Nathalia Kimie Taketa De Paula | igual |
| Criado em | 2024-09-16T12:57:57Z | igual |
| Última edição em | 2025-03-03T21:54:02Z | igual |
| Aplicativo | Microsoft Excel 16.0300 | igual |
| Empresa | WBG | igual |
| Data do arquivo dentro do pacote | 2025-03-19 17:10 (membro do zip) | 2025-10-09 (membro do RAR) |
| Tamanho | 607.888 bytes | 610.790 bytes |

- Dos 26 componentes internos em comum, 22 são iguais byte a byte. Isso inclui todas as abas, os textos, os estilos e o `workbook`.
- Os 4 diferentes são metadados que o SharePoint grava ao guardar o arquivo numa biblioteca:
  - GUID da lista e do campo `TaxCatchAll` (zip: `5a1f95b5…` e `b318f68b…`; ARTESP: `29225797…` e `8b15dc76…`);
  - tipo de conteúdo (zip: "Document", versão 15, em inglês; ARTESP: "Documento", versão 14, em português).
- `[trash]/0000.dat` (2.673 bytes, só na ARTESP): resto de objeto apagado no Excel. Não tem texto legível. Nenhuma relação do arquivo aponta para ele.
- O Anexo 21 tem o mesmo padrão: autor e datas iguais (última edição em 2024-10-02T16:24:35Z, Excel Online) e diferença só nos metadados do SharePoint.

Conclusão: as duas versões partem do mesmo arquivo, salvo pela última vez em 2025-03-03. Depois disso, ele passou por duas bibliotecas SharePoint diferentes, uma em inglês e outra em português. Nenhum dado da planilha mudou.

Observação: a propriedade "Empresa = WBG" sugere que a planilha foi criada em máquina do Grupo Banco Mundial (World Bank Group) [verificar].

## Origem do zip local

O usuário baixou o zip no site da ARTESP na época da assinatura (informado em 2026-11-25). As datas dos arquivos dentro do zip são de 2025-03-19. O RAR publicado hoje no CKAN é de 2025-10-10 e não tem o Apêndice A.1 nem os desenhos do Anexo 12. Assim, o A.1 tem origem oficial (site da ARTESP, março de 2025), mas hoje não tem um link público que se possa citar.

## Pontos para decisão

1. Planilhas dos Anexos 14 e 21 (etapa 4). Decisão de 2026-11-26: o site não hospeda cópia. A página-resumo de cada anexo aponta para o [RAR "Ecovias Raposo Castello - Contrato, anexos e apêndices"](https://dadosabertos.artesp.sp.gov.br/dataset/b2ac626a-6425-4c74-80ef-9e95a5409f5f/resource/4371010d-1b39-461a-9e53-92c66fd40633/download/raposo-castello-contrato_anexos-e-apendices.rar) da ARTESP.
2. Apêndice A.1: o RAR atual da ARTESP não traz esse arquivo. A troca da linha **Fontes** para a ARTESP não cobre o A.1. Ele fica com a origem `raw/`, com a nota de que veio do site da ARTESP em março de 2025.
3. Os cinco documentos só da ARTESP não estão no plano. São declarações e termos assinados junto com o contrato.

## Monitoramento

- Rotina barata, sem download: `uv run python -X utf8 scripts/contrato_checksums.py --monitorar`. O script compara tamanho e datas do recurso no CKAN com `pacote-artesp.json` e sai com código 1 se algo mudou.
- Rotina completa: baixe o RAR de novo, extraia e rode `uv run python -X utf8 scripts/contrato_checksums.py --ckan`. O `git diff dados/contrato/checksums.csv` mostra o arquivo que mudou.
