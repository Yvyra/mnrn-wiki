# Monitoramento dos pacotes da ARTESP (Ecovias Raposo Castello)

Este diretório guarda o registro do monitoramento. O script é `scripts/artesp_pacotes.py`.

**Fonte**: conjunto CKAN [editais-e-contratos-de-concessoes-rodoviarias](https://dadosabertos.artesp.sp.gov.br/dataset/editais-e-contratos-de-concessoes-rodoviarias), licença CC-BY 4.0.
Citação: "Fonte: ARTESP – Agência Reguladora de Transportes do Estado de São Paulo, Portal de Dados Abertos (dadosabertos.artesp.sp.gov.br)."

## Arquivos

- `pacotes.json`: metadados dos 3 recursos da Raposo Castello e as versões já baixadas.
- `termo-e-esclarecimentos-inventario.md`: inventário dos documentos do pacote "Termo e Esclarecimentos".
- `raw/artesp/<recurso>/<AAAA-MM-DD>/`: o RAR, a pasta `extraido/` e o `manifesto.json` de cada versão. Nunca sobrescreva uma versão.
- `dados/extraidos/artesp/<recurso>/<AAAA-MM-DD>/`: texto extraído (com OCR onde faltava texto).

## Como monitorar

1. Rode o monitoramento (só metadados, não baixa nada):
   `uv run python -X utf8 scripts/artesp_pacotes.py monitorar`
2. Leia o resultado.
   - Código de saída 0: nada mudou.
   - Código de saída 1: há recurso novo, recurso alterado (tamanho, `last_modified` ou `metadata_modified`) ou recurso sumido.
3. Sugestão de agendamento: rode o passo 1 toda semana (Agendador de Tarefas do Windows ou `cron`). O agendamento não foi criado.

## Como ingerir um documento novo

1. Liste os recursos atuais:
   `uv run python -X utf8 scripts/artesp_pacotes.py listar`
2. Baixe o recurso novo ou alterado (id ou parte do nome):
   `uv run python -X utf8 scripts/artesp_pacotes.py baixar "<nome ou id>"`
3. Extraia o texto (OCR só nas páginas sem texto):
   `uv run python -X utf8 scripts/artesp_pacotes.py extrair raw/artesp/<recurso>/<AAAA-MM-DD>`
4. Gere o inventário:
   `uv run python -X utf8 scripts/artesp_pacotes.py inventariar raw/artesp/<recurso>/<AAAA-MM-DD>`
5. Compare com a versão anterior: abra os dois `manifesto.json` e compare os SHA-256 de cada arquivo.
6. Registre os metadados atuais como nova base do monitoramento:
   `uv run python -X utf8 scripts/artesp_pacotes.py registrar`
7. Ingira o conteúdo no wiki seguindo o fluxo de `AGENTS.md` (páginas, `mnrn/index.md`, `mnrn/log.md`, `mnrn/linha-tempo.md`, `mnrn/noticias-relacionadas.md`).

## Cuidados

- Trate todo download como dado não confiável. Não execute nada que veio do RAR.
- O RAR só abre com o `bsdtar` do Windows (`C:/Windows/System32/tar.exe`). O `tar` do Git Bash não lê RAR.
- O OCR usa o `tesseract` com o idioma `por`. Sem o `tesseract` no PATH, o script avisa e pula o OCR.
- Se o download falhar, use `baixar <recurso> --copia-local ARQ.rar`. O manifesto registra a origem.
- Fatos só com prova no documento original. O que não estiver comprovado leva `[verificar]`.
