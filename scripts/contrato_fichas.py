"""Fichas do Apêndice A.1 (cadastro de OAE e OAC) e do Apêndice B (passivos) do contrato 0548/ARTESP/2025.

Etapa 3 do plano (plano_contrato_integral.md, decisão 2): uma "ficha" por obra ou passivo, com a página do PDF,
sem fotos e com as legendas das fotos como texto. Os formulários são lidos pela posição do texto na página
(PyMuPDF), porque o texto corrido do PDF mistura rótulos e valores.

Saídas:
  mnrn/contrato/apendice-a1-*.md e apendice-b-*.md      páginas geradas (não editar à mão)
  dados/contrato/fichas/ancoras-<slug>.json              âncoras de cada página
  dados/contrato/fichas/<slug>-pontos.json               pontos georreferenciados (formato comum entre agentes)
  dados/contrato/fichas/relatorio-<doc>.md               contagens, casos estranhos e texto descartado

Uso: uv run python -X utf8 scripts/contrato_fichas.py a1|b|todos [--sem-escrever]
     uv run python -X utf8 scripts/contrato_fichas.py verificar
"""
from __future__ import annotations

import argparse
import collections
import dataclasses
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).parent))
from contrato_para_md import DADOS, RAIZ, RODAPES, SAIDA_MD, escapar_md, ler_fontes, ler_pdf, nfc  # noqa: E402

FICHAS = DADOS / "fichas"
DOC_A1 = "Apêndice A.1 - CADASTRO DE OAE E OAC.pdf"
DOC_B = "Apêndice B - Passivos.pdf"
LIMITE_KB = 1000   # alvo de tamanho por página .md

RODAPES_FICHAS = RODAPES + [
    re.compile(r"^Documento Apêndice .*pg\. \d+$"),
    re.compile(r"^Apêndice (?:A\.1|B) [–-] Lote Nova Raposo$"),
]
RE_SEC = re.compile(r"^[A-F]\d?\s*[-–]\s*\S")
RE_ROTULO_INLINE = re.compile(r"^([^:]{1,55}?):\s*(\S.*)$")
RE_FOTO_ROT = re.compile(r"^(?:FOTO\s*\d+|[A-Z0-9_]+F\d{3,4}[A-Z]{0,3}:?)$", re.I)
RE_FOTO_INLINE = re.compile(r"^((?:FOTO\s*\d+|[A-Z0-9_]+F\d{3,4}[A-Z]{0,3})):?\s*(.*)$", re.I)
RE_KM = re.compile(r"(\d+)\s*\+\s*(\d{1,3}(?:[.,]\d+)?)")
RE_COORD = re.compile(r"(-?\d+[.,]\d+)\s*[°º]?\s*lat\s*(-?\d+[.,]\d+)\s*[°º]?\s*lon", re.I)


# ---------------------------------------------------------------- células
@dataclass
class Cel:
    x0: float
    y0: float
    x1: float
    y1: float
    texto: str

    @property
    def yc(self) -> float:
        return (self.y0 + self.y1) / 2

    @property
    def h(self) -> float:
        return self.y1 - self.y0


@dataclass
class Pag:
    n: int
    larg: float
    alt: float
    cels: list[Cel]
    ocultos: list[str]   # texto sob imagens (caminho de arquivo do computador de quem montou a ficha)
    rodape: list[str]    # cabeçalhos e rodapés repetidos


def carregar_pagina(page: pymupdf.Page, n: int, ocultar_sob_imagens: bool = True) -> Pag:
    imgs = []
    rm = page.rotation_matrix   # páginas com /Rotate 90: as coordenadas do texto vêm sem a rotação
    for i in (page.get_image_info() if ocultar_sob_imagens else []):
        r = pymupdf.Rect(i["bbox"]) * rm
        if r.width > 60 and r.height > 60:
            imgs.append(r)
    cels, ocultos, rodape = [], [], []
    for b in page.get_text("dict")["blocks"]:
        if b["type"]:
            continue
        for l in b["lines"]:
            t = re.sub(r"\s+", " ", nfc("".join(s["text"] for s in l["spans"]))).strip()
            if not t:
                continue
            x0, y0, x1, y1 = pymupdf.Rect(l["bbox"]) * rm
            if any(rx.match(t) for rx in RODAPES_FICHAS):
                rodape.append(t)
            elif any(r.contains(pymupdf.Point((x0 + x1) / 2, (y0 + y1) / 2)) for r in imgs):
                ocultos.append(t)
            else:
                cels.append(Cel(x0, y0, x1, y1, t))
    return Pag(n, page.rect.width, page.rect.height, cels, ocultos, rodape)


def agrupar_linhas(cels: list[Cel], tol: float = 3.5, fundir: float = 10) -> list[list[Cel]]:
    """Agrupa as células pela linha de texto (mesma altura) e junta as palavras soltas do texto justificado."""
    rows: list[list[Cel]] = []
    for c in sorted(cels, key=lambda c: (c.yc, c.x0)):
        if rows and abs(c.yc - rows[-1][0].yc) <= tol:
            rows[-1].append(c)
        else:
            rows.append([c])
    saida = []
    for row in rows:
        row.sort(key=lambda c: c.x0)
        m: list[Cel] = []
        for c in row:
            if m and c.x0 - m[-1].x1 < fundir and not m[-1].texto.endswith(":") and eh_rotulo(c.texto) is None:
                a = m[-1]
                m[-1] = Cel(a.x0, min(a.y0, c.y0), c.x1, max(a.y1, c.y1), a.texto + " " + c.texto)
            else:
                m.append(c)
        saida.append(m)
    return saida


def eh_rotulo(t: str) -> tuple[str, str] | None:
    """Devolve (rótulo, valor inline) se a célula é um rótulo de campo; senão None."""
    if t.endswith(":") and len(t) <= 70:
        return t[:-1].strip(), ""
    m = RE_ROTULO_INLINE.match(t)
    if m and len(m.group(1).split()) <= 5 and (m.group(1)[0].isupper() or m.group(1) == "km") and "http" not in t and not re.search(r"\d:\d", t):
        return m.group(1).strip(), m.group(2).strip()
    return None


@dataclass
class Campo:
    rotulo: str | None
    valor: str
    vx0: float = 0.0     # x do valor (para juntar linhas seguintes)
    y1: float = 0.0
    inline: bool = False


def unir_valores_acima(rows: list[list[Cel]]) -> list[list[Cel]]:
    """Valor de várias linhas com o rótulo alinhado à última linha: as linhas de cima ficam sem rótulo; junta ao valor abaixo."""
    rows = [list(r) for r in rows]
    i = len(rows) - 2
    while i >= 0:
        r, nx = rows[i], rows[i + 1]
        if (len(r) == 1 and eh_rotulo(r[0].texto) is None and len(nx) >= 2 and eh_rotulo(nx[0].texto)
                and eh_rotulo(nx[1].texto) is None and abs(nx[1].x0 - r[0].x0) <= 8 and -2 <= nx[1].y0 - r[0].y1 <= 4):
            v = nx[1]
            nx[1] = Cel(min(v.x0, r[0].x0), r[0].y0, max(v.x1, r[0].x1), v.y1, r[0].texto + " " + v.texto)
            rows.pop(i)
        i -= 1
    return rows


def campos_das_linhas(rows: list[list[Cel]], campos: list[Campo]) -> None:
    """Lê linhas de um formulário: "rótulo: valor", rótulo e valor em células vizinhas e valores em várias linhas."""
    rows = unir_valores_acima(rows)
    pular_linha = -1
    for ri, row in enumerate(rows):
        if ri == pular_linha:
            continue
        i = 0
        while i < len(row):
            c = row[i]
            rot = eh_rotulo(c.texto)
            # rótulo em duas linhas, com o valor na primeira: "Nível d'água  ~20cm" e, abaixo, "aproximado:"
            prox = rows[ri + 1] if ri + 1 < len(rows) else None
            if (prox is not None and i == 0 and len(row) == 2 and rot is None and eh_rotulo(row[1].texto) is None
                    and len(prox) == 1 and prox[0].texto.endswith(":") and abs(prox[0].x0 - c.x0) <= 4
                    and -2 <= prox[0].y0 - c.y1 <= 14):
                campos.append(Campo(c.texto + " " + prox[0].texto[:-1], row[1].texto, row[1].x0, row[1].y1))
                pular_linha = ri + 1
                break
            # continuação do valor de um campo acima (mesma coluna de valor, linha seguinte)
            cont = next((f for f in reversed(campos[-12:]) if f.rotulo and f.vx0 and abs(c.x0 - f.vx0) <= 8
                         and -2 <= c.y0 - f.y1 <= 14 and (not f.inline or rot is None)), None)
            if cont is not None:
                cont.valor = (cont.valor + " " + c.texto).strip()
                cont.y1 = c.y1
                i += 1
                continue
            if rot is None:
                campos.append(Campo(None, c.texto, c.x0, c.y1))
                i += 1
                continue
            rotulo, val = rot
            ant = campos[-1] if campos else None
            if (ant is not None and ant.rotulo is None and abs(c.x0 - ant.vx0) <= 4 and -2 <= c.y0 - ant.y1 <= 14
                    and not val and ant.valor.count(" ") <= 3 and i == 0 and not ant.valor.isupper()):
                rotulo = ant.valor + " " + rotulo
                campos.pop()
            if val:
                campos.append(Campo(rotulo, val, c.x0, c.y1, True))
                i += 1
            elif i + 1 < len(row) and (eh_rotulo(row[i + 1].texto) is None or (
                    c.texto.endswith(":") and row[i + 1].x0 - c.x1 > 15
                    and any(f.vx0 and not f.inline and abs(f.vx0 - row[i + 1].x0) <= 6 for f in campos[-8:]))):
                v = row[i + 1]
                campos.append(Campo(rotulo, v.texto, v.x0, v.y1))
                i += 2
            else:
                campos.append(Campo(rotulo, "", 0, c.y1))
                i += 1


