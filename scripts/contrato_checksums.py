"""Etapa 0 do plano do contrato integral: compara o zip local com a cópia da ARTESP.

Calcula o SHA-256 de cada arquivo da pasta do contrato dentro do zip local
(sem extrair para o disco) e de cada arquivo da cópia extraída do RAR da ARTESP.
Grava a tabela em dados/contrato/checksums.csv e o hash do RAR em
dados/contrato/pacote-artesp.json.

Monitoramento em dois níveis:
- barato: --monitorar consulta só os metadados do recurso no CKAN (tamanho e
  data) e compara com pacote-artesp.json. Não baixa nada. Sai com código 1 se mudou.
- completo: baixe o RAR de novo, extraia e rode o script sem --monitorar.
  O git diff de checksums.csv mostra qualquer arquivo que mudou.

Uso:
    uv run python -X utf8 scripts/contrato_checksums.py --ckan
    uv run python -X utf8 scripts/contrato_checksums.py --monitorar
    uv run python -X utf8 scripts/contrato_checksums.py --artesp-dir DIR --rar ARQ.rar
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import unicodedata
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from extrair_txt import fix_cp850  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
ZIP_PADRAO = RAIZ / "raw" / "Lote 34 - Ecovias Raposo-Castelo.zip"
PASTA_ZIP = "Lote 34 - Contrato, Anexos e Apêndices/"
ARTESP_BASE = Path(
    r"C:\Users\Pedro\Dev\projs_mnrn\mnrn_dados_abertos\data\artesp\2026-11"
    r"\concessao_raposo_castello"
)
ARTESP_DIR_PADRAO = (
    ARTESP_BASE / "raposo-castello-contrato_anexos-e-apendices"
    / "Nova Raposo - Contrato_Anexos e Apêndices"
)
RAR_PADRAO = ARTESP_BASE / "raposo-castello-contrato_anexos-e-apendices.rar"
SAIDA = RAIZ / "dados" / "contrato"
CKAN_API = ("https://dadosabertos.artesp.sp.gov.br/api/3/action/resource_show"
            "?id=4371010d-1b39-461a-9e53-92c66fd40633")
CAMPOS_CKAN = ("ckan_url", "ckan_tamanho", "ckan_last_modified", "ckan_metadata_modified")
BLOCO = 1 << 20


def chave(nome: str) -> str:
    return unicodedata.normalize("NFC", nome).casefold()


def sha256_stream(f) -> tuple[str, int]:
    h, n = hashlib.sha256(), 0
    while b := f.read(BLOCO):
        h.update(b)
        n += len(b)
    return h.hexdigest(), n


def hashes_zip(zpath: Path) -> tuple[dict, int]:
    """Arquivos de primeiro nível da pasta do contrato. Conta os desenhos do Anexo 12."""
    out, desenhos = {}, 0
    with zipfile.ZipFile(zpath) as z:
        for e in z.infolist():
            nome = e.filename if e.flag_bits & 0x800 else fix_cp850(e.filename)
            nome = unicodedata.normalize("NFC", nome)
            if not nome.startswith(PASTA_ZIP) or nome.endswith("/"):
                continue
            rel = nome[len(PASTA_ZIP):]
            if "/" in rel:
                desenhos += 1
                continue
            with z.open(e) as f:
                sha, n = sha256_stream(f)
            out[chave(rel)] = {"arquivo": rel, "tamanho": n, "sha256": sha}
    return out, desenhos


def hashes_dir(pasta: Path) -> dict:
    out = {}
    for p in sorted(pasta.iterdir()):
        if p.is_file():
            with p.open("rb") as f:
                sha, n = sha256_stream(f)
            nome = unicodedata.normalize("NFC", p.name)
            out[chave(nome)] = {"arquivo": nome, "tamanho": n, "sha256": sha}
    return out


def ckan_recurso() -> dict:
    """Metadados do recurso 'Contrato, anexos e apêndices' no CKAN da ARTESP."""
    req = urllib.request.Request(CKAN_API, headers={"User-Agent": "mnrn-wiki/0.1"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        r = json.load(resp)["result"]
    return {"ckan_recurso_id": r["id"], "ckan_url": r["url"], "ckan_tamanho": r["size"],
            "ckan_last_modified": r["last_modified"],
            "ckan_metadata_modified": r["metadata_modified"]}


def monitorar() -> None:
    base = json.loads((SAIDA / "pacote-artesp.json").read_text(encoding="utf-8"))
    atual = ckan_recurso()
    mud = {k: (base.get(k), atual[k]) for k in CAMPOS_CKAN if base.get(k) != atual[k]}
    if not mud:
        print("sem mudança no recurso da ARTESP desde", base["verificado_em"])
        return
    print("MUDOU no CKAN da ARTESP (base -> atual):")
    for k, (b, n) in mud.items():
        print(f"  {k}: {b} -> {n}")
    print("Baixe o RAR, extraia e rode o script sem --monitorar para comparar os hashes.")
    sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zip", type=Path, default=ZIP_PADRAO)
    ap.add_argument("--artesp-dir", type=Path, default=ARTESP_DIR_PADRAO)
    ap.add_argument("--rar", type=Path, default=RAR_PADRAO)
    ap.add_argument("--ckan", action="store_true", help="grava os metadados do CKAN")
    ap.add_argument("--monitorar", action="store_true", help="só compara os metadados do CKAN")
    a = ap.parse_args()
    if a.monitorar:
        monitorar()
        return

    z, desenhos = hashes_zip(a.zip)
    r = hashes_dir(a.artesp_dir)
    linhas = []
    for k in sorted(set(z) | set(r), key=lambda k: (z.get(k) or r.get(k))["arquivo"]):
        zz, rr = z.get(k), r.get(k)
        if zz and rr:
            sit = "igual" if zz["sha256"] == rr["sha256"] else "diferente"
        else:
            sit = "so_zip" if zz else "so_artesp"
        linhas.append({
            "arquivo": (zz or rr)["arquivo"],
            "situacao": sit,
            "tamanho_zip": zz["tamanho"] if zz else "",
            "tamanho_artesp": rr["tamanho"] if rr else "",
            "sha256_zip": zz["sha256"] if zz else "",
            "sha256_artesp": rr["sha256"] if rr else "",
        })

    SAIDA.mkdir(parents=True, exist_ok=True)
    with (SAIDA / "checksums.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)

    pacote = {"verificado_em": date.today().isoformat(), "zip_local": a.zip.name,
              "zip_desenhos_anexo_12": desenhos}
    if a.rar.exists():
        with a.rar.open("rb") as f:
            sha, n = sha256_stream(f)
        pacote |= {"rar": a.rar.name, "rar_tamanho": n, "rar_sha256": sha}
    if a.ckan:
        pacote |= ckan_recurso()
    (SAIDA / "pacote-artesp.json").write_text(
        json.dumps(pacote, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    cont = {}
    for l in linhas:
        cont[l["situacao"]] = cont.get(l["situacao"], 0) + 1
    print("resumo:", cont, "| desenhos do Anexo 12 só no zip:", desenhos)
    for l in linhas:
        if l["situacao"] != "igual":
            print(f'{l["situacao"]:10} {l["tamanho_zip"]!s:>10} {l["tamanho_artesp"]!s:>10}  {l["arquivo"]}')


if __name__ == "__main__":
    main()
