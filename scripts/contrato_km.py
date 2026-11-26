"""Referência linear (km -> coordenada) sobre o traçado OSM e levantamento de trechos em km do contrato.

Etapas:
  1. Linha de referência contínua por rodovia (SP-270, SP-280, SP-029) a partir do cache Overpass
     (dados/contrato/geo/cache/overpass-rodovias.json.gz). Critério (pista dupla): uma única pista, a do
     caminho dirigido mais longo entre as pontas da rede OSM (ways highway=motorway|trunk, sem ramos *_link,
     seguindo o sentido do tráfego). Entre os caminhos completos, prefere a pista cujo sentido de tráfego
     é o do km crescente; se só existir a outra, usa essa e inverte a linha. A linha é orientada para o km
     crescer ao longo dela.
  2. Pontos de controle: todo ponto do contrato com km E coordenada (Anexos 2 e 4 e os arquivos
     dados/contrato/fichas/*-pontos.json e dados/contrato/tabelas/*-pontos.json, se existirem).
     Cada ponto é projetado na linha. Descartes: a mais de 300 m da linha; quebra da ordem (km crescente
     com posição crescente). Pontos com km a menos de 50 m um do outro viram um só (média).
  3. Calibração: interpolação linear por partes entre pontos de controle consecutivos; fora da faixa,
     1 km = 1.000 m a partir do ponto de controle mais próximo. Toda coordenada obtida assim é "calculada".
  4. Levantamento de menções de km em mnrn/contrato/*.md (faixas e pontos), com rodovia, página, âncora,
     trecho literal, coordenadas do contrato (se a mesma linha as traz) e coordenadas calculadas.

Saídas: dados/contrato/trechos-km.json e dados/contrato/relatorio-calibracao-km.txt.
Os mapas (scripts/contrato_mapas.py) importam este módulo.

Uso: uv run python -X utf8 scripts/contrato_km.py
"""
import bisect
import gzip
import json
import math
import re
from datetime import date
from pathlib import Path

import networkx as nx
import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.ops import substring

RAIZ = Path(__file__).resolve().parent.parent
CONTRATO = RAIZ / "mnrn" / "contrato"
GEO = RAIZ / "dados" / "contrato" / "geo"
DADOS = RAIZ / "dados" / "contrato"
CACHE_OSM = GEO / "cache" / "overpass-rodovias.json.gz"
SAIDA = DADOS / "trechos-km.json"
RELATORIO = DADOS / "relatorio-calibracao-km.txt"

RODOVIAS = ("SP-270", "SP-280", "SP-029")
PRIMARIAS = {"anexo-02-sistema-rodoviario", "anexo-04-estrutura-tarifaria"}   # calibração-base
CORRECOES = DADOS / "correcoes-km.json"
JANELA_ALTA_KM = 1.0        # ponto de menor precisão só entra se não há ponto de alta precisão a menos disso
LIM_PAR_M = 300.0           # par de controles em atenção: discordância acima disto...
LIM_PAR_PCT = 0.10          # ...ou acima desta fração da diferença de km
LIM_GRUPO_M = 150.0          # fonte inteira só entra se |resíduo mediano| e MAD forem de até isso
LIM_RES_M = 300.0            # resíduo máximo para um ponto de outra fonte entrar na calibração
LIMITE_DIST_M = 300.0        # descarta ponto de controle a mais que isso da linha
JANELA_FUSAO_KM = 0.05       # pontos de controle mais próximos que isso viram um só
UTM = Transformer.from_crs(4326, 31983, always_xy=True)      # SIRGAS 2000 / UTM 23S
INV = Transformer.from_crs(31983, 4326, always_xy=True)

# ------------------------------------------------------------------ utilidades


def norm_rod(txt):
    """'SP 270', 'SP-029 (2)', 'SP-29' -> 'SP-270', 'SP-029'; outra rodovia -> None."""
    m = re.search(r"\bSP[\s\-]*0*(270|280|29)\b", txt or "", re.I)
    if not m:
        return None
    n = m.group(1)
    return "SP-" + ("029" if n == "29" else n)


def num_km(t):
    """'34,065' -> 34.065; '12+345' -> 12.345; '\\-23,5' -> -23.5; vazio -> None."""
    t = (t or "").replace("\\", "").strip()
    m = re.fullmatch(r"(-?\d+)\+(\d{3})", t)
    if m:
        return float(m.group(1)) + int(m.group(2)) / 1000
    try:
        return float(t.replace(",", "."))
    except ValueError:
        return None


def km_fmt(km):
    return f"{km:.3f}".replace(".", ",") if km is not None else "-"


def xy(lon, lat):
    return UTM.transform(lon, lat)


def lonlat(x, y):
    lon, lat = INV.transform(x, y)
    return lon, lat


DMS = re.compile(r"(\d+)\s*°\s*(\d+)\s*[′'’]\s*(\d+(?:[.,]\d+)?)\s*[”\"″]?\s*([NSLEWO])")


def dms_para_graus(m):
    g, mi, s, hem = m.groups()
    v = int(g) + int(mi) / 60 + float(s.replace(",", ".")) / 3600
    return -v if hem in ("S", "O", "W") else v


# ------------------------------------------------------------------ linhas OSM


def le_elementos():
    obj = json.loads(gzip.decompress(CACHE_OSM.read_bytes()).decode("utf-8"))
    return obj["resposta"]["elements"], obj


def grafo(els, rod):
    g = nx.DiGraph()
    pos = {}
    for e in els:
        t = e.get("tags", {})
        if rod not in t.get("ref", "") or t.get("highway") not in ("motorway", "trunk"):
            continue
        for n, p in zip(e["nodes"], e["geometry"]):
            pos[n] = xy(p["lon"], p["lat"])
        ns = e["nodes"]
        for a, b in zip(ns, ns[1:]):
            d = math.dist(pos[a], pos[b])
            g.add_edge(a, b, weight=d)
            if t.get("oneway") != "yes":
                g.add_edge(b, a, weight=d)
    return g, pos


def projeta(linha, lon, lat):
    p = Point(*xy(lon, lat))
    return linha.project(p), linha.distance(p)


def correlacao_sinal(linha, controles):
    """Sinal da correlação entre posição ao longo da linha e km (só pontos a até LIMITE_DIST_M)."""
    pares = []
    for c in controles:
        s, d = projeta(linha, c["lon"], c["lat"])
        if d <= LIMITE_DIST_M:
            pares.append((s, c["km"], d))
    if len(pares) < 2:
        return 0, pares
    s = np.array([p[0] for p in pares])
    k = np.array([p[1] for p in pares])
    if np.ptp(s) == 0 or np.ptp(k) == 0:
        return 0, pares
    return float(np.sign(np.corrcoef(s, k)[0, 1])), pares


