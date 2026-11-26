# Pacote "Termo e Esclarecimentos" da ARTESP — Lote Nova Raposo

**Resumo**: A ARTESP publicou, no portal de dados abertos, um pacote com nove documentos do Lote Nova Raposo: quatro atas de esclarecimentos do edital, o Termo de Transferência Inicial, o Contrato de Administração de Contas assinado, o Contrato do Relator Independente e o Termo do Comitê de Divergências. Esta página resume o pacote, liga cada documento ao contrato e explica como monitorar documentos novos.

**Fontes**: `raw/artesp/raposo-castello-termo-e-esclarecimentos/2025-10-10/` (RAR, SHA-256 `52aa8af34a06acf66e55b09349d9f89e3d9f8d6462c9b99291e90492e209d4fc`, 31.187.170 bytes; manifesto com o SHA-256 e as páginas de cada PDF); inventário `dados/artesp/termo-e-esclarecimentos-inventario.md`; registro CKAN `dados/artesp/pacotes.json`.

**Última atualização**: 2026-11-26

---

## O que é o pacote

- Recurso "Ecovias Raposo Castello - Termo e Esclarecimentos" (RAR), id CKAN `896203e5-6ae7-4d5a-b503-f63fbbf80c36`, licença CC-BY 4.0.
- Conjunto de dados: [editais-e-contratos-de-concessoes-rodoviarias](https://dadosabertos.artesp.sp.gov.br/dataset/editais-e-contratos-de-concessoes-rodoviarias).
- Publicação no CKAN: `created` e `last_modified` em 2025-10-10 (fonte: `manifesto.json`).
- O campo `metadata_modified` do recurso é 2026-10-22. O RAR baixado em 2026-11-26 tem o mesmo SHA-256 da cópia que o projeto paralelo `mnrn_dados_abertos` guarda desde 2026-11-25 (fonte: conferência de `sha256` dos dois arquivos). O que mudou nos metadados em 2026-10-22 não aparece nas fontes [verificar].
- O pacote tem 9 PDFs em 5 pastas. Os outros dois pacotes da ARTESP para o lote são "Contrato, anexos e apêndices" (veja [[anexos-e-apendices-contrato]] e [[contrato-0548-artesp-2025]]) e "Edital e Anexos" (veja [[edital-lote-1]]).

## Os nove documentos

A coluna "Data de assinatura literal" repete o que o próprio documento mostra. Onde o documento não mostra data, a célula diz isso. Os documentos lidos por OCR estão marcados.

| Documento | Páginas | Partes e processo | Data de assinatura literal | Texto integral |
|---|---|---|---|---|
| Termo de Constituição do Comitê de Prevenção e Resolução de Divergências | 3 | SPI (Secretário Rafael Antônio Cren Benini); Concessionária Ecovias Raposo-Castelo S.A.; DER/SP e ARTESP como intervenientes-anuentes. Processo SEI 134.00009930/2025-24 | O texto diz "São Paulo, na data da assinatura digital". Cinco assinaturas eletrônicas SEI em 28/03/2025, das 12:56 às 19:23 (pg. 2 e pg. 3) | [[termo-constituicao-comite-divergencias]] |
| Contrato de Administração de Contas (versão com manifesto de assinatura) | 38 | PODER CONCEDENTE, ARTESP, Concessionária, DER e Banco Bradesco S.A. (banco depositário) | "São Paulo, 26 de Março de 2025" (pg. 32). O protocolo de assinatura (pg. 37 e pg. 38) lista assinaturas em 26/03/2025 e em 27/03/2025 | [[contrato-administracao-contas-assinado]] |
| Contrato do Relator Independente (OCR) | 97 | Concessionária × Houer Consultoria e Concessões LTDA. Processo SEI 134.00010406/2025-04 | "Barueri, 28 de março de 2025" (pg. 11); registros DocuSign de 28/03/2025 (pg. 12 e seguintes). Texto por OCR | [[contrato-relator-independente]] |
| 1ª Ata de Esclarecimentos | 51 | Comissão de Contratação da ARTESP; perguntas 1 a 151. Processo SEI 134.00032755/2024-98 | Assinaturas eletrônicas SEI em 08/11/2024 (pg. 51) | [[ata-esclarecimentos-1-lote-nova-raposo]] |
| 2ª Ata de Esclarecimentos | 39 | Idem; perguntas 152 a 261 | Assinaturas eletrônicas SEI em 13/11/2024 | [[ata-esclarecimentos-2-lote-nova-raposo]] |
| 3ª Ata de Esclarecimentos | 100 | Idem; perguntas 262 a 566 | Assinaturas eletrônicas SEI em 18/11/2024 | [[ata-esclarecimentos-3-lote-nova-raposo]] |
| 4ª Ata de Esclarecimentos | 21 | Idem; perguntas 567 a 616 e uma errata à pergunta 80 | Assinaturas eletrônicas SEI em 18/11/2024 | [[ata-esclarecimentos-4-lote-nova-raposo]] |
| Publicação no DOE do extrato do Termo de Transferência Inicial | 1 | PODER CONCEDENTE (SPI), Concessionária, ARTESP e DER. Processo SEI 134.00005927/2024-51 | "Data da assinatura do Termo de Transferência Inicial: 28/03/2025". Edição de 1 de abril de 2025. O PDF tem 1 campo de assinatura digital | [[extrato-doe-termo-transferencia-inicial]] |
| Termo de Transferência Inicial e Termo de Ciência do TCE (OCR) | 7 | SPI, Concessionária, DER e ARTESP. Processo SEI 134.00005927/2024-51 | "São Paulo, 28 de março de 2025." (pg. 2); assinaturas eletrônicas SEI em 28/03/2025. O Termo de Ciência traz "São Paulo, na data da assinatura digital" (pg. 5). Texto por OCR | [[termo-transferencia-inicial]] |

(fonte: manifesto e PDFs em `raw/artesp/raposo-castello-termo-e-esclarecimentos/2025-10-10/extraido/`; inventário `dados/artesp/termo-e-esclarecimentos-inventario.md`.)

Observações sobre a leitura dos PDFs:

- O PDF do Contrato do Relator Independente tem camada de texto ilegível: as fontes não têm mapeamento Unicode. Por isso as 97 páginas passam por OCR e a página integral pode conter erros. O texto extraído antes em `dados/extraidos/` tem trechos ilegíveis nessas páginas.
- O Termo de Transferência Inicial é um PDF escaneado, sem camada de texto. A página integral também vem de OCR.
- Na 2ª ata, pg. 34, a resposta à pergunta 248 traz um símbolo que o PDF desenha como quadrado (`□B□□`). A página integral reproduz o quadrado.
- O wiki registra o que o texto dos documentos mostra sobre assinaturas (nomes, datas, plataforma). Ele não valida assinatura digital.

## Relação com o contrato

### Apêndice D: minuta × versão com manifesto

O pacote "Contrato, anexos e apêndices" traz a minuta do Contrato de Administração de Contas ([[apendice-d-contrato-de-administracao-de-contas]], 26 páginas). Este pacote traz o documento com manifesto de assinatura ([[contrato-administracao-contas-assinado]], 38 páginas). A comparação palavra a palavra está em `dados/contrato/termos/comparacao-apendice-d.md` (139 trechos diferentes; muitos são renumeração de páginas e de cláusulas). Diferenças objetivas:

- Os campos "[•]" das partes estão preenchidos na versão com manifesto: razão social, sede e CNPJ da Concessionária; dados do Banco Bradesco; representantes. O Considerando A traz "com data de 14 de Março de 2025" e o contrato nº "0548/ARTESP/2025".
- O nome do Diretor-Presidente da ARTESP aparece como "André Insper Rodrigues Barnabé" no corpo do contrato (pg. 3) e como "André Isper Rodrigues Barnabé" nos outros documentos do pacote.
- A nota de rodapé da minuta ("Essa é uma minuta referencial...") não aparece na versão com manifesto.
- A Cláusula 1.1 da versão com manifesto define sete contas com número de conta corrente e agência (incisos vi a xii); a minuta não as define.
- Prazos que mudam: [[contrato-administracao-contas-assinado#^c14-1-1|Cláusula 14.1.1]] e [[contrato-administracao-contas-assinado#^c14-1-2|14.1.2]] trazem 60 (sessenta) dias; na minuta ([[apendice-d-contrato-de-administracao-de-contas#^c14-1-1|14.1.1]] e [[apendice-d-contrato-de-administracao-de-contas#^c14-1-2|14.1.2]]) são 30 (trinta). A [[contrato-administracao-contas-assinado#^c15-3-i|Cláusula 15.3, inciso i]] traz 15 (quinze) dias; a minuta traz 5 (cinco).
- A versão com manifesto acrescenta, em vários pontos, a frase "mediante envio de notificação ao BANCO DEPOSITÁRIO" ou "devendo notificar tal fato por escrito".
- A [[contrato-administracao-contas-assinado#^c2-10|Cláusula 2.10]] (acesso do Agente ao sistema de consulta de extratos) e as Cláusulas [[contrato-administracao-contas-assinado#^c17-4|17.4]] e [[contrato-administracao-contas-assinado#^c17-5|17.5]] existem só na versão com manifesto; as cláusulas seguintes mudam de número.
- O Anexo I (modelo de Termo de Adesão) continua com campos em branco "[•]" nas duas versões.

A data de 26 de março de 2025 e as datas do protocolo estão na tabela acima. O wiki não deduz o motivo de nenhuma diferença.

### Anexo 9: folha reservada

O [[anexo-09-termos-de-transferencia-assinados]] do contrato é uma folha com o título "TERMOS DE TRANSFERÊNCIA ASSINADOS" e a frase "(documentos a serem oportunamente acostados pelas partes)". O Termo de Transferência Inicial e o extrato do DOE deste pacote são os documentos que a folha prevê. O wiki não afirma que a ARTESP os acostou ao Anexo 9 do contrato [verificar].

### Anexo 23: comitê de divergências

O Termo de Constituição do Comitê cita "o item 4 e seguintes do Anexo 23" e "o item 4.11 do Anexo 23". O [[anexo-23-solucao-de-divergencias#^i4-11|item 4.11 do Anexo 23]] manda indicar os membros "no prazo de 30 (trinta) dias contados da data de constituição" do comitê. O item 4 do Termo repete o prazo: "30 (trinta) dias contados desta data". O Termo não informa os membros nomeados [verificar].

### Cláusula 6.2.3: condição de assinatura do Termo de Transferência Inicial

A [[contrato-0548-artesp-2025#^c6-2-3|Cláusula 6.2.3]] diz que é condição de assinatura do TERMO DE TRANSFERÊNCIA INICIAL a abertura das CONTAS DA CONCESSÃO e a celebração do CONTRATO DE ADMINISTRAÇÃO DE CONTAS (Apêndice D). As datas literais dos documentos do pacote, em ordem:

1. 14 de março de 2025: data do contrato de concessão, segundo o Considerando A do Contrato de Administração de Contas e o item 1 do Termo do Comitê.
2. 26 de Março de 2025: data no texto do Contrato de Administração de Contas; o protocolo registra assinaturas em 26/03/2025 e em 27/03/2025.
3. 28 de março de 2025: data do Termo de Transferência Inicial e das assinaturas SEI do Termo do Comitê.

O [[anexo-15-transicao-do-sistema-rodoviario#^i2-1|item 2.1 do Anexo 15]] fixa o prazo de 30 dias contados da DATA DE ASSINATURA DO CONTRATO para a transferência dos sistemas. O extrato do DOE diz que a transferência do controle vale "a partir da 00:00 hora de 30 de março de 2025". O wiki não conclui se os prazos e a condição foram cumpridos: isso pede análise própria [verificar].

### Relator independente

A carta de encaminhamento do Contrato do Relator Independente (pg. 4 e pg. 5, texto por OCR) cita o item 5.3 do Anexo 15 e diz que a ARTESP fez o sorteio em 26 de março de 2025, com a Deliberação ARTESP nº 60. O [[anexo-15-transicao-do-sistema-rodoviario#^i5-3|item 5.3 do Anexo 15]] dá 5 dias, contados da seleção por sorteio, para a Concessionária contratar o relator independente. A carta é de 31 de março de 2025 (fonte: Contrato Relator Independente assinado.pdf).

### Atas de esclarecimentos

As quatro atas têm 616 perguntas, mais uma errata à pergunta 80 na 4ª ata. Cada pergunta tem âncora `^qN` e cada resposta tem `^rN`, por exemplo [[ata-esclarecimentos-1-lote-nova-raposo#^q1]]. A linha "Ref." de cada pergunta cita o item do edital ou do contrato. Perguntas que citam os pontos deste resumo:

- Apêndice D: [[ata-esclarecimentos-1-lote-nova-raposo#^q102|102]], [[ata-esclarecimentos-1-lote-nova-raposo#^q122|122]], [[ata-esclarecimentos-1-lote-nova-raposo#^q123|123]], [[ata-esclarecimentos-2-lote-nova-raposo#^q202|202]], [[ata-esclarecimentos-2-lote-nova-raposo#^q258|258]], [[ata-esclarecimentos-3-lote-nova-raposo#^q391|391]], [[ata-esclarecimentos-3-lote-nova-raposo#^q392|392]], [[ata-esclarecimentos-3-lote-nova-raposo#^q393|393]], [[ata-esclarecimentos-4-lote-nova-raposo#^q593|593]], [[ata-esclarecimentos-4-lote-nova-raposo#^q594|594]], [[ata-esclarecimentos-4-lote-nova-raposo#^q616|616]].
- Cláusula 6.2.3 (minuta do contrato): [[ata-esclarecimentos-2-lote-nova-raposo#^q220|220]], [[ata-esclarecimentos-3-lote-nova-raposo#^q267|267]], [[ata-esclarecimentos-3-lote-nova-raposo#^q396|396]].
- Anexo 23: [[ata-esclarecimentos-3-lote-nova-raposo#^q292|292]], [[ata-esclarecimentos-3-lote-nova-raposo#^q293|293]], [[ata-esclarecimentos-3-lote-nova-raposo#^q550|550]], [[ata-esclarecimentos-3-lote-nova-raposo#^q551|551]].
- Anexo 15: 23 perguntas (por exemplo [[ata-esclarecimentos-1-lote-nova-raposo#^q119|119]], [[ata-esclarecimentos-2-lote-nova-raposo#^q153|153]], [[ata-esclarecimentos-2-lote-nova-raposo#^q214|214]]).

Esta lista vem do texto da linha "Ref." de cada pergunta (`dados/contrato/termos/perguntas-*.json`). Perguntas que citam o mesmo item sem a palavra "Ref." na linha não entram nela.

## Diagrama

```mermaid
flowchart LR
  P["Pacote ARTESP: Termo e Esclarecimentos (2025-10-10)"]
  P --> TTI["Termo de Transferência Inicial e extrato do DOE"]
  P --> CAC["Contrato de Administração de Contas"]
  P --> CPD["Termo do Comitê de Divergências"]
  P --> RI["Contrato do Relator Independente"]
  P --> AT["Quatro atas de esclarecimentos"]
  TTI --> A9["Anexo 9: folha reservada"]
  TTI --> C623["Cláusula 6.2.3"]
  C623 --> CAC
  CAC --> APD["Apêndice D: minuta"]
  CPD --> A23["Anexo 23, itens 4 e 4.11"]
  RI --> A15["Anexo 15, item 5.3"]
  AT --> ED["Edital e contrato: itens da linha Ref."]
```

## Como monitorar documentos novos

1. Rode o monitoramento. Ele só lê metadados e não baixa nada:
   `uv run python -X utf8 scripts/artesp_pacotes.py monitorar`
2. Leia a saída. Código 0 quer dizer que nada mudou. Código 1 quer dizer recurso novo, alterado (tamanho, `last_modified` ou `metadata_modified`) ou sumido.
3. Para ingerir, siga o procedimento de `dados/artesp/README.md`: `baixar`, `extrair`, `inventariar`, comparar os `manifesto.json` e `registrar`.
4. Converta os PDFs novos para páginas de texto integral com `scripts/termos_para_md.py` (acrescente o documento em `DOCS_T`). Use `--ocr` para PDFs sem texto legível e `--verificar` para medir a completude.
5. Atualize os quatro arquivos de registro do wiki.

Sugestão: rode o passo 1 toda semana. O agendamento ainda não existe.

## Regra de leitura

Este wiki só afirma o que o documento original prova. Status de assinatura exige o documento. Todo o resto leva [verificar]. Dado externo, como OpenStreetMap ou DER, nunca corrige o contrato.

## Páginas relacionadas

- [[contrato-concessao-nova-raposo]]
- [[contrato-0548-artesp-2025]]
- [[anexos-e-apendices-contrato]]
- [[prazos-e-obrigacoes-contratuais]]
- [[edital-lote-1]]
- [[atores-institucionais]]
