---
title: "Referências sem link"
---

# Referências sem link

**Resumo**: Lista de cada referência cruzada do contrato que o conversor não ligou, separada entre documentos de assinatura obrigatória e documentos de assinatura facultativa. Hoje são 194 referências sem link: 154 em documentos de assinatura obrigatória e 40 no Anexo 8 (Acordo Tripartite), de assinatura facultativa.

**Fontes**: páginas de `mnrn/contrato/` (texto do pacote do contrato da ARTESP), `dados/contrato/ancoras.json` e as cláusulas citadas abaixo.

**Última atualização**: 2026-11-26

> [!note] Página gerada por `scripts/contrato_links.py`; não editar à mão
> Rode `contrato_para_md.py` e depois `contrato_links.py` para gerar de novo. O relatório técnico está em `dados/contrato/referencias-nao-resolvidas.md`.

---

## Critério

Uma referência ganha link quando o conversor identifica o documento de destino e a âncora existe. Ela fica sem link em quatro casos:

- **“Cláusula N” sem indicar o documento**: no Anexo 8 e no Apêndice D, “Cláusula N” pode ser do próprio documento ou do contrato. Sem indicação, o conversor não liga (regra do plano). Com indicação (“deste Acordo”, “do Contrato de Concessão”), liga.
- **número de cláusula sem âncora no destino** ou **item sem âncora no destino**: o documento de destino existe, mas a cláusula ou o item citado não tem âncora.
- **documento de destino ainda sem página no wiki**: Anexos 12, 14 e 21 ainda não têm página (etapa 4 do plano). Os Apêndices A.1, A.2, B e E já têm página e recebem link.
- **destino não consta da lista de ANEXOS e APÊNDICES (Cláusulas 4.1 e 4.2) [verificar]**.

Referências ao Edital, a leis e a decretos não entram aqui: o destino não faz parte do pacote do contrato.

### Páginas que o conversor não liga: as quatro atas de esclarecimentos

As atas ([[ata-esclarecimentos-1-lote-nova-raposo]], [[ata-esclarecimentos-2-lote-nova-raposo]], [[ata-esclarecimentos-3-lote-nova-raposo]], [[ata-esclarecimentos-4-lote-nova-raposo]]) citam anexos, itens e páginas do EDITAL, não do contrato. Um “Anexo 20” numa pergunta pode ser o anexo do edital, que tem outro texto. Por isso o linker não cria link automático dentro delas. **Pergunta ao usuário**: ligar as perguntas das atas ao contrato só depois de conferir, pergunta a pergunta, a que documento cada citação se refere?

### Pergunta obrigatória: a assinatura do documento de origem é obrigatória?

Para cada documento com referência sem link, a página responde a pergunta e separa as referências em duas seções. A resposta não explica o motivo técnico do link ausente. No Anexo 8, por exemplo, os links faltam porque o texto da minuta cita “Cláusula N” sem dizer de que documento. A assinatura facultativa muda o peso da lacuna: uma referência sem link num documento facultativo e não assinado (minuta) não afeta nenhuma obrigação do contrato.

## Quadro por documento de origem