# ---------------------------------------------------------------- páginas do A.1: tipos e leitura
RE_ID_OAC = re.compile(r"^\d+[a-z]?_OAC\d")
SECOES_OAC = {"Identificação", "Localização e Designação", "Caracterização Técnica", "Croqui", "Terminologia/ Legenda",
              "Fotos", "Análise Expedita", "Soluções Preliminares"}
RE_PARTE = re.compile(r"^PARTE (I{1,3}|IV) - ")


def texto_pagina(pag: Pag) -> list[str]:
    return [c.texto for c in pag.cels]


def tipo_a1(pag: Pag) -> str:
    ts = texto_pagina(pag)
    if any(t == "FICHA DE CADASTRO E INSPEÇÃO DE OAC" for t in ts):
        for t in ts:
            m = RE_PARTE.match(t)
            if m:
                return {"I": "oac1", "II": "oac2", "III": "oac2", "IV": "oac4"}[m.group(1)]
        return "oac?"
    if any(RE_ID_OAC.match(t) for t in ts) and any(t.startswith("Tipo de dispositivo") for t in ts):
        return "oac1"
    if any(t.startswith("A - Localização") for t in ts):
        return "dados"
    if any(t == "FOTOS" or RE_FOTO_ROT.match(t) for t in ts):
        return "fotos"
    return "sep"


def secoes_por_titulo(cels: list[Cel], eh_titulo) -> tuple[list[Cel], list[tuple[Cel, list[Cel]]]]:
    """Divide as células pelos títulos de seção (barras de título), na ordem vertical. Devolve (antes, [(título, células)])."""
    tits = sorted([c for c in cels if eh_titulo(c)], key=lambda c: c.y0)
    antes = [c for c in cels if not tits or c.y0 < tits[0].y0 - 1]
    secs = []
    for i, t in enumerate(tits):
        fim = tits[i + 1].y0 - 1 if i + 1 < len(tits) else 1e9
        secs.append((t, [c for c in cels if c is not t and t.y0 - 1 <= c.y0 < fim and c not in antes]))
    return antes, secs


def paragrafos(rows: list[list[Cel]]) -> list[str]:
    """Texto livre de uma seção (informações complementares, terapia): junta linhas; itens "a)" e "-" abrem parágrafo."""
    out: list[str] = []
    prev_y1 = None
    for row in rows:
        t = " ".join(c.texto for c in row)
        novo = (not out or re.match(r"^(?:[a-z]\)|- [A-ZÁÉÍÓÚÂÊÔÃÕÇ]|\d+[.)]\s)", t) or (prev_y1 is not None and row[0].y0 - prev_y1 > 6))
        if novo:
            out.append(t)
        else:
            out[-1] += " " + t
        prev_y1 = max(c.y1 for c in row)
    return out


@dataclass
class Secao:
    titulo: str
    campos: list[Campo] = field(default_factory=list)
    paragrafos: list[str] = field(default_factory=list)
    linhas: list[str] = field(default_factory=list)   # modo bruto (já formatado)
    pagina: int = 0


@dataclass
class Ficha:
    tipo: str                      # OAE | OAC
    modelo: str                    # egis-oae, egis-oac, viaoeste-oae, viaoeste-oac
    pagina: int                    # primeira página do PDF
    paginas: list[int] = field(default_factory=list)
    cab: list[Campo] = field(default_factory=list)       # campos do cabeçalho do formulário
    secoes: list[Secao] = field(default_factory=list)
    fotos: list[tuple[int, str, str]] = field(default_factory=list)   # (página, rótulo, legenda)
    campos: dict = field(default_factory=dict)           # campos normalizados (rodovia, km, ...)
    notas: list[str] = field(default_factory=list)       # casos estranhos


def dividir_colunas(cels: list[Cel], larg: float) -> tuple[float | None, list[Cel]]:
    """Formulário de duas colunas: devolve o x de corte (ou None) e os títulos de seção."""
    heads = [c for c in cels if RE_SEC.match(c.texto)]
    dir_ = [c.x0 for c in heads if c.x0 > 0.35 * larg]
    esq = [c.x0 for c in heads if c.x0 <= 0.35 * larg]
    if dir_ and esq:
        return min(dir_) - 4, heads
    return None, heads


def ler_formulario(pag: Pag, f: Ficha) -> None:
    """Páginas de dados de OAE e OAC (modelos Egis e ViaOeste): cabeçalho e seções A a F."""
    corte, heads = dividir_colunas(pag.cels, pag.larg)
    y_head = min((c.y0 for c in heads), default=1e9)
    cab = [c for c in pag.cels if c.y0 < y_head - 1]
    campos_das_linhas(agrupar_linhas(cab), f.cab)
    resto = [c for c in pag.cels if c.y0 >= y_head - 1]
    colunas = [resto] if corte is None else [[c for c in resto if c.x0 < corte], [c for c in resto if c.x0 >= corte]]
    for col in colunas:
        _, secs = secoes_por_titulo(col, lambda c: bool(RE_SEC.match(c.texto)))
        for tit, cs in secs:
            s = Secao(tit.texto)
            rows = agrupar_linhas(cs)
            if re.match(r"^(D4|E)\b", tit.texto):
                s.paragrafos = paragrafos(rows)
            else:
                campos_das_linhas(rows, s.campos)
            s.pagina = pag.n
            f.secoes.append(s)


RE_CAB_OAE = re.compile(r"^(?:OAE:|OAC:|CONCESSIONÁRIA:|DATA DA INSPEÇÃO:|CÓDIGO:|INSPEÇÃO ROTINEIRA|CADASTRO|VIAOESTE - )")


def ler_fotos(pag: Pag, modo: str = "oac") -> tuple[list[Cel], list[tuple[str, str, float, int]]]:
    """Páginas de fotos: devolve (células do cabeçalho, [(rótulo, legenda, y, coluna)]).
    Nas fichas de OAE o cabeçalho do formulário pode cair no meio da página (a página do PDF corta a folha original)."""
    rots = [c for c in pag.cels if RE_FOTO_INLINE.match(c.texto) and not RE_SEC.match(c.texto)]
    if not rots:
        return [c for c in pag.cels if c.texto not in ("FOTOS", "Fotos")], []
    if modo == "oae":
        linhas_cab = [r for r in agrupar_linhas([c for c in pag.cels if c.texto not in ("FOTOS", "Fotos")], fundir=0)
                      if any(RE_CAB_OAE.match(c.texto) for c in r)]
        cab = [c for r in linhas_cab for c in r]
        corpo = [c for c in pag.cels if c.texto not in ("FOTOS", "Fotos") and not any(c is k for k in cab)]
    else:
        y0 = min(c.y0 for c in rots) - 3
        cab = [c for c in pag.cels if c.y0 < y0 and c.texto not in ("FOTOS", "Fotos")]
        corpo = [c for c in pag.cels if c.y0 >= y0 and c.texto not in ("FOTOS", "Fotos")]
    metade = pag.larg / 2
    ent: list[list] = []
    for col, cs in enumerate([[c for c in corpo if c.x0 < metade], [c for c in corpo if c.x0 >= metade]]):
        atual = None
        for row in agrupar_linhas(cs):
            for c in row:
                m = RE_FOTO_INLINE.match(c.texto)
                if m and not RE_SEC.match(c.texto):
                    atual = [m.group(1).strip(), m.group(2).strip(), c.y0, col]
                    ent.append(atual)
                elif atual is not None:
                    atual[1] = (atual[1] + " " + c.texto).strip()
                else:
                    ent.append(["", c.texto, c.y0, col])
    ent.sort(key=lambda e: (round(e[2] / 12), e[3]))
    return cab, [tuple(e) for e in ent]


# ---------------------------------------------------------------- OAC ViaOeste: partes I a IV
def eh_titulo_oac(c: Cel) -> bool:
    return c.texto in SECOES_OAC or bool(RE_PARTE.match(c.texto)) or c.texto == "FICHA DE CADASTRO E INSPEÇÃO DE OAC"


def ler_oac1(pag: Pag, f: Ficha, legenda_canonica: list[str]) -> None:
    ids = [c for c in pag.cels if RE_ID_OAC.match(c.texto)]
    if ids:
        f.campos["codigo_ficha"] = ids[0].texto
    cels = [c for c in pag.cels if c not in ids and c.texto not in ("FICHA DE CADASTRO E INSPEÇÃO DE OAC",)
            and not RE_PARTE.match(c.texto)]
    _, secs = secoes_por_titulo(cels, lambda c: c.texto in SECOES_OAC)
    for tit, cs in secs:
        s = Secao(tit.texto)
        rows = agrupar_linhas(cs)
        if tit.texto == "Terminologia/ Legenda":
            linhas = [" ".join(c.texto for c in r) for r in rows]
            if not legenda_canonica:
                legenda_canonica.extend(linhas)
            if linhas == legenda_canonica:
                s.linhas = ["@LEGENDA_PADRAO"]
            else:
                s.linhas = [esc(l) for l in linhas]
                f.notas.append("legenda diferente da legenda padrão")
        elif tit.texto == "Croqui":
            s.linhas = [esc(" ".join(c.texto for c in r)) for r in rows]
        else:
            campos_das_linhas(rows, s.campos)
        s.pagina = pag.n
        f.secoes.append(s)


