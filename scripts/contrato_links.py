"""Cria os links de referência cruzada nas páginas geradas do contrato (mnrn/contrato/).

Lê as âncoras de dados/contrato/ancoras.json (gravado por contrato_para_md.py) e, como destino de link, também as de
dados/contrato/fichas/ancoras-*.json, dados/contrato/tabelas/ancoras-*.json e dados/contrato/termos/ancoras-*.json
(arquivos de contrato_fichas.py, contrato_tabelas_dados.py e termos_para_md.py; ficam separados, sem fusão no ancoras.json).
O linker só edita as páginas do ancoras.json (conversor). Não edita fichas, tabelas nem as 4 atas de esclarecimentos:
as atas citam anexos e páginas do EDITAL, não do contrato (decisão a confirmar com o usuário; veja referencias-sem-link.md).
Troca, no .md:
- "Cláusula 19.20"              -> [[contrato-0548-artesp-2025#^c19-20|Cláusula 19.20]]
- "inciso xi da Cláusula 42.1"  -> âncora do inciso (^c42-1-xi)
- "Cláusula 46.6 “ii”"          -> âncora do inciso (^c46-6-ii)
- "Cláusula Décima Nona"         -> título da cláusula
- "ANEXO 16" / "APÊNDICE D"     -> página do documento, se ela já existe
- "item 3.2 do ANEXO 5"          -> âncora do item (^i3-2), ou [[slug#texto do heading]] se o item é título
- "itens 4.1 e 4.2", "item 3.2"  -> cada número liga ao próprio documento (item sem documento indicado)
- "ANEXOS 3, 5 e 6"              -> cada número liga à página do seu anexo

No Anexo 8 e no Apêndice D, "Cláusula N" só liga com contexto explícito: "deste Acordo" (Anexo 8) ou
"deste Contrato" (Apêndice D) ligam ao próprio documento; "do Contrato de Concessão" e "do CONTRATO" ligam ao contrato.
Sem contexto, a referência fica sem link e entra no relatório.

Os termos definidos NÃO entram aqui: viram link no build do site (mnrn-transforms.ts).
Rode depois de contrato_para_md.py. Rodar duas vezes não duplica links.

Uso: uv run python -X utf8 scripts/contrato_links.py
Grava mnrn/contrato/referencias-sem-link.md (página do wiki, com a separação entre documentos de assinatura
obrigatória e facultativa), dados/contrato/referencias-nao-resolvidas.md e dados/contrato/referencias.json.
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from contrato_para_md import DADOS, ORD_DEZ, ORD_UNI, SAIDA_MD  # noqa: E402

CONTRATO = "contrato-0548-artesp-2025"
BT = chr(96)
NUM = r"\d{1,2}(?:\.\d{1,2}){0,4}"
ROM = r"[ivxlc]+"
Q = r"[\"“”']?"
UNI = "|".join(w.title() for w in ORD_UNI) + "|" + "|".join(ORD_UNI)
DEZ = "|".join(w.title() for w in ORD_DEZ) + "|" + "|".join(ORD_DEZ)
ORDINAL = rf"(?:(?:{DEZ})(?:\s+(?:{UNI}))?|(?:{UNI}))"
RE_CLAUSULA = re.compile(
    rf"(?:(?P<ali>alínea\s+{Q}(?P<l>[a-z]){Q}\s+d[oa]s?\s+)?(?P<inc>incisos?\s+{Q}(?P<r>{ROM}){Q}"
    rf"(?:\s+(?:a|e)\s+{Q}{ROM}{Q})?\s+d[ao]s?\s+))?"
    rf"(?P<kw>[Cc]láusulas?|[Ss]ubcláusulas?)\s+"
    rf"(?:(?P<ord>{ORDINAL})(?![\wáéíóúâêôãõç])|(?P<num>{NUM})(?:\s+{Q}(?P<r2>{ROM}){Q}(?=[\s,;.)]))?"
    rf"(?:,\s+inciso\s+{Q}(?P<r3>{ROM}){Q})?)"
)
RE_CONT = re.compile(rf"^(\s*(?:,|e|a|ou|e\s+seguintes\s+e|e\s+seguintes,)\s+)(?P<num>\d{{1,2}}(?:\.\d{{1,2}}){{1,4}})")
RE_DOC = re.compile(r"(?P<item>(?:item|itens|subitem)\s+(?P<it>\d{1,2}(?:\.\d{1,2}){0,4})\.?\s+d[oa]\s+)?"
                    r"(?P<tipo>ANEXO|Anexo|APÊNDICE|Apêndice)\s+(?P<id>\d{1,2}(?![\d.]*\d)|[A-I](?:\.\d)?)(?![\w.]*\w)")
RE_LINKS = re.compile(r"(\[\[[^\]]*\]\]|\[[^\]]*\]\([^)]*\)|" + BT + "[^" + BT + "]*" + BT + ")")
AMBIGUOS = re.compile(r"^(anexo-08|apendice-d)-")   # "Cláusula N" pode ser do próprio documento
# Contexto explícito depois de "Cláusula N" nos documentos ambíguos:
PRINCIPAL = re.compile(r"^\s*(?:,\s*)?(?:d[oae]|deste|neste)\s+(?:presente\s+)?(?:CONTRATO DE CONCESSÃO|Contrato de Concessão|CONTRATO\b(?!\s+DE))")
PROPRIO = {"anexo-08": re.compile(r"^\s*(?:,\s*)?(?:deste|neste|d[oa]\s+presente)\s+(?:Acordo|ACORDO)\b"),
           "apendice-d": re.compile(r"^\s*(?:,\s*)?(?:deste|neste|d[oa]\s+presente)\s+Contrato\b(?!\s+de\s+Concessão)")}
ID_DOC = r"\d{1,2}(?![\d.]*\d)|[A-I](?:\.\d)?"
# listas: "ANEXOS 3, 5 e 6", "APÊNDICES C e G"
RE_LISTA = re.compile(r"(?P<ltipo>ANEXOS|Anexos|APÊNDICES|Apêndices)\s+(?P<lids>(?:\d{1,2}|[B-DF-I](?:\.\d)?)(?![\w.]*\w)(?:\s*(?:,|e|ou)\s+(?:\d{1,2}|[A-I](?:\.\d)?)(?![\w.]*\w))*)")
# itens: "item 3.2", "itens 4.1 e 4.2", "item 3.2 do ANEXO 5", "itens 1.1 a 1.4"
RE_ITENS = re.compile(rf"(?P<ikw>itens|item|subitens|subitem)\s+(?P<ilst>{NUM}(?:\s*(?:,|e|ou|a)\s+{NUM})*)\b"
                      rf"(?P<idest>\.?\s+(?:d[oa]s?|deste|neste)\s+(?:presente\s+)?(?:(?P<itipo>ANEXO|Anexo|APÊNDICE|Apêndice)\s+(?P<iid>{ID_DOC})|(?P<iprop>ANEXO|Anexo|APÊNDICE|Apêndice)\b|(?P<ioutro>[A-ZÀ-Ý][\wÀ-ÿ]+)))?")
OUTRO_DOC = re.compile(r"^\s*(?:,\s*)?d[oa]s?\s+(?:presente\s+)?(?P<d>EDITAL|ACORDO|ANEXO|APÊNDICE|CONTRATO DE|Lei|Decreto|Termo|TERMO)")


def ordinal(txt: str) -> int:
    p = txt.upper().split()
    if p[0] in ORD_UNI:
        return ORD_UNI[p[0]]
    return ORD_DEZ[p[0]] + (ORD_UNI.get(p[1], 0) if len(p) > 1 else 0)


RE_DOC2 =re.compile(r"(?P<tipo>ANEXO|Anexo|APÊNDICE|Apêndice)\s+(?P<id>" + ID_DOC + r")(?![\w.]*\w)")
RE_TUDO = re.compile("|".join(r.pattern for r in (RE_ITENS, RE_LISTA, RE_DOC2)))
RE_PAG = re.compile(r"^pg\. (\d+) \^pg\d+$")

# Documentos de origem: a assinatura é obrigatória? (fundamentos conferidos no texto do contrato; veja gerar_pagina)
# Apêndices com várias páginas: o link aponta para a página-índice.
ALVOS_FIXOS = {("APÊNDICE", "A.1"): "apendice-a1-cadastro-oae-oac", ("APÊNDICE", "A.2"): "apendice-a2-interferencias",
               ("APÊNDICE", "B"): "apendice-b-passivos", ("APÊNDICE", "E"): "apendice-e-acessos"}
ASSINATURA = {"anexo-08-acordo-tripartite": "facultativa", "apendice-d-contrato-de-administracao-de-contas": "obrigatória"}
CATEGORIAS = {"sem-contexto": "“Cláusula N” sem indicar o documento",
              "sem-ancora": "número de cláusula sem âncora no destino",
              "item-sem-ancora": "item sem âncora no destino",
              "destino-sem-pagina": "documento de destino ainda sem página no wiki",
              "destino-inexistente": "destino não consta da lista de ANEXOS e APÊNDICES (Cláusulas 4.1 e 4.2) [verificar]"}
NUMERADOS = set(range(1, 24))
LETRAS = {"A.1", "A.2", "B", "C", "D", "E", "F", "G", "H", "I"}


def limpa(x: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[\[\]|^`]+", " ", x)).strip()


def norm_id(ident: str) -> str:
    return str(int(ident)) if ident.isdigit() else ident


class Linker:
    def __init__(self):
        self.anc = json.loads((DADOS / "ancoras.json").read_text(encoding="utf-8"))
        self.conversor = set(self.anc)   # só estas páginas recebem links
        for sub in ("fichas", "tabelas", "termos"):   # âncoras dos outros geradores: só como destino
            for f in sorted((DADOS / sub).glob("ancoras-*.json")):
                self.anc.setdefault(f.stem[len("ancoras-"):], json.loads(f.read_text(encoding="utf-8")))
        self.paginas = {p.stem for p in SAIDA_MD.glob("*.md")}
        self.docs = {}   # ("ANEXO", "16") -> slug
        self.internos = {}   # (slug, "ANEXO", "I") -> texto do heading ("ANEXO I – MODELO ...")
        for s in self.paginas:
            m = re.match(r"anexo-(\d{2})-", s)
            if m:
                self.docs[("ANEXO", str(int(m.group(1))))] = s
            m = re.match(r"apendice-([a-i])-", s)   # A.1 e A.2 têm várias páginas: alvos fixos em ALVOS_FIXOS
            if m:
                self.docs[("APÊNDICE", m.group(1).upper())] = s
            for l in (SAIDA_MD / f"{s}.md").read_text(encoding="utf-8").split("\n"):
                h = re.match(r"^## ((ANEXO|APÊNDICE) ([A-I]))\b.*$", l)
                if h:
                    self.internos[(s, h.group(2), h.group(3))] = h.group(0)[3:].strip()
        for k, v in ALVOS_FIXOS.items():
            if v not in self.paginas:
                raise SystemExit(f"página de destino não existe: {v}")
            self.docs[k] = v
        self.com_itens = {s for s in self.anc if any(re.match(r"i\d", k) for k in self.ids(s))}
        self.sem_link: list[dict] = []
        self.pendentes = collections.Counter()
        self.feitos = collections.Counter()
        self.feitos_doc = collections.Counter()   # links criados nesta execução, por documento de origem

    def ids(self, slug):
        return self.anc.get(slug, {}).get("ancoras", {})

    def ref(self, slug, pag, t, a, b, motivo, destino=""):
        self.sem_link.append({"origem": slug, "pagina": pag, "trecho": limpa(t[max(0, a - 40):b + 40]),
                              "motivo": motivo, "destino": destino})

    def alvo_clausula(self, slug, num=None, ordn=None, inc=None, ali=None):
        if ordn is not None or (num and "." not in num):
            n = str(ordn if ordn is not None else int(num))
            tit = self.anc.get(slug, {}).get("clausulas", {}).get(n)
            return f"{slug}#{tit}" if tit else None
        aid = "c" + num.replace(".", "-") + (f"-{inc}" if inc else "") + (f"-{ali}" if ali and inc else "")
        if aid in self.ids(slug):
            return f"{slug}#^{aid}"
        base = "c" + num.replace(".", "-")
        return f"{slug}#^{base}" if (inc and base in self.ids(slug)) else None

    def alvo_item(self, destino, num):
        aid = "i" + num.replace(".", "-")
        if aid in self.ids(destino):
            return f"{destino}#^{aid}"
        titulo = self.anc.get(destino, {}).get("titulos", {}).get(aid)   # item que é título: liga pelo texto do heading
        return f"{destino}#{titulo}" if titulo else None

    def alvo_doc(self, slug, tipo, ident):
        d = self.docs.get((tipo, ident))
        if d:
            return d
        h = self.internos.get((slug, tipo, ident))   # ANEXO A/B do Anexo 19, ANEXO I do Apêndice D
        return f"{slug}#{h}" if h else None

    def doc_ausente(self, slug, pag, parte, a, b, tipo, ident):
        """Documento de destino sem página: conta e registra."""
        self.pendentes[f"{tipo} {ident}"] += 1
        existe = (tipo == "ANEXO" and ident.isdigit() and int(ident) in NUMERADOS) or (tipo == "APÊNDICE" and ident in LETRAS)
        self.ref(slug, pag, parte, a, b, "destino-sem-pagina" if existe else "destino-inexistente", f"{tipo} {ident}")

    def clausulas(self, slug, t, pag):
        out, pos = [], 0
        amb = AMBIGUOS.match(slug)
        chave = "anexo-08" if slug.startswith("anexo-08") else "apendice-d"
        for m in RE_CLAUSULA.finditer(t):
            if m.start() < pos:
                continue
            fim = m.end()
            if amb:   # o contexto pode vir depois da lista: "Cláusulas 4.7 e 4.8 do CONTRATO DE CONCESSÃO"
                while True:
                    c = RE_CONT.match(t[fim:])
                    if not c:
                        break
                    fim += c.end()
            depois = t[fim:fim + 60] if amb else t[m.end():m.end() + 60]
            if OUTRO_DOC.match(depois) and not amb:
                continue       # cláusula de outro documento ("do EDITAL", "do ACORDO TRIPARTITE")
            alvo_slug = CONTRATO
            if amb:
                if PRINCIPAL.match(depois):
                    alvo_slug = CONTRATO
                elif PROPRIO[chave].match(depois):
                    alvo_slug = slug
                else:
                    self.pendentes[f"{slug}: cláusula sem contexto"] += 1
                    self.ref(slug, pag, t, m.start(), m.end(), "sem-contexto", "")
                    continue
            inc = m.group("r") or m.group("r2") or m.group("r3")
            alvo = self.alvo_clausula(alvo_slug, m.group("num"),
                                      ordinal(m.group("ord")) if m.group("ord") else None, inc, m.group("l"))
            if not alvo:
                self.ref(slug, pag, t, m.start(), m.end(), "sem-ancora", alvo_slug)
                continue
            out.append(t[pos:m.start()])
            out.append(f"[[{alvo}|{m.group(0)}]]")
            self.feitos["cláusula"] += 1
            self.feitos_doc[slug] += 1
            pos = m.end()
            # continuação: "Cláusulas 19.1 e 19.2", "16.2 e seguintes e 19.3"
            while True:
                c = RE_CONT.match(t[pos:])
                if not c:
                    break
                alvo = self.alvo_clausula(alvo_slug, c.group("num"))
                if not alvo:
                    self.ref(slug, pag, t, pos, pos + c.end(), "sem-ancora", alvo_slug)
                    break
                out.append(c.group(1))
                out.append(f"[[{alvo}|{c.group('num')}]]")
                self.feitos["cláusula"] += 1
                self.feitos_doc[slug] += 1
                pos += c.end()
        return "".join(out) + t[pos:]

    def itens(self, slug, pag, parte, m):
        """Devolve o texto novo para "item N", "itens N e M", "item N do ANEXO X" ou None (fica como está)."""
        tipo_x = m.group("itipo")
        if tipo_x:
            tipo = "ANEXO" if tipo_x.upper() == "ANEXO" else "APÊNDICE"
            ident = norm_id(m.group("iid"))
            destino = self.docs.get((tipo, ident))
            if not destino:
                self.doc_ausente(slug, pag, parte, m.start(), m.end(), tipo, ident)
                return None
        else:
            if m.group("ioutro"):
                return None                       # "do EDITAL", "da Lei": item de outro documento
            if not m.group("idest") and re.match(r"\.?\s+(?:\(\w\)\s+)?(?:d[oa]s?|n[oa]s?)\s", parte[m.end():]):
                return None                       # "item 17.5 do edital", "item 4.2.20 (l) do ...": outro documento
            if re.search(r"EDITAL|Edital", parte[m.end():m.end() + 70]):
                return None                       # "item 12.11 e hipóteses aventadas no EDITAL"
            if slug not in self.com_itens:
                return None
            destino = slug
        nums = list(re.finditer(NUM, parte[m.start("ilst"):m.end("ilst")]))
        alvos = [self.alvo_item(destino, n.group(0)) for n in nums]
        if tipo_x and len(nums) == 1 and alvos[0]:   # frase inteira: "item 3.2 do ANEXO 5"
            self.feitos["item"] += 1
            self.feitos_doc[slug] += 1
            return f"[[{alvos[0]}|{m.group(0)}]]"
        base = m.start()
        pedacos, q = [], 0
        for n, alvo in zip(nums, alvos):
            a, b = m.start("ilst") - base + n.start(), m.start("ilst") - base + n.end()
            if not alvo:
                self.ref(slug, pag, parte, m.start("ilst") + n.start(), m.start("ilst") + n.end(), "item-sem-ancora",
                         f"{destino} item {n.group(0)}")
                continue
            pedacos += [m.group(0)[q:a], f"[[{alvo}|{n.group(0)}]]"]
            q = b
            self.feitos["item"] += 1
            self.feitos_doc[slug] += 1
        if not pedacos:
            return None
        return "".join(pedacos) + m.group(0)[q:]

    def segmento(self, slug, t, pag):
        """Liga as referências de um trecho de texto sem links."""
        t = self.clausulas(slug, t, pag)
        out = []
        for k, parte in enumerate(RE_LINKS.split(t)):
            if k % 2 == 1:
                out.append(parte)
                continue
            p2, q = [], 0
            for m in RE_TUDO.finditer(parte):
                if m.group("ikw"):
                    novo = self.itens(slug, pag, parte, m)
                elif m.group("ltipo"):
                    tipo = "ANEXO" if m.group("ltipo").upper() == "ANEXOS" else "APÊNDICE"
                    novo, r, achou = [], 0, False
                    base = m.start("lids")
                    for i in re.finditer(r"(?<![\w.])(?:\d{1,2}|[A-I](?:\.\d)?)(?![\w.]*\w)", m.group("lids")):
                        ident = norm_id(i.group(0))
                        destino = self.docs.get((tipo, ident))
                        if not destino:
                            self.doc_ausente(slug, pag, parte, base + i.start(), base + i.end(), tipo, ident)
                            continue
                        if destino == slug:
                            continue
                        novo += [m.group("lids")[r:i.start()], f"[[{destino}|{i.group(0)}]]"]
                        r = i.end()
                        achou = True
                        self.feitos[tipo.lower()] += 1
                        self.feitos_doc[slug] += 1
                    novo = (parte[m.start():m.start("lids")] + "".join(novo) + m.group("lids")[r:]) if achou else None
                else:
                    if re.match(r"\s+(?:ao|à)\s+(?:CÓDIGO|Código|Lei|Decreto|EDITAL)", parte[m.end():m.end() + 30]):
                        continue   # anexo de outra norma ("Anexo I ao CÓDIGO DE TRÂNSITO BRASILEIRO")
                    tipo = "ANEXO" if m.group("tipo").upper() == "ANEXO" else "APÊNDICE"
                    ident = norm_id(m.group("id"))
                    destino = self.alvo_doc(slug, tipo, ident)
                    if not destino:
                        self.doc_ausente(slug, pag, parte, m.start(), m.end(), tipo, ident)
                        continue
                    if destino == slug:
                        continue
                    novo = f"[[{destino}|{m.group(0)}]]"
                    self.feitos[tipo.lower()] += 1
                    self.feitos_doc[slug] += 1
                if novo:
                    p2 += [parte[q:m.start()], novo]
                    q = m.end()
            out.append("".join(p2) + parte[q:])
        return "".join(out)

    def pagina(self, slug):
        caminho = SAIDA_MD / f"{slug}.md"
        linhas = caminho.read_text(encoding="utf-8").split("\n")
        corpo_ini = [i for i, l in enumerate(linhas) if l == "---"][2] + 1   # depois do frontmatter e do cabeçalho
        pag = 1
        for i in range(corpo_ini, len(linhas)):
            l = linhas[i]
            m = RE_PAG.match(l)
            if m:
                pag = int(m.group(1))
                continue
            if not l.strip() or l.startswith("#") or l.lstrip().startswith("- [[") or l.startswith("^"):
                continue
            anc = re.search(r" \^[A-Za-z0-9-]+$", l)
            fim = anc.start() if anc else len(l)
            partes = RE_LINKS.split(l[:fim])
            novo = "".join(p if k % 2 else self.segmento(slug, p, pag) for k, p in enumerate(partes))
            if l.startswith("|"):
                # linha de tabela: o "|" do alias precisa de escape, senão divide a célula
                novo = re.sub(r"(\[\[[^\]|\\]*)\|", r"\1\\|", novo)
            linhas[i] = novo + l[fim:]
        caminho.write_text("\n".join(linhas), encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- página referencias-sem-link

def linhas_pagina(slug):
    """Linhas do .md de um documento; devolve também a página do PDF de cada linha."""
    ls = (SAIDA_MD / f"{slug}.md").read_text(encoding="utf-8").split("\n")
    pag, res = 1, []
    for l in ls:
        m = RE_PAG.match(l)
        if m:
            pag = int(m.group(1))
        res.append((pag, l))
    return res


def sem_links(l: str) -> str:
    l = re.sub(r"\[\[[^\]|]*\\?\|([^\]]*)\]\]", r"\1", l)
    return re.sub(r"\s\^[A-Za-z0-9-]+$", "", l)


def clausula(aid: str, trecho: str, slug: str = CONTRATO):
    """Confere que a âncora existe e que o trecho literal consta da linha dela. Devolve (link da cláusula, trecho, página)."""
    for pag, l in linhas_pagina(slug):
        if l.endswith(f" ^{aid}"):
            texto = sem_links(l)
            if trecho not in texto:
                raise SystemExit(f"trecho não encontrado em {slug} ^{aid}: {trecho!r}")
            return pag
    raise SystemExit(f"âncora ^{aid} não existe em {slug}")


def pg(slug, n):
    return f"[[{slug}#^pg{n}|p. {n}]]"


def fundamentos():
    """Cada fundamento: (rótulo, link da cláusula, trecho literal conferido no texto)."""
    itens = {}
    for chave, aid, trecho, rotulo in [
        ("6.2.3", "c6-2-3", "É condição de assinatura do TERMO DE TRANSFERÊNCIA INICIAL a abertura das CONTAS DA CONCESSÃO, bem como a celebração do CONTRATO DE ADMINISTRAÇÃO DE CONTAS", "Cláusula 6.2.3"),
        ("16.1xiii", "c16-1-xiii", "assegurar, durante o PRAZO DA CONCESSÃO, que as RECEITAS TARIFÁRIAS sejam integralmente vertidas à CONTA BANCÁRIA CENTRALIZADORA", "Cláusula 16.1, inciso xiii"),
        ("33.8", "c33-8", "as RECEITAS TARIFÁRIAS auferidas pela CONCESSIONÁRIA deverão ser vertidas para CONTA BANCÁRIA CENTRALIZADORA", "Cláusula 33.8"),
        ("33.8.1", "c33-8-1", "poderá(ão) integrar a relação contratual", "Cláusula 33.8.1"),
        ("33.5", "c33-5", "será facultada a celebração do ACORDO TRIPARTITE", "Cláusula 33.5"),
        ("33.6", "c33-6", "Na eventualidade de o ACORDO TRIPARTITE não ser celebrado", "Cláusula 33.6"),
        ("2.2i", "c2-2-i", "ACORDO TRIPARTITE, constante do ANEXO 8, caso assinado", "Cláusula 2.2, inciso i"),
        ("4.2", "c4-2", "terão o mesmo tratamento dispensado aos ANEXOS", "Cláusula 4.2"),
        ("4.1", "c4-1", "São ANEXOS os seguintes documentos", "Cláusula 4.1"),
    ]:
        pag = clausula(aid, trecho)
        itens[chave] = (f"[[{CONTRATO}#^{aid}|{rotulo}]] ({pg(CONTRATO, pag)})", f"“{trecho}”")
    # frase do próprio Anexo 8
    frase = "A assinatura do Acordo Tripartite é facultativa para os Credores"
    p8 = next((p for p, l in linhas_pagina("anexo-08-acordo-tripartite") if frase in sem_links(l)), None)
    if p8 is None:
        raise SystemExit("frase do Anexo 8 não encontrada")
    itens["anexo8"] = (f"texto do próprio [[anexo-08-acordo-tripartite|Anexo 8]] ({pg('anexo-08-acordo-tripartite', p8)})", f"“{frase}”")
    return itens


def tabela_refs(refs):
    ls = ["| Página | Trecho | Motivo | Destino |", "|---|---|---|---|"]
    for r in refs:
        d = r["destino"] or "-"
        if d.startswith(CONTRATO):
            d = "Contrato"
        ls.append(f"| {pg(r['origem'], r['pagina'])} | “…{r['trecho']}…” | {CATEGORIAS[r['motivo']]} | {d} |")
    return ls


def nome_doc(slug):
    t = (SAIDA_MD / f"{slug}.md").read_text(encoding="utf-8").split("\n")[1]
    return t.replace("title: ", "").strip('"')


def gerar_pagina(lk):
    import datetime
    f = fundamentos()
    por_doc = collections.defaultdict(list)
    for r in lk.sem_link:
        por_doc[r["origem"]].append(r)
    obrig = {s: v for s, v in por_doc.items() if ASSINATURA.get(s, "obrigatória") == "obrigatória"}
    facul = {s: v for s, v in por_doc.items() if ASSINATURA.get(s) == "facultativa"}
    n_ob, n_fa = sum(map(len, obrig.values())), sum(map(len, facul.values()))
    total = n_ob + n_fa
    por_motivo = collections.Counter(r["motivo"] for r in lk.sem_link)
    L = ["---", 'title: "Referências sem link"', "---", "", "# Referências sem link", "",
         f"**Resumo**: Lista de cada referência cruzada do contrato que o conversor não ligou, separada entre documentos de assinatura obrigatória e documentos de assinatura facultativa. Hoje são {total} referências sem link: {n_ob} em documentos de assinatura obrigatória e {n_fa} no Anexo 8 (Acordo Tripartite), de assinatura facultativa.", "",
         "**Fontes**: páginas de `mnrn/contrato/` (texto do pacote do contrato da ARTESP), `dados/contrato/ancoras.json` e as cláusulas citadas abaixo.", "",
         f"**Última atualização**: {datetime.date.today().isoformat()}", "",
         "> [!note] Página gerada por `scripts/contrato_links.py`; não editar à mão",
         "> Rode `contrato_para_md.py` e depois `contrato_links.py` para gerar de novo. O relatório técnico está em `dados/contrato/referencias-nao-resolvidas.md`.", "",
         "---", "", "## Critério", "",
         "Uma referência ganha link quando o conversor identifica o documento de destino e a âncora existe. Ela fica sem link em quatro casos:", "",
         f"- **{CATEGORIAS['sem-contexto']}**: no Anexo 8 e no Apêndice D, “Cláusula N” pode ser do próprio documento ou do contrato. Sem indicação, o conversor não liga (regra do plano). Com indicação (“deste Acordo”, “do Contrato de Concessão”), liga.",
         f"- **{CATEGORIAS['sem-ancora']}** ou **{CATEGORIAS['item-sem-ancora']}**: o documento de destino existe, mas a cláusula ou o item citado não tem âncora.",
         f"- **{CATEGORIAS['destino-sem-pagina']}**: Anexos 12, 14 e 21 ainda não têm página (etapa 4 do plano). Os Apêndices A.1, A.2, B e E já têm página e recebem link.",
         f"- **{CATEGORIAS['destino-inexistente']}**.", "",
         "Referências ao Edital, a leis e a decretos não entram aqui: o destino não faz parte do pacote do contrato.", "",
         "### Páginas que o conversor não liga: as quatro atas de esclarecimentos", "",
         "As atas ([[ata-esclarecimentos-1-lote-nova-raposo]], [[ata-esclarecimentos-2-lote-nova-raposo]], [[ata-esclarecimentos-3-lote-nova-raposo]], [[ata-esclarecimentos-4-lote-nova-raposo]]) citam anexos, itens e páginas do EDITAL, não do contrato. Um “Anexo 20” numa pergunta pode ser o anexo do edital, que tem outro texto. Por isso o linker não cria link automático dentro delas. **Pergunta ao usuário**: ligar as perguntas das atas ao contrato só depois de conferir, pergunta a pergunta, a que documento cada citação se refere?", "",
         "### Pergunta obrigatória: a assinatura do documento de origem é obrigatória?", "",
         "Para cada documento com referência sem link, a página responde a pergunta e separa as referências em duas seções. A resposta não explica o motivo técnico do link ausente. No Anexo 8, por exemplo, os links faltam porque o texto da minuta cita “Cláusula N” sem dizer de que documento. A assinatura facultativa muda o peso da lacuna: uma referência sem link num documento facultativo e não assinado (minuta) não afeta nenhuma obrigação do contrato.", "",
         "## Quadro por documento de origem", "",
         "| Documento de origem | Assinatura obrigatória? | Fundamento | Situação nos pacotes da ARTESP | Sem link |", "|---|---|---|---|---|"]
    outros = []
    for s in sorted(por_doc, key=lambda x: (x != CONTRATO, x != "anexo-08-acordo-tripartite", x)):
        n = len(por_doc[s])
        nome =f"[[{s}|{nome_doc(s)}]]"
        if s == "anexo-08-acordo-tripartite":
            L.append(f"| {nome} | **Não** (facultativa) | {f['33.5'][0]}: {f['33.5'][1]}. {f['33.6'][0]}: {f['33.6'][1]}. {f['2.2i'][0]}: “caso assinado”. Em {f['anexo8'][0]}: {f['anexo8'][1]}. | Minuta referencial com 23 campos “[▪]” em branco. Os três pacotes de 2025-10-10 (“Contrato, anexos e apêndices”, “Edital e Anexos”, “Termo e Esclarecimentos”) não trazem acordo assinado. Celebração posterior a 2025-10-10: [verificar]. | {n} |")
        elif s == "apendice-d-contrato-de-administracao-de-contas":
            L.append(f"| {nome} | **Sim** (para ARTESP, PODER CONCEDENTE, CONCESSIONÁRIA e BANCO DEPOSITÁRIO). A adesão dos FINANCIADORES é facultativa: {f['33.8.1'][0]}, {f['33.8.1'][1]}. | {f['6.2.3'][0]}: {f['6.2.3'][1]}. {f['16.1xiii'][0]}: {f['16.1xiii'][1]}. {f['33.8'][0]}: {f['33.8'][1]}. | O pacote do contrato traz a minuta. O pacote “Termo e Esclarecimentos” traz o Contrato de Administração de Contas assinado digitalmente em 26/03/2025 (arquivo `Contrato_de_Administracao_de_Contas_EcoVias_Raposo_LOTE_1_Apendice_D_Manifesto.pdf`, 38 páginas). A versão assinada está em [[contrato-administracao-contas-assinado]]. | {n} |")
        elif s == CONTRATO:
            L.append(f"| {nome} | **Sim** (instrumento principal). Assinatura no PDF do pacote: [verificar] | É o instrumento a que os demais documentos se ligam ({f['4.1'][0]}, {f['4.2'][0]}). | Texto do pacote “Contrato, anexos e apêndices”. | {n} |")
        else:
            outros.append((s, n))
    if outros:
        docs = "; ".join(f"[[{s}|{nome_doc(s)}]] ({n})" for s, n in outros)
        L.append(f"| Demais anexos e apêndices com referência sem link: {docs} | **Sim**, como parte do contrato. Assinatura individual no PDF do pacote: [verificar] | {f['4.1'][0]}: {f['4.1'][1]}. {f['4.2'][0]}: {f['4.2'][1]} (para os Apêndices). | Texto do pacote “Contrato, anexos e apêndices”. | {sum(n for _, n in outros)} |")
    L +=["", "## Documentos de assinatura obrigatória", ""]
    L += [f"Total: **{n_ob}** referências sem link em {len(obrig)} documentos.", ""]
    for s in sorted(obrig, key=lambda x: -len(obrig[x])):
        refs = sorted(obrig[s], key=lambda r: (r["pagina"], r["trecho"]))
        L += [f"### {nome_doc(s)} ({len(refs)})", ""]
        mot = collections.Counter(r["motivo"] for r in refs)
        L += ["Por motivo: " + "; ".join(f"{CATEGORIAS[k]}: {v}" for k, v in mot.most_common()) + ".", ""]
        L += tabela_refs(refs) + [""]
    L += ["## Documentos de assinatura não obrigatória (facultativa)", ""]
    L += [f"Total: **{n_fa}** referências sem link em {len(facul)} documento(s).", ""]
    for s in sorted(facul, key=lambda x: -len(facul[x])):
        refs = sorted(facul[s], key=lambda r: (r["pagina"], r["trecho"]))
        L += [f"### {nome_doc(s)} ({len(refs)})", "",
              "O Acordo Tripartite é minuta referencial. Cada trecho abaixo cita “Cláusula N” sem indicar o documento. O conversor não decide a favor do contrato nem do Acordo sem indicação.", ""]
        L += tabela_refs(refs) + [""]
    L += ["## Totais", "", "| Seção | Referências sem link |", "|---|---|",
          f"| Documentos de assinatura obrigatória | {n_ob} |", f"| Documentos de assinatura não obrigatória (facultativa) | {n_fa} |",
          f"| **Total** | **{total}** |", "", "| Motivo | Referências sem link |", "|---|---|"]
    L += [f"| {CATEGORIAS[k]} | {v} |" for k, v in por_motivo.most_common()]
    L += ["", "## Páginas relacionadas", "", f"- [[{CONTRATO}|Contrato nº 0548/ARTESP/2025]]",
          "- [[anexo-08-acordo-tripartite|Anexo 8 – Acordo Tripartite]]",
          "- [[apendice-d-contrato-de-administracao-de-contas|Apêndice D – Contrato de Administração de Contas]]",
          "- [[contrato-concessao-nova-raposo]]", ""]
    # linha de tabela: o "|" do alias precisa de escape, senão divide a célula
    L = [re.sub(r"(\[\[[^\]|\\]*)\|", r"\1\\|", l) if l.startswith("|") else l for l in L]
    (SAIDA_MD / "referencias-sem-link.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    return por_doc, por_motivo, n_ob, n_fa


def main():
    lk = Linker()
    for slug in sorted(lk.anc):
        if slug in lk.paginas and slug in lk.conversor:
            lk.pagina(slug)
    por_doc, por_motivo, n_ob, n_fa = gerar_pagina(lk)
    out = ["# Referências não resolvidas", "",
           f"Gerado por {BT}scripts/contrato_links.py{BT}. Relatório técnico; a página do wiki é {BT}mnrn/contrato/referencias-sem-link.md{BT}.",
           f"Total: {n_ob + n_fa} (assinatura obrigatória: {n_ob}; facultativa: {n_fa}).", "",
           "Cada linha: página do PDF, trecho, motivo, destino.", ""]
    for titulo, filtro in (("Documentos de assinatura obrigatória", lambda s: ASSINATURA.get(s, "obrigatória") == "obrigatória"),
                           ("Documentos de assinatura não obrigatória (facultativa)", lambda s: ASSINATURA.get(s) == "facultativa")):
        out += [f"## {titulo}", ""]
        for s in sorted(por_doc):
            if filtro(s):
                out += [f"### {s} ({len(por_doc[s])})", ""]
                out += [f"- p. {r['pagina']}: “…{r['trecho']}…” ({CATEGORIAS[r['motivo']]}{'; destino: ' + r['destino'] if r['destino'] else ''})"
                        for r in sorted(por_doc[s], key=lambda r: (r["pagina"], r["trecho"]))]
                out += [""]
    out += ["## Por motivo", ""] + [f"- {CATEGORIAS[k]}: {v}" for k, v in por_motivo.most_common()]
    out += ["", "## Documentos de destino sem página", ""]
    out += [f"- {k}: {v}" for k, v in sorted(lk.pendentes.items(), key=lambda x: -x[1]) if ": cláusula sem contexto" not in k]
    (DADOS / "referencias-nao-resolvidas.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    (DADOS / "referencias.json").write_text(json.dumps(
        {"links_criados": lk.feitos, "links_criados_por_documento": lk.feitos_doc,
         "sem_link": {"total": n_ob + n_fa, "assinatura_obrigatoria": n_ob, "assinatura_facultativa": n_fa,
                      "por_documento": {s: len(v) for s, v in sorted(por_doc.items())},
                      "por_motivo": dict(por_motivo)},
         "destino_sem_pagina": {k: v for k, v in lk.pendentes.items() if ": cláusula sem contexto" not in k}},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("links criados:", dict(lk.feitos), "| sem link:", n_ob + n_fa, f"(obrigatória {n_ob}, facultativa {n_fa})",
          "| por documento:", {s: len(v) for s, v in sorted(por_doc.items())})


if __name__ == "__main__":
    main()