| Documento de origem | Assinatura obrigatória? | Fundamento | Situação nos pacotes da ARTESP | Sem link |
|---|---|---|---|---|
| [[contrato-0548-artesp-2025\|Contrato nº 0548/ARTESP/2025 – texto integral]] | **Sim** (instrumento principal). Assinatura no PDF do pacote: [verificar] | É o instrumento a que os demais documentos se ligam ([[contrato-0548-artesp-2025#^c4-1\|Cláusula 4.1]] ([[contrato-0548-artesp-2025#^pg10\|p. 10]]), [[contrato-0548-artesp-2025#^c4-2\|Cláusula 4.2]] ([[contrato-0548-artesp-2025#^pg12\|p. 12]])). | Texto do pacote “Contrato, anexos e apêndices”. | 22 |
| [[anexo-08-acordo-tripartite\|Anexo 8 – Acordo Tripartite]] | **Não** (facultativa) | [[contrato-0548-artesp-2025#^c33-5\|Cláusula 33.5]] ([[contrato-0548-artesp-2025#^pg97\|p. 97]]): “será facultada a celebração do ACORDO TRIPARTITE”. [[contrato-0548-artesp-2025#^c33-6\|Cláusula 33.6]] ([[contrato-0548-artesp-2025#^pg97\|p. 97]]): “Na eventualidade de o ACORDO TRIPARTITE não ser celebrado”. [[contrato-0548-artesp-2025#^c2-2-i\|Cláusula 2.2, inciso i]] ([[contrato-0548-artesp-2025#^pg9\|p. 9]]): “caso assinado”. Em texto do próprio [[anexo-08-acordo-tripartite\|Anexo 8]] ([[anexo-08-acordo-tripartite#^pg2\|p. 2]]): “A assinatura do Acordo Tripartite é facultativa para os Credores”. | Minuta referencial com 23 campos “[▪]” em branco. Os três pacotes de 2025-10-10 (“Contrato, anexos e apêndices”, “Edital e Anexos”, “Termo e Esclarecimentos”) não trazem acordo assinado. Celebração posterior a 2025-10-10: [verificar]. | 40 |
| [[apendice-d-contrato-de-administracao-de-contas\|Apêndice D – Contrato de Administração de Contas]] | **Sim** (para ARTESP, PODER CONCEDENTE, CONCESSIONÁRIA e BANCO DEPOSITÁRIO). A adesão dos FINANCIADORES é facultativa: [[contrato-0548-artesp-2025#^c33-8-1\|Cláusula 33.8.1]] ([[contrato-0548-artesp-2025#^pg98\|p. 98]]), “poderá(ão) integrar a relação contratual”. | [[contrato-0548-artesp-2025#^c6-2-3\|Cláusula 6.2.3]] ([[contrato-0548-artesp-2025#^pg14\|p. 14]]): “É condição de assinatura do TERMO DE TRANSFERÊNCIA INICIAL a abertura das CONTAS DA CONCESSÃO, bem como a celebração do CONTRATO DE ADMINISTRAÇÃO DE CONTAS”. [[contrato-0548-artesp-2025#^c16-1-xiii\|Cláusula 16.1, inciso xiii]] ([[contrato-0548-artesp-2025#^pg31\|p. 31]]): “assegurar, durante o PRAZO DA CONCESSÃO, que as RECEITAS TARIFÁRIAS sejam integralmente vertidas à CONTA BANCÁRIA CENTRALIZADORA”. [[contrato-0548-artesp-2025#^c33-8\|Cláusula 33.8]] ([[contrato-0548-artesp-2025#^pg98\|p. 98]]): “as RECEITAS TARIFÁRIAS auferidas pela CONCESSIONÁRIA deverão ser vertidas para CONTA BANCÁRIA CENTRALIZADORA”. | O pacote do contrato traz a minuta. O pacote “Termo e Esclarecimentos” traz o Contrato de Administração de Contas assinado digitalmente em 26/03/2025 (arquivo `Contrato_de_Administracao_de_Contas_EcoVias_Raposo_LOTE_1_Apendice_D_Manifesto.pdf`, 38 páginas). A versão assinada está em [[contrato-administracao-contas-assinado]]. | 43 |
| Demais anexos e apêndices com referência sem link: [[anexo-02-sistema-rodoviario\|Anexo 2 – Sistema Rodoviário]] (6); [[anexo-03-indicadores-de-desempenho\|Anexo 3 – Indicadores de Desempenho]] (4); [[anexo-04-estrutura-tarifaria\|Anexo 4 – Estrutura Tarifária]] (2); [[anexo-05-servicos-correspondentes-a-funcoes-operacionais\|Anexo 5 – Serviços Correspondentes a Funções Operacionais]] (3); [[anexo-06-servicos-de-conservacao-do-sistema-rodoviario\|Anexo 6 – Serviços de Conservação do Sistema Rodoviário]] (8); [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao\|Anexo 7 – Serviços Correspondentes a Funções de Ampliação]] (50); [[anexo-11-penalidades\|Anexo 11 – Penalidades]] (8); [[anexo-16-glossario\|Anexo 16 – Glossário]] (5); [[anexo-20-sistema-automatico-livre\|Anexo 20 – Adoção do Sistema Automático Livre]] (3) | **Sim**, como parte do contrato. Assinatura individual no PDF do pacote: [verificar] | [[contrato-0548-artesp-2025#^c4-1\|Cláusula 4.1]] ([[contrato-0548-artesp-2025#^pg10\|p. 10]]): “São ANEXOS os seguintes documentos”. [[contrato-0548-artesp-2025#^c4-2\|Cláusula 4.2]] ([[contrato-0548-artesp-2025#^pg12\|p. 12]]): “terão o mesmo tratamento dispensado aos ANEXOS” (para os Apêndices). | Texto do pacote “Contrato, anexos e apêndices”. | 89 |

## Documentos de assinatura obrigatória

Total: **154** referências sem link em 11 documentos.

### Anexo 7 – Serviços Correspondentes a Funções de Ampliação (50)

Por motivo: documento de destino ainda sem página no wiki: 49; item sem âncora no destino: 1.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg2\|p. 2]] | “…O ANEXO 21 é vinculante para os seguintes propósit…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg2\|p. 2]] | “…ealizados os investimentos, proposta no ANEXO 21, é meramente referencial e não vinculat…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg2\|p. 2]] | “…o e revitalização, conforme disposto no ANEXO 21, poderá apresentar para aprovação da AR…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg3\|p. 3]] | “…s finais estabelecidos neste ANEXO e no ANEXO 21, sendo que a distribuição dos marcos in…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg6\|p. 6]] | “…e 21. Os investimentos contemplados no ANEXO 21, no item de AMPLIAÇÕES PRINCIPAIS, cont…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg6\|p. 6]] | “…ncipais estão descritos nos ANEXOS 12 e 21. Os investimentos contemplados no ANEXO…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg6\|p. 6]] | “…s Principais estão descritos nos ANEXOS 12 e 21. Os investimentos contemplados no…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg9\|p. 9]] | “…evistas originalmente neste ANEXO ou no ANEXO 21, caso requeridas pelo PODER CONCEDENTE,…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg9\|p. 9]] | “…onsabilidade apenas quando previstas no ANEXO 21.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg11\|p. 11]] | “…amento rodoviário, conforme previsão no ANEXO 21.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg15\|p. 15]] | “…revistos no presente ANEXO e nos ANEXOS 12 e 21 não ensejará o EVENTO DE DESEQUILÍ…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg15\|p. 15]] | “…tos no presente ANEXO e nos ANEXOS 12 e 21 não ensejará o EVENTO DE DESEQUILÍBRIO.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg18\|p. 18]] | “…epcionais, conforme previsão nos ANEXOS 12 e 21, medindo 100 (cem) metros de compr…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg18\|p. 18]] | “…nais, conforme previsão nos ANEXOS 12 e 21, medindo 100 (cem) metros de compriment…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg19\|p. 19]] | “…das vias marginais previstas nos ANEXOS 12 e 21, as quais deverão contemplar todas…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg19\|p. 19]] | “…entroncamento previstos nos ANEXOS 12 e 21, os quais deverão contemplar todas as o…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg19\|p. 19]] | “…ias marginais previstas nos ANEXOS 12 e 21, as quais deverão contemplar todas as o…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg19\|p. 19]] | “…o-se os critérios compreendidos no item 5.4 - Trevos e interseções com vias municip…” | item sem âncora no destino | anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao item 5.4 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg19\|p. 19]] | “…s de entroncamento previstos nos ANEXOS 12 e 21, os quais deverão contemplar todas…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg20\|p. 20]] | “…o nos PROJETOS FUNCIONAIS constantes no ANEXO 12, caso atendidas as seguintes condições:…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg20\|p. 20]] | “…sabilidade, nos prazos estabelecidos no ANEXO 21.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg20\|p. 20]] | “…tados conforme previsto nos ANEXOS 12 e 21. Deverá ser realizado de acordo com o p…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg20\|p. 20]] | “…vimentados conforme previsto nos ANEXOS 12 e 21. Deverá ser realizado de acordo co…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg21\|p. 21]] | “…antidades estabelecidas nos ANEXOS 12 e 21, devendo analisar os locais mais adequa…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg21\|p. 21]] | “…as quantidades estabelecidas nos ANEXOS 12 e 21, devendo analisar os locais mais a…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg22\|p. 22]] | “…AZO DA CONCESSÃO, além das previstas no ANEXO 21, são aqueles definidos neste item ou de…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg22\|p. 22]] | “…as nos prazos previstos nos ANEXOS 12 e 21. Caso no âmbito da elaboração periódica…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg22\|p. 22]] | “…de passarelas prevista nos ANEXOS 12 e 21 deverá ser avaliada pela CONCESSIONÁRIA…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg22\|p. 22]] | “…idade de passarelas prevista nos ANEXOS 12 e 21 deverá ser avaliada pela CONCESSIO…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg22\|p. 22]] | “…xpensas nos prazos previstos nos ANEXOS 12 e 21. Caso no âmbito da elaboração peri…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg23\|p. 23]] | “…intervenções originalmente previstas no ANEXO 21, recompor, às suas expensas, o acesso c…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg23\|p. 23]] | “…us, conforme quantitativos previstos no ANEXO 21.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg24\|p. 24]] | “…correr da CONCESSÃO, estão previstas no ANEXO 21 as verbas de implantação/regularização…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg24\|p. 24]] | “…mogêneos e quantidades estabelecidas no ANEXO 21 e a seguinte ordem de prioridade:…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg25\|p. 25]] | “…ealizadas quando do momento previsto no ANEXO 21 para o respectivo investimento. Entreta…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg25\|p. 25]] | “…ra cicloviária prevista nos ANEXOS 12 e 21.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg25\|p. 25]] | “…trutura cicloviária prevista nos ANEXOS 12 e 21.…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg26\|p. 26]] | “…Para os itens de investimentos do ANEXO 21, relacionados a intervenções previstas…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg27\|p. 27]] | “…a implantação e o disposto no ANEXO 6 e ANEXO 12.…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg29\|p. 29]] | “…go nas obras de duplicação previstas no ANEXO 21, a CONCESSIONÁRIA poderá optar pela imp…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg30\|p. 30]] | “…go nas obras de duplicação previstas no ANEXO 21, a CONCESSIONÁRIA poderá optar pela imp…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg33\|p. 33]] | “…ma de acostamento: conforme definido no ANEXO 21;…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg36\|p. 36]] | “…adas, conforme aplicável, nos termos do ANEXO 21:…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg36\|p. 36]] | “…izadas estão detalhadas nos ANEXOS 12 e 21.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg36\|p. 36]] | “…pais de São Paulo, conforme previsão do ANEXO 12 e 21.…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg36\|p. 36]] | “…realizadas estão detalhadas nos ANEXOS 12 e 21.…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg37\|p. 37]] | “…apresentados no POI, baseado nos ANEXOS 12 e 21, deverão ser executados pela CONCE…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg37\|p. 37]] | “…bservando-se os prazos pré-definidos no ANEXO 21. Este cronograma deverá conter o detalh…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg37\|p. 37]] | “…entados no POI, baseado nos ANEXOS 12 e 21, deverão ser executados pela CONCESSION…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao#^pg37\|p. 37]] | “…os dados, projeções e situação atual, o ANEXO 21 contempla os melhoramentos mínimos que…” | documento de destino ainda sem página no wiki | ANEXO 21 |