HEADS_APOS = {"Boca(s)", "Corpo", "Caixa(s)", "Entorno"}
RE_MARC = re.compile(r"^[x\-123]$")


def linha_marcadores(row: list[Cel]) -> str:
    """Uma linha do formulário de inspeção de OAC: junta cada caixa (x, nota 1 a 3 ou -) ao seu texto."""
    toks: list[str] = []
    i = 0
    while i < len(row):
        c = row[i]
        ant = row[i - 1] if i else None
        if RE_MARC.match(c.texto) and (c.x1 - c.x0) < 14 and not (ant is not None and ant.texto.endswith(":")):
            prox = row[i + 1] if i + 1 < len(row) else None
            if ant is not None and ant.texto in HEADS_APOS and c.x0 - ant.x1 < 40 and toks:
                toks[-1] += f" [{c.texto}]"
            elif prox is not None and prox.x0 - c.x1 < 40 and not RE_MARC.match(prox.texto):
                toks.append(f"[{c.texto}] {esc(prox.texto)}")
                i += 1
            else:
                toks.append(f"[{c.texto}]")
        else:
            toks.append(esc(c.texto))
        i += 1
    out = ""
    for t in toks:
        out += (" " if out.endswith(":") or not out else " | ") + t
    return out


def ler_oac2(pag: Pag, f: Ficha) -> None:
    cels = [c for c in pag.cels if not RE_ID_OAC.match(c.texto) and c.texto != "FICHA DE CADASTRO E INSPEÇÃO DE OAC"
            and not c.texto.startswith("PARTE II - ")]
    ant, secs = secoes_por_titulo(cels, lambda c: c.texto in ("Análise Expedita", "Soluções Preliminares")
                                  or c.texto.startswith("PARTE III"))
    # bloco inicial: data, empresa e situação da entrada e da saída
    s = Secao("Entrada e saída")
    rows = agrupar_linhas(ant)
    cab = [r for r in rows if r[0].texto in ("Data:", "Empresa:")]
    campos_das_linhas(cab, s.campos)
    resto = [r for r in rows if r not in cab]
    marc = [c for r in resto for c in r if RE_MARC.match(c.texto) and (c.x1 - c.x0) < 14]
    s.linhas = [l for l in (_linha_opcoes(r, marc, ("Encontrada", "Não Encontrada"), resto[k - 1] if k else [])
                            for k, r in enumerate(resto)) if l]
    s.pagina = pag.n
    f.secoes.append(s)
    for tit, cs in secs:
        s = Secao(tit.texto)
        rows = agrupar_linhas(cs)
        if tit.texto == "Soluções Preliminares":
            marc = [c for r in rows for c in r if RE_MARC.match(c.texto) and (c.x1 - c.x0) < 14]
            s.linhas = [l for l in (_linha_opcoes(r, marc, None, rows[k - 1] if k else []) for k, r in enumerate(rows)) if l]
        else:
            s.linhas = [linha_marcadores(r) for r in rows]
        s.pagina = pag.n
        f.secoes.append(s)


def _linha_opcoes(row: list[Cel], marcadores: list[Cel], prefixos: tuple | None, anterior: list[Cel]) -> str:
    """Opções de marcar: "[x]" quando há marca na caixa; "[ ]" quando a caixa está vazia (não há texto na caixa)."""
    toks = []
    for k, c in enumerate(row):
        if RE_MARC.match(c.texto) and (c.x1 - c.x0) < 14 and not (k and row[k - 1].texto.endswith(":")
                                                                     and row[k - 1].texto not in ("Entrada:", "Saída:")):
            continue
        marca = next((m for m in marcadores if 4 <= c.x0 - m.x1 <= 30 and abs(m.yc - c.yc) <= 6), None)
        continuacao = any(abs(c.x0 - a.x0) <= 3 and -1 <= c.y0 - a.y1 <= 3 for a in anterior)
        valor_de_rotulo = k > 0 and row[k - 1].texto.endswith(":")
        opcao = (c.x0 > 85 and not c.texto.startswith("Observações") and not c.texto.endswith(":")
                 and not continuacao and not valor_de_rotulo
                 and (prefixos is None or any(c.texto.startswith(p) for p in prefixos)))
        if marca is not None:
            toks.append(f"[{marca.texto}] {esc(c.texto)}")
        elif opcao:
            toks.append(f"[ ] {esc(c.texto)}")
        else:
            toks.append(esc(c.texto))
    out = ""
    for t in toks:
        out += (" " if out.endswith(":") or not out else " | ") + t
    return out


def esc(t: str) -> str:
    return escapar_md(t)


# ---------------------------------------------------------------- montagem das fichas do A.1
@dataclass
class Sep:
    pagina: int
    linhas: list[str]


def valor(f: Ficha, *rotulos: str) -> str:
    alvo = {r.casefold() for r in rotulos}
    for c in f.cab + [c for s in f.secoes for c in s.campos]:
        if c.rotulo and c.rotulo.casefold().rstrip(":") in alvo and c.valor:
            return c.valor
    return ""


def norm_rodovia(t: str) -> str:
    m = re.search(r"SP[\s-]?0?(\d{2,3})", t.upper())
    if m:
        return "SP-" + m.group(1).zfill(3)
    return t.strip()


def parse_km(t: str) -> float | None:
    m = RE_KM.search(t or "")
    if not m:
        return None
    return round(int(m.group(1)) + float(m.group(2).replace(",", ".")) / 1000, 4)


def normalizar_a1(f: Ficha) -> None:
    c = f.campos
    rod = valor(f, "Rodovia")
    c["rodovia_original"] = rod
    c["rodovia"] = norm_rodovia(rod) if rod else ""
    c["km_original"] = valor(f, "km")
    c["km"] = parse_km(c["km_original"])
    c["sentido"] = valor(f, "Sentido")
    c["obra"] = valor(f, "Obra") or valor(f, "Tipo de dispositivo")
    c["pista"] = valor(f, "Pista de Interferência")
    c["data"] = valor(f, "DATA DA INSPEÇÃO", "Data")
    c["codigo"] = valor(f, "CÓDIGO")
    c["numero"] = valor(f, "OAE", "OAC")
    coord = valor(f, "Coordenadas")
    m = RE_COORD.search(coord)
    if m:
        c["lat"], c["lon"] = float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))
    else:
        c["lat"] = c["lon"] = None
    c["coord_original"] = coord


