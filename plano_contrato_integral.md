# Plano: contrato de concessão integral no wiki

**Status**: decisões aprovadas pelo usuário em 2026-11-25. Etapas 0 e 1 executadas em 2026-11-25/26. Etapa 2 executada em 2026-11-26; aguarda revisão do usuário antes da etapa 3.

**Registro da execução (etapa 2, 2026-11-26)**:

- 25 páginas novas em `mnrn/contrato/`: Anexos 01–11, 13, 15, 17–20, 22, 23; Apêndices C, D, F, G, H, I. Completude de 99,59% a 100% em todas as 27 páginas; 0 âncoras ou headings quebrados.
- O conversor ganhou: tipo "anexo" (numeração, cláusulas próprias, modelos, decreto), mapa `titulos` em `ancoras.json`, tabelas com células mescladas e cabeçalhos repetidos, fórmulas recortadas em PNG com o texto abaixo, notas de rodapé GFM `[^pN-k]`, imagens por documento (JPEG nos mapas do Anexo 2) e iframes de mapa.
- Mapas: `scripts/contrato_mapas.py` (coordenadas do contrato) e `scripts/contrato_camadas_externas.py` (DER-SP e OSM). Página de análise `mnrn/quilometragem-contrato-e-der.md`.
- Pendências conhecidas, para a etapa 5 ou para decisão do usuário:
  - 98 "Cláusula N" sem documento indicado no Anexo 08 e no Apêndice D ficam sem link (regra AMBIGUOS).
  - Referências "item N" sem documento e listas "ANEXOS 3, 5, 6" ainda sem link.
  - Anexos 5 e 6: alíneas "a. Pavimento Descrição ..." com o rótulo fundido ao texto.
  - Anexo 6, pp. 68–70: tabelas de parâmetros com linhas partidas, como no original.
  - Anexo 7, item 3.2.1: coordenadas das bases da PM Rodoviária em texto, ainda fora dos mapas.

**Registro da execução (etapas 0 e 1)**:

- Etapa 0: `scripts/contrato_checksums.py` e `dados/contrato/etapa0-comparacao.md`. Os 32 PDFs em comum são idênticos. O RAR da ARTESP (2025-10-10) não tem o Apêndice A.1 nem os desenhos do Anexo 12; o zip local veio do site da ARTESP em 2025-03. As planilhas dos Anexos 14 e 21 diferem só em metadados do SharePoint. Use `--monitorar` para checar mudanças no CKAN.
- Etapa 1: o piloto incluiu o Anexo 16, porque os links de termos precisam do glossário. Páginas: `mnrn/contrato/contrato-0548-artesp-2025.md` e `mnrn/contrato/anexo-16-glossario.md`. Relatórios em `dados/contrato/`.
- Desvios do plano:
  - marcador de página sem itálico (`pg. N ^pgN`), porque com `*pg. N*` o Quartz põe a âncora no parágrafo anterior;
  - `mnrn-transforms.ts` põe um word joiner entre link e âncora de bloco, pelo mesmo motivo;
  - os links nomeados do PDF são o índice (_Toc); o conversor usa o destino deles para achar os títulos;
  - o frontmatter `termos_do_contrato: true` marca as páginas que recebem links de termos no build.
- Decisões pendentes, resolvidas em 2026-11-26:
  - Abreviaturas do Anexo 16: também viram link, como os termos.
  - Planilhas da etapa 4: o site não hospeda cópia. As páginas-resumo apontam para o RAR da ARTESP.
- Decisões de 2026-11-26 (etapa 2):
  - Mapas do Anexo 2 (pp. 5–14, 33,9 MB): publicar versão reduzida em JPEG, com cerca de 1.600 px de largura (opção 2 do usuário). Motivo: mostrar quais trechos são da concessão e quais não são.
  - A tabela final do Anexo 2 (lista de trechos devolvidos aos municípios e Matriz 1) fica em texto, sem imagem.
  - Mapa interativo das coordenadas: veja a seção "Mapas de coordenadas".
- Ordem para gerar de novo: `contrato_para_md.py <docs>`, `contrato_links.py`, `contrato_verificar.py`, `npx quartz build -d mnrn`.