### Apêndice D – Contrato de Administração de Contas (43)

Por motivo: “Cláusula N” sem indicar o documento: 43.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[apendice-d-contrato-de-administracao-de-contas#^pg5\|p. 5]] | “…e Ajuste”: tem significado atribuído na Cláusula 4.2.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg5\|p. 5]] | “…opriação": tem significado atribuído na Cláusula 6.1.1.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg5\|p. 5]] | “…uilíbrio”: tem significado atribuído na Cláusula 5.2…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg5\|p. 5]] | “…xercício”: tem significado atribuído na Cláusula 4.6, inciso iii.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg6\|p. 6]] | “…ão de contas específicas de que trata a cláusula 2.3.1, acima não altera as prerrogativas e ob…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg7\|p. 7]] | “…ada descumprida a obrigação prevista na Cláusula 3.1.1 se a Tarifa Eletrônica transitar por co…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg8\|p. 8]] | “…4.1.1. As movimentações previstas na Cláusula 4.1, incisos i, ii, iii, iv não ocorrerão d…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg8\|p. 8]] | “…4.1.2. Caso o percentual indicado na Cláusula 4.1, inciso iii, sofra alterações, nos termos permitido…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg8\|p. 8]] | “…na Notificação de Ajuste, nos termos da Cláusula 4.2;…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg9\|p. 9]] | “…4.7.1. A transferência indicada na Cláusula 4.7, acima, deverá ser feita de acordo com…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg9\|p. 9]] | “…4.7.2. A transferência indicada na Cláusula 4.7 deve ocorrer independentemente do receb…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg9\|p. 9]] | “…A BANCÁRIA CENTRALIZADORA nos termos da Cláusula 4.1.1.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg10\|p. 10]] | “…% (dois por cento) do valor previsto na Cláusula 4.8 para a CONTA DESAPROPRIAÇÃO II;…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg10\|p. 10]] | “…% (meio por cento) do valor previsto na Cláusula 4.8 para a CONTA INADIMPLÊNCIA;…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg10\|p. 10]] | “…4.9. As transferências indicadas na Cláusula 4.8, acima, deverão ser feitas na periodici…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg10\|p. 10]] | “…4.9.1. As transferências indicadas na Cláusula 4.8 devem ocorrer independentemente do rece…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg10\|p. 10]] | “…A BANCÁRIA CENTRALIZADORA nos termos da Cláusula 4.1.1.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg10\|p. 10]] | “…RIA após as movimentações previstas nas Cláusulas 4.7 e 4.8.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg10\|p. 10]] | “…de priorização distinta da prevista na Cláusula 4.11, acima.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg10\|p. 10]] | “…e meio por cento) do valor previsto na Cláusula 4.8 para a CONTA DUF E DEMANDA.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg10\|p. 10]] | “…ez realizados os descontos previstos na Cláusula 4.1, incisos i, ii e iii, o BANCO DEPOSITÁR…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg10\|p. 10]] | “…i. as transferências determinadas na Cláusula 4.1, incisos i, ii e iii;…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg10\|p. 10]] | “…nviada pela ARTESP no prazo indicado na Cláusula 4.2, o BANCO DEPOSITÁRIO deverá realizar a…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg11\|p. 11]] | “…5.2. Para fins do disposto na Cláusula 5.1, acima, a ARTESP deverá notificar o BAN…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg11\|p. 11]] | “…6.1.1.1. Nos termos da Cláusula 34.2.1 do Contrato, a CONTA DESAPROPRIAÇÃO I s…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg12\|p. 12]] | “…7.3.1. A movimentação prevista na Cláusula 7.3, acima, ocorrerá mediante comunicação d…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg12\|p. 12]] | “…INADIMPLÊNCIA, observado o disposto na Cláusula 7.2.1.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg12\|p. 12]] | “…deverão ser transferidos nos termos das Cláusulas 34.1 (vi) (a) e 34.2.1.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg12\|p. 12]] | “…não tenham sido utilizados na forma da Cláusula 7.3 serão transferidos ao DER/SP.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg13\|p. 13]] | “…MULTA e, subsidiariamente, na forma da Cláusula 7.2.1, da CONTA INADIMPLÊNCIA, para a CONTA D…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg14\|p. 14]] | “…A BANCÁRIA CENTRALIZADORA, previstas na Cláusula 4.1, incisos i e iv, para a CONTA DE AJUSTE…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg14\|p. 14]] | “…de instruções do Agente (a) conforme a Cláusula 9.2; ou (b) conforme venha a ser previsto n…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg14\|p. 14]] | “…deverão ser transferidos nos termos da Cláusula 4, conforme aplicável; ou…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg14\|p. 14]] | “…ÇÃO e da OUTORGA VARIÁVEL, previstos na Cláusula 4.1, incisos ii e iii, que deverão permanec…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg15\|p. 15]] | “…IZADORA voltarão a seguir o disposto na Cláusula 4.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg15\|p. 15]] | “…conservação dos documentos referidos na Cláusula 11.1, acima, conforme aplicável.…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg15\|p. 15]] | “…everá atender à solicitação prevista na cláusula 11.3, acima, em até 5 (cinco) dias do seu re…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg17\|p. 17]] | “…RIO que houver renunciado nos termos da Cláusula 14.1.1 ficará liberado dos respectivos deveres…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg19\|p. 19]] | “…ncordam que, não obstante o disposto na Cláusula 15.1 acima, enquanto o BANCO DEPOSITÁRIO não…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg20\|p. 20]] | “…. Caso ocorra qualquer das hipóteses da Cláusula 15.3 acima, o BANCO DEPOSITÁRIO prestará os…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg21\|p. 21]] | “…as com recursos das contas indicadas na Cláusula 17.3 e os resgates deverão ser feitos por me…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg21\|p. 21]] | “…lusivamente nos ativos identificados na Cláusula 16.3, inciso i, acima, e apenas admita a realização de…” | “Cláusula N” sem indicar o documento | - |
| [[apendice-d-contrato-de-administracao-de-contas#^pg21\|p. 21]] | “…res depositados das contas indicadas na Cláusula 17.3 será acrescido ao saldo da respectiva c…” | “Cláusula N” sem indicar o documento | - |

### Contrato nº 0548/ARTESP/2025 – texto integral (22)

Por motivo: documento de destino ainda sem página no wiki: 20; número de cláusula sem âncora no destino: 2.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[contrato-0548-artesp-2025#^pg9\|p. 9]] | “…10. ANEXO 12…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[contrato-0548-artesp-2025#^pg9\|p. 9]] | “…5. ANEXO 21…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg10\|p. 10]] | “…Anexo 12 Projetos Funcionais da Malha Concedid…” | documento de destino ainda sem página no wiki | ANEXO 12 |
| [[contrato-0548-artesp-2025#^pg10\|p. 10]] | “…Anexo 14 PLANOS DE INVESTIMENTOS (PLANO ORIGIN…” | documento de destino ainda sem página no wiki | ANEXO 14 |
| [[contrato-0548-artesp-2025#^pg10\|p. 10]] | “…Anexo 21 Estudo de Viabilidade Técnico-Econômi…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg22\|p. 22]] | “…om o respectivo regramento, observado o ANEXO 21.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg25\|p. 25]] | “…observar os marcos finais constantes do ANEXO 21 para cada um dos investimentos apresent…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg40\|p. 40]] | “…INTERVENÇÕES RAPOSO TAVARES previsto no ANEXO 21 não serão objeto de reequilíbrio.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg55\|p. 55]] | “…a partir dos custos anuais estimados no item 6.5 do ANEXO 21 e considerando os marcos temporais indi…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg57\|p. 57]] | “…ERTIFICADOR INDEPENDENTE, nos termos da Cláusula 19.3.3.1.…” | número de cláusula sem âncora no destino | Contrato |
| [[contrato-0548-artesp-2025#^pg57\|p. 57]] | “…superação do montante anual previsto no ANEXO 21, observadas as regras de compartilhamen…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg61\|p. 61]] | “…ico-financeiro do CONTRATO, na forma da Cláusula 22.32, a depender do EVENTO DE DESEQUILÍBRIO.…” | número de cláusula sem âncora no destino | Contrato |
| [[contrato-0548-artesp-2025#^pg70\|p. 70]] | “…) do montante originalmente previsto no ANEXO 21.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg70\|p. 70]] | “…, de acordo com os valores definidos no ANEXO 21;…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg70\|p. 70]] | “…s valores de investimentos definidos no ANEXO 21 serão reajustados pelo IPCA/IBGE até a…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg70\|p. 70]] | “…timentos não originalmente previstos no ANEXO 21, caso a avaliação da hipótese de sua re…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg77\|p. 77]] | “…os investimentos previstos até ano 7 no ANEXO 21; e (ii) o IQD apurado no ano contratual…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg83\|p. 83]] | “…os investimentos previstos até ano 5 no ANEXO 21.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg90\|p. 90]] | “…ssificadas como Ampliação Principal, no ANEXO 21 e; (ii) nos 2 (dois) últimos anos contr…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg90\|p. 90]] | “…total dos investimentos, nos termos do ANEXO 21, , devendo ser anualmente reajustados c…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg91\|p. 91]] | “…do maior montante anual, nos termos do ANEXO 21, de investimentos entre (a) os investim…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[contrato-0548-artesp-2025#^pg91\|p. 91]] | “…os investimentos, tal qual estimados no ANEXO 21, ao qual se computam, também, os valore…” | documento de destino ainda sem página no wiki | ANEXO 21 |

### Anexo 6 – Serviços de Conservação do Sistema Rodoviário (8)

Por motivo: documento de destino ainda sem página no wiki: 6; item sem âncora no destino: 2.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[anexo-06-servicos-de-conservacao-do-sistema-rodoviario#^pg62\|p. 62]] | “…a para conservação especial prevista no ANEXO 21, poderá apresentar para aprovação da AR…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-06-servicos-de-conservacao-do-sistema-rodoviario#^pg73\|p. 73]] | “…adequados quando do momento previsto no ANEXO 21 para o respectivo investimento. Entreta…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-06-servicos-de-conservacao-do-sistema-rodoviario#^pg73\|p. 73]] | “…refúgio e acostamentos previsto no item 5.3.9 - Recuperação de Rodovias da instrução…” | item sem âncora no destino | anexo-06-servicos-de-conservacao-do-sistema-rodoviario item 5.3.9 |
| [[anexo-06-servicos-de-conservacao-do-sistema-rodoviario#^pg73\|p. 73]] | “…refúgio e acostamentos previsto no item 5.3.9 - Recuperação de Rodovias da instrução…” | item sem âncora no destino | anexo-06-servicos-de-conservacao-do-sistema-rodoviario item 5.3.9 |
| [[anexo-06-servicos-de-conservacao-do-sistema-rodoviario#^pg76\|p. 76]] | “…greide para adequação não previstos no ANEXO 21 deverão observar o regramento aplicável…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-06-servicos-de-conservacao-do-sistema-rodoviario#^pg80\|p. 80]] | “…adequados quando do momento previsto no ANEXO 21 para o respectivo investimento.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-06-servicos-de-conservacao-do-sistema-rodoviario#^pg102\|p. 102]] | “…entificados “hotspots” não previstos no ANEXO 21. Os estudos realizados pela CONCESSIONÁ…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-06-servicos-de-conservacao-do-sistema-rodoviario#^pg102\|p. 102]] | “…riores) previstas e disponibilizadas no ANEXO 21. De acordo com o plano de manejo, e des…” | documento de destino ainda sem página no wiki | ANEXO 21 |

### Anexo 11 – Penalidades (8)

Por motivo: item sem âncora no destino: 7; destino não consta da lista de ANEXOS e APÊNDICES (Cláusulas 4.1 e 4.2) [verificar]: 1.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[anexo-11-penalidades#^pg3\|p. 3]] | “…E DESEMPENHO indicados no ANEXO 3 (item 7.5).…” | item sem âncora no destino | anexo-11-penalidades item 7.5 |
| [[anexo-11-penalidades#^pg3\|p. 3]] | “…a Aspectos Econômico-Financeiros (item 7.3), Obrigações Relativas a Assuntos Insti…” | item sem âncora no destino | anexo-11-penalidades item 7.3 |
| [[anexo-11-penalidades#^pg3\|p. 3]] | “…lativas a Assuntos Institucionais (item 7.4) e descumprimento dos INDICADORES DE DE…” | item sem âncora no destino | anexo-11-penalidades item 7.4 |
| [[anexo-11-penalidades#^pg3\|p. 3]] | “…pliação, Conservação e Manutenção (item 7.2), Obrigações Relativas a Aspectos Econô…” | item sem âncora no destino | anexo-11-penalidades item 7.2 |
| [[anexo-11-penalidades#^pg3\|p. 3]] | “…pondentes às Funções Operacionais (item 7.1), Serviços Correspondentes às Funções d…” | item sem âncora no destino | anexo-11-penalidades item 7.1 |
| [[anexo-11-penalidades#^pg4\|p. 4]] | “…as, nos casos elencados nos itens 7.1 e 7.2 em que os efeitos do descumprimento per…” | item sem âncora no destino | anexo-11-penalidades item 7.2 |
| [[anexo-11-penalidades#^pg4\|p. 4]] | “…e Multas, nos casos elencados nos itens 7.1 e 7.2 em que os efeitos do descumprimen…” | item sem âncora no destino | anexo-11-penalidades item 7.1 |
| [[anexo-11-penalidades#^pg40\|p. 40]] | “…ar cada um dos sistemas apresentados no ANEXO F, nos termos e prazos estabelecidos em C…” | destino não consta da lista de ANEXOS e APÊNDICES (Cláusulas 4.1 e 4.2) [verificar] | ANEXO F |

### Anexo 2 – Sistema Rodoviário (6)

Por motivo: item sem âncora no destino: 5; documento de destino ainda sem página no wiki: 1.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[anexo-02-sistema-rodoviario#^pg19\|p. 19]] | “…alização dos investimentos previstos no ANEXO 21, os seguintes trechos serão devolvidos…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-02-sistema-rodoviario#^pg19\|p. 19]] | “…exo 7 nos itens 3.2.10, 3.2.11, 3.2.13, 3.2.14, 3.2.15.…” | item sem âncora no destino | anexo-02-sistema-rodoviario item 3.2.14 |
| [[anexo-02-sistema-rodoviario#^pg19\|p. 19]] | “…melhorias prevista no Anexo 7 nos itens 3.2.10, 3.2.11, 3.2.13, 3.2.14, 3.2.15.…” | item sem âncora no destino | anexo-02-sistema-rodoviario item 3.2.10 |
| [[anexo-02-sistema-rodoviario#^pg19\|p. 19]] | “…s itens 3.2.10, 3.2.11, 3.2.13, 3.2.14, 3.2.15.…” | item sem âncora no destino | anexo-02-sistema-rodoviario item 3.2.15 |
| [[anexo-02-sistema-rodoviario#^pg19\|p. 19]] | “…s prevista no Anexo 7 nos itens 3.2.10, 3.2.11, 3.2.13, 3.2.14, 3.2.15.…” | item sem âncora no destino | anexo-02-sistema-rodoviario item 3.2.11 |
| [[anexo-02-sistema-rodoviario#^pg19\|p. 19]] | “…ta no Anexo 7 nos itens 3.2.10, 3.2.11, 3.2.13, 3.2.14, 3.2.15.…” | item sem âncora no destino | anexo-02-sistema-rodoviario item 3.2.13 |

### Anexo 16 – Glossário (5)

Por motivo: documento de destino ainda sem página no wiki: 3; item sem âncora no destino: 2.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[anexo-16-glossario#^pg11\|p. 11]] | “…ARES**: Obras de ampliação previstas no ANEXO 21 a serem realizadas em trechos da Rodovi…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-16-glossario#^pg13\|p. 13]] | “…rmas operacionais disciplinadas no item 6.3 do ANEXO 4.…” | item sem âncora no destino | anexo-04-estrutura-tarifaria item 6.3 |
| [[anexo-16-glossario#^pg15\|p. 15]] | “…INVESTIMENTOS definidos e detalhados no ANEXO 21, o qual será revisto nas REVISÕES ORDIN…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-16-glossario#^pg15\|p. 15]] | “…laborados conforme as especificações do ANEXO 21.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-16-glossario#^pg20\|p. 20]] | “…s trechos de rodovias indicados no item 2.1 do ANEXO 2 e representados graficamente…” | item sem âncora no destino | anexo-02-sistema-rodoviario item 2.1 |

### Anexo 3 – Indicadores de Desempenho (4)

Por motivo: item sem âncora no destino: 4.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[anexo-03-indicadores-de-desempenho#^pg4\|p. 4]] | “…a 1.4) e de Conservação de Rotina (item 5.1) descritos no Apêndice C; e…” | item sem âncora no destino | anexo-03-indicadores-de-desempenho item 5.1 |
| [[anexo-03-indicadores-de-desempenho#^pg4\|p. 4]] | “…de Atendimento ao Usuário (itens 2.1 a 2.3) e Fluidez (item 6) descritos no Apêndi…” | item sem âncora no destino | anexo-03-indicadores-de-desempenho item 2.3 |
| [[anexo-03-indicadores-de-desempenho#^pg4\|p. 4]] | “…erviço de Atendimento ao Usuário (itens 2.1 a 2.3) e Fluidez (item 6) descritos no…” | item sem âncora no destino | anexo-03-indicadores-de-desempenho item 2.1 |
| [[anexo-03-indicadores-de-desempenho#^pg4\|p. 4]] | “…uário (itens 2.1 a 2.3) e Fluidez (item 6) descritos no Apêndice C para os trecho…” | item sem âncora no destino | anexo-03-indicadores-de-desempenho item 6 |

### Anexo 5 – Serviços Correspondentes a Funções Operacionais (3)

Por motivo: documento de destino ainda sem página no wiki: 3.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[anexo-05-servicos-correspondentes-a-funcoes-operacionais#^pg21\|p. 21]] | “…sito rodoviário, indicados no ANEXO 7 e ANEXO 21. Os recursos deverão ser empregados, co…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-05-servicos-correspondentes-a-funcoes-operacionais#^pg23\|p. 23]] | “…enão pela rodovia, caso não prevista no ANEXO 21, esta deverá ser pleiteada por meio do…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-05-servicos-correspondentes-a-funcoes-operacionais#^pg57\|p. 57]] | “…ste parágrafo não estão relacionados no ANEXO 21.…” | documento de destino ainda sem página no wiki | ANEXO 21 |

### Anexo 20 – Adoção do Sistema Automático Livre (3)

Por motivo: documento de destino ainda sem página no wiki: 3.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[anexo-20-sistema-automatico-livre#^pg2\|p. 2]] | “…onclusão dos investimentos previstos no ANEXO 21 para o PÓRTICO P13.…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-20-sistema-automatico-livre#^pg2\|p. 2]] | “…onclusão dos investimentos previstos no ANEXO 21 para os pórticos P01, P02, P03, P04 e P…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-20-sistema-automatico-livre#^pg4\|p. 4]] | “…SSOS de maneira distinta da prevista no ANEXO 12 e 21.…” | documento de destino ainda sem página no wiki | ANEXO 12 |

### Anexo 4 – Estrutura Tarifária (2)

Por motivo: documento de destino ainda sem página no wiki: 2.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[anexo-04-estrutura-tarifaria#^pg5\|p. 5]] | “…cada um dos itens, individualmente, do ANEXO 21, bem como as condições de segurança da…” | documento de destino ainda sem página no wiki | ANEXO 21 |
| [[anexo-04-estrutura-tarifaria#^pg5\|p. 5]] | “…os investimentos previstos nos itens do ANEXO 21, individualmente.…” | documento de destino ainda sem página no wiki | ANEXO 21 |

## Documentos de assinatura não obrigatória (facultativa)

Total: **40** referências sem link em 1 documento(s).

### Anexo 8 – Acordo Tripartite (40)

O Acordo Tripartite é minuta referencial. Cada trecho abaixo cita “Cláusula N” sem indicar o documento. O conversor não decide a favor do contrato nem do Acordo sem indicação.

| Página | Trecho | Motivo | Destino |
|---|---|---|---|
| [[anexo-08-acordo-tripartite#^pg10\|p. 10]] | “…do Financiamento, conforme previsto na Cláusula 9.4. O prazo de 30 (trinta) dias não será a…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg10\|p. 10]] | “…ão do Agente, com a duração prevista na Cláusula 9.5, e que se encerra conforme um dos quatr…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg12\|p. 12]] | “…4.4. A previsão constante da Cláusula 4.3, acima, não constitui uma obrigação a c…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg12\|p. 12]] | “…do elaborado pela ARTESP, nos termos da Cláusula 7.6, acerca do desempenho de suas obrigaçõe…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg13\|p. 13]] | “…7.6.1. No mesmo prazo previsto na Cláusula 7.6, a Concessionária enviará ao Agente, co…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg14\|p. 14]] | “…contida no relatório a que se refere a Cláusula 7.6.1 não poderá ser tomada, em nenhuma hipót…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg14\|p. 14]] | “…de Situação Regulatória disciplinado na Cláusula 7.6 ao Agente deverão informar a situação d…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg15\|p. 15]] | “…cimento de Evento de Alerta previsto na Cláusula 8.1, inciso iv, v ou vi.…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg15\|p. 15]] | “…e um dos Eventos de Alerta previstos na Cláusula 8.1, incisos i, ii, iii, v e vi, Notificaçã…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg15\|p. 15]] | “…iv. na hipótese específica prevista na cláusula 8.1, inciso iv, apresentação de laudo econômico-financ…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg16\|p. 16]] | “…Lei 8.987/1995, na hipótese prevista na Cláusula 8.1, inciso ii.…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg16\|p. 16]] | “…poderá exercer os direitos previstos na Cláusula 9.5, acima, dando início ao Período de Exer…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg16\|p. 16]] | “…r a indicar, nas hipóteses previstas na Cláusula 14 ("Transferência da Concessão"); e…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg17\|p. 17]] | “….9. O Agente, para os fins previstos na Cláusula 9.8, poderá contratar terceiros para a exec…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg17\|p. 17]] | “…9.7. Os direitos previstos na Cláusula 9.5 representam uma faculdade conferida ao…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg17\|p. 17]] | “…do Agente, da faculdade conferida pela Cláusula 9.8 não deverá ser interpretado como uma as…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg17\|p. 17]] | “…em um dos procedimentos de que trata a inciso vi da Cláusula 8.1, mediante notificação prévia por escrit…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg18\|p. 18]] | “…ra-se verificada a condição prevista na Cláusula 9.20, acima, assim que em algum deles advir…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg18\|p. 18]] | “…vas à cobrança dos valores referidos na Cláusula 9.15 e das penalidades aplicadas pela ARTESP…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg19\|p. 19]] | “…atendimento dos critérios previstos na Cláusula 10.1 não obsta a apresentação de nova Notifi…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg21\|p. 21]] | “…se o prazo para a aprovação previsto na Cláusula 10.5, acima, e o direito de execução das gar…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg22\|p. 22]] | “…ncessão, nos mesmos termos previstos na Cláusula 10.4.1.…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg22\|p. 22]] | “…zão do não atendimento dos critérios da Cláusula 11.1 não obsta a apresentação de nova Notifi…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg23\|p. 23]] | “…agamento efetuado em conformidade com a Cláusula 12.9, acima, constituirá completa quitação d…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg24\|p. 24]] | “…pela ARTESP com relação ao disposto na Cláusula 13.2, inciso vi deverão ser consideradas para fins de a…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg25\|p. 25]] | “…13.6.1. A previsão da Cláusula 13.6 não inibe que, caso na Transferência do…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg25\|p. 25]] | “…atendimento dos requisitos previstos na Cláusula 13.2.…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg25\|p. 25]] | “…icitar modificação no plano previsto na Cláusula 13.2, inciso v e no Plano de Investimentos a que se re…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg25\|p. 25]] | “…lano de Investimentos a que se refere a Cláusula 13.2, inciso vi, caso seja necessário para a normalizaç…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg26\|p. 26]] | “…atendimento dos requisitos previstos na Cláusula 14.3.…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg27\|p. 27]] | “…14.7.1. A previsão da Cláusula 14.7, acima, não inibe que, no caso de Trans…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg27\|p. 27]] | “…ormações fornecidas para atendimento da Cláusula 14.3, inciso iii;…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg27\|p. 27]] | “…regularmente os documentos indicados na Cláusula 14.5, a Cessionária, o Poder Concedente e a…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg27\|p. 27]] | “…sponsabilidade, observado o disposto na Cláusula 14.12;…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg28\|p. 28]] | “…ssionária por parte do Agente, conforme Cláusula 9.8;…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg29\|p. 29]] | “…Ao elaborar a manifestação descrita na Cláusula 16.3, acima, o Agente poderá se valer de ver…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg29\|p. 29]] | “…o, atendidos os requisitos previstos na Cláusula 13;…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg29\|p. 29]] | “…o, atendidos os requisitos previstos na Cláusula 14;…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg30\|p. 30]] | “…ncia da Concessão, conforme previsão da Cláusula 14.11;…” | “Cláusula N” sem indicar o documento | - |
| [[anexo-08-acordo-tripartite#^pg31\|p. 31]] | “…23.2. Nenhuma das disposições da Cláusula 23.1 altera os direitos e ações que poderão…” | “Cláusula N” sem indicar o documento | - |

## Totais

| Seção | Referências sem link |
|---|---|
| Documentos de assinatura obrigatória | 154 |
| Documentos de assinatura não obrigatória (facultativa) | 40 |
| **Total** | **194** |

| Motivo | Referências sem link |
|---|---|
| documento de destino ainda sem página no wiki | 87 |
| “Cláusula N” sem indicar o documento | 83 |
| item sem âncora no destino | 21 |
| número de cláusula sem âncora no destino | 2 |
| destino não consta da lista de ANEXOS e APÊNDICES (Cláusulas 4.1 e 4.2) [verificar] | 1 |

## Páginas relacionadas

- [[contrato-0548-artesp-2025|Contrato nº 0548/ARTESP/2025]]
- [[anexo-08-acordo-tripartite|Anexo 8 – Acordo Tripartite]]
- [[apendice-d-contrato-de-administracao-de-contas|Apêndice D – Contrato de Administração de Contas]]
- [[contrato-concessao-nova-raposo]]