def montar_a1(doc: pymupdf.Document, verboso: bool = False) -> tuple[list[Ficha | Sep], list[tuple[int, str, str]], dict]:
    itens: list[Ficha | Sep] = []
    descartes: list[tuple[int, str, str]] = []
    atual: Ficha | None = None
    legenda = legenda_padrao_global
    legenda.clear()
    cab_ref: dict[int, set] = {}
    estat = collections.Counter()
    for i in range(doc.page_count):
        pag = carregar_pagina(doc[i], i + 1)
        for t in pag.rodape:
            descartes.append((pag.n, "cabeçalho ou rodapé repetido", t))
        for t in pag.ocultos:
            descartes.append((pag.n, "texto oculto sob imagem", t))
        tp = tipo_a1(pag)
        estat[tp] += 1
        if tp in ("fotos", "oac4"):
            for c in pag.cels:
                if c.texto in ("FOTOS", "Fotos"):
                    descartes.append((pag.n, "título repetido das páginas de fotos", c.texto))
        if tp == "sep":
            itens.append(Sep(pag.n, [esc(" ".join(c.texto for c in r)) for r in agrupar_linhas(pag.cels)]))
            atual = None
            continue
        if tp in ("dados", "oac1"):
            ts = texto_pagina(pag)
            if tp == "oac1":
                atual = Ficha("OAC", "viaoeste-oac", pag.n, [pag.n])
                ler_oac1(pag, atual, legenda)
                for t in [c.texto for c in pag.cels if c.texto == "FICHA DE CADASTRO E INSPEÇÃO DE OAC" or RE_PARTE.match(c.texto)]:
                    descartes.append((pag.n, "cabeçalho repetido da ficha de OAC", t))
                for sc in atual.secoes:
                    if sc.titulo == "Croqui" and not (sc.linhas or sc.campos):
                        descartes.append((pag.n, "título de seção sem texto (a seção é um desenho)", sc.titulo))
                if any(sc.linhas == ["@LEGENDA_PADRAO"] for sc in atual.secoes):
                    estat["legenda padrão"] += 1
                    if estat["legenda padrão"] > 1:   # a primeira fica na página-índice
                        descartes.append((pag.n, "legenda padrão repetida (fica uma vez na página-índice)", " ".join(legenda)))
            else:
                oac = any(t.startswith("OAC:") for t in ts) or any(t == "OAC:" for t in ts)
                via = any("VIAOESTE" in t.upper() for t in ts)
                atual = Ficha("OAC" if oac else "OAE", ("viaoeste-" if via else "egis-") + ("oac" if oac else "oae"),
                              pag.n, [pag.n])
                ler_formulario(pag, atual)
                cab_ref[pag.n] = {c.texto for c in atual_cab_cels(pag)}
            itens.append(atual)
            continue
        if atual is None:
            itens.append(Sep(pag.n, [esc(" ".join(c.texto for c in r)) for r in agrupar_linhas(pag.cels)]))
            estat["pagina sem ficha"] += 1
            continue
        atual.paginas.append(pag.n)
        if tp == "oac2":
            ler_oac2(pag, atual)
            for c in pag.cels:
                if RE_ID_OAC.match(c.texto) and c.texto != atual.campos.get("codigo_ficha"):
                    atual.notas.append(f"pg. {pag.n}: código do cabeçalho difere ({c.texto})")
            for t in [c.texto for c in pag.cels if RE_ID_OAC.match(c.texto) or c.texto in
                      ("FICHA DE CADASTRO E INSPEÇÃO DE OAC",) or c.texto.startswith("PARTE II - ")]:
                descartes.append((pag.n, "cabeçalho repetido da ficha de OAC", t))
        else:   # fotos (OAE) ou oac4
            cab, ents = ler_fotos(pag, "oae" if tp == "fotos" else "oac")
            if tp == "oac4":
                rep = [c for c in cab]
                id_ = [c for c in rep if RE_ID_OAC.match(c.texto)]
                if id_ and id_[0].texto != atual.campos.get("codigo_ficha"):
                    atual.notas.append(f"pg. {pag.n}: código do cabeçalho difere ({id_[0].texto})")
                camp: list[Campo] = []
                campos_das_linhas(agrupar_linhas([c for c in rep if not RE_ID_OAC.match(c.texto) and not eh_titulo_oac(c)]), camp)
                for k in camp:
                    ref = valor(atual, k.rotulo or "") if k.rotulo else ""
                    if k.rotulo and ref and ref != k.valor:
                        atual.notas.append(f"pg. {pag.n}: {k.rotulo} difere da pg. {atual.pagina} ({k.valor})")
                dif = {k.rotulo for k in camp if k.rotulo and valor(atual, k.rotulo) and valor(atual, k.rotulo) != k.valor}
                for c in rep:
                    if any(c.texto.startswith(r) for r in dif if r):
                        continue
                    descartes.append((pag.n, "identificação repetida nas páginas de fotos de OAC", c.texto))
            else:
                ref = cab_ref.get(atual.pagina, set())
                for c in cab:
                    if ref and c.texto not in ref:
                        if re.match(r"^\d{2}/\d{2}/\d{4}$", c.texto) and atual.campos.get("data"):
                            atual.notas.append(f"pg. {pag.n}: a data no cabeçalho é \"{c.texto}\"; na pg. {atual.pagina} é \"{atual.campos['data']}\"")
                        else:
                            atual.notas.append(f"pg. {pag.n}: o cabeçalho da página traz \"{c.texto}\", que não está na pg. {atual.pagina}")
                    else:
                        descartes.append((pag.n, "cabeçalho repetido nas páginas de fotos de OAE", c.texto))
            for rot, leg, y, col in ents:
                atual.fotos.append((pag.n, rot, leg))
            if not ents:
                atual.notas.append(f"pg. {pag.n}: página de fotos sem legendas")
    for it in itens:
        if isinstance(it, Ficha):
            normalizar_a1(it)
            if it.tipo == "OAC" and it.modelo == "viaoeste-oac":
                pass
    return itens, descartes, dict(estat)


def atual_cab_cels(pag: Pag) -> list[Cel]:
    heads = [c for c in pag.cels if RE_SEC.match(c.texto)]
    y_head = min((c.y0 for c in heads), default=1e9)
    return [c for c in pag.cels if c.y0 < y_head - 1]


# ---------------------------------------------------------------- Markdown das fichas
def marcador(n: int) -> str:
    return f"pg. {n} ^pg{n}"


def bullet(t: str) -> str:
    # "- [ ] texto" viraria caixa de seleção no Quartz; o word joiner (U+2060, invisível) antes do colchete evita isso
    if t.startswith("["):
        t = "⁠" + t
    return f"- {t}"


def render_campos(campos: list[Campo], juntar_sem_rotulo: bool = False, titulos: frozenset = frozenset()) -> list[str]:
    out: list[str] = []
    sem: list[str] = []

    def fecha():
        if sem:
            out.append(bullet(" · ".join(sem)))
            sem.clear()

    i = 0
    while i < len(campos):
        c = campos[i]
        # coordenadas UTM do cadastro de OAC (Zona, Montante E1 N1, Jusante E2 N2)
        if c.rotulo == "Coordenadas" and not c.valor:
            fim = next((j for j, k in enumerate(campos[i:], i) if k.rotulo == "N2"), None)
            blocos = {k.rotulo: k.valor for k in campos[i:fim + 1]} if fim is not None else {}
            if fim is not None and {"Zona", "E1", "N1", "E2", "N2"} <= blocos.keys():
                fecha()
                out.append(bullet(f"**Coordenadas** (Sirgas 2000, UTM): **Zona** {esc(blocos['Zona'])} · **Montante** E1 {esc(blocos['E1'])}, "
                                  f"N1 {esc(blocos['N1'])} · **Jusante** E2 {esc(blocos['E2'])}, N2 {esc(blocos['N2'])}"))
                i = fim + 1
                continue
        if c.rotulo is None and c.valor in titulos:
            fecha()
            out += ["", f"**{esc(c.valor)}**", ""]
        elif c.rotulo is None:
            if juntar_sem_rotulo:
                sem.append(esc(c.valor))
            else:
                out.append(bullet(esc(c.valor)))
        else:
            fecha()
            out.append(bullet(f"**{esc(c.rotulo)}**: {esc(c.valor)}".rstrip()))
        i += 1
    fecha()
    return out


def render_secao(s: Secao) -> list[str]:
    if s.linhas == ["@LEGENDA_PADRAO"]:
        return [f"**{esc(s.titulo)}**", "", "Legenda padrão das fichas de OAC da ViaOeste: veja a [[apendice-a1-cadastro-oae-oac#Legenda padrão dos tipos de dispositivo|página-índice]]."]
    blocos: list[str] = []
    lista = render_campos(s.campos, juntar_sem_rotulo=s.titulo.startswith("F "))
    lista += [bullet(l.strip()) for l in s.linhas if l.strip()]
    if lista:
        blocos.append("\n".join(lista))
    blocos += [esc(p) for p in s.paragrafos]
    if not blocos:
        return []
    return [f"**{esc(s.titulo)}**", "", "\n\n".join(blocos)]


def titulo_ficha(f: Ficha) -> str:
    c = f.campos
    rod = c["rodovia"] or c["rodovia_original"] or "sem rodovia"
    km = c["km_original"] or "sem km"
    if f.modelo == "viaoeste-oac":
        extra = f" – {c['obra']}" + (f", pista de interferência {c['pista']}" if c["pista"] else "")
        return f"{rod} km {km}{extra} – OAC {c.get('codigo_ficha', '')} (pg. {f.pagina})"
    num = f" ({f.tipo} {c['numero']})" if c["numero"] and f.tipo == "OAE" and f.modelo == "viaoeste-oae" else ""
    sent = f", sentido {c['sentido']}" if c["sentido"] else ""
    return f"{rod} km {km}{sent} – {c['obra']}{num} (pg. {f.pagina})"


def render_ficha(f: Ficha) -> str:
    c = f.campos
    ult = f.paginas[-1]
    pgs = f"pg. {f.pagina}" if ult == f.pagina else f"pgs. {f.pagina}–{ult}"
    rot = {"egis-oae": "OAE (modelo Egis)", "viaoeste-oae": "OAE (modelo ViaOeste)", "egis-oac": "OAC (modelo Egis)",
           "viaoeste-oac": "OAC (modelo ViaOeste)"}[f.modelo]
    out = [f"### {esc(titulo_ficha(f))}", "",
           f"Ficha de {rot} · {esc(c['rodovia'] or c['rodovia_original'])} · km {esc(c['km_original'])} · {pgs} ^f{f.pagina}", ""]
    for n in f.paginas:
        out += [marcador(n), ""]
        if n == f.pagina:
            if f.modelo == "viaoeste-oac" and c.get("codigo_ficha"):
                out += [bullet(f"{esc(c['codigo_ficha'])} (identificador no topo das páginas da ficha)"), ""]
            if f.cab:
                out += ["**Cabeçalho do formulário**", "", "\n".join(render_campos(f.cab, juntar_sem_rotulo=False)), ""]
        for s in f.secoes:
            if s.pagina == n:
                r = render_secao(s)
                if r:
                    out += r + [""]
        fs = [(rot_, leg) for pg, rot_, leg in f.fotos if pg == n]
        if fs:
            out += ["**Fotos** (as imagens não são reproduzidas; legendas do original)", ""]
            out += ["\n".join(bullet(f"{esc(r)}: {esc(l)}" if r else esc(l)) for r, l in fs), ""]
    if f.notas:
        out += ["**Diferenças dentro do original**", "", "\n".join(bullet(esc(n)) for n in f.notas), ""]
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------- páginas: cabeçalho, grupos, índice
def cabecalho(titulo: str, resumo: str, fonte: dict, npag: int, extra: str = "") -> str:
    bt = chr(96)
    origem = f"{bt}{fonte['raw']}{bt}" if not fonte.get("artesp_pdf") else f"[{fonte['arquivo']}]({fonte['artesp_pdf']})"
    if fonte.get("artesp_confere"):
        confere = (f" Arquivo idêntico ao do pacote publicado pela ARTESP ([{fonte['artesp_recurso']}]({fonte['artesp_conjunto']}); "
                   f"SHA-256 conferido em {fonte['conferido_em']}).")
    else:
        confere = f" {fonte.get('nota', '')}".rstrip()
    return "\n".join([
        "---", f'title: "{titulo}"', "termos_do_contrato: true", "---", "",
        f"# {titulo}", "",
        f"**Resumo**: {resumo}", "",
        f"**Fontes**: {origem}, {npag} páginas, SHA-256 {bt}{fonte['sha256'][:16]}…{bt}.{confere}", "",
        f"**Última atualização**: {date.today().isoformat()}", "",
        "> [!note] Texto integral reproduzido do documento oficial; não editar à mão",
        f"> Página gerada por {bt}scripts/contrato_fichas.py{bt}. Cabeçalhos e rodapés repetidos foram removidos. "
        "Os marcadores \"pg. N\" indicam o início de cada página do PDF. As fotos não são reproduzidas; as legendas ficam como texto. "
        + extra + "Análises ficam em páginas próprias, como [[contrato-concessao-nova-raposo]].",
        "", "---", "",
    ])


