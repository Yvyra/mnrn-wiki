"""Gera as camadas externas de referência dos mapas do contrato (DER-SP e OpenStreetMap).

Entradas:
  - ZIP do shapefile "Sistema Rodoviário Estadual" do DER-SP (só leitura; argumento --zip);
  - dados/contrato/geo/anexo-02-sistema-rodoviario.geojson e anexo-04-estrutura-tarifaria.geojson
    (gerados por scripts/contrato_mapas.py);
  - Overpass API (cache em dados/contrato/geo/cache/; sem rede quando o cache existe).

Saídas:
  - dados/contrato/geo/der-sre-recorte.geojson
  - dados/contrato/geo/osm-rodovias.geojson
  - dados/contrato/geo/osm-ruas-devolvidos.geojson
  - dados/contrato/relatorio-camadas-externas.md

Depois rode scripts/contrato_mapas.py para embutir as camadas nos mapas .htm.

Uso: uv run python -X utf8 scripts/contrato_camadas_externas.py [--zip CAMINHO.zip] [--refresh | --refresh-rodovias]
"""
import argparse
import difflib
import gzip
import hashlib
import json
import math
import re
import tempfile
import time
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import networkx as nx
import numpy as np
import pyogrio.raw as ogr
import requests
import shapely
from pyproj import Transformer
from shapely.geometry import LineString, MultiLineString, box, mapping

RAIZ = Path(__file__).resolve().parent.parent
GEO = RAIZ / "dados" / "contrato" / "geo"
CACHE = GEO / "cache"
RELATORIO = RAIZ / "dados" / "contrato" / "relatorio-camadas-externas.md"

ZIP_PADRAO = Path(
    "C:/Users/Pedro/Dev/projs_mnrn/mnrn_dados_abertos/data/der_sp/2026-11/"
    "sistema-rodoviario/Sistema Rodoviário Estadual.zip")
DER_URL = "https://dadosabertos.sp.gov.br/dataset/sistema-rodoviario-estadual"
DER_LICENCA = "CC-BY-4.0"
DER_CITACAO = ("Fonte: DER-SP – Departamento de Estradas de Rodagem do Estado de São Paulo, "
               "Dados Abertos (dadosabertos.sp.gov.br).")
OSM_LICENCA = "ODbL 1.0"
OSM_ATRIBUICAO = "© OpenStreetMap contributors"
OSM_COPYRIGHT = "https://www.openstreetmap.org/copyright"
OVERPASS = "https://overpass-api.de/api/interpreter"
UA = "mnrn-wiki-mapas/0.1"

# caixa de recorte: lat -23,75 a -23,40; lon -47,10 a -46,65
S, N, W, E = -23.75, -23.40, -47.10, -46.65
# rodovias OSM: caixa mais larga a oeste (o fim da SP-280, km 54,14, está em lon -47,107)
W_OSM = -47.20
TOL_SIMPLIF_M = 5.0
ECOVIAS = "Ecovias Raposo-Castelo"
RODOVIAS = {"SP-270": "SP 270", "SP-280": "SP 280", "SP-029": "SP 029"}

linhas_rel = []


def rel(txt=""):
    linhas_rel.append(txt)


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(a))


def fnum(x, casas=1):
    """Número com vírgula decimal."""
    if x is None:
        return "–"
    return f"{x:.{casas}f}".replace(".", ",")


def ptbr_data(s):
    """'30 03 2025' -> '2025-03-30'."""
    if not s:
        return None
    m = re.match(r"(\d\d) (\d\d) (\d{4})$", str(s).strip())
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else str(s)


def arredonda(geom, casas):
    return shapely.set_precision(geom, 10 ** -casas) if not geom.is_empty else geom


def coords_json(geom, casas=5):
    """LineString/MultiLineString em GeoJSON com coordenadas arredondadas."""
    g = mapping(geom)
    def r(c):
        return [round(c[0], casas), round(c[1], casas)]
    if g["type"] == "LineString":
        g["coordinates"] = [r(c) for c in g["coordinates"]]
    else:
        g["coordinates"] = [[r(c) for c in ln] for ln in g["coordinates"]]
    return g


def le_geo(nome):
    return json.loads((GEO / nome).read_text(encoding="utf-8"))["features"]


