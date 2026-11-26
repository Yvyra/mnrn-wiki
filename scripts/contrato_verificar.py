"""Verifica as páginas geradas do contrato (plano_contrato_integral.md, seção Verificação).

1. Completude: fração das palavras do .txt de referência (dados/extraidos) presentes no .md.
   Conta com multiplicidade. Tira do .txt os rodapés e cabeçalhos repetidos, que o .md não tem.
2. Âncoras: todo link [[pagina#^id]] aponta para um ^id que existe na página de destino;
   todo link [[pagina#Heading]] aponta para um heading único da página (compara o slug do Quartz).
3. Tamanho de cada página.

Uso: uv run python -X utf8 scripts/contrato_verificar.py [slug ...]
Grava dados/contrato/verificacao.md e sai com código 1 se algo falhar.
"""
from __future__ import annotations

import collections
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from contrato_para_md import DADOS, DOCS, RAIZ, RODAPES, SAIDA_MD, mascarar  # noqa: E402

TXT = RAIZ / "dados" / "extraidos" / "Lote 34 - Contrato, Anexos e Apêndices"
META = 0.995
# Páginas de análise fora de mnrn/contrato/ que apontam para âncoras e headings das páginas geradas.
ANALISE = ["trechos-km-do-contrato", "termo-e-esclarecimentos-artesp", "quilometragem-contrato-e-der", "contrato-concessao-nova-raposo"]
RE_PAL = re.compile(r"[^\W_]+", re.UNICODE)
RE_LINK = re.compile(r"\[\[([^\[\]|#\\]*)#\^([^\]|\\]+)(?:\\?\|[^\]]*)?\]\]")
RE_LINK_H = re.compile(r"\[\[([^\[\]|#\\]*)#(?!\^)([^\]|\\]+)(?:\\?\|[^\]]*)?\]\]")   # [[slug#Heading|rótulo]]
RE_HEAD = re.compile(r"^#{1,6}\s+(.+?)\s*$", re.M)


def slug_heading(t: str) -> str:
    """Slug do heading como o github-slugger do Quartz: minúsculas, sem pontuação, espaços viram hífen."""
    t = unicodedata.normalize("NFC", t).lower()
    t = re.sub(r"[^\w\- ]", "", t, flags=re.UNICODE)
    return t.replace(" ", "-")


RE_ANC = re.compile(r"(?:^|\s)\^([A-Za-z0-9-]+)$", re.M)   # inclui a âncora em linha própria (^pg51)


def palavras(t: str) -> collections.Counter:
    t = unicodedata.normalize("NFC", t).casefold()
    return collections.Counter(RE_PAL.findall(t))


def texto_md(md: str) -> str:
    corpo = md.split("\n---\n", 2)[-1]                        # pula frontmatter e cabeçalho
    corpo = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", corpo)  # rótulo dos wikilinks
    corpo = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", corpo)       # rótulo dos links
    corpo = RE_ANC.sub("", corpo)
    corpo = re.sub(r"^pg\. \d+$", "", corpo, flags=re.M)   # marcador de página
    return corpo


OMITIDOS: dict = {}


def texto_txt(arquivo: str) -> str:
    linhas = (TXT / (Path(arquivo).stem + ".txt")).read_text(encoding="utf-8").splitlines()
    txt, n = mascarar("\n".join(l for l in linhas if not any(rx.match(l.strip()) for rx in RODAPES)))
    OMITIDOS[Path(arquivo).stem] = n   # dados pessoais omitidos nas páginas: descontados da referência
    return txt


def main() -> None:
    slugs = sys.argv[1:] or [d["slug"] for d in DOCS.values() if (SAIDA_MD / f"{d['slug']}.md").exists()]
    por_slug = {d["slug"]: d for d in DOCS.values()}
    paginas = {p.stem: p.read_text(encoding="utf-8") for p in SAIDA_MD.glob("*.md")}
    n_contrato = len(paginas)
    for a in ANALISE:   # origem dos links; todas as páginas de mnrn/contrato/ já estão em `paginas`
        f = SAIDA_MD.parent / f"{a}.md"
        if f.exists():
            paginas[a] = f.read_text(encoding="utf-8")
    ids = {s: set(RE_ANC.findall(t)) for s, t in paginas.items()}
    out, falhou = ["# Verificação das páginas do contrato", ""], False
    out += ["| Página | Tamanho | Palavras no .txt | Presentes no .md | Completude |", "|---|---|---|---|---|"]
    faltas = {}
    for s in slugs:
        md = paginas[s]
        ref, got = palavras(texto_txt(por_slug[s]["arquivo"])), palavras(texto_md(md))
        rel = DADOS / f"relatorio-{s}.txt"
        if rel.exists():   # cabeçalhos de tabela repetidos a cada página, descartados ao unir a tabela
            for l in rel.read_text(encoding="utf-8").splitlines():
                if l.startswith("cabeçalho repetido descartado"):
                    ref.subtract(palavras(l.split("): ", 1)[1]))
                elif l.startswith("número de página descartado: "):
                    ref.subtract(palavras(l.split(": ", 1)[1]))
                elif l.startswith("token colado descartado: "):   # "artes1": o sobrescrito virou nota de rodapé ou <sup>
                    ref.subtract(palavras(l.split(": ", 1)[1]))
            ref = collections.Counter({w: c for w, c in ref.items() if c > 0})
        tot = sum(ref.values())
        ok = sum(min(c, got[w]) for w, c in ref.items())
        frac = ok / tot if tot else 1
        falhou |= frac < META
        faltas[s] = sorted(((w, c - got[w]) for w, c in ref.items() if c > got[w]), key=lambda x: -x[1])
        out.append(f"| {s} | {len(md.encode('utf-8')) // 1024} KB | {tot} | {ok} | {frac:.2%} |")
    out += ["", "## Palavras do .txt que faltam no .md (as 40 mais frequentes)", ""]
    for s, f in faltas.items():
        out.append(f"- {s}: " + ", ".join(f"{w} ({n})" for w, n in f[:40]) if f else f"- {s}: nenhuma")
    quebrados = []
    for s, t in paginas.items():
        for alvo, aid in RE_LINK.findall(t):
            alvo = alvo or s
            if aid not in ids.get(alvo, set()):
                quebrados.append(f"{s} -> {alvo}#^{aid}")
    heads = {s: collections.Counter(slug_heading(h) for h in RE_HEAD.findall(t.replace("\\*", "").replace("\\[", "[").replace("\\]", "]")))
             for s, t in paginas.items()}
    for s, t in paginas.items():
        for alvo, h in RE_LINK_H.findall(t):
            alvo = alvo or s
            n = heads.get(alvo, {}).get(slug_heading(h), 0)
            if n != 1:
                quebrados.append(f"{s} -> {alvo}#{h} ({'heading não existe' if n == 0 else 'heading duplicado'})")
    falhou |= bool(quebrados)
    out += ["", f"## Âncoras e headings quebrados: {len(quebrados)}", "",
            f"Páginas conferidas: {n_contrato} de mnrn/contrato/ e {len(paginas) - n_contrato} páginas de análise ({', '.join(a for a in ANALISE if a in paginas)}).", ""] + [f"- {q}" for q in quebrados[:200]]
    (DADOS / "verificacao.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(out[2:3 + len(slugs) + 1]))
    print(f"âncoras/headings quebrados: {len(quebrados)}")
    sys.exit(1 if falhou else 0)


if __name__ == "__main__":
    main()