def monta_linha(els, rod, controles):
    """Devolve (LineString em UTM com km crescendo ao longo dela, descrição do critério usado)."""
    g, pos = grafo(els, rod)
    if g.number_of_nodes() == 0:
        return None, "sem dados OSM"
    fontes = [n for n in g if g.in_degree(n) == 0]
    sumid = [n for n in g if g.out_degree(n) == 0]
    cand = []
    for s in fontes:
        dist, caminhos = nx.single_source_dijkstra(g, s, weight="weight")
        for t in sumid:
            if t in caminhos and t != s:
                cand.append((dist[t], caminhos[t]))
    if not cand:
        return None, "nenhum caminho dirigido entre as pontas da rede OSM"
    maior = max(c[0] for c in cand)
    cand = [c for c in cand if c[0] >= 0.9 * maior]
    avaliados = []
    for comp, caminho in cand:
        ln = LineString([pos[n] for n in caminho])
        sinal, pares = correlacao_sinal(ln, controles)
        mediana = float(np.median([p[2] for p in pares])) if pares else 1e9
        avaliados.append({"linha": ln, "comp": comp, "sinal": sinal, "n": len(pares), "mediana": mediana})
    pref = [a for a in avaliados if a["sinal"] > 0] or [a for a in avaliados if a["sinal"] < 0] or avaliados
    pref.sort(key=lambda a: (-a["n"], a["mediana"]))
    esc = pref[0]
    ln = esc["linha"]
    if esc["sinal"] > 0:
        crit = "pista no sentido do tráfego igual ao do km crescente (linha percorrida como no OSM)"
    elif esc["sinal"] < 0:
        crit = ("só a pista no sentido do km decrescente forma caminho contínuo no OSM; "
                "a linha foi invertida para o km crescer ao longo dela")
        ln = LineString(list(ln.coords)[::-1])
    else:
        crit = "orientação não determinada pelos pontos de controle; linha como no OSM"
    return ln, (f"{crit}; {len(cand)} caminho(s) completo(s) candidato(s); "
                f"{esc['n']} ponto(s) de controle a até {LIMITE_DIST_M:.0f} m")


# ------------------------------------------------------------------ pontos de controle


