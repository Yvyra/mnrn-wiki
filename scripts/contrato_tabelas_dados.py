"""Converte as tabelas de dados dos Apêndices A.2 (interferências) e E (acessos) em páginas Markdown.

Etapa 3 do plano (plano_contrato_integral.md). As páginas geradas são saída de script: não edite à mão.

- Lê os PDFs direto do zip em raw/ (ler_pdf de contrato_para_md.py).
- Texto de cada célula: get_text recortado na célula do find_tables (preserva o "_" de "SPM_280").
- Tabelas divididas por rodovia (## SP-270, ## SP-280...). Marcador "pg. N ^pgN" a cada página do PDF;
  a tabela recomeça depois do marcador, com o cabeçalho.
- Grava pontos georreferenciados (formato comum entre agentes) em dados/contrato/tabelas/<slug>-pontos.json.
- Grava âncoras em dados/contrato/tabelas/ancoras-<slug>.json (não toca em dados/contrato/ancoras.json).
- Verifica completude contra o .txt de referência e grava dados/contrato/tabelas/relatorio-tabelas-dados.md.

Uso:
    uv run python -X utf8 scripts/contrato_tabelas_dados.py            # a2 e e
    uv run python -X utf8 scripts/contrato_tabelas_dados.py e
    uv run python -X utf8 scripts/contrato_tabelas_dados.py a2 --reusar   # reaproveita extracao-*.json
Ordem de geração: contrato_para_md.py <docs> -> contrato_tabelas_dados.py -> contrato_links.py -> contrato_verificar.py -> build.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from datetime import date
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).parent))
from contrato_para_md import (DADOS, RAIZ, RODAPES, SAIDA_MD, escapar_md, ler_fontes, ler_pdf,  # noqa: E402
                              linhas_da_pagina, nfc, tabela_md)
from contrato_verificar import RE_ANC, RE_LINK, TXT, palavras, texto_md  # noqa: E402

SAIDA = DADOS / "tabelas"
BT = chr(96)
FAIXAS = {"SP-270": (10.940, 34.065), "SP-280": (13.29, 54.14), "SP-029": (32.58, 43.70)}   # Anexo 2 (trechos)
CABEC_PAGINA = re.compile(r"^Apêndice [A-Z](?:\.\d)? [–-] Lote Nova Raposo(?: Folha \d+ de \d+)?$")

DOCS = {
    "a2": {
        "arquivo": "Apêndice A.2 - INTERFERÊNCIAS.pdf",
        "base": "apendice-a2",
        "indice": "apendice-a2-interferencias",
        "titulo": "Apêndice A.2 – Interferências",
        "colunas": 16,
        "prefixo_id": "a2",
        "o_que": "interferências",
        # grupo (rótulo do original) -> slug da página; grupos fora do dict: erro
        "paginas": {
            "SP-270": "apendice-a2-sp-270",
            "SP-280": "apendice-a2-sp-280",
            "SP 029": "apendice-a2-sp-029",
            "Municipal": "apendice-a2-municipal",
            "MARG SPM_270_1": "apendice-a2-marginais",
            "MARG SPM_270_2": "apendice-a2-marginais",
            "MARG SPM_280 D": "apendice-a2-marginais",
            "MARG SPM_280 E": "apendice-a2-marginais",
        },
        "titulos_paginas": {
            "apendice-a2-sp-270": "Apêndice A.2 – Interferências: SP-270",
            "apendice-a2-sp-280": "Apêndice A.2 – Interferências: SP-280",
            "apendice-a2-sp-029": "Apêndice A.2 – Interferências: SP-029",
            "apendice-a2-municipal": "Apêndice A.2 – Interferências: Municipal",
            "apendice-a2-marginais": "Apêndice A.2 – Interferências: marginais (MARG SPM)",
        },
        "resumo_indice": ("Texto integral do Apêndice A.2 do contrato de concessão: tabela de interferências "
                          "(ocupações da faixa de domínio, como postes, redes e torres) com km, tipo, material, status "
                          "e coordenadas. A tabela tem {n} linhas e está dividida por rodovia em {np} páginas do wiki."),
    },
    "e": {
        "arquivo": "Apêndice E - ACESSOS.pdf",
        "base": "apendice-e",
        "indice": "apendice-e-acessos",
        "titulo": "Apêndice E – Acessos",
        "colunas": 7,
        "prefixo_id": "e",
        "o_que": "acessos",
        "paginas": {g: "apendice-e-acessos" for g in
                    ("Municipal", "SP 029", "SP-270", "SP-280", "MARG SPM_270_1", "MARG SPM_280 E")},
        "titulos_paginas": {"apendice-e-acessos": "Apêndice E – Acessos"},
        "resumo_indice": ("Texto integral do Apêndice E do contrato de concessão: tabela de acessos ao sistema rodoviário "
                          "com rodovia, km, pista, tipo de uso e coordenadas. A tabela tem {n} linhas, divididas por "
                          "rodovia em seções da página."),
    },
}


# ---------------------------------------------------------------- extração
RE_NUM = re.compile(r"-?\d+(?:[.,]\d+)?")


def texto_celula(p: pymupdf.Page, r: pymupdf.Rect) -> str:
    return nfc(" ".join(p.get_text("text", clip=r).split()))


def extrair(cfg: dict, avisos: list[str]) -> dict:
    """Devolve {"cabecalho": [...], "linhas": [{"pag": n, "i": k, "c": [células]}], "paginas_sem_tabela": [...]}."""
    doc = pymupdf.open(stream=ler_pdf(cfg["arquivo"]), filetype="pdf")
    ncol = cfg["colunas"]
    cab_por_pag: dict[int, list[str]] = {}
    linhas = []
    for p in doc:
        n = p.number + 1
        tabs = p.find_tables().tables
        if not tabs:
            continue
        if len(tabs) != 1:
            avisos.append(f"p.{n}: {len(tabs)} tabelas encontradas (esperada 1)")
        k, topo_dados, colunas = 0, None, None
        for t in tabs:
            for r in t.rows:
                cels = [pymupdf.Rect(c) for c in r.cells if c]
                tx = [(c, texto_celula(p, c)) for c in cels]
                tx = [(c, s) for c, s in tx if s or c.width >= 8]   # descarta as "fitas" vazias da grade
                eh_dado = (len(tx) == ncol and RE_NUM.fullmatch(tx[-1][1]) is not None
                           and RE_NUM.fullmatch(tx[-2][1]) is not None and RE_NUM.fullmatch(tx[-3][1]) is not None)
                if not eh_dado:
                    if len(tx) > 1 or (tx and tx[0][1]):
                        if not (tx and any(s in ("RODOVIA", "INICIAL", "KM", "TIPO DE") or s.isupper() for _, s in tx)):
                            avisos.append(f"p.{n}: linha fora do padrão (nem cabeçalho nem dado): {[s for _, s in tx][:8]}")
                    continue
                if topo_dados is None:
                    topo_dados, colunas = r.bbox[1], [c for c, _ in tx]
                k += 1
                linhas.append({"pag": n, "i": k, "c": [s for _, s in tx]})
            if colunas:
                # cabeçalho: palavras acima da primeira linha de dados, por coluna (centro x)
                ws = p.get_text("words", clip=pymupdf.Rect(t.bbox[0], t.bbox[1], t.bbox[2], topo_dados))
                nomes: list[list] = [[] for _ in colunas]
                for w in ws:
                    cx = (w[0] + w[2]) / 2
                    j = next((j for j, c in enumerate(colunas) if c.x0 - 1 <= cx <= c.x1 + 1), None)
                    if j is None:
                        j = min(range(len(colunas)), key=lambda j: abs((colunas[j].x0 + colunas[j].x1) / 2 - cx))
                        avisos.append(f"p.{n}: palavra de cabeçalho '{w[4]}' fora das colunas, atribuída à coluna {j + 1}")
                    nomes[j].append((round(w[1]), w[0], w[4]))
                cab_por_pag[n] = [nfc(" ".join(x[2] for x in sorted(c))) for c in nomes]
        if k == 0:
            avisos.append(f"p.{n}: tabela sem linhas de dados")
    cabs = collections.Counter(tuple(v) for v in cab_por_pag.values())
    cab = list(cabs.most_common(1)[0][0])
    for n, v in cab_por_pag.items():
        if v != cab:
            avisos.append(f"p.{n}: cabeçalho diferente do mais comum: {v}")
    return {"cabecalho": cab, "paginas": doc.page_count, "linhas": linhas}


def texto_txt(arquivo: str) -> str:
    """Como contrato_verificar.texto_txt, mas colapsa espaços duplos antes de testar os rodapés
    (no .txt do A.2 o rodapé da ARTESP vem com espaços duplos e não casaria com RODAPES)."""
    linhas = (TXT / (Path(arquivo).stem + ".txt")).read_text(encoding="utf-8").splitlines()
    out = []
    for l in linhas:
        n = re.sub(r"\s+", " ", l).strip()
        if not (any(rx.match(n) for rx in RODAPES) or CABEC_PAGINA.match(n) or re.match(r"^Folhas? \d+ de \d+$", n)):
            out.append(l)
    return "\n".join(out)


# ---------------------------------------------------------------- páginas
def cabecalho_pagina(fonte: dict, titulo: str, resumo: str, npaginas: int, extra: str = "") -> list[str]:
    origem = f"[{fonte['arquivo']}]({fonte['artesp_pdf']})" if fonte.get("artesp_pdf") else f"{BT}{fonte['raw']}{BT}"
    confere = (f" Arquivo idêntico ao do pacote publicado pela ARTESP ([{fonte['artesp_recurso']}]({fonte['artesp_conjunto']}); "
               f"SHA-256 conferido em {fonte['conferido_em']}).") if fonte.get("artesp_confere") else ""
    return [
        "---", f'title: "{titulo}"', "termos_do_contrato: true", "---", "",
        f"# {titulo}", "",
        f"**Resumo**: {resumo}", "",
        f"**Fontes**: {origem}, {npaginas} páginas, SHA-256 {BT}{fonte['sha256'][:16]}…{BT}.{confere}", "",
        f"**Última atualização**: {date.today().isoformat()}", "",
        "> [!note] Texto integral reproduzido do documento oficial; não editar à mão",
        f"> Página gerada por {BT}scripts/contrato_tabelas_dados.py{BT}. Cabeçalhos e rodapés repetidos foram removidos. "
        "Os marcadores \"pg. N\" indicam a página do PDF em que as linhas seguintes aparecem; a tabela recomeça, com o cabeçalho, "
        "depois de cada marcador. Análises ficam em páginas próprias, como [[contrato-concessao-nova-raposo]]." + extra,
        "", "---", "",
    ]


def capa(cfg: dict) -> list[str]:
    """Texto da página 1 (capa), parágrafos separados por vãos verticais; linhas do mesmo parágrafo com quebra."""
    doc = pymupdf.open(stream=ler_pdf(cfg["arquivo"]), filetype="pdf")
    p = doc[0]
    lins = [l for l in linhas_da_pagina(p, [])
            if not any(rx.match(l.texto) for rx in RODAPES) and not CABEC_PAGINA.match(l.texto)]
    grupos: list[list] = []
    for l in lins:
        if grupos and l.y - grupos[-1][-1].y < 20:
            grupos[-1].append(l)
        else:
            grupos.append([l])
    return ["\\\n".join(escapar_md(l.texto) for l in g) + "\n" for g in grupos]


def num(s: str) -> float | None:
    s = s.strip()
    if not RE_NUM.fullmatch(s):
        return None
    return float(s.replace(",", "."))


def rodovia_h2(rotulo: str) -> str:
    return "SP-029" if rotulo == "SP 029" else rotulo


def rodovia_ponto(rotulo: str) -> str:
    return "SP-029" if rotulo == "SP 029" else rotulo   # SP-270/280/029 normalizados; Municipal e MARG SPM: rótulo do original


def fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def tabela_da_pagina(cab: list[str], linhas: list[dict]) -> str:
    md = tabela_md([[c.capitalize() if c.isupper() else c for c in cab]] + [r["c"] for r in linhas], cabecalho=True)
    return md.replace(r"| \-", "| -")   # "-23,6" e "-" no começo da célula não precisam de escape


def rotulo_ponto(cfg: dict, c: list[str]) -> str:
    if cfg["prefixo_id"] == "a2":
        partes = [c[6] + (" " + c[7] if c[7] not in ("-", "") else ""), c[3], c[4]]
        return "; ".join(x for x in partes if x and x != "-")[:80]
    return f"{c[3]}; pista {c[2]}"


def gerar(chave: str, reusar: bool, fontes: dict, relatorio: list[str]) -> dict:
    cfg = DOCS[chave]
    cache = SAIDA / f"extracao-{cfg['base']}.json"
    avisos: list[str] = []
    if reusar and cache.exists():
        ext = json.loads(cache.read_text(encoding="utf-8"))
    else:
        ext = extrair(cfg, avisos)
        cache.write_text(json.dumps(ext, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    cab, linhas = ext["cabecalho"], ext["linhas"]
    fonte = fontes[nfc(cfg["arquivo"])]
    ncol = cfg["colunas"]

    # grupos por rodovia, na ordem do documento (cada grupo deve ser contíguo)
    ordem: list[str] = []
    ult = None
    for r in linhas:
        g = r["c"][0]
        if g not in cfg["paginas"]:
            raise SystemExit(f"grupo de rodovia inesperado: {g!r} (p.{r['pag']})")
        if g != ult:
            if g in ordem:
                avisos.append(f"grupo {g!r} reaparece na p.{r['pag']} (não contíguo)")
            else:
                ordem.append(g)
            ult = g
    por_grupo = {g: [r for r in linhas if r["c"][0] == g] for g in ordem}

    # páginas do wiki: slug -> lista de grupos
    por_slug: dict[str, list[str]] = collections.defaultdict(list)
    for g in ordem:
        por_slug[cfg["paginas"][g]].append(g)

    resumo_g = {}
    for g, rs in por_grupo.items():
        kms = [num(r["c"][1]) for r in rs if num(r["c"][1]) is not None]
        kmf = [num(r["c"][2]) for r in rs] if cfg["prefixo_id"] == "a2" else []
        resumo_g[g] = {"n": len(rs), "pag": (rs[0]["pag"], rs[-1]["pag"]),
                       "km": (min(kms), max(kms + [x for x in kmf if x is not None])) if kms else None}

    paginas_md: dict[str, str] = {}
    ancoras: dict[str, dict] = {}
    pontos: dict[str, list] = collections.defaultdict(list)
    sem_km, fora_faixa, sem_coord = [], [], []

    def bloco_grupos(slug: str, grupos: list[str], com_h2: bool) -> tuple[list[str], dict]:
        md, anc, tit = [], {}, {}
        ult_pag = None
        for g in grupos:
            rs = por_grupo[g]
            info = resumo_g[g]
            h2 = rodovia_h2(g)
            if com_h2:
                md += [f"## {h2}", ""]
                tit[slug_h(h2)] = h2
                nota = f"{fmt(info['n'])} linhas, páginas {info['pag'][0]} a {info['pag'][1]} do PDF (contagem do script)."
                if g == "SP 029":
                    nota += " O original grafa \"SP 029\"."
                md += [nota, ""]
            for pag, grupo_pag in itertools_groupby(rs):
                if pag != ult_pag:
                    md += [f"pg. {pag} ^pg{pag}", ""]
                    anc[f"pg{pag}"] = f"pg. {pag}"
                    ult_pag = pag
                md += [tabela_da_pagina(cab, grupo_pag), ""]
        return md, {"ancoras": anc, "clausulas": {}, **({"titulos": tit} if tit else {})}

    for slug, grupos in por_slug.items():
        titulo = cfg["titulos_paginas"][slug]
        nl = sum(resumo_g[g]["n"] for g in grupos)
        if len(cfg["titulos_paginas"]) == 1:   # E: página única
            resumo = cfg["resumo_indice"].format(n=fmt(len(linhas)))
        else:
            nomes = ", ".join(rodovia_h2(g) for g in grupos)
            resumo = (f"Texto integral do Apêndice A.2 do contrato de concessão, parte da tabela de interferências: "
                      f"{nomes} ({fmt(nl)} linhas, páginas {min(resumo_g[g]['pag'][0] for g in grupos)} a "
                      f"{max(resumo_g[g]['pag'][1] for g in grupos)} do PDF). Índice do documento em [[{cfg['indice']}]].")
        com_h2 = True
        corpo = []
        anc_extra = {}
        if slug == cfg["indice"] and len(cfg["titulos_paginas"]) == 1:
            corpo += ["pg. 1 ^pg1", ""] + capa(cfg)
            anc_extra["pg1"] = "pg. 1"
        md, anc = bloco_grupos(slug, grupos, com_h2)
        anc["ancoras"].update(anc_extra)
        paginas_md[slug] = "\n".join(cabecalho_pagina(fonte, titulo, resumo, ext["paginas"]) + corpo + md).rstrip() + "\n"
        ancoras[slug] = anc

    # página de índice (A.2): capa + lista dos grupos
    if cfg["indice"] not in paginas_md:
        corpo = ["pg. 1 ^pg1", ""] + capa(cfg)
        resumo = cfg["resumo_indice"].format(n=fmt(len(linhas)), np=len(por_slug))
        corpo += ["## Tabelas por rodovia", "",
                  "> [!info] Índice gerado pelo script; não faz parte do original.",
                  f"> A tabela original tem {fmt(len(linhas))} linhas em {len(set(r['pag'] for r in linhas))} páginas do PDF "
                  f"(páginas {min(r['pag'] for r in linhas)} a {max(r['pag'] for r in linhas)}). "
                  "O texto do original grafa a rodovia como em cada linha: \"SP-270\", \"SP-280\", \"SP 029\", \"Municipal\" e "
                  "\"MARG SPM_…\" (valores da coluna Rodovia).", "",
                  "| Rodovia (coluna do original) | Linhas | Páginas do PDF | Km (menor e maior valor da coluna km) | Página do wiki |",
                  "|---|---:|---|---|---|"]
        for g in ordem:
            i = resumo_g[g]
            kmtxt = f"{i['km'][0]:.3f} a {i['km'][1]:.3f}".replace(".", ",") if i["km"] else ""
            corpo.append(f"| {escapar_md(g)} | {fmt(i['n'])} | {i['pag'][0]} a {i['pag'][1]} | {kmtxt} | [[{cfg['paginas'][g]}]] |")
        corpo += ["", "## Colunas da tabela", ""] + [f"- {c}" for c in cab] + [""]
        paginas_md[cfg["indice"]] = "\n".join(cabecalho_pagina(fonte, cfg["titulo"], resumo, ext["paginas"]) + corpo).rstrip() + "\n"
        ancoras[cfg["indice"]] = {"ancoras": {"pg1": "pg. 1"}, "clausulas": {}}

    # pontos
    for r in linhas:
        c, g = r["c"], r["c"][0]
        slug = cfg["paginas"][g]
        km, lat, lon = num(c[1]), num(c[-3]), num(c[-2])
        if km is None:
            sem_km.append((r["pag"], g, c[1]))
            continue
        km_fim = num(c[2]) if cfg["prefixo_id"] == "a2" else None
        if km_fim is not None and km_fim == km:
            km_fim = None
        if lat is None or lon is None:
            sem_coord.append((r["pag"], g))
        rod = rodovia_ponto(g)
        if rod in FAIXAS and not (FAIXAS[rod][0] - 1e-9 <= km <= FAIXAS[rod][1] + 1e-9 and
                                  (km_fim is None or FAIXAS[rod][0] - 1e-9 <= km_fim <= FAIXAS[rod][1] + 1e-9)):
            fora_faixa.append((rod, km, km_fim, r["pag"]))
        sentido = None   # CRESCENTE/DECRESCENTE é "pista" no original; não há sentido geográfico no documento
        pontos[slug].append({"id": f"{cfg['prefixo_id']}-p{r['pag']}-{r['i']:02d}", "rodovia": rod, "km": km, "km_fim": km_fim,
                             "sentido": sentido, "lat": lat, "lon": lon, "pagina": r["pag"], "ancora": f"^pg{r['pag']}",
                             "rotulo": rotulo_ponto(cfg, c)})

    for slug, md in paginas_md.items():
        (SAIDA_MD / f"{slug}.md").write_text(md, encoding="utf-8", newline="\n")
        (SAIDA / f"ancoras-{slug}.json").write_text(json.dumps(ancoras[slug], ensure_ascii=False, indent=1) + "\n",
                                                    encoding="utf-8", newline="\n")
    for slug, pts in pontos.items():
        (SAIDA / f"{slug}-pontos.json").write_text(
            json.dumps({"fonte": slug, "gerado_por": "scripts/contrato_tabelas_dados.py", "pontos": pts}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8", newline="\n")

    # verificação
    ref = palavras(texto_txt(cfg["arquivo"]))
    got = collections.Counter()
    for slug, md in paginas_md.items():
        if slug == cfg["indice"] and len(cfg["titulos_paginas"]) > 1:
            pass   # o índice também traz a capa: conta
        got += palavras(texto_md(md))
    tot = sum(ref.values())
    ok = sum(min(c, got[w]) for w, c in ref.items())
    faltam = sorted(((w, c - got[w]) for w, c in ref.items() if c > got[w]), key=lambda x: -x[1])
    ids = {s: set(RE_ANC.findall(md)) for s, md in paginas_md.items()}
    todos_ids = {p.stem: set(RE_ANC.findall(p.read_text(encoding="utf-8"))) for p in SAIDA_MD.glob("*.md")}
    quebrados = [f"{s} -> {a}#^{i}" for s, md in paginas_md.items() for a, i in RE_LINK.findall(md)
                 if i not in todos_ids.get(a or s, set())]
    links_wiki = {m for md in paginas_md.values() for m in re.findall(r"\[\[([^\]|#]+)", md)}
    sem_pagina = sorted(x for x in links_wiki if not (SAIDA_MD / f"{x}.md").exists() and not (RAIZ / "mnrn" / f"{x}.md").exists())

    relatorio += [f"## {cfg['titulo']}", "",
                  f"- PDF: {ext['paginas']} páginas; tabela nas páginas {min(r['pag'] for r in linhas)} a {max(r['pag'] for r in linhas)}.",
                  f"- Colunas ({len(cab)}): " + " | ".join(cab),
                  f"- Linhas de dados: {fmt(len(linhas))}; páginas do wiki: {', '.join(f'{s} ({len(md) // 1024} KB)' for s, md in paginas_md.items())}.",
                  f"- Completude: {ok}/{tot} palavras = {ok / tot:.2%}" if tot else "- Completude: sem referência",
                  "- Linhas por rodovia (rótulo do original): " + "; ".join(
                      f"{g}: {resumo_g[g]['n']} (pp. {resumo_g[g]['pag'][0]}-{resumo_g[g]['pag'][1]})" for g in ordem),
                  f"- Palavras do .txt que faltam no .md: " + (", ".join(f"{w} ({n})" for w, n in faltam[:40]) if faltam else "nenhuma"),
                  f"- Âncoras quebradas: {len(quebrados)} {quebrados[:5]}; wikilinks sem página: {sem_pagina}",
                  f"- Linhas sem km numérico: {len(sem_km)} {sem_km[:5]}; sem coordenada: {len(sem_coord)}",
                  f"- Linhas fora da faixa de km do Anexo 2 (SP-270 {FAIXAS['SP-270']}, SP-280 {FAIXAS['SP-280']}, SP-029 {FAIXAS['SP-029']}): {len(fora_faixa)}"
                  + "".join(f"; {r}: {sum(1 for x in fora_faixa if x[0] == r and x[1] < FAIXAS[r][0])} abaixo, "
                            f"{sum(1 for x in fora_faixa if x[0] == r and x[1] > FAIXAS[r][1])} acima (km "
                            f"{min(x[1] for x in fora_faixa if x[0] == r):.3f} a {max(x[1] for x in fora_faixa if x[0] == r):.3f})"
                            for r in FAIXAS if any(x[0] == r for x in fora_faixa)),
                  "- Colunas com um único valor em todas as linhas: " + (
                      "; ".join(f"{cab[j]} = {vals.pop()!r}" for j, vals in
                                ((j, {r['c'][j] for r in linhas}) for j in range(ncol)) if len(vals) == 1) or "nenhuma"),
                  f"- Linhas com km final diferente do km inicial: {sum(1 for r in linhas if cfg['prefixo_id'] == 'a2' and r['c'][1] != r['c'][2])}",
                  f"- Valores de latitude {min(num(r['c'][-3]) for r in linhas):.4f} a {max(num(r['c'][-3]) for r in linhas):.4f}; "
                  f"longitude {min(num(r['c'][-2]) for r in linhas):.4f} a {max(num(r['c'][-2]) for r in linhas):.4f}.",
                  "- Intervalo de km por rodovia (menor, maior): " + "; ".join(
                      f"{g}: {resumo_g[g]['km'][0]:.3f}-{resumo_g[g]['km'][1]:.3f}" for g in ordem if resumo_g[g]["km"]),
                  "- Avisos da extração: " + (str(len(avisos)) + " " + str(avisos[:10]) if avisos else "nenhum"), ""]
    print(f"{chave}: {len(linhas)} linhas, {ok}/{tot} = {ok / tot:.2%}, âncoras quebradas {len(quebrados)}, avisos {len(avisos)}")
    return {"completude": ok / tot, "quebrados": len(quebrados), "sem_pagina": sem_pagina}


def itertools_groupby(rs: list[dict]):
    """Agrupa linhas consecutivas pela página do PDF."""
    out: list[tuple[int, list[dict]]] = []
    for r in rs:
        if out and out[-1][0] == r["pag"]:
            out[-1][1].append(r)
        else:
            out.append((r["pag"], [r]))
    return out


def slug_h(t: str) -> str:
    return re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("docs", nargs="*", default=["a2", "e"])
    ap.add_argument("--reusar", action="store_true", help="reaproveita dados/contrato/tabelas/extracao-*.json")
    a = ap.parse_args()
    SAIDA.mkdir(parents=True, exist_ok=True)
    fontes = ler_fontes()
    relatorio = ["# Relatório das tabelas de dados (Apêndices A.2 e E)", "", "Gerado por scripts/contrato_tabelas_dados.py.", ""]
    falhou = False
    for chave in a.docs:
        r = gerar(chave, a.reusar, fontes, relatorio)
        falhou |= r["completude"] < 0.995 or r["quebrados"] > 0 or bool(r["sem_pagina"])
    (SAIDA / f"relatorio-tabelas-dados{'' if a.docs == ['a2', 'e'] else '-' + '-'.join(a.docs)}.md").write_text(
        "\n".join(relatorio) + "\n", encoding="utf-8", newline="\n")
    sys.exit(1 if falhou else 0)


if __name__ == "__main__":
    main()