**Leitor**: uma sessão nova do Claude Code neste repositório. Leia este arquivo inteiro antes de começar. Leia também `AGENTS.md` e `contexto_mnrn_wiki.md`.

## Objetivo

Publicar no wiki o texto integral do Contrato nº 0548/ARTESP/2025, com seus anexos e apêndices. Ligar por links as cláusulas, os itens, os anexos e os apêndices que se citam. Toda pesquisa no contrato deve ser possível pelo wiki.

## Fonte

- Pacote local: `raw/Lote 34 - Ecovias Raposo-Castelo.zip`. Não altere. Leia os PDFs direto do zip.
- Os nomes no zip estão em CP850. Use a função `fix_cp850()` de `scripts/extrair_txt.py`.
- São 33 PDFs (sem os desenhos do Anexo 12). Todos têm texto embutido em todas as páginas. Não use OCR.
- Texto já extraído, usado só como referência de completude: `dados/extraidos/Lote 34 - Contrato, Anexos e Apêndices/*.txt`.
- O mesmo pacote está no CKAN da ARTESP:
  - conjunto: https://dadosabertos.artesp.sp.gov.br/dataset/editais-e-contratos-de-concessoes-rodoviarias
  - recurso: "Contrato, anexos e apêndices" (RAR, 103,5 MB, publicado em 2025-10-10).
- Cópia já extraída do RAR, no projeto paralelo (outro repositório, só leitura): `C:\Users\Pedro\Dev\projs_mnrn\mnrn_dados_abertos\data\artesp\2026-11\concessao_raposo_castello\raposo-castello-contrato_anexos-e-apendices\`. O catálogo fica em `catalogo/fontes/artesp.toml` daquele projeto.

## Decisões do usuário (2026-11-25)

1. Contrato e anexos/apêndices de texto: reprodução integral em Markdown.
2. Apêndice A.1 (cadastro de OAE/OAC, 1.433 páginas): registre uma "ficha" por obra, com a página onde a ficha está. Não converta fotos. Deixe os dados da ficha pesquisáveis. Use o mesmo tratamento no Apêndice B (fichas de passivos).
   - Padrão proposto, a confirmar no piloto: manter as legendas das fotos como texto, porque descrevem os defeitos.
3. Anexos 14 e 21: só uma página-resumo. A página aponta para o [RAR "Ecovias Raposo Castello - Contrato, anexos e apêndices"](https://dadosabertos.artesp.sp.gov.br/dataset/b2ac626a-6425-4c74-80ef-9e95a5409f5f/resource/4371010d-1b39-461a-9e53-92c66fd40633/download/raposo-castello-contrato_anexos-e-apendices.rar) no CKAN da ARTESP ([conjunto de dados](https://dadosabertos.artesp.sp.gov.br/dataset/editais-e-contratos-de-concessoes-rodoviarias)). O site não hospeda cópia das planilhas (decisão de 2026-11-26). Ignore o PDF do Anexo 14.
4. Anexo 12: só a lista de pranchas (código, trecho, formato, tamanho). Não publique PDF nem DWG.
5. Termos definidos (CONCESSIONÁRIA, PODER CONCEDENTE...): link em todas as ocorrências, feito no build do site, não no .md. As abreviaturas do Anexo 16 (CCO, DER, SGA...) também viram link (decisão de 2026-11-26). Veja a seção "Termos definidos".
6. Publicação no site público: aprovada. O contrato é documento público.
7. Fontes: deixe pronto para trocar a origem `raw/` local pelo link da ARTESP. Veja a seção "Fontes".

## Por que converter de novo (PDF para Markdown)

O .txt atual tem os caracteres corretos, mas perdeu ou estragou:

- tabelas (Anexos 3, 4, 16, 20, 22; Apêndices A.2, C, E, G, I);
- links externos do PDF (o contrato tem 10, sete para leis na ALESP);
- parágrafos: linhas cortadas na largura da página e rodapé no meio das frases;
- texto justificado: `v i .` no lugar de `vi.`, títulos com uma palavra por linha.

Converta do PDF com PyMuPDF (`get_text` por blocos e `find_tables`). Use o .txt só para medir completude.

## Estrutura de saída

- `mnrn/contrato/index.md`: lista dos documentos, matriz de citações e instrução de navegação.
- Uma página por documento, com nome em minúsculas, hífens e sem acento:
  - `mnrn/contrato/contrato-0548-artesp-2025.md`
  - `mnrn/contrato/anexo-01-regulamento-da-concessao.md` ... `anexo-23-solucao-de-divergencias.md`
  - `mnrn/contrato/apendice-a1-cadastro-oae-oac.md` ... `apendice-i-adequacoes-geometricas.md`
- Apêndice A.1: uma página-índice com tabela de todas as fichas (rodovia, km, sentido, obra, data da inspeção, página). As fichas ficam em páginas por rodovia (`apendice-a1-sp-270.md` etc.). Conte as fichas por rodovia antes de fixar a divisão.
- Apêndices A.2 e E: tabelas de dados divididas por rodovia, com marcador de página.
- Planilhas dos Anexos 14 e 21: sem cópia no site. As páginas-resumo trazem o link para o [RAR "Ecovias Raposo Castello - Contrato, anexos e apêndices"](https://dadosabertos.artesp.sp.gov.br/dataset/b2ac626a-6425-4c74-80ef-9e95a5409f5f/resource/4371010d-1b39-461a-9e53-92c66fd40633/download/raposo-castello-contrato_anexos-e-apendices.rar) da ARTESP.
- Dados intermediários: `dados/contrato/` (fontes, âncoras, referências, termos, relatórios).
- Scripts: `scripts/contrato_para_md.py` (conversão), `scripts/contrato_links.py` (referências), `scripts/contrato_verificar.py` (verificação).
- As páginas de `mnrn/contrato/` são saída de script. Não edite essas páginas à mão: corrija o script e gere de novo. Análises ficam em páginas próprias, como `contrato-concessao-nova-raposo.md`.

## Formato de cada página gerada

- Cabeçalho padrão do wiki: Resumo, Fontes, Última atualização. Acrescente uma nota: "Texto integral reproduzido do documento oficial; não editar à mão".
- Capítulos em `##` e cláusulas em `###`. Eles aparecem no sumário lateral do Quartz.
- Subcláusulas, incisos e alíneas: um parágrafo cada, com âncora de bloco no fim da linha:
  - `^c19-20` (subcláusula 19.20), `^c19-1-xxix` (inciso), `^c19-1-xxix-a` (alínea);
  - itens de anexo: `^i3-2`.