def controles_contrato():
    """Pontos do contrato com km e coordenada, no formato comum."""
    out = []
    # Anexo 2: início e fim do Sistema Existente e do Remanescente
    p2 = GEO / "anexo-02-sistema-rodoviario.geojson"
    if p2.exists():
        for f in json.loads(p2.read_text(encoding="utf-8"))["features"]:
            pr = f["properties"]
            if pr.get("camada") not in ("existente", "remanescente") or not pr.get("km"):
                continue
            rod = norm_rod(pr.get("rodovia") or "")
            m = re.fullmatch(r"([\d,.]+) ao ([\d,.]+)", pr["km"])
            if not rod or not m:
                continue
            km = num_km(m.group(1) if pr["papel"] == "início" else m.group(2))
            lon, lat = f["geometry"]["coordinates"]
            out.append({"id": f"A2 {rod} {pr['papel']}", "rodovia": rod, "km": km, "lat": lat, "lon": lon,
                        "fonte": "anexo-02-sistema-rodoviario", "pagina": pr["pagina"],
                        "prec": pr.get("prec") or precisao(casas=casas_float(min(abs(lat), abs(lon)))),
                        "rotulo": f"{rod} – {pr['papel']} (Anexo 2)"})
    # Anexo 4: pórticos
    p4 = GEO / "anexo-04-estrutura-tarifaria.geojson"
    if p4.exists():
        for f in json.loads(p4.read_text(encoding="utf-8"))["features"]:
            pr = f["properties"]
            rod = norm_rod(pr.get("rodovia") or "")
            km = num_km(pr.get("km"))
            if not rod or km is None:
                continue
            lon, lat = f["geometry"]["coordinates"]
            out.append({"id": f"A4 {pr['nome']}", "rodovia": rod, "km": km, "lat": lat, "lon": lon,
                        "fonte": "anexo-04-estrutura-tarifaria", "pagina": pr["pagina"],
                        "prec": pr.get("prec") or precisao(casas=casas_float(min(abs(lat), abs(lon)))),
                        "rotulo": f"{pr['nome']} (Anexo 4)"})
    # arquivos de pontos de outros agentes (formato comum)
    arquivos = sorted((DADOS / "fichas").glob("*-pontos.json")) + sorted((DADOS / "tabelas").glob("*-pontos.json"))
    for arq in arquivos:
        try:
            obj = json.loads(arq.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for p in obj.get("pontos", []):
            rod = norm_rod(p.get("rodovia") or "")
            if (not rod or p.get("km") is None or p.get("km_fim") is not None
                    or p.get("lat") is None or p.get("lon") is None):
                continue
            out.append({"id": f"{obj.get('fonte', arq.stem)} {p.get('id', '')}".strip(), "rodovia": rod,
                        "km": float(p["km"]), "lat": float(p["lat"]), "lon": float(p["lon"]),
                        "fonte": obj.get("fonte", arq.stem), "pagina": p.get("pagina"), "ancora": p.get("ancora"),
                        "prec": precisao(casas=min(casas_float(p["lat"]), casas_float(p["lon"]))),
                        "rotulo": p.get("rotulo") or p.get("id") or ""})
    vistos, uniq = set(), []
    for c in out:
        k = (c["rodovia"], round(c["km"], 4), round(c["lat"], 6), round(c["lon"], 6))
        if k not in vistos:
            vistos.add(k)
            uniq.append(c)
    return uniq


def pontos_do_contrato_todos():
    """Todos os pontos com coordenada dos arquivos *-pontos.json (mesmo sem km ou sem rodovia SP-270/280/029),
    para o mapa de avaliação. Precisão pelas casas decimais do valor gravado."""
    out = []
    for arq in sorted((DADOS / "fichas").glob("*-pontos.json")) + sorted((DADOS / "tabelas").glob("*-pontos.json")):
        try:
            obj = json.loads(arq.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for p in obj.get("pontos", []):
            if p.get("lat") is None or p.get("lon") is None:
                continue
            out.append({"id": f"{obj.get('fonte', arq.stem)} {p.get('id', '')}".strip(), "fonte": obj.get("fonte", arq.stem),
                        "rodovia": p.get("rodovia"), "km": p.get("km"), "km_fim": p.get("km_fim"), "sentido": p.get("sentido"),
                        "lat": float(p["lat"]), "lon": float(p["lon"]), "pagina": p.get("pagina"), "ancora": p.get("ancora"),
                        "rotulo": p.get("rotulo") or "",
                        "prec": precisao(casas=min(casas_float(p["lat"]), casas_float(p["lon"])))})
    return out


# ------------------------------------------------------------------ calibração


def maior_crescente(valores):
    """Índices de uma subsequência estritamente crescente de tamanho máximo (O(n log n))."""
    caudas, idx, pai = [], [], [-1] * len(valores)
    for i, v in enumerate(valores):
        j = bisect.bisect_left(caudas, v)
        if j == len(caudas):
            caudas.append(v)
            idx.append(i)
        else:
            caudas[j] = v
            idx[j] = i
        pai[i] = idx[j - 1] if j else -1
    sel, i = [], idx[-1] if idx else -1
    while i >= 0:
        sel.append(i)
        i = pai[i]
    return sel[::-1]


class Calibracao:
    """km -> posição ao longo da linha (m), por rodovia.

    Ordem de prioridade dos pontos de controle:
      0. correções do usuário com usar_na_calibracao = true (dados/contrato/correcoes-km.json);
      1. coordenadas de alta precisão (>= 7 casas decimais em graus) dos Anexos 2 e 4 (base contratual);
      2. coordenadas de alta precisão de outras fontes (Apêndices A.1, E, B...), se a fonte concordar com a base;
      3. coordenadas de menor precisão (< 7 casas; GMS com segundos), só quando NÃO há ponto de alta precisão
         a menos de JANELA_ALTA_KM km (em km) de distância. Pontos dos Anexos 2 e 4 não passam pelo teste de
         resíduo (são o próprio contrato); os de outras fontes passam.
    """

    def __init__(self, rod, linha, criterio, controles):
        self.rod, self.linha, self.criterio = rod, linha, criterio
        self.comp = linha.length if linha is not None else 0.0
        self.pontos = []      # todos os controles da rodovia, com status
        self.km_c, self.s_c, self.pt_c = [], [], []
        self.pares = []
        self.grupos = {}
        if linha is None:
            for c in controles:
                self.pontos.append(dict(c, s_m=None, dist_m=None, usado=False, motivo="sem linha OSM"))
            return
        for c in controles:
            s, d = projeta(linha, c["lon"], c["lat"])
            c = dict(c, s_m=round(s, 1), dist_m=round(d, 1), usado=False, motivo="")
            if d > LIMITE_DIST_M and not c.get("corrigido"):
                c["motivo"] = f"a {d:.0f} m da linha OSM (limite {LIMITE_DIST_M:.0f} m)"
            self.pontos.append(c)
        bons = [p for p in self.pontos if not p["motivo"]]
        corr = [p for p in bons if p.get("corrigido")]
        base = [p for p in bons if p["fonte"] in PRIMARIAS and not p.get("corrigido")]
        outros = [p for p in bons if p["fonte"] not in PRIMARIAS and not p.get("corrigido")]
        alta = lambda p: p["prec"]["alta"]
        seed = corr + [p for p in base if alta(p)]
        if not seed:
            seed, base = corr + base, []
        else:
            base = [p for p in base if not alta(p)]
        self._calibra_primarios(seed)
        self._admite([p for p in outros if alta(p)], consistencia=True, baixa=False)
        self._admite(base, consistencia=False, baixa=True)
        self._admite([p for p in outros if not alta(p)], consistencia=True, baixa=True)
        self._pares()

    def _calibra_primarios(self, prim):
        """Pontos-semente: fusão de km a menos de 50 m e maior sequência com posição crescente."""
        prim = sorted(prim, key=lambda p: (p["km"], p["s_m"]))
        grupos = []
        for p in prim:
            if grupos and p["km"] - grupos[-1][-1]["km"] < JANELA_FUSAO_KM:
                grupos[-1].append(p)
            else:
                grupos.append([p])
        reps = [{"km": float(np.mean([p["km"] for p in gr])), "s": float(np.mean([p["s_m"] for p in gr])),
                 "membros": gr} for gr in grupos]
        ordem = maior_crescente([r["s"] for r in reps])
        manter = set(ordem)
        for i, r in enumerate(reps):
            for p in r["membros"]:
                if i in manter:
                    p["usado"] = True
                    p["classe_uso"] = "alta precisão" if p["prec"]["alta"] else "base contratual"
                    if len(r["membros"]) > 1:
                        p["motivo"] = f"fundido com {len(r['membros']) - 1} ponto(s) a menos de {JANELA_FUSAO_KM * 1000:.0f} m em km"
                else:
                    p["motivo"] = "quebra a ordem (posição não cresce com o km)"
        self.km_c = [reps[i]["km"] for i in ordem]
        self.s_c = [reps[i]["s"] for i in ordem]
        self.pt_c = [reps[i]["membros"][0] for i in ordem]

    def _admite(self, cand, consistencia, baixa):
        """Admite pontos um a um (menor resíduo primeiro). Regras, na ordem:
        (baixa precisão) nenhum ponto de alta precisão usado a menos de JANELA_ALTA_KM km;
        (consistência) fonte inteira com resíduo mediano e MAD até LIM_GRUPO_M e ponto com resíduo até LIM_RES_M;
        km a mais de 50 m de ponto já usado; posição crescente com o km."""
        classe = "menor precisão" if baixa else "alta precisão"
        stats = {}
        for p in cand:
            pred, _ = self.s_de_km(p["km"])
            p["residuo_m"] = round(p["s_m"] - pred, 1) if pred is not None else None
        for f in sorted({p["fonte"] for p in cand}):
            res = [p["residuo_m"] for p in cand if p["fonte"] == f and p["residuo_m"] is not None]
            if res:
                mediana = float(np.median(res))
                stats[f] = {"fonte": f, "classe": classe, "n": len(res), "mediana_m": round(mediana, 1),
                            "mad_m": round(float(np.median([abs(r - mediana) for r in res])), 1), "usados": 0,
                            "teste_de_residuo": consistencia}
                stats[f]["admitida"] = (not consistencia) or (abs(mediana) <= LIM_GRUPO_M and stats[f]["mad_m"] <= LIM_GRUPO_M)
        for p in sorted((p for p in cand if p["residuo_m"] is not None), key=lambda p: abs(p["residuo_m"])):
            g = stats[p["fonte"]]
            if baixa:
                altos = [k for k, q in zip(self.km_c, self.pt_c) if q["prec"]["alta"] and abs(k - p["km"]) < JANELA_ALTA_KM]
                if altos:
                    p["motivo"] = (f"há ponto de alta precisão (≥ 7 casas) a menos de {JANELA_ALTA_KM:g} km, no km "
                                   f"{km_fmt(min(altos, key=lambda k: abs(k - p['km'])))}; ele prevalece")
                    continue
            if not g["admitida"]:
                p["motivo"] = (f"fonte com deslocamento sistemático em relação à base (resíduo mediano "
                               f"{g['mediana_m']:+.0f} m, MAD {g['mad_m']:.0f} m; limite {LIM_GRUPO_M:.0f} m)")
                continue
            if consistencia and abs(p["residuo_m"]) > LIM_RES_M:
                p["motivo"] = f"resíduo de {p['residuo_m']:+.0f} m em relação à calibração (limite {LIM_RES_M:.0f} m)"
                continue
            i = bisect.bisect_left(self.km_c, p["km"])
            esq = (self.km_c[i - 1], self.s_c[i - 1]) if i > 0 else None
            dir_ = (self.km_c[i], self.s_c[i]) if i < len(self.km_c) else None
            if (esq and p["km"] - esq[0] < JANELA_FUSAO_KM) or (dir_ and dir_[0] - p["km"] < JANELA_FUSAO_KM):
                p["motivo"] = f"km a menos de {JANELA_FUSAO_KM * 1000:.0f} m de um ponto já usado (redundante)"
                continue
            if (esq and p["s_m"] <= esq[1]) or (dir_ and p["s_m"] >= dir_[1]):
                p["motivo"] = "quebra a ordem (posição não cresce com o km)"
                continue
            self.km_c.insert(i, p["km"])
            self.s_c.insert(i, p["s_m"])
            self.pt_c.insert(i, p)
            p["usado"] = True
            p["classe_uso"] = ("secundária (usada porque não há ponto de alta precisão a menos de "
                               f"{JANELA_ALTA_KM:g} km)") if baixa else "alta precisão"
            g["usados"] += 1
        for f, g in stats.items():
            self.grupos[f"{f} | {classe}"] = g

    def _pares(self):
        for (k1, s1, p1), (k2, s2, p2) in zip(zip(self.km_c, self.s_c, self.pt_c),
                                              zip(self.km_c[1:], self.s_c[1:], self.pt_c[1:])):
            dk = k2 - k1
            disc = abs((s2 - s1) - 1000 * dk)
            pct = disc / (1000 * dk) if dk else None
            self.pares.append({"km_de": k1, "km_para": k2, "delta_km": dk, "delta_s_m": s2 - s1,
                               "razao": (s2 - s1) / (dk * 1000) if dk else None,
                               "discordancia_m": disc, "discordancia_pct": pct,
                               "atencao": disc > LIM_PAR_M or (pct is not None and pct > LIM_PAR_PCT),
                               "de_id": p1["id"], "para_id": p2["id"]})

    def s_de_km(self, km):
        """Posição (m) e modo: 'interpolado' | 'extrapolado'. Pode sair de [0, comprimento]."""
        if len(self.km_c) == 0:
            return None, "sem calibração"
        if len(self.km_c) == 1:
            return self.s_c[0] + (km - self.km_c[0]) * 1000, "extrapolado"
        if km < self.km_c[0]:
            return self.s_c[0] + (km - self.km_c[0]) * 1000, "extrapolado"
        if km > self.km_c[-1]:
            return self.s_c[-1] + (km - self.km_c[-1]) * 1000, "extrapolado"
        return float(np.interp(km, self.km_c, self.s_c)), "interpolado"

    def margem(self, km):
        """Margem de erro (m) da posição calculada para o km: discordância |distância OSM − 1.000 × diferença de km|
        dos dois pontos de controle que cercam o km. Fora da faixa dos pontos, usa o par mais próximo (extrapolado).
        Devolve (margem_m, par) ou (None, None)."""
        if len(self.pares) == 0:
            return None, None
        i = bisect.bisect_right(self.km_c, km) - 1
        i = min(max(i, 0), len(self.pares) - 1)
        return self.pares[i]["discordancia_m"], self.pares[i]

    def coordenada(self, km):
        """{'lat','lon','s_m','modo','margem_m','intervalo'} ou {'modo': motivo} se fora da linha."""
        s, modo = self.s_de_km(km)
        if s is None:
            return {"modo": modo}
        mg, par = self.margem(km)
        extra = {"margem_m": round(mg, 1) if mg is not None else None,
                 "intervalo_km": [round(par["km_de"], 3), round(par["km_para"], 3)] if par else None}
        if s < -0.5 or s > self.comp + 0.5:
            return dict({"modo": "fora da linha OSM", "s_m": round(s, 1)}, **extra)
        p = self.linha.interpolate(min(max(s, 0), self.comp))
        lon, lat = lonlat(p.x, p.y)
        return dict({"lat": round(lat, 7), "lon": round(lon, 7), "s_m": round(s, 1), "modo": modo}, **extra)

    def coord_em_s(self, s):
        p = self.linha.interpolate(min(max(s, 0), self.comp))
        lon, lat = lonlat(p.x, p.y)
        return lat, lon

    def subtraco_s(self, s1, s2):
        """Coordenadas [lon, lat] da linha entre duas posições (m), limitadas à linha, ou None."""
        a, b = sorted((min(max(s1, 0), self.comp), min(max(s2, 0), self.comp)))
        if b - a < 1:
            return None
        sub = substring(self.linha, a, b)
        if sub.geom_type != "LineString":
            return None
        return [[round(v, 6) for v in lonlat(x, y)] for x, y in sub.coords]

    def subtraco(self, km_i, km_f):
        s1, _ = self.s_de_km(km_i)
        s2, _ = self.s_de_km(km_f)
        if s1 is None or s2 is None:
            return None
        return self.subtraco_s(s1, s2)

    def extensao_m(self, km_i, km_f):
        s1, _ = self.s_de_km(km_i)
        s2, _ = self.s_de_km(km_f)
        if s1 is None or s2 is None:
            return None
        a, b = sorted((s1, s2))
        a, b = min(max(a, 0), self.comp), min(max(b, 0), self.comp)
        return b - a

    def referencia_js(self, tol_m=3.0):
        """Linha simplificada com posição acumulada (m) e a calibração, para o mapa calcular o km de um clique."""
        if self.linha is None:
            return None
        pts, s_acum = [], []
        simp = self.linha.simplify(tol_m, preserve_topology=False)
        for x, y in simp.coords:
            s_acum.append(round(self.linha.project(Point(x, y)), 1))
            lon, lat = lonlat(x, y)
            pts.append([round(lon, 6), round(lat, 6)])
        return {"pts": pts, "s": s_acum, "cal": [[round(k, 4), round(s, 1)] for k, s in zip(self.km_c, self.s_c)]}


def casas_txt(t):
    """Casas decimais de um número escrito: '\\-46,7191546' -> 7."""
    m = re.search(r"[.,](\d+)\s*$", (t or "").replace("\\", "").strip())
    return len(m.group(1)) if m else 0


def casas_float(x):
    r = repr(float(x))
    return len(r.split(".")[1]) if "." in r and "e" not in r else 0


def precisao(casas=None, gms_seg=None):
    """Precisão de uma coordenada do contrato. casas: graus decimais; gms_seg: casas decimais dos segundos (GMS).
    Alta precisão = equivalente a 7 casas decimais em graus ou mais."""
    if gms_seg is not None:
        eq = gms_seg + math.log10(3600)
        nome = {0: "segundos inteiros", 1: "décimos de segundo", 2: "centésimos de segundo",
                3: "milésimos de segundo"}.get(gms_seg, f"{gms_seg} casas decimais do segundo")
        return {"tipo": "GMS", "casas": round(eq, 1), "gms_seg": gms_seg, "alta": eq >= 7,
                "txt": f"GMS, {nome} (≈{eq:.1f} casas em graus)".replace(".", ",") + (" – alta precisão" if eq >= 7 else " – menor precisão")}
    return {"tipo": "graus", "casas": casas, "gms_seg": None, "alta": casas >= 7,
            "txt": f"{casas} casas decimais em graus" + (" – alta precisão (≥ 7 casas)" if casas >= 7 else " – menor precisão (< 7 casas)")}


def le_correcoes():
    """Correções do usuário (dados/contrato/correcoes-km.json): lista de objetos com id, rodovia, km, lat, lon,
    autor, data, nota, usar_na_calibracao. Aceita também {"correcoes": [...]}."""
    if not CORRECOES.exists():
        return []
    try:
        obj = json.loads(CORRECOES.read_text(encoding="utf-8"))
    except ValueError:
        print("AVISO: correcoes-km.json inválido; ignorado")
        return []
    lista = obj.get("correcoes", []) if isinstance(obj, dict) else obj
    out = []
    for c in lista:
        rod = norm_rod(str(c.get("rodovia", "")))
        try:
            km, lat, lon = float(c["km"]), float(c["lat"]), float(c["lon"])
        except (KeyError, TypeError, ValueError):
            print(f"AVISO: correção ignorada (faltam km, lat ou lon): {c}")
            continue
        if rod:
            out.append(dict(c, rodovia=rod, km=km, lat=lat, lon=lon, usar_na_calibracao=bool(c.get("usar_na_calibracao"))))
    return out


def calibra_tudo():
    els, meta = le_elementos()
    controles = controles_contrato()
    correcoes = le_correcoes()
    for c in correcoes:
        if c["usar_na_calibracao"]:
            controles.append({"id": f"correção {c['rodovia']}@{c['km']:.3f}", "rodovia": c["rodovia"], "km": c["km"],
                              "lat": c["lat"], "lon": c["lon"], "fonte": "correcoes-km", "pagina": None,
                              "rotulo": "corrigida pelo usuário", "corrigido": True,
                              "prec": {"tipo": "corrigida", "casas": None, "gms_seg": None, "alta": True, "txt": "corrigida pelo usuário"}})
    cals = {}
    for rod in RODOVIAS:
        ctl = [c for c in controles if c["rodovia"] == rod]
        linha, crit = monta_linha(els, rod, ctl)
        cals[rod] = Calibracao(rod, linha, crit, ctl)
    return cals, controles, meta, correcoes


# ------------------------------------------------------------------ menções de km

NUM = r"(\d+(?:[.,]\d+)?(?:\+\d{3})?)"
RE_FAIXA = re.compile(r"\bkm\s*" + NUM + r"\s*(?:ao|a|até|e|à|–|—|-)\s*(?:o\s+)?(?:km\s*)?" + NUM, re.I)
RE_PONTO = re.compile(r"\bkm\s*" + NUM + r"(?![\d,.]*\s*/)(?!\s*/h)", re.I)
RE_ROD = re.compile(r"\b(?:SP|BR)[\s\-]*\d{1,3}\b", re.I)


def limpa(t):
    t = re.sub(r"\[\[[^\]|]+\|([^\]]+)\]\]", r"\1", t)
    t = re.sub(r"\[\[([^\]]+)\]\]", r"\1", t)
    t = re.sub(r"\s*\^[\w-]+\s*$", "", t)
    t = re.sub(r"\[\^[^\]]+\]", "", t)
    t = t.replace("**", "").replace("\\|", "|").replace("\\-", "-").replace("\\", "")
    return re.sub(r"\s+", " ", t).strip()


def celulas(linha):
    s = linha.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", s)]


def rodovia_no_texto(txt, ini, fim):
    """Rodovia citada na mesma oração do km (txt[ini:fim]). Devolve (código|None, texto|None).

    Aceita a citação que vem antes (até 120 caracteres, sem ';' nem fim de frase entre ela e o km) ou a que
    vem logo depois (até 25 caracteres, sem outro km nem pontuação). Não herda rodovia de outro parágrafo."""
    antes = [m for m in RE_ROD.finditer(txt)
             if m.end() <= ini and ini - m.end() <= 120 and not re.search(r"[;]|\.\s", txt[m.end():ini])]
    distintas = {re.sub(r"[\s\-]+", "-", m.group(0).upper()) for m in antes}
    if len(distintas) > 1:   # ex.: "entroncamento da SP-280 com a SP-021 - km 21,000": o km é de qual?
        return None, "ambígua: " + " e ".join(sorted(distintas))
    if antes:
        return norm_rod(antes[-1].group(0)), antes[-1].group(0)
    for m in RE_ROD.finditer(txt):
        if m.start() >= fim and m.start() - fim <= 25 and not re.search(r"[;,.:]|km", txt[fim:m.start()], re.I):
            return norm_rod(m.group(0)), m.group(0)
    return None, None


def coords_dms(txt):
    """('início:' e 'fim:') em graus, minutos e segundos -> (ini, fim) como (lat, lon) ou None."""
    if "início:" not in txt:
        return None, None

    def par(parte):
        ms = list(DMS.finditer(parte))
        if len(ms) < 2:
            return None
        casas_seg = min(casas_txt(m.group(3)) for m in ms[:2])
        return (dms_para_graus(ms[0]), dms_para_graus(ms[1]), precisao(gms_seg=casas_seg))
    ini = txt.split("início:", 1)[1].split("fim:", 1)[0]
    fim = txt.split("fim:", 1)[1] if "fim:" in txt else ""
    return par(ini), par(fim)


def titulo_curto(titulo):
    m = re.match(r"(Anexo \d+|Apêndice [A-Z](?:\.\d)?|Contrato)", titulo)
    return m.group(1) if m else titulo


def varre_documento(arq):
    slug = arq.stem
    linhas = arq.read_text(encoding="utf-8").splitlines()
    titulo = next((l[2:].strip() for l in linhas if l.startswith("# ")), slug)
    doc = {"doc": slug, "doc_titulo": titulo, "doc_curto": titulo_curto(titulo)}
    out = []
    pagina, heading = 0, None
    i = 0
    n_tab = 0
    while i < len(linhas):
        ln = linhas[i]
        m = re.match(r"pg\. (\d+) \^pg\d+", ln)
        if m:
            pagina = int(m.group(1))
            i += 1
            continue
        mh = re.match(r"#{1,6} (.+)", ln)
        if mh:
            heading = limpa(mh.group(1))
        if ln.startswith("|"):
            j = i
            while j < len(linhas) and linhas[j].startswith("|"):
                j += 1
            n_tab += 1
            out += varre_tabela(dict(doc, tabela_id=f"{slug}-t{n_tab}"), linhas, i, j, pagina, heading)
            i = j
            continue
        if re.search(r"\bkm\b", ln, re.I) and not ln.startswith("!["):   # imagem: o alt repete o título
            out += varre_texto(doc, ln, pagina, heading, tipo_local="texto")
        i += 1
    return out


def ancora_linha(ln, pagina):
    m = re.search(r"\^([\w-]+)\s*$", ln)
    if m and not m.group(1).startswith("pg"):
        return "^" + m.group(1), "bloco"
    return (f"^pg{pagina}", "página") if pagina else ("", "documento")   # antes do 1º marcador: só a página do documento


def varre_texto(doc, ln, pagina, heading, tipo_local, rotulo=None, rod_fixa=None, rod_origem=None,
                ext_decl=None, extra=None):
    txt = limpa(ln)
    out = []
    ocup = []
    ini_c, fim_c = coords_dms(txt)
    anc, anc_tipo = ancora_linha(ln, pagina)

    def novo(m, tipo, km_i, km_f):
        rod, rod_txt = (rod_fixa, rod_fixa) if rod_fixa else rodovia_no_texto(txt, m.start(), m.end())
        origem = rod_origem if rod_fixa else ("mesma linha" if rod_txt else None)
        mm = dict(doc, pagina=pagina, ancora=anc, ancora_tipo=anc_tipo, heading=heading, tipo=tipo,
                  trecho_literal=txt[max(0, m.start() - 70): m.end() + 70].strip(),
                  rodovia_texto=rod_txt, rodovia=rod, rodovia_origem=origem, km_ini=km_i, km_fim=km_f,
                  rotulo=rotulo, onde=tipo_local, extensao_declarada_km=ext_decl,
                  coord_ini_contrato=None, coord_fim_contrato=None)
        if rod is None and rod_txt and rod_txt.startswith("ambígua"):
            mm["motivo"] = f"rodovia {rod_txt}; não desenhado"
        elif rod is None and rod_txt:
            mm["motivo"] = f"rodovia citada ({rod_txt}) fora de SP-270, SP-280 e SP-029"
        elif rod is None:
            mm["motivo"] = "rodovia não indicada"
        if tipo == "faixa" and ini_c and fim_c:
            mm["coord_ini_contrato"] = {"lat": round(ini_c[0], 7), "lon": round(ini_c[1], 7), "prec": ini_c[2]}
            mm["coord_fim_contrato"] = {"lat": round(fim_c[0], 7), "lon": round(fim_c[1], 7), "prec": fim_c[2]}
        if extra:
            mm.update(extra)
        return mm
    for m in RE_FAIXA.finditer(txt):
        a, b = num_km(m.group(1)), num_km(m.group(2))
        if a is None or b is None or b <= a:
            continue
        ocup.append(m.span())
        out.append(novo(m, "faixa", a, b))
    for m in RE_PONTO.finditer(txt):
        if any(s <= m.start() < e for s, e in ocup):
            continue
        a = num_km(m.group(1))
        if a is None:
            continue
        out.append(novo(m, "ponto", a, None))
    return out


def varre_tabela(doc, linhas, i0, i1, pagina, heading):
    bloco = linhas[i0:i1]
    linhas_c = [celulas(l) for l in bloco]
    if len(linhas_c) < 3:
        return []
    cab = [c.lower() for c in linhas_c[0]]
    # cabeçalho pode ter uma segunda linha (Anexo 4) ou estar na linha 3 (Apêndice I, linha 1 vazia)
    for r in linhas_c[1:3]:
        if not any(cab) or any(re.search(r"km|rodovia|localiza", c, re.I) for c in r):
            if any(re.search(r"km|rodovia", c, re.I) for c in r):
                cab = [(a + " " + b).strip().lower() for a, b in zip(cab + [""] * len(r), r + [""] * len(cab))]
    def col(*pad):
        return next((j for j, c in enumerate(cab) if any(re.search(p, c) for p in pad)), None)
    c_ini = col(r"km\s*in[ií]cio", r"km\s*inicial")
    c_fim = col(r"km\s*fim", r"km\s*final")
    c_rod = col(r"^rodovia", r"\brodovia\b")
    c_loc = col(r"localiza")
    c_ext = col(r"exten|extensão")
    c_lat = col(r"^latitude")
    c_lon = col(r"^longitude")
    out = []
    rod_ant = None
    # textos do cabeçalho (3 primeiras linhas) que identificam a tabela no PDF (usado pelo conversor)
    contem = []
    for r in linhas_c[:3]:
        for c in r:
            t = limpa(c)
            if len(t) >= 3 and re.search(r"[A-Za-zÀ-ú]{3}", t) and t not in contem and not re.search(r"\d", t):
                contem.append(t)
    contem = contem[:3]
    for k, r in enumerate(linhas_c):
        if k < 2 and not any(re.search(r"\d", c) for c in r):
            continue
        r = r + [""] * (len(cab) - len(r))
        txt_lin = limpa(bloco[k])
        anc, anc_tipo = ancora_linha(bloco[k], pagina)
        rot = limpa(r[0]) if r[0] else None
        if rot and len(r) > 1 and "praça" in cab[1] and r[1].strip():
            rot = f"{rot} – {limpa(r[1])}"
        rod = rod_txt = None
        origem = None
        if c_rod is not None and c_rod < len(r) and r[c_rod].strip():
            rod, rod_txt = norm_rod(r[c_rod]), limpa(r[c_rod])
            rod_ant = (rod, rod_txt) if (rod or rod_txt) else rod_ant
            origem = "célula da linha"
        elif c_rod is not None and c_rod < len(r):
            if rod_ant:
                rod, rod_txt = rod_ant
                origem = "herdada da célula mesclada acima"
        if rod is None and rod_txt is None and c_loc is not None and c_loc < len(r) and RE_ROD.search(r[c_loc]):
            rod, rod_txt = norm_rod(r[c_loc]), RE_ROD.search(r[c_loc]).group(0)
            origem = "célula da linha"
        ext = num_km(r[c_ext]) if c_ext is not None and c_ext < len(r) else None
        achou = False
        # km por colunas
        base = dict(doc, tabela_contem=contem, pagina=pagina, ancora=anc, ancora_tipo=anc_tipo, heading=heading, onde="tabela",
                    rodovia_texto=rod_txt, rodovia=rod, rodovia_origem=origem, rotulo=rot,
                    trecho_literal=txt_lin[:200], extensao_declarada_km=ext,
                    coord_ini_contrato=None, coord_fim_contrato=None)

        def fecha(mm):
            if mm["rodovia"] is None:
                mm["motivo"] = ("rodovia não indicada" if not mm["rodovia_texto"]
                                else f"trecho/rodovia sem traçado de referência ({mm['rodovia_texto']})")
            return mm
        if c_ini is not None and c_fim is not None and max(c_ini, c_fim) < len(r):
            a, b = num_km(r[c_ini]), num_km(r[c_fim])
            if a is not None and b is not None and b > a:
                out.append(fecha(dict(base, tipo="faixa", km_ini=a, km_fim=b)))
                achou = True
        elif c_loc is not None and c_loc < len(r) and not RE_ROD.search(r[c_loc]):
            a = num_km(re.sub(r"^\s*km\s*", "", r[c_loc], flags=re.I))
            if a is not None:
                mm = dict(base, tipo="ponto", km_ini=a, km_fim=None)
                if c_lat is not None and c_lon is not None and max(c_lat, c_lon) < len(r):
                    la, lo = num_km(r[c_lat]), num_km(r[c_lon])
                    if la is not None and lo is not None:
                        mm["coord_ini_contrato"] = {"lat": la, "lon": lo,
                                                    "prec": precisao(casas=min(casas_txt(r[c_lat]), casas_txt(r[c_lon])))}
                out.append(fecha(mm))
                achou = True
        if not achou:
            # células de texto livre (ex.: Matriz 1): varre cada célula com a sua rodovia
            for cel in r:
                if re.search(r"\bkm\b", cel, re.I):
                    for mm in varre_texto(doc, bloco[k].replace(cel, cel) if False else cel, pagina, heading,
                                          "tabela", rotulo=rot):
                        mm["ancora"], mm["ancora_tipo"] = anc, anc_tipo
                        mm["tabela_contem"] = contem
                        mm["trecho_literal"] = limpa(cel)[:200]
                        out.append(mm)
    return out


# ------------------------------------------------------------------ resolução e saída


def resolve(mencoes, cals, controles=(), correcoes=()):
    por_anc = {(c["fonte"], c.get("ancora"), round(c["km"], 4)): c for c in controles if c.get("ancora")}
    corr_por = {(c["rodovia"], round(c["km"], 3)): c for c in correcoes}
    por_km = {}
    for c in controles:   # ponto da mesma fonte, rodovia e km (a âncora da ficha pode não coincidir)
        por_km.setdefault((c["fonte"], c["rodovia"], round(c["km"], 3)), c)
    for mm in mencoes:
        rod = mm["rodovia"]
        # menção de ficha/tabela de dados: a coordenada do ponto (arquivo *-pontos.json) é "do contrato"
        if mm["tipo"] == "ponto" and not mm["coord_ini_contrato"]:
            c = por_anc.get((mm["doc"], mm["ancora"], round(mm["km_ini"], 4)))
            if not c and rod:
                c = por_km.get((mm["doc"], rod, round(mm["km_ini"], 3)))
            if c:
                mm["coord_ini_contrato"] = {"lat": c["lat"], "lon": c["lon"], "prec": c["prec"]}
                mm["coord_origem"] = f"ponto {c['id']} em dados/contrato (extraído da ficha)"
        mm["desenhar"] = False
        mm["coord_ini_calculada"] = mm["coord_fim_calculada"] = None
        mm["correcao_ini"] = mm["correcao_fim"] = None
        mm["origem_ini"] = mm["origem_fim"] = None
        mm["rota_osm"] = None
        mm["margem_trecho_m"] = None
        mm["extensao_osm_km"] = None
        mm["extensao_pela_diferenca_km"] = (round(mm["km_fim"] - mm["km_ini"], 3) if mm["km_fim"] is not None else None)
        if rod not in cals or cals[rod].linha is None:
            continue
        c = cals[rod]
        mm["coord_ini_calculada"] = c.coordenada(mm["km_ini"])
        ci = corr_por.get((rod, round(mm["km_ini"], 3)))
        if ci:
            mm["correcao_ini"] = {k: ci.get(k) for k in ("lat", "lon", "autor", "data", "nota", "usar_na_calibracao")}
        mm["origem_ini"] = ("corrigida pelo usuário" if ci else "contrato" if mm["coord_ini_contrato"] else "calculada")
        mm["parcial"] = False
        if mm["km_fim"] is not None:
            mm["coord_fim_calculada"] = c.coordenada(mm["km_fim"])
            cf = corr_por.get((rod, round(mm["km_fim"], 3)))
            if cf:
                mm["correcao_fim"] = {k: cf.get(k) for k in ("lat", "lon", "autor", "data", "nota", "usar_na_calibracao")}
            mm["origem_fim"] = ("corrigida pelo usuário" if cf else "contrato" if mm["coord_fim_contrato"] else "calculada")
            e = c.extensao_m(mm["km_ini"], mm["km_fim"])
            mm["extensao_osm_km"] = round(e / 1000, 3) if e is not None else None
            if mm["coord_ini_contrato"] and mm["coord_fim_contrato"]:
                # coordenadas de início e fim no contrato: rota OSM entre elas, pela linha da rodovia
                a, b = mm["coord_ini_contrato"], mm["coord_fim_contrato"]
                s1, d1 = projeta(c.linha, a["lon"], a["lat"])
                s2, d2 = projeta(c.linha, b["lon"], b["lat"])
                ext_m = abs(s2 - s1)
                decl = mm["extensao_declarada_km"]
                contr_km = decl if decl is not None else mm["extensao_pela_diferenca_km"]
                mm["rota_osm"] = {"s_ini_m": round(s1, 1), "s_fim_m": round(s2, 1), "extensao_m": round(ext_m, 1),
                                  "contratual_km": contr_km,
                                  "contratual_base": "extensão declarada" if decl is not None else "diferença de km",
                                  "dif_m": round(ext_m - contr_km * 1000, 1),
                                  "dif_pct": round((ext_m - contr_km * 1000) / (contr_km * 1000) * 100, 2),
                                  "dist_ini_linha_m": round(d1, 1), "dist_fim_linha_m": round(d2, 1)}
                mm["extensao_osm_km"] = round(ext_m / 1000, 3)
                mm["desenhar"] = bool(c.subtraco_s(s1, s2))
            else:
                ms_ = [x["margem_m"] for x in (mm["coord_ini_calculada"], mm["coord_fim_calculada"])
                       if x.get("margem_m") is not None]
                mm["margem_trecho_m"] = round(max(ms_), 1) if ms_ else None
                mm["desenhar"] = bool(c.subtraco(mm["km_ini"], mm["km_fim"]))
                mm["parcial"] = mm["desenhar"] and not ("lat" in mm["coord_ini_calculada"] and "lat" in mm["coord_fim_calculada"])
                if mm["parcial"]:
                    mm["motivo"] = ("trecho parcial: parte do km fica além das pontas da linha OSM; "
                                    "só a parte sobre a linha é desenhada e a extensão medida é a dessa parte")
        else:
            mm["desenhar"] = "lat" in mm["coord_ini_calculada"]
        mm["so_km_ini"] = not mm["coord_ini_contrato"] and not mm["correcao_ini"]
        mm["so_km_fim"] = mm["km_fim"] is not None and not mm["coord_fim_contrato"] and not mm["correcao_fim"]
        if not mm["desenhar"]:
            mm["motivo"] = "fora da linha OSM (km além das pontas do traçado)"
    return mencoes


def varre_tudo():
    out = []
    for arq in sorted(CONTRATO.glob("*.md")):
        out += varre_documento(arq)
    for n, mm in enumerate(out, 1):
        mm["id"] = f"m{n:03d}"
    return out


def agrupa(mencoes):
    """Trechos únicos (rodovia, km ini, km fim) e pontos únicos, com a lista de menções."""
    grupos = {}
    for mm in mencoes:
        chave = (mm["tipo"], mm["rodovia"] or mm["rodovia_texto"] or "-", mm["km_ini"], mm["km_fim"])
        grupos.setdefault(chave, []).append(mm)
    return grupos


def estatisticas(cals, controles):
    """Resumo para o relatório e a página: pontos de alta precisão e pares em atenção por rodovia."""
    out = {}
    for rod, c in cals.items():
        ctl = [p for p in controles if p["rodovia"] == rod]
        marg = [pr["discordancia_m"] for pr in c.pares]
        out[rod] = {
            "controles": len(ctl),
            "alta_precisao": sum(1 for p in ctl if p["prec"]["alta"]),
            "usados": sum(p["usado"] for p in c.pontos),
            "usados_alta": sum(1 for p in c.pontos if p["usado"] and p["prec"]["alta"]),
            "pares": len(c.pares),
            "pares_atencao": sum(pr["atencao"] for pr in c.pares),
            "margem_max_m": round(max(marg), 1) if marg else None,
            "margem_mediana_m": round(float(np.median(marg)), 1) if marg else None,
        }
    return out


def relatorio_texto(cals, controles, meta, mencoes, est):
    L = ["RELATÓRIO DA CALIBRAÇÃO KM -> COORDENADA (gerado por scripts/contrato_km.py)", ""]
    L.append(f"OSM: consulta de {meta['data_consulta']} (base {meta.get('osm_base')}). Projeção de trabalho: EPSG:31983.")
    L.append(f"Limite de distância à linha: {LIMITE_DIST_M:.0f} m. Fusão de pontos a menos de {JANELA_FUSAO_KM * 1000:.0f} m em km.")
    L.append("Prioridade: (0) correções do usuário com usar_na_calibracao; (1) alta precisão (>= 7 casas) dos Anexos 2 e 4; "
             "(2) alta precisão de outras fontes, se concordarem com a base; (3) menor precisão, só sem ponto de alta "
             f"precisão a menos de {JANELA_ALTA_KM:g} km.")
    L.append("Margem de erro de um km sem coordenada: |distância OSM entre os dois controles que o cercam − 1.000 × diferença de km|.")
    L.append(f"Par em atenção: discordância > {LIM_PAR_M:.0f} m ou > {LIM_PAR_PCT * 100:.0f}% da diferença de km.")
    for rod, c in cals.items():
        e = est[rod]
        L += ["", f"== {rod} ==", f"Critério da linha: {c.criterio}"]
        L.append(f"Comprimento da linha OSM: {c.comp / 1000:.3f} km" if c.linha is not None else "Sem linha.")
        L.append(f"Pontos de controle: {len(c.pontos)}; alta precisão (>= 7 casas): {e['alta_precisao']}; usados {e['usados']} "
                 f"(alta precisão: {e['usados_alta']}); descartados {len(c.pontos) - e['usados']}.")
        L.append(f"Pares consecutivos usados: {e['pares']}; em atenção: {e['pares_atencao']}; discordância máxima "
                 f"{e['margem_max_m']} m, mediana {e['margem_mediana_m']} m.")
        for f, g in c.grupos.items():
            L.append(f"  fonte {f}: {g['n']} ponto(s) a até {LIMITE_DIST_M:.0f} m da linha; resíduo mediano {g['mediana_m']:+.0f} m "
                     f"(MAD {g['mad_m']:.0f} m); {'admitida' if g['admitida'] else 'NÃO admitida'}"
                     f"{'' if g['teste_de_residuo'] else ' (sem teste de resíduo: é a base contratual)'}; {g['usados']} usado(s)")
        L.append("Pontos de controle (km declarado, posição s ao longo da linha, distância à linha, resíduo, precisão):")
        for p in sorted(c.pontos, key=lambda p: p["km"]):
            st = "USADO" if p["usado"] else "DESCARTADO"
            res = f"  res={p['residuo_m']:+.0f} m" if p.get("residuo_m") is not None else ""
            L.append(f"  {st:10} {p['id']:<40} km {km_fmt(p['km'])}  s={p['s_m']} m  d={p['dist_m']} m{res}  [{p['prec']['txt']}]"
                     + (f"  [{p['classe_uso']}]" if p.get("classe_uso") else "")
                     + (f"  [{p['motivo']}]" if p["motivo"] else ""))
        L.append("Pares consecutivos de controles usados (diferença de km × distância OSM):")
        for pr in c.pares:
            L.append(f"  km {km_fmt(pr['km_de'])} -> {km_fmt(pr['km_para'])}: Δkm {pr['delta_km']:.3f}, Δs {pr['delta_s_m']:.0f} m, "
                     f"razão {pr['razao']:.3f}, discordância {pr['discordancia_m']:.0f} m ({pr['discordancia_pct'] * 100:.1f}%)"
                     + ("  ATENÇÃO" if pr["atencao"] else ""))
    L += ["", f"Menções de km no contrato: {len(mencoes)}"]
    return "\n".join(L) + "\n"


def serializa_cals(cals):
    out = {}
    for rod, c in cals.items():
        out[rod] = {
            "criterio": c.criterio,
            "comprimento_m": round(c.comp, 1),
            "controles": [{k: p.get(k) for k in ("id", "km", "lat", "lon", "fonte", "pagina", "s_m", "dist_m",
                                                 "residuo_m", "usado", "motivo", "prec", "classe_uso")}
                          for p in sorted(c.pontos, key=lambda p: p["km"])],
            "grupos_secundarios": c.grupos,
            "pares": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in pr.items()} for pr in c.pares],
        }
    return out


