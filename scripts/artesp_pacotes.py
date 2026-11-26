"""Monitora e guarda os pacotes RAR da ARTESP sobre a Ecovias Raposo Castello (Nova Raposo).

Fonte: conjunto CKAN "editais-e-contratos-de-concessoes-rodoviarias" (CC-BY 4.0).
Citação: "Fonte: ARTESP - Agência Reguladora de Transportes do Estado de São Paulo,
Portal de Dados Abertos (dadosabertos.artesp.sp.gov.br)."

Subcomandos:
    listar                  recursos ligados à Raposo Castello / Nova Raposo
    monitorar               compara com dados/artesp/pacotes.json (só metadados); código 1 se mudou
    registrar               grava os metadados atuais em pacotes.json (base do monitoramento)
    baixar <id|nome>        baixa o RAR, calcula SHA-256, extrai e grava manifesto.json
    extrair <pasta>         texto de cada PDF em dados/extraidos/artesp/<slug>/<versão>/ (OCR só onde falta texto)
    inventariar <pasta>     gera o inventário em Markdown a partir do manifesto e do texto extraído

Uso:
    uv run python -X utf8 scripts/artesp_pacotes.py listar
    uv run python -X utf8 scripts/artesp_pacotes.py monitorar
    uv run python -X utf8 scripts/artesp_pacotes.py baixar "Termo e Esclarecimentos"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import date, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RAW = RAIZ / "raw" / "artesp"
DADOS = RAIZ / "dados" / "artesp"
EXTRAIDOS = RAIZ / "dados" / "extraidos" / "artesp"
REGISTRO = DADOS / "pacotes.json"

CKAN = "https://dadosabertos.artesp.sp.gov.br"
PACOTE_ID = "editais-e-contratos-de-concessoes-rodoviarias"
UA = "mnrn-wiki-artesp/0.1"
TIMEOUT = 60
PAUSA = 1.0
BLOCO = 1 << 20
BSDTAR = "C:/Windows/System32/tar.exe"
TESSERACT = "tesseract"
LANG = "por"
LIMITE_OCR = 30  # caracteres por página abaixo disso => sem camada de texto
FILTRO = re.compile(r"raposo|castell?o", re.I)
CAMPOS = ("name", "format", "size", "created", "last_modified", "metadata_modified", "url")


# ---------- utilidades ----------

def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def sha256_arquivo(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while b := f.read(BLOCO):
            h.update(b)
    return h.hexdigest()


def req(url: str):
    return urllib.request.Request(url, headers={"User-Agent": UA})


def ckan_recursos() -> tuple[list[dict], str]:
    url = f"{CKAN}/api/3/action/package_show?id={PACOTE_ID}"
    with urllib.request.urlopen(req(url), timeout=TIMEOUT) as r:
        pkg = json.load(r)["result"]
    time.sleep(PAUSA)
    sel = [x for x in pkg["resources"]
           if FILTRO.search(x.get("name") or "") or FILTRO.search(x.get("description") or "")]
    return sel, pkg["metadata_modified"]


def resumo(r: dict) -> dict:
    d = {k: r.get(k) for k in CAMPOS}
    d["id"] = r["id"]
    return d


def data_versao(r: dict) -> str:
    return (r.get("last_modified") or r.get("created") or "")[:10] or date.today().isoformat()


def nome_rar(r: dict) -> str:
    n = Path(urllib.parse.unquote(urllib.parse.urlparse(r["url"]).path)).name
    return n or slug(r["name"]) + ".rar"


def slug_recurso(r: dict) -> str:
    return slug(Path(nome_rar(r)).stem)


def ler_registro() -> dict:
    if REGISTRO.exists():
        return json.loads(REGISTRO.read_text(encoding="utf-8"))
    return {"recursos": {}}


def gravar_registro(reg: dict) -> None:
    DADOS.mkdir(parents=True, exist_ok=True)
    REGISTRO.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")


def achar(recursos: list[dict], chave: str) -> dict:
    c = slug(chave)
    for r in recursos:
        if r["id"] == chave or c in slug(r["name"]):
            return r
    sys.exit(f"recurso não encontrado: {chave}")


# ---------- subcomandos ----------

def cmd_listar(_a) -> None:
    recursos, mod = ckan_recursos()
    print(f"conjunto {PACOTE_ID} (metadata_modified {mod}): {len(recursos)} recurso(s)")
    for r in recursos:
        print(f"- {r['name']}\n    id {r['id']} | {r.get('format')} | {r.get('size')} bytes\n"
              f"    created {r.get('created')} | last_modified {r.get('last_modified')} "
              f"| metadata_modified {r.get('metadata_modified')}\n    {r['url']}")


def cmd_registrar(_a) -> None:
    recursos, mod = ckan_recursos()
    reg = ler_registro()
    reg["conjunto"] = PACOTE_ID
    reg["verificado_em"] = date.today().isoformat()
    reg["conjunto_metadata_modified"] = mod
    for r in recursos:
        atual = reg["recursos"].setdefault(r["id"], {})
        atual.update(resumo(r))
    gravar_registro(reg)
    print(f"registrados {len(recursos)} recursos em {REGISTRO.relative_to(RAIZ)}")


def cmd_monitorar(_a) -> None:
    reg = ler_registro()
    if not reg["recursos"]:
        sys.exit("pacotes.json vazio: rode 'registrar' primeiro")
    recursos, _ = ckan_recursos()
    mudou = False
    ids = set()
    for r in recursos:
        ids.add(r["id"])
        antigo = reg["recursos"].get(r["id"])
        if antigo is None:
            print(f"NOVO: {r['name']} (id {r['id']}, {r.get('size')} bytes, {data_versao(r)})")
            mudou = True
            continue
        dif = {k: (antigo.get(k), r.get(k)) for k in ("size", "last_modified", "metadata_modified", "url")
               if antigo.get(k) != r.get(k)}
        if dif:
            mudou = True
            print(f"ALTERADO: {r['name']}")
            for k, (b, n) in dif.items():
                print(f"  {k}: {b} -> {n}")
    for i, a in reg["recursos"].items():
        if i not in ids:
            mudou = True
            print(f"SUMIU do CKAN: {a.get('name')} (id {i})")
    if not mudou:
        print("sem mudança desde", reg.get("verificado_em"))
        return
    print("Rode 'baixar <id>' para guardar a nova versão e 'registrar' para atualizar a base.")
    sys.exit(1)


def baixar_arquivo(url: str, destino: Path) -> str:
    h = hashlib.sha256()
    with urllib.request.urlopen(req(url), timeout=TIMEOUT) as resp, destino.open("wb") as f:
        while b := resp.read(BLOCO):
            h.update(b)
            f.write(b)
    return h.hexdigest()


def info_pdf(p: Path) -> dict:
    import pymupdf
    d = {"arquivo": p.name, "tamanho": p.stat().st_size, "sha256": sha256_arquivo(p)}
    try:
        doc = pymupdf.open(p)
    except Exception as e:  # noqa: BLE001
        d["erro"] = str(e)
        return d
    chars = [len(pg.get_text().strip()) for pg in doc]
    d["paginas"] = doc.page_count
    d["chars_por_pagina"] = chars
    d["paginas_sem_texto"] = [i + 1 for i, c in enumerate(chars) if c < LIMITE_OCR]
    d["precisa_ocr"] = bool(d["paginas_sem_texto"])
    doc.close()
    return d


def manifesto_pasta(pasta: Path, extra: dict | None = None) -> dict:
    ext = pasta / "extraido"
    arqs = []
    for p in sorted(ext.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix.lower() == ".pdf":
            i = info_pdf(p)
        else:
            i = {"arquivo": p.name, "tamanho": p.stat().st_size, "sha256": sha256_arquivo(p)}
        i["caminho"] = p.relative_to(ext).as_posix()
        arqs.append(i)
    m = dict(extra or {})
    m["arquivos"] = arqs
    (pasta / "manifesto.json").write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n",
                                          encoding="utf-8", newline="\n")
    return m


def cmd_baixar(a) -> None:
    recursos, mod = ckan_recursos()
    r = achar(recursos, a.recurso)
    pasta = RAW / slug_recurso(r) / data_versao(r)
    if pasta.exists():
        sys.exit(f"a versão já existe e não será sobrescrita: {pasta}")
    pasta.mkdir(parents=True)
    rar = pasta / nome_rar(r)
    origem = {"tipo": "download", "url": r["url"], "data": datetime.now().isoformat(timespec="seconds")}
    try:
        sha = baixar_arquivo(r["url"], rar)
    except Exception as e:  # noqa: BLE001
        print("download falhou:", e)
        if not a.copia_local:
            sys.exit("passe --copia-local ARQ.rar para usar uma cópia local")
        origem = {"tipo": "copia_local", "caminho": str(a.copia_local), "erro_download": str(e)}
        shutil.copy2(a.copia_local, rar)
        sha = sha256_arquivo(rar)
    ext = pasta / "extraido"
    ext.mkdir()
    p = subprocess.run([BSDTAR, "-xf", str(rar), "-C", str(ext)], capture_output=True)
    if p.returncode:
        sys.exit("bsdtar falhou: " + p.stderr.decode("utf-8", "replace"))
    extra = {"recurso_id": r["id"], "recurso": r["name"], "slug": slug_recurso(r),
             "versao": data_versao(r), "ckan": resumo(r), "origem": origem,
             "rar": {"arquivo": rar.name, "tamanho": rar.stat().st_size, "sha256": sha},
             "licenca": "CC-BY 4.0",
             "citacao": "Fonte: ARTESP - Agência Reguladora de Transportes do Estado de São Paulo, "
                        "Portal de Dados Abertos (dadosabertos.artesp.sp.gov.br)."}
    m = manifesto_pasta(pasta, extra)
    reg = ler_registro()
    reg["conjunto"] = PACOTE_ID
    reg["verificado_em"] = date.today().isoformat()
    reg["conjunto_metadata_modified"] = mod
    entrada = reg["recursos"].setdefault(r["id"], {})
    entrada.update(resumo(r))
    entrada.setdefault("versoes_baixadas", []).append({
        "versao": data_versao(r), "pasta": pasta.relative_to(RAIZ).as_posix(),
        "rar_sha256": sha, "rar_tamanho": rar.stat().st_size, "origem": origem["tipo"],
        "baixado_em": date.today().isoformat()})
    gravar_registro(reg)
    print(f"baixado: {rar.relative_to(RAIZ)} ({rar.stat().st_size} bytes, sha256 {sha})")
    print(f"extraídos {len(m['arquivos'])} arquivos; manifesto em {(pasta / 'manifesto.json').relative_to(RAIZ)}")


def ocr_pagina(page) -> str:
    img = page.get_pixmap(dpi=300, alpha=False).tobytes("png")
    p = subprocess.run([TESSERACT, "stdin", "stdout", "-l", LANG, "--psm", "3"],
                       input=img, capture_output=True, timeout=600)
    return p.stdout.decode("utf-8", errors="replace")


def cmd_extrair(a) -> None:
    import pymupdf
    pasta = Path(a.pasta).resolve()
    ext = pasta / "extraido"
    versao, sl = pasta.name, pasta.parent.name
    out = EXTRAIDOS / sl / versao
    tem_ocr = shutil.which(TESSERACT) is not None
    if not tem_ocr:
        print("AVISO: tesseract não está no PATH; o OCR será pulado.")
    out.mkdir(parents=True, exist_ok=True)
    relatorio = []
    for p in sorted(ext.rglob("*.pdf")):
        doc = pymupdf.open(p)
        partes, n_ocr, pulou = [], 0, 0
        for pg in doc:
            t = pg.get_text()
            if len(t.strip()) < LIMITE_OCR:
                if tem_ocr:
                    try:
                        t = ocr_pagina(pg)
                        n_ocr += 1
                    except Exception as e:  # noqa: BLE001
                        print(f"  falha de OCR em {p.name} p.{pg.number + 1}: {e}")
                        pulou += 1
                else:
                    pulou += 1
            partes.append(t)
        texto = "\n\n".join(partes)
        dest = out / (p.relative_to(ext).with_suffix(".txt"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(texto, encoding="utf-8", newline="\n")
        relatorio.append({"arquivo": p.relative_to(ext).as_posix(), "txt": dest.relative_to(RAIZ).as_posix(),
                          "paginas": doc.page_count, "paginas_ocr": n_ocr, "paginas_sem_texto_puladas": pulou,
                          "chars": len(texto)})
        doc.close()
        print(f"{p.name}: {relatorio[-1]['paginas']} p., OCR em {n_ocr}, chars {len(texto)}")
    (out / "extracao.json").write_text(json.dumps({"tesseract": tem_ocr, "lang": LANG, "arquivos": relatorio},
                                                  ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf-8", newline="\n")


RE_ASSIN = re.compile(r"assinad|assinatura|digitalmente|certificad|DocuSign|ICP", re.I)
RE_DATA = re.compile(r"\d{1,2}\s*(?:/|de)\s*(?:\d{1,2}|[a-zç]+)\s*(?:/|de)\s*\d{4}|\d{4}-\d{2}-\d{2}", re.I)


def sinais_assinatura(p: Path) -> tuple[bool, int, list[str]]:
    import pymupdf
    doc = pymupdf.open(p)
    flags = doc.get_sigflags()
    campos = 0
    for pg in doc:
        for w in pg.widgets() or []:
            if w.field_type == pymupdf.PDF_WIDGET_TYPE_SIGNATURE:
                campos += 1
    doc.close()
    return flags, campos


def trechos(txt: Path, maximo: int = 2) -> list[str]:
    if not txt.exists():
        return []
    achados = []
    for linha in txt.read_text(encoding="utf-8", errors="replace").splitlines():
        l = " ".join(linha.split())
        if RE_ASSIN.search(l) and RE_DATA.search(l):
            achados.append(l[:220])
            if len(achados) >= maximo:
                break
    return achados


def cmd_inventariar(a) -> None:
    pasta = Path(a.pasta).resolve()
    m = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
    out = EXTRAIDOS / pasta.parent.name / pasta.name
    ext = pasta / "extraido"
    ocr = {}
    ej = out / "extracao.json"
    if ej.exists():
        ocr = {x["arquivo"]: x for x in json.loads(ej.read_text(encoding="utf-8"))["arquivos"]}
    linhas = [
        f"# Inventário: {m['recurso']} ({m['versao']})", "",
        f"**Fonte**: recurso CKAN `{m['recurso_id']}` da ARTESP, licença {m['licenca']}. {m['citacao']}", "",
        f"**RAR**: `{m['rar']['arquivo']}`, {m['rar']['tamanho']} bytes, SHA-256 `{m['rar']['sha256']}`.",
        f"**Origem do arquivo**: {m['origem']['tipo']}.", "",
        "Só fatos lidos nos arquivos. Campo de assinatura digital = campo de assinatura no PDF "
        "(pymupdf: `get_sigflags()` e widgets). Trecho = linha do texto extraído que cita "
        "assinatura e data.", "",
        "| Documento | Páginas | Camada de texto | OCR necessário | Campo de assinatura digital | Trecho literal (assinatura e data) |",
        "|---|---|---|---|---|---|"]
    for f in m["arquivos"]:
        if "paginas" not in f:
            linhas.append(f"| {f['arquivo']} | não é PDF | - | - | - | - |")
            continue
        sem = len(f["paginas_sem_texto"])
        camada = "sim" if sem == 0 else ("não" if sem == f["paginas"] else "parcial")
        ocr_txt = "não" if sem == 0 else f"sim ({sem} de {f['paginas']} páginas)"
        fl, nc = sinais_assinatura(ext / f["caminho"])
        sig = f"sim (sigflags {fl}, {nc} campo(s))" if (fl > 0 or nc) else f"não (sigflags {fl}, {nc} campos)"
        txt = out / Path(f["caminho"]).with_suffix(".txt")
        tr = trechos(txt)
        if tr:
            trecho = "<br>".join(f"\"{t}\"".replace("|", "\\|") for t in tr)
        elif txt.exists():
            trecho = "nenhum trecho encontrado"
        else:
            trecho = "texto ainda não extraído"
        linhas.append(f"| {f['arquivo'].replace('|', '/')} | {f['paginas']} | {camada} | {ocr_txt} | {sig} | {trecho} |")
    linhas.append("")
    dest = DADOS / f"{pasta.parent.name.removeprefix('raposo-castello-')}-inventario.md"
    DADOS.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(linhas), encoding="utf-8", newline="\n")
    print("inventário:", dest.relative_to(RAIZ))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("listar").set_defaults(f=cmd_listar)
    sub.add_parser("registrar").set_defaults(f=cmd_registrar)
    sub.add_parser("monitorar").set_defaults(f=cmd_monitorar)
    b = sub.add_parser("baixar")
    b.add_argument("recurso", help="id ou parte do nome")
    b.add_argument("--copia-local", type=Path, help="RAR local, usado só se o download falhar")
    b.set_defaults(f=cmd_baixar)
    e = sub.add_parser("extrair")
    e.add_argument("pasta", help="raw/artesp/<slug>/<versão>")
    e.set_defaults(f=cmd_extrair)
    i = sub.add_parser("inventariar")
    i.add_argument("pasta")
    i.set_defaults(f=cmd_inventariar)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