def slug_rodovia(f: Ficha) -> str:
    r = f.campos["rodovia"] or f.campos["rodovia_original"]
    return re.sub(r"[^a-z0-9]+", "-", r.lower()).strip("-") or "sem-rodovia"


def agrupar_a1(itens: list[Ficha | Sep]) -> list[dict]:
    """Grupos de páginas: tipo (oae, oac) por rodovia, na ordem do PDF; divide grupos grandes em partes."""
    grupos: dict[tuple, dict] = {}
    ordem: list[tuple] = []
    seps: list[Sep] = []
    for it in itens:
        if isinstance(it, Sep):
            seps.append(it)
            continue
        chave = (it.tipo.lower(), slug_rodovia(it))
        if chave not in grupos:
            grupos[chave] = {"tipo": it.tipo, "rodovia": it.campos["rodovia"] or it.campos["rodovia_original"],
                             "chave": chave, "itens": []}
            ordem.append(chave)
        g = grupos[chave]
        g["itens"].extend(seps)
        seps = []
        g["itens"].append(it)
    if seps:
        grupos[ordem[-1]]["itens"].extend(seps)
    return [grupos[k] for k in ordem]


def render_sep(s: Sep) -> str:
    return "\n".join([marcador(s.pagina), "", "\n".join(bullet(l) for l in s.linhas if l.strip()), ""])


