# AGENTS.md — mnrn-wiki

Knowledge wiki about the **Movimento Nova Raposo, NÃO! (MNRN)**, a social movement opposing the 30-year private concession of Rodovia Raposo Tavares (SP-270 + SP-280 + SP-029) in São Paulo. Follows the Andrej Karpathy "LLM Wiki" pattern: short interlinked pages connected by `[[wikilinks]]`, built from primary sources in `raw/`.

This is primarily a **documentation repository**: `raw/` + `mnrn/` are Markdown/PDF content written in Brazilian Portuguese (pt-BR). A small `uv`-managed Python environment runs the ingestion/analysis scripts in `scripts/`. Git repo on branch `main` (remote `Yvyra/mnrn-wiki`, SSH via alias `github.com-yvyra`).

`contexto_mnrn_wiki.md` is the operational playbook of this project — read it before doing any ingestion work. This file distills it; on conflict, `contexto_mnrn_wiki.md` wins.

## Repository Structure

```
raw/              Immutable primary sources (PDFs, press clippings). Never modified.
  descartes/      Quarantine for unreadable files
mnrn/             Markdown pages maintained by the AI agent
  index.md        Master index: ingested sources + page directory
  log.md          Append-only operations log (one entry per ingestion session)
  linha-tempo.md  Chronology of events
  noticias-relacionadas.md  Press coverage registry
dados/
  extraidos/      Text extracted from raw/ by scripts/extrair_txt.py (manifesto.json maps each file to its source)
  contrato/       Data behind the contract pages: anchors, reports, km corrections, geo, fichas/, tabelas/, termos/
  artesp/         ARTESP package monitoring (README.md, pacotes.json, inventories)
  dossie/         Derived products: dossier, infographics, draw.io diagrams
scripts/          Python ingestion/analysis scripts (run with `uv run`)
README.md              setup & local preview instructions (Quartz, uv)
contexto_mnrn_wiki.md   Operational playbook (rules, flow, formats)
mapa_mental_mnrn.md     Mermaid mindmaps of the "auction postponement" analysis
pyproject.toml          uv manifest (Python deps); .python-version pins CPython 3.14.7
.gitignore              ignores .venv/, secrets, caches
.codewhale/             Agent tool state — ignore, never edit
```

Exception to "sources at the root of `raw/`": ARTESP packages downloaded by `scripts/artesp_pacotes.py` sit in `raw/artesp/<package>/<publication date>/` (RAR, SHA-256 manifest, extracted PDFs). `raw/` is git-ignored.

Content subdirectories: `mnrn/contrato/` (full text of Contract 0548/ARTESP/2025 and related documents — generated, see "Contract Pages"), `mnrn/legislacao/` (analyses of laws) and `mnrn/assets/grafos/` (interactive `.htm` graphs). `mnrn/projetos/` (bill analyses) does not exist yet — create it with the first bill analysis.

## Core Rules (non-negotiable)

- Never modify anything in `raw/`. If a file is unreadable, move it to `raw/descartes/`.
- Page filenames: lowercase, hyphen-separated (`impactos-ambientais.md`).
- Write wiki content in clear, direct pt-BR unless told otherwise.
- When you cannot categorize something, ask the user.
- The wiki has three analytical axes (Eixos): (1) Meio Ambiente, (2) Habitação e Urbanismo, (3) Patrimônio Público/Interesses Difusos. A source touching multiple axes gets one page per axis, cross-linked. Analysis should use Legística and Avaliação de Impacto Legislativo (AIL) ex-ante/ex-post methods.

## Ingestion Workflow

Triggered when the user adds a file to `raw/` or provides a URL of an official legislative portal. Steps, in order:

1. Read the whole source (OCR if it is a scanned PDF).
2. Map citations to other norms; follow each citation to reasonable depth (avoid infinite loops).
3. Track the validity of each cited norm on official portals: Prefeitura de SP (https://legislacao.prefeitura.sp.gov.br/), ALESP (https://www.al.sp.gov.br/norma/pesquisa), Planalto (https://legislacao.presidencia.gov.br/). Adapt portals for other jurisdictions.
4. Create the summary page. Current law → `mnrn/legislacao/`; bill → `mnrn/projetos/`.
5. Apply AIL and axis bifurcation.
6. Create or update one concept page per important entity.
7. Generate a Mermaid diagram at the end of the analysis. For dense normative webs, also generate an interactive d3blocks graph — save as `mnrn/assets/grafos/<page-name>.htm` (extension `.htm`, NOT `.html` — Quartz strips `.html` from files in its content folder `mnrn/`, breaking the embed) and embed via `<iframe src="assets/grafos/<page-name>.htm" width="100%" height="600px" frameborder="0">` (adjust `../` for page depth). Do not use other-language code blocks (e.g. Cypher) as visualization.
8. Update the four registry files: `mnrn/index.md`, `mnrn/log.md`, `mnrn/linha-tempo.md`, `mnrn/noticias-relacionadas.md`.

## Page Format

Every page follows this template:

```markdown
# Título da Página

**Resumo**: One or two sentences describing this page.

**Fontes**: raw/ files this page draws from.

**Última atualização**: Date.

---

Content. Clear headings, short paragraphs. Link concepts with [[wikilinks]].

## Páginas relacionadas

- [[related-concept-1]]
```

For legislative analyses (laws and bills), add these sections:

```markdown
## Identificação          (Número, Autoria, Status, Instância)
## O que propõe           (accessible synthesis of the normative text)
## Pontos de atenção ou lacunas  (provisions that weaken the study's goal, loopholes)
## Atores envolvidos      (authors, rapporteurs, supporting/opposing entities)
```

## Citation Rules

- Every factual claim cites its source inline: `(fonte: nome-do-arquivo.pdf)`.
- For legislative portals, link directly to the Article/Paragraph/Inciso in the consulted HTML.
- If two sources disagree, record the contradiction explicitly on the page.
- Claims without documentary support in `raw/` get marked `[verificar]`.

## Answering Questions

1. Read `mnrn/index.md` to find relevant pages.
2. Read those pages and synthesize the answer.
3. Cite the specific wiki pages used.
4. If the answer is not in the wiki, say so clearly.
5. If the answer is valuable, offer to save it as a new page.

## Wiki Audit (the project's "lint")

When the user asks for a wiki audit, report a numbered list with a suggested fix for each finding:

- Contradictions between pages
- Orphan pages (no inbound links)
- Concepts referenced but lacking their own page
- Claims possibly outdated by a newer source
- Pages that deviate from the standard format

## Python Environment & Tooling

Wiki content has no test suite; the site build is under "Quartz Site" below. An isolated `uv` environment is provided for data/document scripts, pinned to CPython 3.14.7 via `.python-version`.

- Sync/install: `uv sync`
- Run a script: `uv run python scripts/<name>.py`
- Add a dependency: `uv add <package>` (commit `pyproject.toml` + `uv.lock`)
- Dependencies: see `pyproject.toml`.

Verification for this repo means: format-check edited pages against the templates above, confirm the four registry files were updated, and run `uv run python scripts/auditar_wiki.py` to list `[[wikilinks]]` with no target page (it searches every `.md` under `mnrn/`, subfolders included).

## Quartz Site (build & preview)

The site is built with Quartz v5, integrated in-repo (`quartz/` code, `quartz.config.yaml`). Content source is `mnrn/` — do not create a `content/` dir.

- Install deps (once): `npm install`
- Build static site: `npx quartz build -d mnrn` → output `public/` (git-ignored)
- Live preview: `npx quartz build -d mnrn --serve` → http://localhost:8080
- `baseUrl` is `yvyra.github.io/mnrn-wiki`; `public/` and `node_modules/` are git-ignored.
- Deploy: every push to `main` runs `.github/workflows/deploy.yml` (build + GitHub Pages). Pages source must be set to "GitHub Actions" in the repo settings (admin only).
- Build-time text transforms live in `mnrn-transforms.ts` (registered in `quartz.ts`): they escape currency `$` (`R$`, `US$`) and strip `raw/` folder prefixes from the HTML. Write `R$` and `raw/...` normally in Markdown — do not escape or remove them by hand. The `latex` plugin is disabled, but `obsidian-flavored-markdown` still parses `$...$` as math; it has no option to turn that off.

- "← Voltar" button and scroll restoration: `SCRIPT_VOLTAR` in `mnrn-transforms.ts` (via `externalResources`) and `.mnrn-voltar` in `quartz/styles/custom.scss`.
- Contract pages (`termos_do_contrato: true` in the frontmatter) get a link on every defined term at build time (`mnrn-transforms.ts`; data in `dados/contrato/termos.json`). Do not link terms in the `.md`.
- Test build without touching `public/`: `npx quartz build -d mnrn -o "$TEMP/mnrn-<topic>"`.

`mnrn/log.md` and `mnrn/grandes-arquivos-pendentes.md` are excluded from the site via `ignorePatterns` in `quartz.config.yaml` (not just git-ignored).

## Contract Pages (generated)

`mnrn/contrato/*` holds the full text of Contract 0548/ARTESP/2025 (Nova Raposo lot), its annexes and appendices, the cadastro and tables, and the nine documents of the ARTESP "Termo e Esclarecimentos" package. `mnrn/trechos-km-do-contrato.md` is the km survey page. Plan, decisions and pending items: `plano_contrato_integral.md`.

Scripts (run with `uv run python -X utf8 scripts/<name>.py`):

- `contrato_para_md.py <docs>` — annexes and appendices of text, plus the main contract (writes `dados/contrato/ancoras.json`).
- `contrato_fichas.py todos` — Appendix A.1 (OAE/OAC cadastro, 9 pages + index) and Appendix B (passivos): one ficha per work.
- `contrato_tabelas_dados.py` — Appendix A.2 (interferências) and Appendix E (acessos).
- `termos_para_md.py` — the nine PDFs of the "Termo e Esclarecimentos" package (OCR cache in `dados/contrato/termos/ocr/`).
- `contrato_camadas_externas.py` — OSM and DER-SP reference layers (needs network; cached).
- `contrato_km.py` + `contrato_mapas.py` — km to coordinate (calibration over OSM, error margin), maps in `mnrn/assets/contrato/mapas/`, `trechos-km-do-contrato.md`, `mapas-tabelas.json`. Manual km fixes: `dados/contrato/correcoes-km.json`.
- `contrato_links.py` — cross-reference links and `mnrn/contrato/referencias-sem-link.md` (signature mandatory × optional).
- `contrato_verificar.py` — completeness (≥ 99.5%) and broken anchors/headings across all contract pages and the analysis pages that link to them.
- `contrato_checksums.py` — SHA-256 comparison of the zip with the ARTESP RAR; `artesp_pacotes.py` — list, monitor, download, extract and register ARTESP packages.

Generation order: `contrato_para_md.py <all docs>` → `contrato_fichas.py todos` → `contrato_tabelas_dados.py` → `termos_para_md.py` → `contrato_mapas.py` → `contrato_para_md.py <all docs>` again if `dados/contrato/mapas-tabelas.json` changed → `contrato_links.py` → `contrato_verificar.py` → `npx quartz build -d mnrn`. A second run must change nothing. The linker only edits the pages of `contrato_para_md.py`; it reads the anchors of fichas, tabelas and termos only as link targets.

ARTESP monitoring: `dados/artesp/README.md` (commands `listar`, `monitorar`, `baixar`, `extrair`, `registrar`, `inventariar`). Run `monitorar` to detect changes in the CKAN resources before a new ingestion.

Rules: facts only with proof in the original documents; what is unproved gets `[verificar]`; external data (OSM, DER) never corrects the contract.

Personal data: published pages omit personal identifiers of signatories (CPF, RG, personal e-mail, mobile phone, bank account and branch), replaced by markers such as `[CPF omitido]`. Names, positions, company names, CNPJ and institutional e-mails stay. Each page with omissions says so in its header note, with the link to the original ARTESP package. The masking is `mascarar()` in `contrato_para_md.py`; `contrato_verificar.py` discounts the same items from the completeness count. Do not unmask by hand.

## Tips for AI Agents

- **Path drift**: older entries in `mnrn/log.md` reference `raw/fila/` and `wiki/`, which no longer exist — sources sit at the `raw/` root and pages in `mnrn/`. Trust `Get-ChildItem raw` over historical log entries.
- **Filenames in `raw/` contain spaces and accented characters** (e.g. `2024 09 NFMA D06b_LOTE 1 - Anexo 04 - Estrutura Tarif†ria.pdf`). Always quote paths in shell commands.
- **Huge PDFs**: process large documents (over ~10 MB) one per session, reading by page ranges. `mnrn/grandes-arquivos-pendentes.md` tracks what remains unprocessed, with priority order and per-file strategies — consult it before starting a new ingestion.
- **Wikilink targets are kebab-case filenames** (`[[impactos-ambientais]]` → `mnrn/impactos-ambientais.md`). A link whose target has no matching file is an audit finding.
- **Wikilink with alias syntax** is used: `[[movimento-de-resistencia|MNRN]]`.
- **`mnrn/log.md` is append-only**: add a new dated entry at the top; never rewrite history.
- **Planned skills** (`ingestao-wiki-legislativo`, `pesquisa-legislacao`, `gerador-diagrama-drawio`, `gerador-mapa-interativo-d3blocks`) are described in `contexto_mnrn_wiki.md` but not yet present as `.claude/skills/*/SKILL.md` files. Follow the playbook's prose flow directly until they exist.
- **Dates** in pages use `YYYY-MM-DD`; registry tables use `YYYY-MM-DD` for ingestion dates.
- **Shell**: this machine runs Windows, and PowerShell is the default shell. Match the syntax to the tool you call: PowerShell syntax for the PowerShell tool, POSIX syntax for the Bash tool.
- **PyMuPDF**: use `import pymupdf`, not `import fitz` — the `fitz` alias is deprecated and warns on 1.28+.
- **Contract pages are script output**: never edit `mnrn/contrato/*` or `mnrn/trechos-km-do-contrato.md` by hand. Fix the script and generate again. See "Contract Pages (generated)".
- **Keep scripts out of `raw/` and `mnrn/`**: automation lives in `scripts/`; `raw/` stays source-only and `mnrn/` stays content-only.