- O Quartz deste projeto aceita âncoras de bloco: `parseBlockReferences` está ativo no plugin obsidian-flavored-markdown.
- Quebra de página: uma linha `pg. 51 ^pg51`, que permite o link `[[doc#^pg51]]`. O site mostra o parágrafo discreto (`p[id^="pg"]`). O Obsidian oculta só o `^pg51` com o snippet `ocultar-ids-de-bloco.css` (ajuste de 2026-11-26).
- Remova cabeçalhos e rodapés repetidos. Exemplos:
  - "Contrato nº 0548/ARTESP/2025 - Nova Raposo (0059800576) SEI 134.00005927/2024-51 / pg. N";
  - "AGÊNCIA REGULADORA ... FONE/FAX ..." e "Folha N de M".
- Junte as linhas em parágrafos. Corrija as sobras de texto justificado.
- Preserve os links externos do PDF.
- Tabelas: use `find_tables()` e revise cada documento. Descarte falsos positivos (no Anexo 4, um parágrafo com moldura virou tabela).

## Referências cruzadas

- Padrões medidos no .txt (2026-11-25): cerca de 380 "Cláusula N", cerca de 1.200 "ANEXO N", cerca de 80 "item N do ANEXO N" e milhares de números soltos ("19.1").
- Formatos de link:
  - "Cláusula 19.20" para `[[contrato-0548-artesp-2025#^c19-20|Cláusula 19.20]]`;
  - "Cláusula 19.1, inciso xxix" para a âncora do inciso;
  - "ANEXO 22" para a página do anexo;
  - "item 3.2 do ANEXO 5" para `[[anexo-05-...#^i3-2|item 3.2 do ANEXO 5]]`;
  - "item 3.2" sem documento: o próprio documento.