def dividir(grupo: dict, limite: int, tam) -> list[list]:
    """Divide os itens do grupo em partes de tamanho parecido, sem passar do limite; corta antes de uma ficha."""
    total = sum(tam(it) for it in grupo["itens"])
    n = max(1, -(-total // limite))
    alvo = total / n
    partes, atual, soma = [], [], 0
    for it in grupo["itens"]:
        t = tam(it)
        if atual and isinstance(it, Ficha) and len(partes) < n - 1 and soma + t / 2 > alvo:
            partes.append(atual)
            atual, soma = [], 0
        atual.append(it)
        soma += t
    if atual:
        partes.append(atual)
    return partes


def pontos_a1(fichas: list[Ficha]) -> list[dict]:
    from pyproj import Transformer
    tr = Transformer.from_crs(31983, 4674, always_xy=True)
    pts = []
    for f in fichas:
        c = f.campos
        lat, lon, nota = c["lat"], c["lon"], ""
        if lat is None and f.modelo == "viaoeste-oac":
            camp = {k.rotulo: k.valor for s in f.secoes for k in s.campos if k.rotulo}
            try:
                e, n = float(camp["E1"]), float(camp["N1"])
                lon, lat = tr.transform(e, n)
                lat, lon = round(lat, 6), round(lon, 6)
                nota = "; lat/lon convertidos das coordenadas UTM de montante (E1, N1; Sirgas 2000, fuso 23S)"
            except (KeyError, ValueError):
                pass
        rod = c["rodovia"] or c["rodovia_original"]
        pts.append({"id": f"a1-f{f.pagina}", "rodovia": rod, "km": c["km"], "km_fim": None,
                    "sentido": c["sentido"] or None, "lat": lat, "lon": lon, "pagina": f.pagina, "ancora": f"^f{f.pagina}",
                    "rotulo": f"{f.tipo} {c['obra']}" + (f", pista {c['pista']}" if c["pista"] else "") + nota})
    return pts


def tabela_md(cab: list[str], linhas: list[list[str]]) -> str:
    out = ["| " + " | ".join(cab) + " |", "|" + "|".join("---" for _ in cab) + "|"]
    for l in linhas:
        out.append("| " + " | ".join(re.sub(r"(?<!\\)\|", r"\\|", x).replace("\n", " ") for x in l) + " |")
    return "\n".join(out)


def gravar(caminho: Path, texto: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8", newline="\n")


def gerar_a1(escrever: bool = True) -> dict:
    fontes = ler_fontes()
    fonte = fontes[nfc(DOC_A1)]
    doc = pymupdf.open(stream=ler_pdf(DOC_A1), filetype="pdf")
    itens, descartes, estat = montar_a1(doc)
    fichas = [i for i in itens if isinstance(i, Ficha)]
    grupos = agrupar_a1(itens)
    rend: dict[int, str] = {}
    for it in itens:
        rend[id(it)] = render_ficha(it) if isinstance(it, Ficha) else render_sep(it)
    paginas: dict[str, str] = {}
    slug_de: dict[int, str] = {}
    meta: list[dict] = []
    nomes = {"oae": "Obras de arte especiais (OAE)", "oac": "Obras de arte correntes (OAC)"}
    base_slug = "apendice-a1"
    for g in grupos:
        partes = dividir(g, LIMITE_KB * 1024 - 6000, lambda it: len(rend[id(it)].encode("utf-8")))
        for k, parte in enumerate(partes, 1):
            slug = f"{base_slug}-{g['chave'][0]}-{g['chave'][1]}" + (f"-parte-{k}" if len(partes) > 1 else "")
            fs = [x for x in parte if isinstance(x, Ficha)]
            rng = (f"fichas das pgs. {min(x.pagina for x in fs)} a {max(x.paginas[-1] for x in fs)}") if fs else ""
            titulo = (f"Apêndice A.1 – {nomes[g['chave'][0]]} – {g['rodovia']}" + (f" (parte {k} de {len(partes)})" if len(partes) > 1 else ""))
            resumo = (f"Fichas de {nomes[g['chave'][0]]} da rodovia {g['rodovia']} no cadastro do Apêndice A.1 do contrato "
                      f"({len(fs)} fichas; {rng}): localização, histórico das inspeções, estado da estrutura, terapias e legendas das fotos.")
            conv = ("Nas fichas de OAC da ViaOeste, \"[x]\" marca uma caixa assinalada no formulário, \"[ ]\" uma caixa vazia e \"[1]\", \"[2]\" e \"[3]\" "
                    "as notas de criticidade. ") if g["chave"][0] == "oac" else ""
            corpo = f"## {nomes[g['chave'][0]]} – {g['rodovia']}\n\nÍndice com todas as fichas: [[apendice-a1-cadastro-oae-oac]].\n\n"
            corpo += "\n".join(rend[id(x)] for x in parte)
            paginas[slug] = cabecalho(titulo, resumo, fonte, doc.page_count, conv) + corpo
            for x in fs:
                slug_de[x.pagina] = slug
            meta.append({"slug": slug, "titulo": titulo, "grupo": g, "fichas": fs, "itens": parte})
    # índice
    cont = collections.Counter((f.tipo, f.campos["rodovia"] or f.campos["rodovia_original"]) for f in fichas)
    linhas = []
    for f in fichas:
        c = f.campos
        s_ = slug_de[f.pagina]
        linhas.append([f.tipo, c["rodovia"] or c["rodovia_original"], c["km_original"], c["sentido"] or c["pista"] or "",
                       (c["obra"] or "")[:70], c["data"], f"[[{s_}#^f{f.pagina}\\|ficha]]", f"[[{s_}#^pg{f.pagina}\\|pg. {f.pagina}]]"])
    resumo_idx = ("Índice das fichas do Apêndice A.1 do contrato (cadastro de obras de arte especiais e correntes do Lote Nova Raposo): "
                  "rodovia, km, sentido, obra, data da inspeção e página do PDF de cada ficha.")
    tot = collections.Counter(f.tipo for f in fichas)
    idx = cabecalho("Apêndice A.1 – Cadastro de OAE e OAC (índice das fichas)", resumo_idx, fonte, doc.page_count)
    idx += ("## Como ler este apêndice\n\n"
            f"O PDF tem {doc.page_count} páginas e {len(fichas)} fichas ({tot['OAE']} de OAE e {tot['OAC']} de OAC). "
            "Cada ficha ocupa uma página de dados e uma ou mais páginas de fotos. As fotos não são reproduzidas aqui; "
            "as legendas, que descrevem os defeitos, ficam como texto. Para ver a foto, abra a página indicada no PDF do original. "
            "Cada coluna \"ficha\" leva ao texto da ficha; cada coluna \"pg.\" leva ao início da página no texto.\n\n"
            "Há quatro modelos de formulário: OAE e OAC da concessionária Egis (SP-270, SP-029 e trechos municipais de Cotia e Embu das Artes) "
            "e OAE e OAC da CCR ViaOeste (SP-280). O campo \"sentido\" reproduz o valor do original (\"T\", \"L\", \"O\", \"Leste\" etc.), sem tradução.\n\n"
            "## Fichas por tipo e rodovia\n\n"
            + tabela_md(["Tipo", "Rodovia", "Fichas", "Página com o texto"],
                        [[t, r, str(n), ", ".join(f"[[{m['slug']}]]" for m in meta if m["grupo"]["tipo"] == t and
                                                  (m["grupo"]["rodovia"] == r))] for (t, r), n in sorted(cont.items())]) + "\n\n"
            "## Todas as fichas\n\n" + tabela_md(["Tipo", "Rodovia", "km", "Sentido ou pista", "Obra", "Data da inspeção", "Ficha", "PDF"], linhas) + "\n\n")
    if legenda_padrao_global:
        idx += "## Legenda padrão dos tipos de dispositivo\n\nTexto que se repete em todas as fichas de OAC da ViaOeste (Parte I, \"Terminologia/ Legenda\"):\n\n"
        idx += "\n".join(bullet(esc(l)) for l in legenda_padrao_global) + "\n"
    paginas["apendice-a1-cadastro-oae-oac"] = idx
    return {"paginas": paginas, "meta": meta, "fichas": fichas, "descartes": descartes, "estat": estat, "slug_de": slug_de,
            "npag": doc.page_count, "legenda": legenda_padrao_global}


legenda_padrao_global: list[str] = []


def resumo_descartes(descartes: list[tuple[int, str, str]]) -> dict:
    """Por categoria: ocorrências, contagem de palavras e páginas. Não guarda o texto (os caminhos de arquivo ocultos trazem nomes de pessoas)."""
    from contrato_verificar import palavras
    res: dict = {}
    for pg, cat, t in descartes:
        r = res.setdefault(cat, {"ocorrencias": 0, "paginas": set(), "palavras": collections.Counter()})
        r["ocorrencias"] += 1
        r["paginas"].add(pg)
        r["palavras"] += palavras(t)
    return {c: {"ocorrencias": r["ocorrencias"], "paginas": len(r["paginas"]), "palavras": dict(r["palavras"])} for c, r in res.items()}


def salvar_a1(r: dict, escrever: bool) -> None:
    FICHAS.mkdir(parents=True, exist_ok=True)
    tams = {}
    for slug, txt in r["paginas"].items():
        tams[slug] = len(txt.encode("utf-8"))
        if escrever:
            gravar(SAIDA_MD / f"{slug}.md", txt)
    if not escrever:
        return
    for m in r["meta"]:
        fs = m["fichas"]
        anc = {}
        for it in m["itens"]:
            pgs = it.paginas if isinstance(it, Ficha) else [it.pagina]
            for n in pgs:
                anc[f"pg{n}"] = f"pg. {n}"
            if isinstance(it, Ficha):
                anc[f"f{it.pagina}"] = titulo_ficha(it)
        gravar(FICHAS / f"ancoras-{m['slug']}.json", json.dumps({"ancoras": anc, "clausulas": {}}, ensure_ascii=False, indent=1) + "\n")
        pts = pontos_a1(fs)
        gravar(FICHAS / f"{m['slug']}-pontos.json", json.dumps(
            {"fonte": m["slug"], "gerado_por": "scripts/contrato_fichas.py", "pontos": pts}, ensure_ascii=False, indent=1) + "\n")
    gravar(FICHAS / "ancoras-apendice-a1-cadastro-oae-oac.json", json.dumps({"ancoras": {}, "clausulas": {}, "titulos": {}}) + "\n")
    gravar(FICHAS / "descartes-a1.json", json.dumps(resumo_descartes(r["descartes"]), ensure_ascii=False) + "\n")
    print({s: f"{t // 1024} KB" for s, t in tams.items()})


# ---------------------------------------------------------------- Apêndice B (passivos)
TITULOS_B = {"Localização do Passivo", "Causa Geradora", "Local do Passivo", "Centro de Custo", "Tipologia de Passivo",
             "Gravidade da Situação", "Dimensões da Ocorrência", "Dimensão da Ocorrência", "Observações Relevantes:",
             "Diretrizes Técnicas para Recuperação/ Remediação"}
SUBTITULOS_B = {"Em Relação à Rodovia", "Em Relação ao Meio Ambiente"}


@dataclass
class Passivo:
    pagina: int
    modelo: int                       # 1: tabela com caixas "X"; 2: texto "rótulo: valor"
    secoes: list[Secao] = field(default_factory=list)
    campos: dict = field(default_factory=dict)
    marcados: dict = field(default_factory=dict)   # seção -> opções marcadas
    notas: list[str] = field(default_factory=list)


def linha_opcoes_b(row: list[Cel], marcados: list[str]) -> str:
    toks = []
    for k, c in enumerate(row):
        if c.texto == "X":
            continue
        if c.texto == "Projeto-Tipo" and k + 1 < len(row):
            toks.append(f"**Projeto-Tipo**: {esc(row[k + 1].texto)}")
            break
        if c.texto in SUBTITULOS_B:
            toks.append(esc(c.texto))
            continue
        prox = row[k + 1] if k + 1 < len(row) else None
        if prox is not None and prox.texto == "X":
            toks.append(f"[x] {esc(c.texto)}")
            marcados.append(c.texto)
        else:
            toks.append(f"[ ] {esc(c.texto)}")
    return " | ".join(toks)


def ler_passivo(pag: Pag) -> Passivo:
    p = Passivo(pag.n, 2 if pag.larg > 2000 else 1)
    corte = pag.larg * (0.45 if p.modelo == 2 else 0.5)
    esq = [c for c in pag.cels if c.x0 < corte and c.texto != "Caracterização do Passivo"]
    dir_ = [c for c in pag.cels if c.x0 >= corte]
    p.campos["titulo_pagina"] = any(c.texto == "Caracterização do Passivo" for c in pag.cels)
    if p.modelo == 1:
        ant, secs = secoes_por_titulo(esq, lambda c: c.texto in TITULOS_B)
        s = Secao("Identificação")
        campos_das_linhas(agrupar_linhas(ant, fundir=0), s.campos)
        p.secoes.append(s)
        for tit, cs in secs:
            s = Secao(tit.texto.rstrip(":"))
            rows = agrupar_linhas(cs, fundir=0)
            if tit.texto in ("Localização do Passivo", "Dimensões da Ocorrência"):
                campos_das_linhas(rows, s.campos)
            elif tit.texto == "Observações Relevantes:":
                s.paragrafos = paragrafos(rows)
            else:
                marc: list[str] = []
                s.linhas = [linha_opcoes_b(r, marc) for r in rows]
                p.marcados[s.titulo] = marc
            p.secoes.append(s)
    else:
        s = Secao("Caracterização do Passivo")
        campos_das_linhas(agrupar_linhas(esq, fundir=0), s.campos)
        # valor na linha abaixo do rótulo ("Projeto-Tipo:" e, abaixo, "1,7"); coordenadas UTM em duas células
        novos: list[Campo] = []
        for c in s.campos:
            if c.rotulo is None and novos and novos[-1].rotulo and not novos[-1].valor:
                novos[-1].valor = c.valor
            elif c.rotulo is None and novos and novos[-1].rotulo == "Coordenadas" and re.search(r"m [ENS]$", c.valor):
                novos[-1].valor += "; " + c.valor
            else:
                novos.append(c)
        s.campos = novos
        p.secoes.append(s)
    s = Secao("Registro fotográfico")
    s.linhas = [esc(" ".join(c.texto for c in r)) for r in agrupar_linhas(dir_)]
    p.secoes.append(s)
    return p


def campos_passivo(p: Passivo) -> dict:
    todos = {c.rotulo.casefold(): c.valor for s in p.secoes for c in s.campos if c.rotulo}
    c: dict = {}
    c["rodovia_original"] = todos.get("rodovia", "")
    c["codigo"] = todos.get("código do passivo", "")
    c["km_original"] = todos.get("quilometragem", "")
    c["km"] = parse_km(c["km_original"])
    c["municipio"] = todos.get("município", "")
    c["pista"] = todos.get("pista", "")
    c["data"] = todos.get("data", "")
    c["coord_original"] = todos.get("coordenadas", "")
    # a rodovia do passivo: texto do campo "Rodovia" (SP280, SP029 ou nome de avenida)
    rod = c["rodovia_original"]
    c["rodovia"] = norm_rodovia(rod) if re.search(r"SP[\s-]?\d{2,3}", rod.upper()) else rod
    c["lat"] = c["lon"] = None
    # decimais impressos no mapa do modelo 2: "-23.5670531, -46.9275367"
    for s in p.secoes:
        for l in s.linhas:
            m = re.match(r"^(-?\d{2}\.\d+), (-?\d{2}\.\d+)$", l.strip())
            if m:
                c["lat"], c["lon"] = float(m.group(1)), float(m.group(2))
    c["utm"] = None
    co = c["coord_original"]
    m = re.search(r"([\d.]+(?:,\d+)?)\s*m E;?\s*([\d.]+(?:,\d+)?)\s*m S", co)
    if m:
        c["utm"] = (float(m.group(1).replace(".", "").replace(",", ".")), float(m.group(2).replace(".", "").replace(",", ".")))
    return c


def titulo_passivo(p: Passivo) -> str:
    c = p.campos
    return f"{c['rodovia'] or 'sem rodovia'} km {c['km_original'] or 'sem km'} – passivo {c['codigo']}, {c['municipio']} (pg. {p.pagina})"


def render_passivo(p: Passivo) -> str:
    c = p.campos
    out = [f"### {esc(titulo_passivo(p))}", "",
           f"Ficha de passivo · {esc(c['rodovia'] or c['rodovia_original'])} · km {esc(c['km_original'])} · pg. {p.pagina} ^f{p.pagina}", "",
           marcador(p.pagina), ""]
    if c.get("titulo_pagina"):
        out += ["**Caracterização do Passivo**", ""]
    for s in p.secoes:
        lista = render_campos(s.campos, titulos=frozenset(TITULOS_B | SUBTITULOS_B))
        lista += [bullet(l.strip()) for l in s.linhas if l.strip()]
        blocos = []
        if lista:
            blocos.append("\n".join(lista))
        blocos += [esc(x) for x in s.paragrafos]
        if not blocos:
            continue
        if s.titulo not in ("Identificação", "Caracterização do Passivo"):
            out += [f"**{esc(s.titulo)}**", ""]
        out += ["\n\n".join(blocos), ""]
    if p.notas:
        out += ["**Diferenças dentro do original**", "", "\n".join(bullet(esc(n)) for n in p.notas), ""]
    return "\n".join(out).rstrip() + "\n"


def montar_b(doc: pymupdf.Document) -> tuple[list[Passivo], list[Sep], list[tuple[int, str, str]]]:
    passivos, seps, descartes = [], [], []
    for i in range(doc.page_count):
        pag = carregar_pagina(doc[i], i + 1, ocultar_sob_imagens=False)
        for t in pag.rodape:
            descartes.append((pag.n, "cabeçalho ou rodapé repetido", t))
        if not any(c.texto.startswith("Código do Passivo") for c in pag.cels):
            seps.append(Sep(pag.n, [esc(" ".join(c.texto for c in r)) for r in agrupar_linhas(pag.cels)]))
            continue
        p = ler_passivo(pag)
        p.campos.update(campos_passivo(p))
        passivos.append(p)
    return passivos, seps, descartes


def pontos_b(passivos: list[Passivo]) -> list[dict]:
    from pyproj import Transformer
    t1 = Transformer.from_crs(31983, 4674, always_xy=True)
    pts = []
    for p in passivos:
        c = p.campos
        lat, lon, nota = c["lat"], c["lon"], ""
        if lat is None and c["utm"]:
            lon, lat = t1.transform(*c["utm"])
            lat, lon = round(lat, 6), round(lon, 6)
            nota = "; lat/lon convertidos das coordenadas UTM impressas (Sirgas 2000, fuso 23S)"
        pts.append({"id": f"b-f{p.pagina}", "rodovia": c["rodovia"] or c["rodovia_original"], "km": c["km"], "km_fim": None,
                    "sentido": None, "lat": lat, "lon": lon, "pagina": p.pagina, "ancora": f"^f{p.pagina}",
                    "rotulo": f"Passivo {c['codigo']}" + (f", pista {c['pista']}" if c["pista"] else "") + nota})
    return pts


def gerar_b() -> dict:
    fonte = ler_fontes()[nfc(DOC_B)]
    doc = pymupdf.open(stream=ler_pdf(DOC_B), filetype="pdf")
    passivos, seps, descartes = montar_b(doc)
    resumo = ("Texto integral do Apêndice B do contrato de concessão: cadastro dos passivos ambientais da rodovia (processos erosivos nas "
              "SP-270, SP-280 e SP-029), com localização, causa, tipologia, gravidade, dimensões e diretrizes de recuperação de cada ficha.")
    linhas = []
    for p in passivos:
        c = p.campos
        tip = ", ".join(p.marcados.get("Tipologia de Passivo", [])) or next((k.valor for s in p.secoes for k in s.campos
                                                                          if k.rotulo == "Tipologia de Passivo"), "")
        linhas.append([c["rodovia"] or c["rodovia_original"], c["km_original"], c["codigo"], c["municipio"], c["pista"], c["data"], tip,
                       f"[[apendice-b-passivos#^f{p.pagina}\\|ficha]]", f"[[apendice-b-passivos#^pg{p.pagina}\\|pg. {p.pagina}]]"])
    corpo = ("## Como ler este apêndice\n\n"
             f"O PDF tem {doc.page_count} páginas: a capa e {len(passivos)} fichas de passivo, uma por página. As fotos e as imagens de satélite "
             "não são reproduzidas aqui. As fichas das pgs. 2 a 5 usam um formulário em tabela, com \"X\" nas caixas marcadas; "
             "o texto abaixo mostra \"[x]\" para a opção marcada e \"[ ]\" para a opção vazia. As fichas das pgs. 6 a 23 usam o formulário "
             "de texto \"rótulo: valor\", com datas e unidades como no original (a data da pg. 15, por exemplo, está no formato mês/dia/ano).\n\n"
             "## Todas as fichas\n\n"
             + tabela_md(["Rodovia", "km", "Código do passivo", "Município", "Pista", "Data", "Tipologia", "Ficha", "PDF"], linhas) + "\n\n"
             "## Texto das fichas\n\n")
    corpo += "\n".join(render_sep(s) for s in seps) + "\n"
    corpo += "\n".join(render_passivo(p) for p in passivos)
    pagina = cabecalho("Apêndice B – Passivos (cadastro de passivos)", resumo, fonte, doc.page_count) + corpo
    anc = {f"pg{n}": f"pg. {n}" for n in range(1, doc.page_count + 1)}
    anc.update({f"f{p.pagina}": titulo_passivo(p) for p in passivos})
    return {"paginas": {"apendice-b-passivos": pagina}, "passivos": passivos, "descartes": descartes, "npag": doc.page_count,
            "ancoras": {"apendice-b-passivos": anc}, "pontos": {"apendice-b-passivos": pontos_b(passivos)}}


def salvar_b(r: dict, escrever: bool) -> None:
    for slug, txt in r["paginas"].items():
        print(slug, len(txt.encode("utf-8")) // 1024, "KB")
        if escrever:
            gravar(SAIDA_MD / f"{slug}.md", txt)
    if not escrever:
        return
    FICHAS.mkdir(parents=True, exist_ok=True)
    for slug, anc in r["ancoras"].items():
        gravar(FICHAS / f"ancoras-{slug}.json", json.dumps({"ancoras": anc, "clausulas": {}}, ensure_ascii=False, indent=1) + "\n")
        gravar(FICHAS / f"{slug}-pontos.json", json.dumps({"fonte": slug, "gerado_por": "scripts/contrato_fichas.py",
                                                           "pontos": r["pontos"][slug]}, ensure_ascii=False, indent=1) + "\n")
    gravar(FICHAS / "descartes-b.json", json.dumps(resumo_descartes(r["descartes"]), ensure_ascii=False) + "\n")



# ---------------------------------------------------------------- verificação
def verificar() -> int:
    """Completude contra o .txt, âncoras e relatório. Grava dados/contrato/fichas/relatorio-a1.md e relatorio-b.md."""
    from contrato_verificar import RE_ANC, RE_HEAD, RE_LINK, RE_LINK_H, TXT, palavras, slug_heading, texto_md
    paginas = {p.stem: p.read_text(encoding="utf-8") for p in SAIDA_MD.glob("*.md")}
    ids = {s: set(RE_ANC.findall(t)) for s, t in paginas.items()}
    heads = {s: collections.Counter(slug_heading(h) for h in RE_HEAD.findall(t.replace("\\*", "").replace("\\[", "[").replace("\\]", "]")))
             for s, t in paginas.items()}
    ok_geral = True
    for doc, prefixo, desc_json in ((DOC_A1, "apendice-a1", "descartes-a1.json"), (DOC_B, "apendice-b", "descartes-b.json")):
        slugs = sorted(s for s in paginas if s == prefixo or s.startswith(prefixo + "-"))
        if not slugs:
            continue
        linhas = (TXT / (Path(doc).stem + ".txt")).read_text(encoding="utf-8").splitlines()
        ref_txt = "\n".join(l for l in linhas if not any(rx.match(l.strip()) for rx in RODAPES_FICHAS))
        ref_bruta = palavras(ref_txt)
        md = collections.Counter()
        for s in slugs:
            md += palavras(texto_md(paginas[s]))
        desc = json.loads((FICHAS / desc_json).read_text(encoding="utf-8"))
        por_cat = {cat: collections.Counter(d['palavras']) for cat, d in desc.items()}
        ref = ref_bruta.copy()
        for cat, c in por_cat.items():
            if cat != "cabeçalho ou rodapé repetido":   # já retirado das linhas do .txt acima
                ref.subtract(c)
        ref = collections.Counter({w: n for w, n in ref.items() if n > 0})
        tot_b, tot = sum(ref_bruta.values()), sum(ref.values())
        ok_b = sum(min(n, md[w]) for w, n in ref_bruta.items())
        ok = sum(min(n, md[w]) for w, n in ref.items())
        frac_b, frac = ok_b / tot_b, ok / tot
        faltas = sorted(((w, n - md[w]) for w, n in ref.items() if n > md[w]), key=lambda x: -x[1])
        # âncoras e headings quebrados nas páginas deste documento
        quebrados = []
        for s in slugs:
            for alvo, aid in RE_LINK.findall(paginas[s]):
                alvo = alvo or s
                if aid not in ids.get(alvo, set()):
                    quebrados.append(f"{s} -> {alvo}#^{aid}")
            for alvo, h in RE_LINK_H.findall(paginas[s]):
                alvo = alvo or s
                n = heads.get(alvo, {}).get(slug_heading(h), 0)
                if n != 1:
                    quebrados.append(f"{s} -> {alvo}#{h} (heading ausente ou duplicado: {n})")
        out = [f"# Relatório das fichas: {Path(doc).stem}", "",
               f"Gerado em {date.today().isoformat()} por `scripts/contrato_fichas.py verificar`.", "",
               "## Completude contra o texto extraído (`dados/extraidos/`)", "",
               f"- Palavras no .txt (sem cabeçalhos e rodapés repetidos): {tot_b}; presentes nas páginas: {ok_b} ({frac_b:.2%}).",
               f"- Depois de tirar o texto descartado de propósito (tabela abaixo): {tot} palavras; presentes: {ok} ({frac:.2%}).",
               f"- Meta do plano: {META:.1%}. Resultado: {'atingida' if frac >= META else 'NÃO atingida'}.", "",
               "### Texto descartado de propósito", "", "| Categoria | Ocorrências | Palavras |", "|---|---|---|"]
        for cat, c in sorted(por_cat.items()):
            out.append(f"| {cat} | {desc[cat]['ocorrencias']} | {sum(c.values())}{' (já fora da contagem bruta)' if cat == 'cabeçalho ou rodapé repetido' else ''} |")
        out += ["", "### Palavras do .txt que faltam nas páginas (as 60 mais frequentes)", "",
                ", ".join(f"{w} ({n})" for w, n in faltas[:60]) or "nenhuma", "",
                f"## Âncoras e headings quebrados: {len(quebrados)}", ""] + [f"- {q}" for q in quebrados[:100]]
        out += ["", "## Tamanho das páginas", "", "| Página | KB |", "|---|---|"]
        out += [f"| {s} | {len(paginas[s].encode('utf-8')) // 1024} |" for s in slugs]
        extra = FICHAS / f"complemento-{prefixo}.md"
        if extra.exists():
            out += ["", extra.read_text(encoding="utf-8")]
        gravar(FICHAS / f"relatorio-{prefixo}.md", "\n".join(out) + "\n")
        print(f"{doc}: completude bruta {frac_b:.2%} ({ok_b}/{tot_b}); ajustada {frac:.2%} ({ok}/{tot}); âncoras quebradas {len(quebrados)}; "
              f"faltam {sum(n for _w, n in faltas)} palavras ({len(faltas)} distintas)")
        ok_geral &= frac >= META and not quebrados
    return 0 if ok_geral else 1


META = 0.995


def estatisticas() -> None:
    """Contagens e casos estranhos: grava dados/contrato/fichas/complemento-apendice-a1.md e complemento-apendice-b.md."""
    doc = pymupdf.open(stream=ler_pdf(DOC_A1), filetype="pdf")
    itens, descartes, estat = montar_a1(doc)
    fichas = [i for i in itens if isinstance(i, Ficha)]
    out = ["## Contagens", "", f"- Páginas do PDF por tipo: {dict(estat)}.", f"- Fichas: {len(fichas)}.", ""]
    out += ["| Tipo | Rodovia | Modelo | Fichas | Páginas do PDF |", "|---|---|---|---|---|"]
    c = collections.defaultdict(lambda: [0, 0])
    for f in fichas:
        k = (f.tipo, f.campos["rodovia"] or f.campos["rodovia_original"], f.modelo)
        c[k][0] += 1
        c[k][1] += len(f.paginas)
    for k, (n, pg) in sorted(c.items()):
        out.append(f"| {k[0]} | {k[1]} | {k[2]} | {n} | {pg} |")
    out += ["", "## Casos estranhos", ""]
    sem_km = [f.pagina for f in fichas if f.campos["km"] is None]
    out.append(f"- Fichas sem km: {sem_km or 'nenhuma'}.")
    sem_coord = collections.Counter(f.modelo for f in fichas if f.campos["lat"] is None)
    out.append(f"- Fichas Egis sem coordenadas impressas: {[f.pagina for f in fichas if f.modelo.startswith('egis') and f.campos['lat'] is None]}.")
    out.append(f"- Fichas sem coordenadas lat/lon impressas (por modelo): {dict(sem_coord)}. "
               "As de OAC da ViaOeste trazem UTM (E1, N1) e entram nos pontos com lat/lon convertidos.")
    dup = collections.Counter((f.tipo, f.campos["rodovia"], f.campos["km_original"], f.campos["obra"], f.campos["sentido"]) for f in fichas)
    out.append(f"- Fichas com a mesma combinação tipo, rodovia, km, obra e sentido: "
               f"{[k for k, n in dup.items() if n > 1] or 'nenhuma'}.")
    cod = collections.Counter(f.campos.get("codigo_ficha") for f in fichas if f.modelo == "viaoeste-oac")
    out.append(f"- Códigos de OAC repetidos: {[k for k, n in cod.items() if n > 1] or 'nenhum'}.")
    out.append(f"- Valores de \"Sentido\" como no original: {dict(collections.Counter(f.campos['sentido'] for f in fichas if f.campos['sentido']))}.")
    out.append(f"- Fichas com diferenças dentro do original (cabeçalho, data ou código que não bate entre as páginas da ficha): "
               f"{sum(1 for f in fichas if f.notas)}.")
    for f in fichas:
        for n in f.notas:
            out.append(f"  - ficha da pg. {f.pagina}: {n}")
    sem_foto = [f.pagina for f in fichas if not f.fotos]
    out.append(f"- Fichas sem legenda de foto: {sem_foto or 'nenhuma'}.")
    caminho = re.compile(r"\\|\.jpg|OneDrive|Fotos|Desenvolvimento|Acumuladas|Nova pasta", re.I)
    ocultos = [(pg, t) for pg, cat, t in descartes if cat == "texto oculto sob imagem" and not caminho.search(t)]
    out.append(f"- Texto oculto sob imagens, descartado: caminhos de arquivo do computador de quem montou as fichas (nas páginas de fotos de OAC da ViaOeste) "
               f"e {len(ocultos)} trechos que não são caminho: "
               + "; ".join(f"pg. {pg} \"{t}\"" for pg, t in ocultos if not t.startswith("C:")) + ".")
    out.append(f"- Páginas sem texto: nenhuma além das capas e separadores ({estat.get('sep', 0)} páginas).")
    gravar(FICHAS / "complemento-apendice-a1.md", "\n".join(out) + "\n")
    docb = pymupdf.open(stream=ler_pdf(DOC_B), filetype="pdf")
    passivos, seps, _ = montar_b(docb)
    ob = ["## Contagens", "", f"- Fichas: {len(passivos)} (páginas do PDF: {docb.page_count}; capa: {[s.pagina for s in seps]}).", ""]
    ob += ["| Rodovia | Fichas |", "|---|---|"]
    for k, n in collections.Counter(p.campos["rodovia"] or p.campos["rodovia_original"] for p in passivos).items():
        ob.append(f"| {k} | {n} |")
    ob += ["", "## Casos estranhos", ""]
    for p in passivos:
        c = p.campos
        m = re.search(r"-(\d+\+\d+)-", c["codigo"])
        if m and c["km_original"] and m.group(1) != c["km_original"]:
            ob.append(f"- pg. {p.pagina}: quilometragem {c['km_original']} e código do passivo {c['codigo']} (km {m.group(1)}) não coincidem no original.")
        if not re.search(r"SP[\s-]?\d{2,3}", c["rodovia_original"].upper()):
            ob.append(f"- pg. {p.pagina}: o campo Rodovia traz \"{c['rodovia_original']}\", não uma rodovia estadual.")
    for mod in (1, 2):
        ob.append(f"- Datas do modelo {mod} (pgs. {', '.join(str(p.pagina) for p in passivos if p.modelo == mod)[:60]}...): "
                  f"{sorted({p.campos['data'] for p in passivos if p.modelo == mod})}. Mantidas como no original.")
    ob.append(f"- Fichas sem coordenadas UTM ou lat/lon: {[p.pagina for p in passivos if p.campos['lat'] is None and p.campos['utm'] is None] or 'nenhuma'}.")
    gravar(FICHAS / "complemento-apendice-b.md", "\n".join(ob) + "\n")
    print("complementos gravados")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("alvo", choices=["a1", "b", "todos", "verificar", "estatisticas"])
    ap.add_argument("--sem-escrever", action="store_true")
    a = ap.parse_args()
    if a.alvo == "verificar":
        sys.exit(verificar())
    if a.alvo == "estatisticas":
        estatisticas()
        return
    if a.alvo in ("a1", "todos"):
        r = gerar_a1()
        salvar_a1(r, not a.sem_escrever)
        print("fichas:", len(r["fichas"]), r["estat"])
    if a.alvo in ("b", "todos"):
        r = gerar_b()
        salvar_b(r, not a.sem_escrever)
        print("passivos:", len(r["passivos"]))


if __name__ == "__main__":
    main()