def executa():
    """Calibra, varre o contrato, grava trechos-km.json e o relatório. Devolve (saída, calibrações)."""
    cals, controles, meta, correcoes = calibra_tudo()
    mencoes = resolve(varre_tudo(), cals, controles, correcoes)
    grp = agrupa(mencoes)
    est = estatisticas(cals, controles)
    saida = {
        "gerado_por": "scripts/contrato_km.py",
        "data": date.today().isoformat(),
        "osm": {"data_consulta": meta["data_consulta"], "osm_base": meta.get("osm_base"),
                "licenca": "ODbL 1.0", "atribuicao": "© OpenStreetMap contributors"},
        "calibracao": serializa_cals(cals),
        "estatisticas": est,
        "correcoes": correcoes,
        "mencoes": mencoes,
        "n_trechos_unicos": sum(1 for k in grp if k[0] == "faixa"),
        "n_pontos_unicos": sum(1 for k in grp if k[0] == "ponto"),
    }
    SAIDA.write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    RELATORIO.write_text(relatorio_texto(cals, controles, meta, mencoes, est), encoding="utf-8")
    return saida, cals


def main():
    saida, _ = executa()
    print(RELATORIO.read_text(encoding="utf-8"))
    print(f"faixas únicas: {saida['n_trechos_unicos']}; pontos únicos: {saida['n_pontos_unicos']}; "
          f"menções: {len(saida['mencoes'])}")
    print(json.dumps(saida["estatisticas"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
