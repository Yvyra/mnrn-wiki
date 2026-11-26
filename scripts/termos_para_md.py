"""Converte os 9 PDFs do pacote "Termo e Esclarecimentos" da ARTESP em páginas Markdown de texto integral.

Reaproveita o Conversor de scripts/contrato_para_md.py (sem editá-lo): troca a leitura do zip pela leitura
do PDF em raw/artesp/, acrescenta OCR para páginas sem texto utilizável e trata as atas de esclarecimentos
(uma âncora ^qN por pergunta). As páginas de mnrn/contrato/ são saída de script: não edite à mão.

Uso:
    uv run python -X utf8 scripts/termos_para_md.py --ocr            # OCR (cache em dados/contrato/termos/ocr/)
    uv run python -X utf8 scripts/termos_para_md.py                  # converte os 9 documentos
    uv run python -X utf8 scripts/termos_para_md.py ata-1 contas     # só alguns
    uv run python -X utf8 scripts/termos_para_md.py --verificar      # completude e âncoras
    uv run python -X utf8 scripts/termos_para_md.py contas --debug 1,37

Âncoras: dados/contrato/termos/ancoras-<slug>.json (não grava dados/contrato/ancoras.json).
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).parent))
import contrato_para_md as cp  # noqa: E402
from contrato_para_md import Bloco, Linha, nfc  # noqa: E402

RAIZ = cp.RAIZ
VERSAO = "2025-10-10"
RAW = RAIZ / "raw" / "artesp" / "raposo-castello-termo-e-esclarecimentos" / VERSAO
RAW_REL = "raw/artesp/raposo-castello-termo-e-esclarecimentos/" + VERSAO
TXT = RAIZ / "dados" / "extraidos" / "artesp" / "raposo-castello-termo-e-esclarecimentos" / VERSAO
SAIDA_DADOS = RAIZ / "dados" / "contrato" / "termos"
OCR_DIR = SAIDA_DADOS / "ocr"
CKAN_CONJUNTO = cp.CKAN_CONJUNTO
CKAN_RECURSO_ID = "896203e5-6ae7-4d5a-b503-f63fbbf80c36"
CKAN_RECURSO = "Ecovias Raposo Castello - Termo e Esclarecimentos (RAR)"
RODAPES_BASE = list(cp.RODAPES)
TESSERACT = "tesseract"
NUL = chr(0)

RE_CARIMBO = [
    r"^Este documento foi assinado digitalmente por",
    r"^Rodagem, Marcio Jose Gomes Faria",
    r"^e Thais Akemi Piovani Siribeli\.$",
    r"^Para verificar as assinaturas vá ao site https://bradesco",
    r"^Página \d+ de \d+$",
]
NOTA_Q = ("Os rótulos \"Nº Questionamento:\" do original foram trocados pelos títulos \"Pergunta N\", cada um "
          "com a âncora ^qN no primeiro parágrafo e ^rN no primeiro parágrafo \"RESPOSTA:\". O texto da pergunta, "
          "a linha \"Ref.:\" (item do edital ou do contrato citado) e a resposta estão como no original.")

DOCS_T: dict[str, dict] = {
    "comite": {
        "pasta": "Nova Raposo - Comitê de Prevenção e Resolução de Divergências",
        "arquivo": "Termo de Constituição do Comitê de Prevenção e Resolução de Divergências - Nova Raposo assinado.pdf",
        "slug": "termo-constituicao-comite-divergencias",
        "colunas": True,
        "titulo": "Termo de Constituição do Comitê de Prevenção e Resolução de Divergências – texto integral",
        "tipo": "anexo",
        "resumo": "Texto integral do Termo de Constituição do Comitê de Prevenção e Resolução de Divergências do Lote Nova Raposo, com as assinaturas eletrônicas (SEI) e as datas que o próprio documento registra.",
    },
    "contas": {
        "pasta": "Nova Raposo - Contrato de Administração de Contas",
        "arquivo": "Contrato_de_Administracao_de_Contas_EcoVias_Raposo_LOTE_1_Apendice_D_Manifesto.pdf",
        "slug": "contrato-administracao-contas-assinado",
        "titulo": "Contrato de Administração de Contas (Apêndice D, versão com manifesto de assinatura) – texto integral",
        "tipo": "anexo",
        "clausulas_proprias": True,
        "h2": [(r"INSTRUMENTO PARTICULAR DE CONTRATO DE ADMINISTRAÇÃO DE CONTAS$", 3), (r"ANEXO I\b", 3)],
        "titulo_dividido": {r"ANEXO I\b": 2},
        "tabelas_ignorar": {14, 19},   # molduras de parágrafo, como na minuta do Apêndice D
        "rodapes_extra": RE_CARIMBO,
        "quebra_antes": [r"^PROTOCOLO DE ASSINATURA\(S\)$", r"^3\. DEPÓSITO NA CONTA BANCÁRIA CENTRALIZADORA$"],   # "2.11." vem sozinha no original, seguida do título 3
        "quebra_apos": {pg: [r"UTC-03:00$", r"^Tipo: Certificado Digital$", r"0001-\d\d$"] for pg in (37, 38)},
        "carimbo": True,
        "resumo": "Texto integral do Contrato de Administração de Contas (Apêndice D do contrato de concessão) na versão publicada no pacote \"Termo e Esclarecimentos\", com o protocolo de assinatura digital das páginas 37 e 38 (nomes, certificados e datas literais).",
    },
    "relator": {
        "pasta": "Nova Raposo - Contrato do Relator Independente",
        "arquivo": "Contrato Relator Independente assinado.pdf",
        "slug": "contrato-relator-independente",
        "titulo": "Contrato do Relator Independente – texto integral (OCR)",
        "tipo": "anexo",
        "ocr": "todas",   # a camada de texto do PDF tem fonte sem mapeamento Unicode (texto ilegível): todas as páginas por OCR
        "clausulas_ocr": True,
        "resumo": "Texto integral, obtido por OCR, do Contrato do Relator Independente do Lote Nova Raposo (processo SEI 134.00010406/2025-04). A camada de texto do PDF é ilegível em todas as páginas que a têm; as 97 páginas passam por OCR e podem conter erros.",
    },
    "ata-1": {
        "pasta": "Nova Raposo - Esclarecimentos",
        "arquivo": "1ª Ata de Esclarecimentos - Lote Nova Raposo - (01 ao 151).pdf",
        "slug": "ata-esclarecimentos-1-lote-nova-raposo",
        "titulo": "1ª Ata de Esclarecimentos (perguntas 1 a 151) – texto integral",
        "tipo": "ata", "faixa": (1, 151), "n": 1,
        "resumo": "Texto integral da 1ª Ata de Esclarecimentos da Concorrência Internacional nº 02/2024 (Lote Nova Raposo): perguntas 1 a 151 e respostas da Comissão de Contratação.",
    },
    "ata-2": {
        "pasta": "Nova Raposo - Esclarecimentos",
        "arquivo": "2ª Ata de Esclarecimentos - Lote Nova Raposo - (152 ao 261).pdf",
        "slug": "ata-esclarecimentos-2-lote-nova-raposo",
        "titulo": "2ª Ata de Esclarecimentos (perguntas 152 a 261) – texto integral",
        "tipo": "ata", "faixa": (152, 261), "n": 2,
        "resumo": "Texto integral da 2ª Ata de Esclarecimentos da Concorrência Internacional nº 02/2024 (Lote Nova Raposo): perguntas 152 a 261 e respostas da Comissão de Contratação.",
    },
    "ata-3": {
        "pasta": "Nova Raposo - Esclarecimentos",
        "arquivo": "3ª Ata de Esclarecimentos - Lote Nova Raposo - (262 ao 566).pdf",
        "slug": "ata-esclarecimentos-3-lote-nova-raposo",
        "titulo": "3ª Ata de Esclarecimentos (perguntas 262 a 566) – texto integral",
        "tipo": "ata", "faixa": (262, 566), "n": 3,
        "resumo": "Texto integral da 3ª Ata de Esclarecimentos da Concorrência Internacional nº 02/2024 (Lote Nova Raposo): perguntas 262 a 566 e respostas da Comissão de Contratação.",
    },
    "ata-4": {
        "pasta": "Nova Raposo - Esclarecimentos",
        "arquivo": "4ª Ata de Esclarecimentos - Lote Nova Raposo - (567 ao 616 ).pdf",
        "slug": "ata-esclarecimentos-4-lote-nova-raposo",
        "titulo": "4ª Ata de Esclarecimentos (perguntas 567 a 616) – texto integral",
        "tipo": "ata", "faixa": (567, 616), "n": 4,
        "resumo": "Texto integral da 4ª Ata de Esclarecimentos da Concorrência Internacional nº 02/2024 (Lote Nova Raposo): perguntas 567 a 616 e respostas da Comissão de Contratação, mais uma nova resposta à pergunta 80, que a ata manda considerar no lugar da publicada na 1ª ata.",
    },
    "doe": {
        "pasta": "Nova Raposo - Termos de Transferência",
        "arquivo": "Publicacao_DOE_Exec_I_01_04_25_Extrato_do_Termo_de_Transferencia_Inicial.pdf",
        "slug": "extrato-doe-termo-transferencia-inicial",
        "titulo": "Extrato do Termo de Transferência Inicial (DOE de 01/04/2025) – texto integral",
        "tipo": "anexo",
        "rodapes": [],   # o rodapé do DOE (código de verificação e carimbo ICP-Brasil) é conteúdo da prova de assinatura
        "resumo": "Texto integral da publicação no Diário Oficial do Estado de São Paulo (Caderno Executivo, 1 de abril de 2025) do extrato do Termo de Transferência Inicial do Contrato de Concessão nº 0548/ARTESP/2025.",
    },
    "tti": {
        "pasta": "Nova Raposo - Termos de Transferência",
        "arquivo": "Termo de Transferência Inicial + Termo de Ciência TCE.pdf",
        "slug": "termo-transferencia-inicial",
        "titulo": "Termo de Transferência Inicial e Termo de Ciência do TCE – texto integral (OCR)",
        "tipo": "anexo",
        "ocr": "todas",   # PDF escaneado, sem camada de texto
        "resumo": "Texto integral, obtido por OCR, do Termo de Transferência Inicial do Lote Nova Raposo e do Termo de Ciência do TCE (PDF escaneado de 7 páginas). O OCR pode conter erros.",
    },
}

CTX: dict = {}   # documento em conversão (lido pelos substitutos de contrato_para_md)


# ---------------------------------------------------------------- manifesto e OCR
def manifesto() -> dict:
    m = json.loads((RAW / "manifesto.json").read_text(encoding="utf-8"))
    return {nfc(a["arquivo"]): a for a in m["arquivos"]}


def caminho_pdf(cfg: dict) -> Path:
    return RAW / "extraido" / cfg["pasta"] / cfg["arquivo"]


def ocr_pagina(pdf: Path, n: int, slug: str) -> str:
    """Texto de OCR da página n (cache em dados/contrato/termos/ocr/<slug>/pNNN.txt). Mesmos parâmetros de artesp_pacotes.py."""
    saida = OCR_DIR / slug / f"p{n:03d}.txt"
    if saida.exists():
        return saida.read_text(encoding="utf-8")
    doc = pymupdf.open(pdf)
    img = doc[n - 1].get_pixmap(dpi=300, alpha=False).tobytes("png")
    r = subprocess.run([TESSERACT, "stdin", "stdout", "-l", "por", "--psm", "3"], input=img, capture_output=True, timeout=900)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_bytes(r.stdout)
    return r.stdout.decode("utf-8", errors="replace")


def rodar_ocr(chaves: list[str]) -> None:
    tarefas = []
    for k in chaves:
        cfg = DOCS_T[k]
        if cfg.get("ocr"):
            pdf = caminho_pdf(cfg)
            tarefas += [(pdf, n, cfg["slug"]) for n in range(1, pymupdf.open(pdf).page_count + 1)]
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda a: ocr_pagina(*a), tarefas))
    print(f"OCR: {len(tarefas)} páginas (cache em {OCR_DIR.relative_to(RAIZ)})")


def paginas_ocr(cfg: dict, doc: pymupdf.Document) -> set[int]:
    return set(range(1, doc.page_count + 1)) if cfg.get("ocr") == "todas" else set()


# ---------------------------------------------------------------- substitutos de funções do conversor
_linhas_orig = cp.linhas_da_pagina


def linhas_ocr(n: int, texto: str) -> list[Linha]:
    """Linhas sintéticas do texto de OCR: y cresce 14,4 pt por linha e 43,2 pt por linha em branco, o que faz o
    Conversor separar os parágrafos como no original. Rodapés conhecidos são descartados (e anotados)."""
    out, y, vazio = [], 50.0, False
    for bruto in texto.splitlines():
        t = re.sub(r"\s+", " ", bruto).strip()
        if not t:
            vazio = True
            continue
        if any(rx.match(t) for rx in cp.RODAPES):
            CTX["relatorio"].append(f"rodapé de OCR descartado (p.{n}): {t}")
            continue
        y += 43.2 if vazio and out else 14.4
        vazio = False
        fim = bool(re.search(r"[.;:!?]$", t))
        out.append(Linha(n, y, y - 10, y + 2, 50.0, 400.0 if fim else 540.0, nfc(t), False))
    return out


class PaginaHorizontal:
    """Página que entrega ao Conversor só as linhas de texto horizontais (o carimbo de assinatura girado, na margem
    direita, sobrepõe o fim das linhas do corpo: recortar por área apagaria letras do corpo)."""
    def __init__(self, p):
        self._p = p

    def __getattr__(self, k):
        return getattr(self._p, k)

    def get_text(self, *a, **kw):
        r = self._p.get_text(*a, **kw)
        if a and a[0] == "rawdict":
            r["blocks"] = [dict(b, lines=[ln for ln in b["lines"] if abs(ln["dir"][0] - 1) < 0.01 and abs(ln["dir"][1]) < 0.01])
                           if b["type"] == 0 else b for b in r["blocks"]]
        return r


def linhas_da_pagina(p: pymupdf.Page, excluir: list[pymupdf.Rect]) -> list[Linha]:
    n = p.number + 1
    if n in CTX["ocr"]:
        return linhas_ocr(n, ocr_pagina(CTX["pdf"], n, CTX["cfg"]["slug"]))
    if CTX["cfg"].get("carimbo") and "Este documento foi assinado digitalmente por" in p.get_text():
        CTX["carimbo_pgs"].append(n)
    return _linhas_orig(PaginaHorizontal(p), excluir)   # texto girado (carimbo lateral) fica fora do corpo


class ConversorTermos(cp.Conversor):
    def marcador(self, k: int) -> str:
        m = super().marcador(k)
        if k in CTX["ocr"]:
            m += "\n\n> [!warning] Texto obtido por OCR; pode conter erros."
        return m

    def dividir(self, blocos):
        """Quebras de parágrafo que o Conversor não vê: cfg["quebra_antes"] (regex da linha que abre parágrafo, mesmo
        na virada de página) e cfg["quebra_apos"] = {páginas: [regex da linha que fecha parágrafo]} (protocolo de assinatura)."""
        antes = [re.compile(x) for x in self.cfg.get("quebra_antes", [])]
        apos = {pg: [re.compile(x) for x in rx] for pg, rx in self.cfg.get("quebra_apos", {}).items()}
        if not antes and not apos:
            return blocos
        out = []
        for b in blocos:
            if b.tipo != "par" or len(b.linhas) < 2:
                out.append(b)
                continue
            grupos, atual = [], []
            for i, l in enumerate(b.linhas):
                if atual and any(rx.search(l.texto) for rx in antes):
                    grupos.append(atual)
                    atual = []
                atual.append(l)
                if any(rx.search(l.texto) for rx in apos.get(l.pag, [])):
                    grupos.append(atual)
                    atual = []
            if atual:
                grupos.append(atual)
            for g in grupos:
                nb = Bloco("par", g[0].pag, g[0].y, linhas=g)
                nb.texto, nb.quebras = self.juntar(g), b.quebras
                out.append(nb)
        return out

    def paragrafos(self, itens, titulos):
        blocos = super().paragrafos(itens, titulos)
        blocos = self.dividir(blocos)
        if self.cfg.get("colunas"):   # assinaturas lado a lado: uma linha por linha, colunas separadas por " | "
            for b in blocos:
                if b.tipo == "par" and any(len(l.segs) >= 2 for l in b.linhas):
                    for l in b.linhas:
                        if len(l.segs) >= 2:
                            l.texto = " | ".join(t for _, t in l.segs)
                    b.quebras = True
        return blocos

    def numerar_anexo(self, blocos):
        if self.cfg.get("clausulas_ocr"):
            for b in blocos:   # "CLÁUSULA PRIMEIRA - ..." em maiúsculas (OCR, sem negrito): título
                if (b.tipo == "par" and len(b.texto) <= 200 and b.texto.isupper()
                        and re.match(r"CLÁUSULA\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ]+\b", b.texto)):
                    b.tipo, b.nivel = "titulo", 3
        return super().numerar_anexo(blocos)

    def converter(self) -> str:
        if self.cfg["tipo"] != "ata":
            md = super().converter()
        else:
            itens = self.itens()
            md = "\n\n".join(self.render(self.ata(itens)))
            md = re.sub(cp.MARCA_INI + r"(\d+)" + cp.MARCA_FIM, lambda m: self.guardados[int(m.group(1))], md)
        if NUL in md:   # glifo sem mapeamento no PDF (a página mostra um quadrado): U+0000 não cabe em Markdown
            self.relatorio.append(f"caractere U+0000 do PDF trocado por □ (o original desenha um quadrado): {md.count(NUL)} vezes")
            md = md.replace(NUL, "□")
        return md

    def ata(self, itens: list) -> list[Bloco]:
        """Cada "Nº Questionamento:" vira "### Pergunta N"; o primeiro parágrafo da pergunta leva ^qN e o primeiro
        "RESPOSTA:" leva ^rN. A linha "Ref.:" entra no rótulo da âncora (dados/contrato/termos/ancoras-<slug>.json)."""
        ini, fim = self.cfg["faixa"]
        blocos = self.paragrafos(itens, {})
        out, n, pend, resp, perguntas = [], None, False, False, []
        re_q = re.compile(r"^(\d+)\s*[º°o]\s+Questionamento:?$")
        for b in blocos:
            if b.tipo == "par":
                m = re_q.match(b.texto.strip())
                if m:
                    n = int(m.group(1))
                    extra = "" if ini <= n <= fim else " (errata)"
                    out.append(Bloco("titulo", b.pag, b.y, texto=f"Pergunta {n}{extra}", nivel=3))
                    perguntas.append({"n": n, "pagina": b.pag, "ref": "", "fora_da_faixa": not (ini <= n <= fim)})
                    pend, resp = True, False
                    self.relatorio.append(f"pergunta {n} p.{b.pag}" + ("" if not extra else " (fora da faixa da ata)"))
                    continue
                if n is not None:
                    if pend:
                        self.ancorar(b, f"q{n}", f"Pergunta {n}")
                        pend = False
                    if re.match(r"Ref\.?\s*:", b.texto) and not perguntas[-1]["ref"]:
                        ref = re.split(r"\s+RESPOSTA\s*:", b.texto)[0]
                        perguntas[-1]["ref"] = ref
                        self.ancoras[f"q{n}"] = f"Pergunta {n} – " + ref[:110]
                    if not resp and re.search(r"(?:^|\s)RESPOSTA\s*:", b.texto) and not b.ancora.startswith("q"):
                        self.ancorar(b, f"r{n}", f"Resposta à pergunta {n}")
                        resp = True
            out.append(b)
        seq = [p["n"] for p in perguntas if not p["fora_da_faixa"]]
        esperado = list(range(ini, fim + 1))
        self.relatorio.append(f"perguntas: {len(seq)} na faixa {ini}-{fim}; sequência completa: {seq == esperado}")
        self.perguntas = perguntas
        return out

    def pagina(self, corpo: str) -> str:
        f, bt, cfg = self.fonte, chr(96), self.cfg
        nota_extra = []
        if cfg["tipo"] == "ata":
            nota_extra.append(NOTA_Q)
        if cfg.get("ocr"):
            nota_extra.append("Todas as páginas vêm de OCR (tesseract, idioma por, 300 dpi). O OCR pode errar letras, números e "
                              "sinais; confira no PDF original antes de citar. Tabelas e colunas aparecem como parágrafos.")
        if cfg.get("carimbo") and CTX.get("carimbo_pgs"):
            pgs = sorted(set(CTX["carimbo_pgs"]))
            nota_extra.append(f"O carimbo de assinatura digital que o original repete na margem lateral e no rodapé das páginas "
                              f"{pgs[0]} a {pgs[-1]} foi retirado do corpo e vem uma vez aqui, como no original: "
                              "\"Este documento foi assinado digitalmente por Agencia Reguladora De Servicos Publicos Delegados, "
                              "Departamento De Estradas De Rodagem, Marcio Jose Gomes Faria, Roseli Maria Louzano, Luciano De Moraes e "
                              "Thais Akemi Piovani Siribeli. Para verificar as assinaturas vá ao site "
                              "https://bradesco.portaldeassinaturas.com.br e utilize o código 28AF-382F-7DCC-1AE4.\"")
        corpo, n_mask = cp.mascarar(corpo)
        if n_mask:
            self.relatorio.append(f"dado pessoal omitido: {n_mask}")
            nota_extra.append(cp.nota_mascara(cp.URL_PACOTE_TERMO))
        nota = "".join(f"\n> {x}" for x in nota_extra)
        cab = [
            "---", f'title: "{cfg["titulo"]}"', "termos_do_contrato: true", "---", "",
            f"# {cfg['titulo']}", "",
            f"**Resumo**: {cfg['resumo']}", "",
            f"**Fontes**: {bt}{f['raw']}{bt}, {self.doc.page_count} páginas, SHA-256 {bt}{f['sha256']}{bt}. "
            f"Pacote da ARTESP \"{CKAN_RECURSO}\" (recurso CKAN {bt}{CKAN_RECURSO_ID}{bt}, publicado em 2025-10-10; "
            f"[conjunto de dados]({CKAN_CONJUNTO})).", "",
            f"**Última atualização**: {date.today().isoformat()}", "",
            "> [!note] Texto integral reproduzido do documento oficial; não editar à mão",
            f"> Página gerada por {bt}scripts/termos_para_md.py{bt}. Cabeçalhos e rodapés repetidos foram removidos. "
            "Os marcadores \"pg. N\" indicam o início de cada página do PDF. Resumo e análise: [[termo-e-esclarecimentos-artesp]]."
            + nota, "", "---", "",
        ]
        return "\n".join(cab) + corpo.strip() + "\n"


# ---------------------------------------------------------------- execução
def converter(chave: str, man: dict, debug: str | None = None) -> None:
    cfg = DOCS_T[chave]
    pdf = caminho_pdf(cfg)
    arq = nfc(cfg["arquivo"])
    m = man[arq]
    base = dict(cfg)
    base.setdefault("tabelas_ignorar", set())
    base.setdefault("imagens_paginas", set())   # sem imagens: nenhuma imagem de assinatura
    if cfg.get("ocr") == "todas":
        base["tabelas_ignorar"] = set(range(1, m["paginas"] + 1))
    cp.DOCS[chave] = base
    cp.ler_pdf = lambda _a, pdf=pdf: pdf.read_bytes()
    cp.linhas_da_pagina = linhas_da_pagina
    lista = cfg["rodapes"] if "rodapes" in cfg else RODAPES_BASE + cfg.get("rodapes_extra", [])
    cp.RODAPES[:] = [re.compile(x) if isinstance(x, str) else x for x in lista]
    fonte = {"arquivo": arq, "raw": f"{RAW_REL}/extraido/{m['caminho']}", "sha256": m["sha256"]}
    doc_tmp = pymupdf.open(pdf)
    CTX.clear()
    CTX.update({"cfg": cfg, "pdf": pdf, "ocr": paginas_ocr(cfg, doc_tmp), "carimbo_pgs": [], "relatorio": []})
    cv = ConversorTermos(chave, {arq: fonte})
    CTX["relatorio"] = cv.relatorio
    if debug:
        for n in map(int, debug.split(",")):
            for l in linhas_da_pagina(cv.doc[n - 1], []):
                print(f"p{n} y{l.y:<6.0f}x{l.x0:<5.0f}{'B' if l.negrito else ' '}| {l.texto[:120]}")
        return
    corpo = cv.converter()
    cp.SAIDA_MD.mkdir(parents=True, exist_ok=True)
    destino = cp.SAIDA_MD / f"{cfg['slug']}.md"
    destino.write_text(cv.pagina(corpo), encoding="utf-8", newline="\n")
    SAIDA_DADOS.mkdir(parents=True, exist_ok=True)
    dados = {"ancoras": cv.ancoras, "clausulas": cv.clausulas}
    if cv.titulos:
        dados["titulos"] = cv.titulos
    (SAIDA_DADOS / f"ancoras-{cfg['slug']}.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n",
                                                             encoding="utf-8", newline="\n")
    if getattr(cv, "perguntas", None):
        (SAIDA_DADOS / f"perguntas-{cfg['slug']}.json").write_text(
            json.dumps({"fonte": cfg["slug"], "gerado_por": "scripts/termos_para_md.py", "perguntas": cv.perguntas},
                       ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (SAIDA_DADOS / f"relatorio-{cfg['slug']}.txt").write_text("\n".join(cv.relatorio) + "\n", encoding="utf-8", newline="\n")
    print(f"{chave}: {destino.relative_to(RAIZ)} ({destino.stat().st_size // 1024} KB), {len(cv.ancoras)} âncoras, "
          f"{len(cv.relatorio)} linhas no relatório")


# ---------------------------------------------------------------- verificação
RE_Q_ROTULO = re.compile(r"^\s*\d+\s*[º°o]\s+Questionamento:?\s*$", re.M)


def referencia(chave: str) -> tuple[str, str]:
    """Texto de referência (palavras do .txt) para medir a completude, e nota sobre o que se descontou."""
    cfg = DOCS_T[chave]
    nota = []
    if cfg.get("ocr") == "todas":
        n = pymupdf.open(caminho_pdf(cfg)).page_count
        txt = "\n".join(ocr_pagina(caminho_pdf(cfg), i, cfg["slug"]) for i in range(1, n + 1))
        nota.append("referência = OCR de todas as páginas")
    else:
        txt = (TXT / cfg["pasta"] / (Path(cfg["arquivo"]).stem + ".txt")).read_text(encoding="utf-8")
    cp.RODAPES[:] = [re.compile(x) if isinstance(x, str) else x for x in
                     (cfg["rodapes"] if "rodapes" in cfg else RODAPES_BASE + cfg.get("rodapes_extra", []))]
    txt = txt.replace(NUL, "□")
    ls = [l for l in txt.splitlines() if not any(rx.match(l.strip()) for rx in cp.RODAPES)]
    txt = "\n".join(ls)
    txt, n_mask = cp.mascarar(txt)
    if n_mask:
        nota.append(f"{n_mask} dados pessoais omitidos (CPF, RG, e-mail pessoal, telefone, conta bancária) descontados da referência")
    if cfg["tipo"] == "ata":
        txt = RE_Q_ROTULO.sub("", txt)
        nota.append("rótulos \"Nº Questionamento:\" descontados (viram o título \"Pergunta N\")")
    if cfg.get("carimbo"):
        txt = re.sub(r"Este documento foi assinado digitalmente por.*?28AF-382F-7DCC-1AE4\.", "", txt, flags=re.S)
        nota.append("carimbo repetido descontado (uma cópia fica na nota da página)")
    return txt, "; ".join(nota)


def verificar(chaves: list[str]) -> bool:
    import contrato_verificar as cv
    out = ["# Verificação das páginas do pacote Termo e Esclarecimentos", "",
           "Gerado por `scripts/termos_para_md.py --verificar`. Completude = fração das palavras do texto de referência "
           "presentes na página (com multiplicidade).", "",
           "| Documento | Tamanho | Palavras na referência | Presentes na página | Completude | Observação |", "|---|---|---|---|---|---|"]
    ok_geral, faltas = True, {}
    for k in chaves:
        cfg = DOCS_T[k]
        md = (cp.SAIDA_MD / f"{cfg['slug']}.md").read_text(encoding="utf-8")
        txt, nota = referencia(k)
        ref, got = cv.palavras(txt), cv.palavras(cv.texto_md(md) + " " + md.split("\n---\n", 1)[0])
        # o cabeçalho com a nota da página (carimbo) conta como texto da página
        rel = SAIDA_DADOS / f"relatorio-{cfg['slug']}.txt"
        if rel.exists():
            for l in rel.read_text(encoding="utf-8").splitlines():
                if l.startswith("cabeçalho repetido descartado"):
                    ref.subtract(cv.palavras(l.split("): ", 1)[1]))
                elif l.startswith(("número de página descartado: ", "token colado descartado: ")):
                    ref.subtract(cv.palavras(l.split(": ", 1)[1]))
            ref = collections.Counter({w: c for w, c in ref.items() if c > 0})
        tot = sum(ref.values())
        ok = sum(min(c, got[w]) for w, c in ref.items())
        frac = ok / tot if tot else 1
        ok_geral &= frac >= cv.META
        faltas[k] = sorted(((w, c - got[w]) for w, c in ref.items() if c > got[w]), key=lambda x: -x[1])
        if cfg.get("ocr"):   # contra o .txt original (só a parte lida por OCR lá bate; a camada de texto do PDF é ilegível)
            orig = cv.palavras((TXT / cfg["pasta"] / (Path(cfg["arquivo"]).stem + ".txt")).read_text(encoding="utf-8"))
            tot_o = sum(orig.values())
            ok_o = sum(min(c, got[w]) for w, c in orig.items())
            nota += f"; contra o .txt original (inclui texto ilegível da camada do PDF): {ok_o}/{tot_o} = {ok_o / tot_o:.2%}"
        out.append(f"| {cfg['slug']} | {len(md.encode('utf-8')) // 1024} KB | {tot} | {ok} | {frac:.2%} | {nota} |")
    out += ["", "## Palavras da referência que faltam na página (as 40 mais frequentes)", ""]
    for k, f in faltas.items():
        out.append(f"- {DOCS_T[k]['slug']}: " + (", ".join(f"{w} ({n})" for w, n in f[:40]) if f else "nenhuma"))
    # âncoras e headings nas páginas do pacote
    paginas = {DOCS_T[k]["slug"]: (cp.SAIDA_MD / f"{DOCS_T[k]['slug']}.md").read_text(encoding="utf-8") for k in chaves}
    todas = {p.stem: p.read_text(encoding="utf-8") for p in cp.SAIDA_MD.glob("*.md")}
    ids = {s: set(cv.RE_ANC.findall(t)) for s, t in todas.items()}
    heads = {s: collections.Counter(cv.slug_heading(h) for h in cv.RE_HEAD.findall(
        t.replace("\\*", "").replace("\\[", "[").replace("\\]", "]"))) for s, t in todas.items()}
    quebrados = []
    for s, t in paginas.items():
        for alvo, aid in cv.RE_LINK.findall(t):
            if aid not in ids.get(alvo or s, set()):
                quebrados.append(f"{s} -> {alvo or s}#^{aid}")
        for alvo, h in cv.RE_LINK_H.findall(t):
            if heads.get(alvo or s, {}).get(cv.slug_heading(h), 0) != 1:
                quebrados.append(f"{s} -> {alvo or s}#{h}")
    out += ["", f"## Âncoras e headings quebrados nas páginas do pacote: {len(quebrados)}", ""] + [f"- {q}" for q in quebrados]
    out += ["", "## Âncoras de pergunta", ""]
    for k in chaves:
        if DOCS_T[k]["tipo"] == "ata":
            s = DOCS_T[k]["slug"]
            qs = [a for a in ids[s] if re.fullmatch(r"q\d+", a)]
            rs = [a for a in ids[s] if re.fullmatch(r"r\d+", a)]
            ini, fim = DOCS_T[k]["faixa"]
            falta = [n for n in range(ini, fim + 1) if f"q{n}" not in ids[s]]
            out.append(f"- {s}: {len(qs)} âncoras ^qN, {len(rs)} âncoras ^rN; perguntas {ini}-{fim} sem âncora: {falta or 'nenhuma'}")
            ok_geral &= not falta
    (SAIDA_DADOS / "verificacao.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(out[5:5 + len(chaves)]))
    print(f"âncoras/headings quebrados: {len(quebrados)}")
    for l in out:
        if l.startswith("- ata") or l.startswith("- ") and "âncoras ^qN" in l:
            print(l)
    return ok_geral and not quebrados


def comparar() -> None:
    """Compara, palavra a palavra, a minuta do Apêndice D (pacote do contrato) com a versão com manifesto (este pacote).
    Grava dados/contrato/termos/comparacao-apendice-d.md. Só diferenças objetivas, sem interpretação."""
    import difflib

    def corpo(arq: str) -> list[str]:
        t = (cp.SAIDA_MD / arq).read_text(encoding="utf-8").split("\n---\n", 2)[-1]
        t = re.sub(r"\^[A-Za-z0-9-]+$", "", t, flags=re.M)
        t = re.sub(r"^pg\. \d+$", "", t, flags=re.M)
        t = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", t)
        t = re.sub(r"\[\[([^\]]*)\]\]", r"\1", t)
        return re.findall(r"\S+", t.replace("\\", "").replace("*", "").replace("#", ""))
    a, b = corpo("apendice-d-contrato-de-administracao-de-contas.md"), corpo("contrato-administracao-contas-assinado.md")
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    ops = [o for o in sm.get_opcodes() if o[0] != "equal"]
    out = ["# Comparação: Apêndice D (minuta) × Contrato de Administração de Contas (versão com manifesto)", "",
           "Gerado por `scripts/termos_para_md.py --comparar`. Compara as palavras das páginas `apendice-d-contrato-de-administracao-de-contas` "
           "(minuta do pacote do contrato) e `contrato-administracao-contas-assinado` (pacote Termo e Esclarecimentos), sem marcadores de página "
           "nem âncoras. Ruído esperado: renumeração de páginas e de cláusulas, quebras de linha. Não deduz motivo nem efeito de nenhuma diferença.", "",
           f"Palavras na minuta: {len(a)}. Palavras na versão com manifesto: {len(b)}. Semelhança (difflib): {sm.ratio():.3f}. Trechos diferentes: {len(ops)}.", ""]
    for tag, i1, i2, j1, j2 in ops:
        out.append(f"- {tag}: minuta «{' '.join(a[i1:i2])[:300]}» | versão com manifesto «{' '.join(b[j1:j2])[:300]}»")
    (SAIDA_DADOS / "comparacao-apendice-d.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(f"comparação: {len(ops)} trechos diferentes, semelhança {sm.ratio():.3f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("docs", nargs="*")
    ap.add_argument("--ocr", action="store_true")
    ap.add_argument("--verificar", action="store_true")
    ap.add_argument("--comparar", action="store_true")
    ap.add_argument("--debug")
    a = ap.parse_args()
    chaves = a.docs or list(DOCS_T)
    if a.ocr:
        rodar_ocr(chaves)
        return
    if a.comparar:
        comparar()
        return
    if a.verificar:
        sys.exit(0 if verificar(chaves) else 1)
    man = manifesto()
    for k in chaves:
        converter(k, man, a.debug)


if __name__ == "__main__":
    main()