def grava_geojson(nome, feats, metadados):
    obj = {"type": "FeatureCollection", "metadados": metadados, "features": feats}
    (GEO / nome).write_text(
        json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


# ============================================================ DER-SP
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def le_der(zip_path):
    """Lê o shapefile direto do ZIP (em pasta temporária). Devolve (linhas, geometrias em EPSG:5880, meta)."""
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(tmp)
        shp = next(Path(tmp).glob("*.shp"))
        # .cpg declara UTF-8; os acentos do .dbf saem corretos (conferido em 2026-11-26)
        meta, _, geom, data = ogr.read(str(shp), encoding="utf-8")
    campos = list(meta["fields"])
    linhas = [dict(zip(campos, v)) for v in zip(*data)]
    geoms = shapely.force_2d(shapely.from_wkb(geom))
    return linhas, geoms, meta


def unica(g):
    """Garante uma LineString (junta partes de uma MultiLineString na ordem)."""
    if g.geom_type == "LineString":
        return g
    m = shapely.line_merge(g)
    if m.geom_type == "LineString":
        return m
    return LineString([c for p in shapely.get_parts(g) for c in p.coords])


def hemi(g_5880, t):
    """Converte geometria de EPSG:5880 para 4326."""
    return shapely.transform(g_5880, lambda c: np.column_stack(t.transform(c[:, 0], c[:, 1])))


def prepara_der(zip_path):
    """Gera o recorte DER e as estruturas para a referência linear. Devolve dict com resultados."""
    t_to = Transformer.from_crs(5880, 4326, always_xy=True)
    t_from = Transformer.from_crs(4326, 5880, always_xy=True)
    linhas, geoms, meta = le_der(zip_path)
    caixa = box(W, S, E, N)
    # --- recorte
    feats = []
    ecov = []   # linhas da Ecovias RC (todas, para a comparação de faixas)
    idx_rod = {}  # rodovia -> lista de (KmInicial, KmFinal, geom5880, linha)
    datas_atual = []
    for lin, g in zip(linhas, geoms):
        if lin.get("DataAtuali") is not None and str(lin["DataAtuali"]) != "NaT":
            datas_atual.append(str(lin["DataAtuali"]))
        rod = str(lin["Rodovia"])
        eh_ecov = ECOVIAS in str(lin["Conservado"])
        if eh_ecov:
            ecov.append(lin)
        if rod in RODOVIAS.values() and lin["KmInicial"] is not None:
            idx_rod.setdefault(rod, []).append((float(lin["KmInicial"]), float(lin["KmFinal"]), unica(g), lin))
        if not (eh_ecov or rod in RODOVIAS.values()):
            continue
        g4326 = hemi(g, t_to)
        if not g4326.intersects(caixa) and not eh_ecov:
            continue
        simp = shapely.simplify(g, TOL_SIMPLIF_M, preserve_topology=False)
        simp4326 = hemi(simp, t_to)
        if not eh_ecov:
            simp4326 = simp4326.intersection(caixa)
        partes = [p for p in shapely.get_parts(simp4326) if p.geom_type == "LineString" and not p.is_empty]
        if not partes:
            continue
        geom = partes[0] if len(partes) == 1 else MultiLineString(partes)
        feats.append({
            "type": "Feature",
            "properties": {
                "fonte": "DER-SP (SRE)",
                "grupo": "concessao" if eh_ecov else "contexto",
                "rodovia": rod,
                "km_ini": lin["KmInicial"], "km_fim": lin["KmFinal"],
                "municipio": lin["Municipio"],
                "jurisdicao": lin["Jurisdicao"], "administrador": lin["Administra"],
                "conservador": lin["Conservado"],
                "inicio_contrato": ptbr_data(lin["DataInicio"]),
                "fim_contrato": ptbr_data(lin["DataFimCon"]),
                "subtrecho": lin["Subtrecho"], "pista": lin["TipoPista"],
            },
            "geometry": coords_json(geom),
        })
    feats.sort(key=lambda f: (f["properties"]["grupo"] != "concessao", f["properties"]["rodovia"],
                              f["properties"]["km_ini"] or 0))
    metadados = {
        "fonte": "DER-SP – Sistema Rodoviário Estadual (shapefile)",
        "url": DER_URL,
        "arquivo": Path(zip_path).name,
        "arquivo_data": datetime.fromtimestamp(Path(zip_path).stat().st_mtime).strftime("%Y-%m-%d"),
        "ultima_atualizacao_registros": max(datas_atual) if datas_atual else None,
        "sha256_zip": sha256(zip_path),
        "licenca": DER_LICENCA,
        "citacao": DER_CITACAO,
        "crs_origem": "EPSG:5880",
        "simplificacao": f"{TOL_SIMPLIF_M:g} m (Douglas-Peucker em EPSG:5880); coordenadas em EPSG:4326, 5 casas",
        "caixa": {"lat": [S, N], "lon": [W, E]},
        "nota": "Traçado de referência; nunca corrige coordenadas do contrato.",
    }
    return {"feats": feats, "metadados": metadados, "ecov": ecov, "idx": idx_rod,
            "t_to": t_to, "t_from": t_from, "n_total": len(linhas)}


def linha_km(idx_rod, rod_der, km, preferir_ecov=True):
    """Posição (lon, lat em 4326 e 5880) do km na rodovia; None se o km está fora de todos os trechos."""
    cands = [c for c in idx_rod.get(rod_der, []) if c[0] - 1e-9 <= km <= c[1] + 1e-9]
    if preferir_ecov:
        cands.sort(key=lambda c: ECOVIAS not in str(c[3]["Conservado"]))
    if not cands:
        return None
    ki, kf, g, lin = cands[0]
    # orientação: o traçado corre no sentido do km crescente? (conferida na continuidade)
    fr = 0 if kf == ki else (km - ki) / (kf - ki)
    return g, fr, lin


def orienta_linhas(idx_rod):
    """Verifica a continuidade entre trechos consecutivos e inverte os que correm contra o km."""
    n_inv = 0
    problemas = []
    for rod, lst in idx_rod.items():
        lst.sort(key=lambda c: (c[0], c[1]))
        for i, (ki, kf, g, lin) in enumerate(lst):
            vizinho = None
            if i > 0 and abs(lst[i - 1][1] - ki) < 0.05:
                vizinho = ("ant", lst[i - 1][2])
            elif i + 1 < len(lst) and abs(lst[i + 1][0] - kf) < 0.05:
                vizinho = ("prox", lst[i + 1][2])
            if vizinho is None:
                continue
            a, b = shapely.Point(g.coords[0]), shapely.Point(g.coords[-1])
            cv = vizinho[1]
            if vizinho[0] == "ant":
                d_ok = min(a.distance(shapely.Point(cv.coords[0])), a.distance(shapely.Point(cv.coords[-1])))
                d_inv = min(b.distance(shapely.Point(cv.coords[0])), b.distance(shapely.Point(cv.coords[-1])))
            else:
                d_ok = min(b.distance(shapely.Point(cv.coords[0])), b.distance(shapely.Point(cv.coords[-1])))
                d_inv = min(a.distance(shapely.Point(cv.coords[0])), a.distance(shapely.Point(cv.coords[-1])))
            if d_inv + 1 < d_ok:
                lst[i] = (ki, kf, shapely.reverse(g), lin)
                n_inv += 1
                problemas.append(f"{rod} km {ki}–{kf} invertido")
    return n_inv, problemas


def km_txt(s):
    return float(str(s).replace(",", "."))


def referencia_linear(der):
    """Posiciona pórticos e pontos do Anexo 2 pelo km no traçado do DER e mede a distância ao contrato."""
    idx, t_to, t_from = der["idx"], der["t_to"], der["t_from"]
    linhas_out = []

    def calc(rotulo, rod_ct, km, lon, lat, tipo, pag=None):
        rod = RODOVIAS.get(rod_ct)
        res = linha_km(idx, rod, km) if rod and km is not None else None
        px, py = t_from.transform(lon, lat)
        pt = shapely.Point(px, py)
        row = {"rotulo": rotulo, "tipo": tipo, "rodovia": rod_ct, "km": km, "lat": lat, "lon": lon}
        if res is None:
            row.update(d_pos=None, d_perp=None, delta_km=None, obs="km fora dos trechos do DER")
            return row
        g, fr, lin = res
        p_km = g.interpolate(fr, normalized=True)
        lo, la = t_to.transform(p_km.x, p_km.y)
        row["d_pos"] = haversine_m(lat, lon, la, lo)
        row["der_lat"], row["der_lon"] = la, lo
        # distância perpendicular à linha do trecho e km projetado
        row["d_perp"] = g.distance(pt)
        # km pelo ponto do contrato projetado no mesmo trecho
        fproj = g.project(pt, normalized=True)
        row["km_proj"] = lin["KmInicial"] + fproj * (lin["KmFinal"] - lin["KmInicial"])
        row["delta_km"] = row["km_proj"] - km
        row["trecho_der"] = f"{lin['KmInicial']:g}–{lin['KmFinal']:g}"
        row["conservador"] = lin["Conservado"]
        return row

    # pórticos (Anexo 4)
    for f in le_geo("anexo-04-estrutura-tarifaria.geojson"):
        p = f["properties"]
        lon, lat = f["geometry"]["coordinates"]
        linhas_out.append(calc(p["rotulo"], p["rodovia"], km_txt(p["km"]), lon, lat, "pórtico"))
    # pontos do Anexo 2: início e fim com km
    for f in le_geo("anexo-02-sistema-rodoviario.geojson"):
        p = f["properties"]
        if p["camada"] not in ("existente", "remanescente"):
            continue
        lon, lat = f["geometry"]["coordinates"]
        km = None
        if p.get("km"):
            a, b = p["km"].split(" ao ")
            km = km_txt(a) if p["papel"] == "início" else km_txt(b)
        linhas_out.append(calc(p["rotulo"], p["rodovia"], km, lon, lat, "Anexo 2"))
    return linhas_out


# ============================================================ OSM (Overpass)
def overpass(nome_cache, consulta, refresh):
    """Consulta a Overpass API ou lê o cache. Devolve (resposta, meta do cache)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    arq = CACHE / f"{nome_cache}.json.gz"
    if arq.exists() and not refresh:
        obj = json.loads(gzip.decompress(arq.read_bytes()).decode("utf-8"))
        print(f"[cache] {arq.name} (consulta de {obj['data_consulta']})")
        return obj["resposta"], obj
    print(f"[rede] Overpass: {nome_cache}")
    ultimo = None
    for tent in range(4):
        r = requests.post(OVERPASS, data={"data": consulta}, headers={"User-Agent": UA}, timeout=240)
        if r.status_code == 200:
            resp = r.json()
            obj = {"url": OVERPASS, "consulta": consulta,
                   "data_consulta": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "osm_base": (resp.get("osm3s") or {}).get("timestamp_osm_base"),
                   "resposta": resp}
            arq.write_bytes(gzip.compress(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 9))
            time.sleep(15)
            return resp, obj
        ultimo = f"HTTP {r.status_code}"
        print(f"  {ultimo}; aguardando para tentar de novo")
        time.sleep(40 * (tent + 1))
    raise RuntimeError(f"Overpass falhou: {ultimo}")


Q_RODOVIAS = (
    '[out:json][timeout:120];\n'
    f'way["highway"]["ref"~"SP[ -]?(270|280|0?29)([^0-9]|$)"]({S},{W_OSM},{N},{E});\n'
    'out geom;'
)
HW = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|service|living_street"
RAIO = 350  # m


def q_devolvidos(trechos):
    partes = []
    vistos = set()
    for t in trechos:
        (la1, lo1), (la2, lo2) = t["ini"], t["fim"]
        ch = (round(la1, 6), round(lo1, 6), round(la2, 6), round(lo2, 6))
        if ch in vistos:
            continue
        vistos.add(ch)
        partes.append(f'  way["highway"~"^({HW})(_link)?$"](around:{RAIO},{la1},{lo1},{la2},{lo2});')
    return "[out:json][timeout:180];\n(\n" + "\n".join(partes) + "\n);\nout geom;"


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9 ]", " ", s)


PARASITAS = {"rua", "r", "avenida", "av", "alameda", "al", "praca", "pca", "viaduto", "ponte", "travessa",
             "tv", "estrada", "rodovia", "de", "da", "do", "das", "dos", "e", "o", "a", "sobre", "rio",
             "prof", "profa", "professor", "dr", "dra", "eng", "cel", "pref", "gal", "sao", "santo", "santa"}


def tokens(s):
    return [t for t in norm(s).split() if t not in PARASITAS and len(t) >= 3]


def nomes_osm(tags):
    return [tags.get(k) for k in ("name", "alt_name", "old_name", "official_name") if tags.get(k)]


def pontuacao_nome(tok_tab, tags):
    """Fração dos termos significativos do nome da tabela presentes em algum nome OSM da via."""
    if not tok_tab:
        return 0.0
    melhor = 0.0
    for n in nomes_osm(tags):
        tk = set(tokens(n))
        ok = sum(1 for t in tok_tab if t in tk or difflib.get_close_matches(t, tk, 1, 0.85))
        melhor = max(melhor, ok / len(tok_tab))
    return melhor


def proj_local(lat0, lon0):
    kx = 111320.0 * math.cos(math.radians(lat0))
    ky = 110574.0
    return (lambda lat, lon: ((lon - lon0) * kx, (lat - lat0) * ky))


def trechos_devolvidos():
    """Pares início/fim dos trechos devolvidos (Anexo 2) lidos do GeoJSON do contrato."""
    por = {}
    for f in le_geo("anexo-02-sistema-rodoviario.geojson"):
        p = f["properties"]
        if p["camada"] != "devolvido" or f["geometry"]["type"] != "Point":
            continue
        lon, lat = f["geometry"]["coordinates"]
        chave = (p["nome"], p["pagina"], p["extensao_declarada_km"], p["reta_km"])
        por.setdefault(chave, {})[p["papel"]] = (lat, lon)
        por[chave]["props"] = p
    out = []
    vistos = {}
    for (nome, pag, ext, reta), d in por.items():
        out.append({"nome": nome, "pagina": pag, "ext": ext, "reta": reta,
                    "ini": d["início"], "fim": d["fim"], "props": d["props"]})
    return out


def roteia(trecho, elementos):
    """Menor caminho OSM entre os dois pontos do trecho. Devolve dict com o resultado."""
    (la1, lo1), (la2, lo2) = trecho["ini"], trecho["fim"]
    lat0, lon0 = (la1 + la2) / 2, (lo1 + lo2) / 2
    pr = proj_local(lat0, lon0)
    a, b = pr(la1, lo1), pr(la2, lo2)
    seg = LineString([a, b])
    tok = tokens(re.sub(r"\(.*?\)", lambda m: m.group(0), trecho["nome"]))
    G = nx.Graph()
    pos = {}
    nome_no = {}   # nó -> melhor pontuação de nome entre as vias que o usam
    n_vias = 0
    for el in elementos:
        if el.get("type") != "way" or "geometry" not in el:
            continue
        geo = el["geometry"]
        xy = [pr(g["lat"], g["lon"]) for g in geo]
        if min(seg.distance(shapely.Point(p)) for p in xy) > 450:
            continue
        n_vias += 1
        tags = el.get("tags", {})
        pont = pontuacao_nome(tok, tags)
        nome = (tags.get("name") or tags.get("ref") or "").strip()
        for i in range(len(xy) - 1):
            u, v = el["nodes"][i], el["nodes"][i + 1]
            pos[u], pos[v] = xy[i], xy[i + 1]
            L = math.dist(xy[i], xy[i + 1])
            w = L * (0.5 if pont >= 0.5 else 1.0)
            if G.has_edge(u, v) and G[u][v]["w"] <= w:
                continue
            G.add_edge(u, v, w=w, L=L, nome=nome, pont=pont)
        for n in (el["nodes"][0], el["nodes"][-1]):
            pass
        for nd in el["nodes"]:
            nome_no[nd] = max(nome_no.get(nd, 0), pont)
    res = {"nome": trecho["nome"], "vias_proximas": n_vias, "aceito": False, "coords": None}
    if not G.number_of_nodes():
        res["motivo"] = "nenhuma via OSM a ≤ 450 m da reta"
        return res

    def escolhe(p):
        cand = [(math.dist(pos[n], p), n) for n in G.nodes]
        cand.sort()
        # prefere nó de via com o nome certo até 150 m; senão o mais próximo até 300 m
        pref = [c for c in cand if c[0] <= 150 and nome_no.get(c[1], 0) >= 0.5]
        if pref:
            return pref[0][1], pref[0][0]
        if cand and cand[0][0] <= 300:
            return cand[0][1], cand[0][0]
        return None, (cand[0][0] if cand else None)

    n1, d1 = escolhe(a)
    n2, d2 = escolhe(b)
    res["snap_ini_m"], res["snap_fim_m"] = d1, d2
    if n1 is None or n2 is None:
        res["motivo"] = "sem nó OSM a ≤ 300 m de um dos pontos"
        return res
    if n1 == n2:
        res["motivo"] = "início e fim caem no mesmo nó OSM"
        return res
    try:
        caminho = nx.shortest_path(G, n1, n2, weight="w")
    except nx.NetworkXNoPath:
        res["motivo"] = "sem caminho conectado entre os nós"
        return res
    comp = casado = 0.0
    por_nome = {}
    for u, v in zip(caminho, caminho[1:]):
        e = G[u][v]
        comp += e["L"]
        if e["pont"] >= 0.5:
            casado += e["L"]
        por_nome[e["nome"] or "(sem nome)"] = por_nome.get(e["nome"] or "(sem nome)", 0) + e["L"]
    res["comp_m"] = comp
    res["casado_m"] = casado
    res["nomes"] = [n for n, _ in sorted(por_nome.items(), key=lambda kv: -kv[1])]
    res["coords"] = [(lon0 + pos[n][0] / (111320.0 * math.cos(math.radians(lat0))),
                      lat0 + pos[n][1] / 110574.0) for n in caminho]
    ext, reta = trecho["ext"], trecho["reta"]
    ok_comp = ok_nome = True
    mot = []
    if ext:
        ratio = comp / (ext * 1000)
        res["razao_ext"] = ratio
        if not 0.8 <= ratio <= 1.2:
            ok_comp = False
            mot.append(f"comprimento {ratio * 100:.0f}% da extensão declarada (fora de 80–120%)")
    else:
        ratio = comp / (reta * 1000) if reta else None
        res["razao_reta"] = ratio
        if ratio is None or ratio > 1.5:
            ok_comp = False
            mot.append(f"sem extensão declarada; caminho {fnum(ratio, 2)}× a reta (> 1,5×)")
    if casado <= 0:
        ok_nome = False
        mot.append("nenhum trecho do caminho com nome compatível")
    res["aceito"] = ok_comp and ok_nome
    res["motivo"] = ("comprimento e nome dentro dos critérios" if res["aceito"] else "; ".join(mot))
    return res


def prepara_osm(refresh, refresh_rodovias=False):
    # (a) rodovias
    resp, meta_a = overpass("overpass-rodovias", Q_RODOVIAS, refresh or refresh_rodovias)
    por = {}
    for el in resp["elements"]:
        if el["type"] != "way" or "geometry" not in el:
            continue
        tags = el.get("tags", {})
        chave = (tags.get("ref", ""), tags.get("name", ""))
        por.setdefault(chave, []).append(LineString([(g["lon"], g["lat"]) for g in el["geometry"]]))
    t_from = Transformer.from_crs(4326, 5880, always_xy=True)
    t_to = Transformer.from_crs(5880, 4326, always_xy=True)
    feats_a = []
    for (ref, nome), lns in sorted(por.items()):
        mls = shapely.line_merge(MultiLineString(lns))
        mp = shapely.transform(mls, lambda c: np.column_stack(t_from.transform(c[:, 0], c[:, 1])))
        mp = shapely.simplify(mp, TOL_SIMPLIF_M, preserve_topology=False)
        mp = hemi(mp, t_to)
        partes = [p for p in shapely.get_parts(mp) if p.geom_type == "LineString" and not p.is_empty]
        if not partes:
            continue
        geom = partes[0] if len(partes) == 1 else MultiLineString(partes)
        feats_a.append({"type": "Feature",
                        "properties": {"fonte": "OpenStreetMap", "ref": ref, "nome": nome,
                                       "vias": len(lns)},
                        "geometry": coords_json(geom)})
    meta = {
        "fonte": "OpenStreetMap, via Overpass API", "url_api": OVERPASS,
        "consulta": meta_a["consulta"], "data_consulta": meta_a["data_consulta"],
        "osm_base": meta_a.get("osm_base"),
        "licenca": OSM_LICENCA, "atribuicao": OSM_ATRIBUICAO, "copyright": OSM_COPYRIGHT,
        "simplificacao": f"{TOL_SIMPLIF_M:g} m (Douglas-Peucker em EPSG:5880); 5 casas",
        "nota": "Base de dados derivada do OSM: permanece sob a ODbL. Traçado de referência; não corrige o contrato.",
    }
    grava_geojson("osm-rodovias.geojson", feats_a, meta)

    # (b) ruas dos trechos devolvidos
    trechos = trechos_devolvidos()
    consulta_b = q_devolvidos(trechos)
    resp_b, meta_b = overpass("overpass-devolvidos", consulta_b, refresh)
    els = resp_b["elements"]
    resultados = [roteia(t, els) for t in trechos]
    feats_b = []
    for t, r in zip(trechos, resultados):
        if not r.get("coords"):
            continue
        ln = LineString(r["coords"]).simplify(0.00002, preserve_topology=False)
        p = t["props"]
        feats_b.append({"type": "Feature",
                        "properties": {"fonte": "OpenStreetMap", "nome": t["nome"], "doc": p["doc"],
                                       "pagina": p["pagina"], "aceito": r["aceito"],
                                       "comprimento_osm_m": round(r["comp_m"]),
                                       "motivo": r["motivo"],
                                       "nome_osm": "; ".join(r["nomes"][:3])},
                        "geometry": coords_json(ln, 6)})
    meta2 = dict(meta, consulta=meta_b["consulta"], data_consulta=meta_b["data_consulta"],
                 osm_base=meta_b.get("osm_base"),
                 criterio="aceito se comprimento entre 80% e 120% da extensão declarada (sem extensão: até 1,5× a reta) "
                          "e nome OSM compatível em parte do caminho",
                 nota="Contém também os caminhos recusados (aceito=false); os mapas mostram só os aceitos.")
    grava_geojson("osm-ruas-devolvidos.geojson", feats_b, meta2)
    return {"feats_a": feats_a, "meta_a": meta, "trechos": trechos, "res": resultados,
            "meta_b": meta2, "n_els": len(els)}


# ============================================================ relatório
def relatorio(der, linear, osm, zip_path, args_zip_ausente):
    md = der["metadados"]
    rel("# Relatório das camadas externas de referência (DER-SP e OpenStreetMap)")
    rel()
    rel("Gerado por `scripts/contrato_camadas_externas.py` em 2026-11-26. Escopo: avaliar e prototipar camadas "
        "de traçado externas nos mapas do contrato. Nenhum dado externo corrige um dado do contrato.")
    rel()
    rel("## 1. Fontes e licenças")
    rel()
    rel(f"- **DER-SP, Sistema Rodoviário Estadual** ({md['url']}): arquivo `{md['arquivo']}`, "
        f"data do arquivo {md['arquivo_data']}, registros atualizados até {md['ultima_atualizacao_registros']}, "
        f"SHA-256 `{md['sha256_zip']}`. Licença {DER_LICENCA}. {DER_CITACAO} {der['n_total']} trechos lidos.")
    ma = osm["meta_a"]
    rel(f"- **OpenStreetMap** via Overpass API: consulta de {ma['data_consulta']} (base OSM de {ma['osm_base']}). "
        f"Licença {OSM_LICENCA}; atribuição \"{OSM_ATRIBUICAO}\" com link para {OSM_COPYRIGHT}.")
    rel()
    rel("## 2. Divergências DER × contrato (faixas de km)")
    rel()
    faixas = {}
    for lin in der["ecov"]:
        faixas.setdefault(lin["Rodovia"], []).append(lin)
    ct = {"SP 270": ("10,940–34,065", 10.94, 34.065), "SP 280": ("13,29–54,14", 13.29, 54.14),
          "SP 029": ("32,58–43,70", 32.58, 43.70)}
    rel("| Rodovia | DER: Ecovias Raposo-Castelo | Trechos | Contrato (Anexo 2) | Diferença |")
    rel("|---|---|---|---|---|")
    for rod, (txt, a, b) in ct.items():
        ls = sorted(faixas.get(rod, []), key=lambda l: l["KmInicial"])
        di, df = ls[0]["KmInicial"], max(l["KmFinal"] for l in ls)
        lacunas = [f"{x['KmFinal']:g}–{y['KmInicial']:g}" for x, y in zip(ls, ls[1:])
                   if y["KmInicial"] - x["KmFinal"] > 0.001]
        dif = []
        if abs(di - a) > 0.001:
            dif.append(f"início DER km {fnum(di, 3)} × contrato km {fnum(a, 3)} (DER {fnum(a - di, 3)} km mais longo no começo)"
                       if di < a else f"início DER km {fnum(di, 3)} × contrato km {fnum(a, 3)}")
        if abs(df - b) > 0.001:
            dif.append(f"fim DER km {fnum(df, 3)} × contrato km {fnum(b, 3)}")
        if lacunas:
            dif.append("lacunas no DER: " + ", ".join(lacunas))
        rel(f"| {rod.replace(' ', '-')} | km {fnum(di, 3)}–{fnum(df, 3)} | {len(ls)} | km {txt} | "
            f"{'; '.join(dif) if dif else 'nenhuma'} |")
    rel()
    datas = {(ptbr_data(l["DataInicio"]), ptbr_data(l["DataFimCon"])) for l in der["ecov"]}
    rel(f"- Datas do contrato no DER (Ecovias Raposo-Castelo): {', '.join(f'{a} a {b}' for a, b in sorted(datas))}. "
        "A data de assinatura e o prazo no contrato não foram conferidos aqui [verificar].")
    rel("- O DER traz SP-270 km 8,8–9,8 como Prefeitura (fora da concessão) e SP-270 km 34,065 em diante como Rota "
        "Sorocabana, o que confere com o fim do lote no contrato (km 34,065).")
    rel("- O **trecho Cotia–Embu das Artes** (Anexo 2) não existe como linha no DER: o contrato o inclui só depois do "
        "projeto funcional de ligação com a BR-116; o DER ainda não o registra. Não há `ref` nem nome no contrato "
        "para buscá-lo no OSM.")
    rel("- O Anexo 2 cita SP-280 km 13,29 a 26,66 em uma tabela de casos (Caso 2 – Castello Branco), enquanto o Sistema "
        "Remanescente e o DER trazem km 13,29 a 54,14. As páginas do contrato tratam o trecho 26,66–54,14 de modo "
        "separado [verificar a razão no Anexo 2].")
    rel()
    rel("## 3. Referência linear: km no traçado do DER × coordenada do contrato")
    rel()
    rel("Método: o ponto do km é interpolado ao longo do trecho do DER que contém o km (fração do comprimento da "
        "geometria). **d(km→coord)** é a distância em metros entre essa posição e a coordenada do contrato. "
        "**d perp.** é a distância da coordenada do contrato à linha do DER. **Δkm** é o km do ponto do DER mais "
        "próximo da coordenada menos o km declarado. Não se corrige nenhuma fonte.")
    rel()
    rel("| Ponto | Tipo | Rodovia | Km declarado | d(km→coord) m | d perp. m | Δkm |")
    rel("|---|---|---|---|---:|---:|---:|")
    for r in linear:
        rel(f"| {r['rotulo']} | {r['tipo']} | {r['rodovia']} | {fnum(r['km'], 3) if r['km'] is not None else 'sem km'} "
            f"| {fnum(r['d_pos'], 0)} | {fnum(r.get('d_perp'), 0)} | "
            f"{fnum(r.get('delta_km'), 3) if r.get('delta_km') is not None else '–'} |")
    rel()
    for tipo in ("pórtico", "Anexo 2"):
        ds = [r["d_pos"] for r in linear if r["tipo"] == tipo and r["d_pos"] is not None]
        dp = [r["d_perp"] for r in linear if r["tipo"] == tipo and r.get("d_perp") is not None]
        if ds:
            rel(f"- {tipo}: {len(ds)} pontos, d(km→coord) mediana {fnum(float(np.median(ds)), 0)} m, "
                f"máxima {fnum(max(ds), 0)} m; d perp. mediana {fnum(float(np.median(dp)), 0)} m, "
                f"máxima {fnum(max(dp), 0)} m.")
    rel()
    rel("Leitura por rodovia (só pontos com d perp. ≤ 100 m, isto é, coordenadas que estão sobre o traçado do DER):")
    rel()
    for rod in RODOVIAS:
        pts = [r for r in linear if r["rodovia"] == rod and r.get("d_perp") is not None and r["d_perp"] <= 100
               and r["tipo"] == "pórtico"]
        if pts:
            dk = sorted(r["delta_km"] for r in pts)
            rel(f"- {rod}: pórticos sobre o traçado, Δkm de {fnum(dk[0], 3)} a {fnum(dk[-1], 3)} "
                f"({', '.join(r['rotulo'].replace('Pórtico ', '') + ' ' + fnum(r['delta_km'], 2) for r in pts)}).")
    fora = [r for r in linear if r.get("d_perp") is not None and r["d_perp"] > 100]
    if fora:
        rel("- Coordenadas do contrato a mais de 100 m do traçado do DER: "
            + "; ".join(f"{r['rotulo']} ({fnum(r['d_perp'], 0)} m)" for r in fora) + ".")
    rel("- Δkm negativo: a coordenada do contrato fica, no DER, em um km menor que o km declarado no contrato "
        "(a quilometragem dos dois não coincide, ou as coordenadas de pórticos/pontos são aproximadas). "
        "A fonte certa não é decidida aqui [verificar com a ARTESP].")
    rel()
    rel("## 4. OpenStreetMap: rodovias")
    rel()
    rel("| ref | nome | geometrias (ways) |")
    rel("|---|---|---:|")
    for f in osm["feats_a"]:
        p = f["properties"]
        rel(f"| {p['ref']} | {p['nome'] or '–'} | {p['vias']} |")
    rel()
    rel("## 5. OpenStreetMap: ruas dos trechos devolvidos aos municípios")
    rel()
    rel(f"Consulta em {osm['meta_b']['data_consulta']}: vias dentro de {RAIO} m da reta de cada trecho "
        f"({osm['n_els']} ways). Menor caminho entre os nós mais próximos, com preferência para vias de nome "
        "compatível. Critério de aceite: comprimento OSM entre 80% e 120% da extensão declarada (sem extensão: "
        "até 1,5× a reta) e nome compatível em parte do caminho.")
    rel()
    rel("| Trecho | Ext. declarada (m) | Reta (m) | Comprimento OSM (m) | Nome OSM (maiores partes) | Nome casado | Resultado | Motivo |")
    rel("|---|---:|---:|---:|---|---:|---|---|")
    nac = 0
    for t, r in zip(osm["trechos"], osm["res"]):
        ext = f"{t['ext'] * 1000:.0f}" if t["ext"] else "–"
        reta = f"{t['reta'] * 1000:.0f}"
        comp = f"{r['comp_m']:.0f}" if r.get("comp_m") is not None else "–"
        nm = ", ".join(r.get("nomes", [])[:3]) or "–"
        casado = (f"{100 * r['casado_m'] / r['comp_m']:.0f}%" if r.get("comp_m") else "–")
        nac += r["aceito"]
        rel(f"| {t['nome']} | {ext} | {reta} | {comp} | {nm} | {casado} | {'aceito' if r['aceito'] else 'recusado'} | {r['motivo']} |")
    rel()
    rel(f"Aceitos: {nac} de {len(osm['res'])} trechos distintos (a tabela do Anexo 2 tem 35 linhas; "
        "\"Marginal Pinheiros\" aparece duas vezes, com as mesmas coordenadas, e é tratada uma vez). "
        "Aceite por nome em parte do caminho é fraco quando a coluna \"Nome casado\" é baixa (por exemplo, "
        "Rua Noronha Santos 19%): o caminho cumpre os critérios do pedido, mas pede conferência visual.")
    rel()
    RELATORIO.write_text("\n".join(linhas_rel) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zip", default=str(ZIP_PADRAO), help="ZIP do shapefile Sistema Rodoviário Estadual (só leitura)")
    ap.add_argument("--refresh-rodovias", action="store_true",
                    help="refaz só a consulta Overpass das rodovias (caixa W_OSM)")
    ap.add_argument("--refresh", action="store_true", help="refaz as consultas Overpass ignorando o cache")
    args = ap.parse_args()
    GEO.mkdir(parents=True, exist_ok=True)
    zip_path = Path(args.zip)
    if not zip_path.exists():
        raise SystemExit(f"ZIP do DER não encontrado: {zip_path}")
    der = prepara_der(zip_path)
    n_inv, probs = orienta_linhas(der["idx"])
    print(f"DER: {len(der['feats'])} feições no recorte; {n_inv} trechos invertidos pela continuidade")
    grava_geojson("der-sre-recorte.geojson", der["feats"], der["metadados"])
    linear = referencia_linear(der)
    osm = prepara_osm(args.refresh, args.refresh_rodovias)
    relatorio(der, linear, osm, zip_path, False)
    print("Relatório:", RELATORIO)


if __name__ == "__main__":
    main()