- Ambiguidade: no Anexo 8 (Acordo Tripartite) e no Apêndice D, "Cláusula N" pode ser do próprio documento. Resolva pelo contexto ("deste ACORDO", "do CONTRATO"). Se não houver contexto, não crie o link e registre o caso.
- Gere `dados/contrato/referencias-nao-resolvidas.md` com cada caso: documento, página, trecho.
- Os PDFs têm links internos nomeados (95 no contrato). Use-os para conferir o linker.

## Termos definidos (todas as ocorrências, no build)

- Definições: Cláusula 1 do contrato e Anexo 16 (Glossário, tabela de duas colunas).
- Gere `dados/contrato/termos.json` (termo para página#âncora).
- Estenda `mnrn-transforms.ts`: nas páginas de `contrato/`, transforme cada termo em maiúsculas num link para a definição.
  - Case o termo mais longo primeiro (PRAZO DA CONCESSÃO antes de CONCESSÃO).
  - Pule títulos, links existentes e código.
- Motivo da escolha (medido em 2026-11-25):
  - O contrato tem até ~3.600 ocorrências em 407 mil caracteres. Os documentos de texto (sem A.1 e A.2) têm até ~17.900 em 2,56 milhões.
  - Como wikilink no .md, cada ocorrência soma ~40 caracteres. O contrato cresceria até ~35%; o conjunto, até ~28%. Os tokens lidos por um agente crescem na mesma proporção.
  - No build, o .md e os tokens não mudam. Só o HTML cresce. A busca do Quartz indexa o texto, não o link.
- Confirme no piloto que o popover do Quartz mostra a definição ao passar o mouse.

## Fontes e troca para a ARTESP

- Crie `dados/contrato/fontes.toml`, com um registro por documento:
  - `arquivo`: nome no pacote;
  - `raw`: caminho dentro do zip local;
  - `artesp_conjunto`: URL do conjunto CKAN;
  - `artesp_recurso`: nome do recurso (RAR);
  - `artesp_pdf`: vazio; preencha se a ARTESP publicar o PDF avulso;
  - `sha256`: hash do PDF.
- O gerador escreve a linha **Fontes** a partir desse arquivo. Para trocar a origem, edite o arquivo e gere de novo.
- Hoje a ARTESP só publica o RAR. Não existe link direto por PDF nem por página.
- Quando `artesp_pdf` tiver valor, gere o marcador de página como link `URL#page=N`.

## Etapas

0. Compare o SHA-256 de cada PDF do zip com a cópia da ARTESP no projeto paralelo. Se algum divergir, registre e pergunte ao usuário qual versão vale.
1. Piloto: só o contrato principal (133 páginas). Entregue para revisão do usuário antes de seguir.
2. Anexos e apêndices de texto: Anexos 01–11, 13, 15–20, 22, 23; Apêndices C, D, F, G, H, I.
3. Fichas e tabelas: A.1 e B (fichas); A.2 e E (tabelas). Revise cada documento.
4. Anexos 12, 14 e 21: lista de pranchas, páginas-resumo e link para o RAR da ARTESP.
5. Links cruzados, termos no build e `mnrn/contrato/index.md` com a matriz de citações.
6. Registros: `mnrn/index.md` e `mnrn/log.md`. Links a partir de `contrato-concessao-nova-raposo.md` e `prazos-e-obrigacoes-contratuais.md`. Nota no `AGENTS.md` sobre páginas geradas.

Situação em 2026-11-26: etapas 0 a 3 concluídas. Etapa 5: links cruzados e termos no build concluídos; `mnrn/contrato/index.md` com a matriz de citações ainda não existe. Etapa 4 pendente. Etapa 6: `mnrn/index.md` (página inicial) e `mnrn/log.md` atualizados; `AGENTS.md` já descreve as páginas geradas. O Explorador do site ordena a pasta `contrato` (contrato integral, anexos, apêndices, demais documentos) por `sortFn` em `quartz.config.yaml`.

Commit e push só com autorização do usuário.

## Verificação (em cada etapa)

- Completude: pelo menos 99,5% das palavras do .txt presentes no .md, por documento. Liste as diferenças.
- Âncoras: toda `#^id` usada existe na página de destino.
- `uv run python scripts/auditar_wiki.py` sem links quebrados.
- `npx quartz build -d mnrn` sem erro. Anote o tamanho da maior página.

## Mapas de coordenadas (decisão de 2026-11-26)

- Documentos com coordenadas:
  - Anexo 2: trechos do Sistema Existente (início e fim em graus, minutos e segundos) e trechos devolvidos aos municípios (início e fim em graus decimais);
  - Anexo 4: pórticos do SISTEMA AUTOMÁTICO LIVRE;
  - Apêndice E (acessos), Apêndice A.2 (interferências), Apêndice A.1 (OAE) e Apêndice B (passivos): etapa 3.
- Formato: um mapa Leaflet com pontos identificados por documento, em `mnrn/assets/contrato/mapas/<slug>.htm` (extensão `.htm`), embutido por `<iframe>` na página do documento. Dados em `dados/contrato/geo/<slug>.geojson`. Script: `scripts/contrato_mapas.py`.
- Trechos com início e fim: o desenho depende da comparação entre a distância em linha reta e a extensão declarada (medido em 2026-11-26):
  - Trechos devolvidos do Anexo 2: a reta tem 97% da extensão declarada (mediana de 27 trechos). Exceções: R. Maria do Rosário (65%) e Rua Antônio Mariani (47%).
  - SP-270 (km 10,940–34,065): reta de 22,4 km para 23,1 km. SP-029: 9,5 km para 11,1 km.
- Regra:
  - Desenhe um segmento de reta quando a extensão declarada for de até 2 km e a reta tiver pelo menos 85% dela.
  - Sem extensão declarada, desenhe o segmento quando a reta tiver até 1 km.
  - Nos demais casos, marque só os 2 pontos (início e fim), com o mesmo rótulo.
  - Todo segmento informa: "linha reta entre início e fim; não segue o traçado da via".
- Trechos longos (rodovias inteiras): só início e fim, nas camadas do contrato.
- Camadas externas de referência (o usuário pediu a avaliação das duas fontes em 2026-11-26):
  - DER-SP, "Sistema Rodoviário Estadual" (shapefile, CC-BY-4.0, cópia em `mnrn_dados_abertos/data/der_sp/2026-11/sistema-rodoviario/`): traçado por rodovia e km, com administrador e concessionária.
  - OpenStreetMap (Overpass API, ODbL): traçado das rodovias e das ruas dos trechos devolvidos.
  - Cada camada externa fica separada das camadas do contrato, com rótulo e citação da fonte. Um dado externo nunca corrige um dado do contrato. As divergências vão para o relatório.

## Observações sobre o conteúdo dos documentos

- **Anexo 01 (Regulamento da Concessão)** (registrado em 2026-11-26, a pedido do usuário):
  - O anexo reproduz o Decreto Estadual nº 68.695, de 11/07/2024 (DOE de 12/07/2024), e o Regulamento da Concessão aprovado por ele.
  - O decreto autoriza a licitação de dois lotes: "Lote Rota Sorocabana" e "Lote Nova Raposo".
  - O foco do wiki é o Lote Nova Raposo, que cobre o primeiro trecho da Raposo Tavares. Ele está no Artigo 3º do decreto e no Artigo 4º do regulamento.
  - As citações da SP-264, de acessos da SP-079 e da Av. Antônio Falci são do Lote Rota Sorocabana. Não são erro do documento.
  - O anexo usa artigos e parágrafos, não itens "1.1.". Há duas séries de "Artigo 1º", uma no decreto e outra no regulamento. Use os prefixos de âncora `dec-` e `reg-`.
  - Etapa 6: cite este fato na página de análise do contrato.

- **Quilometragem do contrato × DER-SP** (medido em 2026-11-26; detalhes em `dados/contrato/relatorio-camadas-externas.md`):
  - As coordenadas do contrato caem sobre o traçado do DER: 17 de 19 pontos ficam a até 94 m da linha, com mediana de 16 m.
  - O km não coincide. Na SP-270, o km do contrato é de 1,13 a 1,26 km maior que o do DER. O início do contrato (km 10,940) cai no km 9,81 do DER, onde o DER começa a concessão (km 9,8).
  - Na SP-280, o deslocamento aparece só em P09 e P10 (cerca de 1,1 km). Na SP-029, aparece só em P12 (0,8 km).
  - P06 e o início da SP-280 ficam a mais de 500 m do traçado do DER.
  - Pendente: o usuário decide se o wiki publica isso como ponto de atenção [verificar] ou se pergunta antes à ARTESP.
- Decisões do usuário de 2026-11-26 sobre os mapas:
  - Quilometragem: publicar como ponto de atenção numa página de análise, marcado [verificar], com a tabela de medições.
  - Camadas DER e OSM: visíveis por padrão, em cinza, sob as camadas do contrato.
  - Ruas OSM: manter os 23 traçados aceitos, com o percentual de nome casado no popup.
  - ZIP do DER: só a cópia local, em `mnrn_dados_abertos/data/der_sp/2026-11/sistema-rodoviario/Sistema Rodoviário Estadual.zip`, SHA-256 `c5f3e6e9504832c43ce38c16395b919598361260a60eb1b3bb3b1d71f8437034` (arquivo de 2026-11-25).
- **Anexo 2, Matriz 1**: o "Caso 2" cita a SP-280 do km 13,29 ao km 26,66. Esse é o trecho urbano com exceções de obrigação, não a extensão da SP-280 na concessão. Não é divergência.

- **Anexo 08 (Acordo Tripartite) e Apêndice D**: assinatura conferida em 2026-11-26 nos originais da ARTESP, a pedido do usuário, sem dedução.
  - Os três pacotes da ARTESP de 2025-10-10 ("Contrato, anexos e apêndices", "Edital e Anexos", "Termo e Esclarecimentos") estão em `mnrn_dados_abertos/data/artesp/2026-11/concessao_raposo_castello/`. Nenhum deles traz Acordo Tripartite assinado.
  - O Anexo 08 é o mesmo texto da minuta do edital: mesma data de criação (2024-09-30) e 23 campos "[▪]" em branco. Só o carimbo do SEI difere. O texto diz que a minuta é "meramente referencial" e que a assinatura é "facultativa para os Credores".
  - Cláusulas 33.4 a 33.7 do contrato: a celebração do acordo é faculdade dos FINANCIADORES. O contrato usa "caso assinado" e "na eventualidade de o ACORDO TRIPARTITE não ser celebrado".
  - Se o acordo foi celebrado depois de 2025-10-10, isso não está nas fontes [verificar].
  - Apêndice D: o pacote do contrato traz a minuta. O pacote "Termo e Esclarecimentos" traz o Contrato de Administração de Contas assinado digitalmente em 26/03/2025 (ARTESP, DER e Concessionária; 38 páginas; arquivo `Contrato_de_Administracao_de_Contas_EcoVias_Raposo_LOTE_1_Apendice_D_Manifesto.pdf`). A versão assinada ainda não foi ingerida.
  - O mesmo pacote traz também o Termo de Constituição do Comitê de Prevenção e Resolução de Divergências (assinado), o Contrato do Relator Independente (assinado), o Termo de Transferência Inicial e quatro atas de esclarecimentos.

## Armadilhas conhecidas

- Os PDFs não têm sumário interno (bookmarks). Os títulos não estão em negrito (corpo 10,2 pt). Detecte a estrutura pela numeração.
- O Apêndice A.1 tem 1.433 páginas: cada ficha ocupa uma página de dados e uma de fotos. O PDF do Apêndice B passa de 60 MB por causa das fotos.
- Use `import pymupdf`, não `import fitz`.
- Não leia PDFs grandes inteiros no contexto do agente. O script processa; o agente lê amostras e relatórios.
