"""Gera os mapas de coordenadas e de trechos em km do Contrato nº 0548/ARTESP/2025.

Lê as páginas mnrn/contrato/*.md, grava os GeoJSON em dados/contrato/geo/, os mapas Leaflet em
mnrn/assets/contrato/mapas/*.htm, a lista dados/contrato/mapas-tabelas.json (lida pelo conversor
scripts/contrato_para_md.py para pôr o iframe logo depois de cada tabela) e o relatório
dados/contrato/relatorio-mapas.txt.

Regras de desenho (decisão do usuário de 2026-11-26):
  - Sem segmentos de reta. Trecho devolvido com traçado OSM aceito: traçado OSM. Sem traçado aceito: só os 2 pontos.
  - Traçado de referência: OpenStreetMap, ligado, em cinza, sob o contrato. DER-SP: no controle de camadas,
    DESLIGADO por padrão.
  - Km -> coordenada: calibração de scripts/contrato_km.py (valor "calculado", nunca "do contrato").

Mapas gerados:
  anexo-02-sistema-rodoviario, anexo-04-estrutura-tarifaria, contrato-visao-geral (coordenadas do contrato);
  trechos-km (todos os trechos em km, sobre o OSM); <slug>-t<N>-trechos (um por tabela com faixas de km);
  anexo-07-bases-pmrv (bases da Polícia Militar Rodoviária, item 3.2.1 ii).

Uso: uv run python -X utf8 scripts/contrato_mapas.py
(antes: scripts/contrato_camadas_externas.py gera as camadas externas; depois: contrato_para_md.py para os
documentos que ganham iframe, contrato_links.py e contrato_verificar.py.)
"""
import html
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contrato_km as ckm  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
CONTRATO = RAIZ / "mnrn" / "contrato"
GEO = RAIZ / "dados" / "contrato" / "geo"
MAPAS = RAIZ / "mnrn" / "assets" / "contrato" / "mapas"
RELATORIO = RAIZ / "dados" / "contrato" / "relatorio-mapas.txt"
REL_EXT = RAIZ / "dados" / "contrato" / "relatorio-camadas-externas.md"
MAPAS_TABELAS = RAIZ / "dados" / "contrato" / "mapas-tabelas.json"

SLUG2 = "anexo-02-sistema-rodoviario"
SLUG4 = "anexo-04-estrutura-tarifaria"
SLUG7 = "anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao"
LAT_MIN, LAT_MAX, LON_MIN, LON_MAX = -24.2, -23.2, -47.5, -46.4

# camada -> (nome, cor, tipo)
CAMADAS = {
    "existente": ("Sistema Existente – início/fim", "#1f5fbf", "ponto"),
    "remanescente": ("Sistema Remanescente – início/fim", "#7b3fa0", "ponto"),
    "devolvido": ("Trechos devolvidos aos municípios – início/fim", "#d62728", "ponto"),
    "devolvido_osm": ("Trechos devolvidos – traçado OSM (rota calculada)", "#d62728", "linha"),
    "portico": ("Pórticos do Sistema Automático Livre", "#2a9d3c", "ponto"),
    "pmrv": ("Bases da Polícia Militar Rodoviária", "#e67e22", "ponto"),
}
FONTE = {
    SLUG2: "Anexo 2 – Sistema Rodoviário",
    SLUG4: "Anexo 4 – Estrutura Tarifária",
    SLUG7: "Anexo 7 – Serviços Correspondentes a Funções de Ampliação",
}
COR_ROD = {"SP-270": "#1f5fbf", "SP-280": "#7b3fa0", "SP-029": "#d9730d"}
PALETA = ["#1f5fbf", "#d62728", "#2a9d3c", "#7b3fa0", "#d9730d", "#0f9ea8", "#b5368b", "#6b6b00"]
FICHAS_PREF = ("apendice-a1", "apendice-a2", "apendice-b", "apendice-e")   # fichas e tabelas de dados (muitos pontos)
TXT_OSM_RUA = "traçado: OpenStreetMap (ODbL), rota calculada entre as coordenadas do contrato"

relatorio = []


def log(msg=""):
    relatorio.append(msg)


def esc(s):
    return html.escape(str(s), quote=True)


def haversine(lat1, lon1, lat2, lon2):
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def num(txt):
    """Converte '\\-23,6035', '-23.5097209', '0,35' em float; vazio/traço = None."""
    t = (txt or "").replace("\\", "").strip()
    if t in ("", "-", "–"):
        return None
    try:
        return float(t.replace(",", "."))
    except ValueError:
        return None


DMS = ckm.DMS
dms_para_graus = ckm.dms_para_graus


def paginas(linhas):
    """Mapeia número da linha (0-based) para a página (marcador no início da página)."""
    pag = 0
    out = []
    for ln in linhas:
        m = re.match(r"pg\. (\d+) \^pg\d+", ln)
        if m:
            pag = int(m.group(1))
        out.append(pag)
    return out


def alerta_caixa(lat, lon):
    if LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX:
        return None
    return "original: coordenada fora da área / possivelmente trocada"


def ponto(coord, props):
    lat, lon = coord
    p = dict(props)
    a = alerta_caixa(lat, lon)
    if a:
        p["alerta"] = a
    return {
        "type": "Feature",
        "properties": p,
        "geometry": {"type": "Point", "coordinates": [round(lon, 7), round(lat, 7)]},
    }


# ---------------------------------------------------------------- Anexo 2
def anexo2():
    linhas = (CONTRATO / f"{SLUG2}.md").read_text(encoding="utf-8").splitlines()
    pg = paginas(linhas)
    feats = []
    base = {"doc": SLUG2}

    # 2.1.2 e 2.1.3: início/fim em DMS
    for i, ln in enumerate(linhas):
        if "início:" not in ln or "°" not in ln:
            continue
        ctx = "\n".join(linhas[max(0, i - 6): i])
        camada = "remanescente" if "REMANESCENTE é formado" in ctx else "existente"
        for item in re.split(r"[•;]\s*(?=SP|Trecho)", ln.lstrip("- ")):
            item = item.strip(" ;")
            m_nome = re.match(r"(SP\s*\d+|Trecho [^\[\-–]+?)(?:\[\^[^\]]+\])?\s*[–-]", item)
            if not m_nome:
                continue
            nome = m_nome.group(1).strip()
            if nome.startswith("Trecho"):
                nome = re.split(r"\[\^| - início", item)[0].strip()
            nome = re.sub(r"^SP\s*(\d+)$", r"SP-\1", nome)
            km = re.search(r"km ([\d,.]+) ao km ([\d,.]+)", item)
            ini_txt = item.split("início:")[1].split("fim:")[0] if "início:" in item else ""
            fim_txt = item.split("fim:")[1] if "fim:" in item else ""
            coords, precs = [], []
            for ms in (ini_txt, fim_txt):
                ms_ = list(DMS.finditer(ms))
                if len(ms_) >= 2:
                    coords.append((dms_para_graus(ms_[0]), dms_para_graus(ms_[1])))
                    precs.append(ckm.precisao(gms_seg=min(ckm.casas_txt(m.group(3)) for m in ms_[:2])))
                else:
                    coords.append(None)
                    precs.append(None)
            props = dict(
                base,
                camada=camada,
                nome=nome,
                rodovia=nome,
                km=f"{km.group(1)} ao {km.group(2)}" if km else None,
                pagina=pg[i],
            )
            ext_decl = reta = None
            if km:
                ext_decl = round(float(km.group(2).replace(",", ".")) - float(km.group(1).replace(",", ".")), 3)
            if coords[0] and coords[1]:
                reta = haversine(*coords[0], *coords[1])
            props["extensao_declarada_km"] = ext_decl
            props["reta_km"] = round(reta, 3) if reta is not None else None
            props["razao"] = round(reta / ext_decl, 3) if reta and ext_decl else None
            props["desenho"] = "2 pontos (início e fim)"
            if not coords[1]:
                props["desenho"] = "só ponto de início (fim sem coordenada: " + (fim_txt.strip(" .") or "n/d") + ")"
            for k, c, pr_ in (("início", coords[0], precs[0]), ("fim", coords[1], precs[1])):
                if c:
                    feats.append(ponto(c, dict(props, papel=k, rotulo=f"{nome} – {k}", prec=pr_)))
            log(f"[{camada}] {nome}: ext. declarada {ext_decl} km, reta {props['reta_km']} km, "
                f"razão {props['razao']}, {props['desenho']}, p. {pg[i]}")

    # Seção 6: trechos devolvidos
    ini = next(i for i, ln in enumerate(linhas) if ln.startswith("| Lista de Trechos"))
    cab = [x.strip().lower() for x in linhas[ini].strip().strip("|").split("|")]

    def achar(*pref):
        return next(i for i, h in enumerate(cab) if h.startswith(pref))
    col = {"ext": achar("exten"), "lat_i": achar("lat i"), "lon_i": achar("long i"),
           "lat_f": achar("lat f"), "lon_f": achar("long f"), "interv": achar("interv")}
    herdada = None
    vistos = set()
    n_linhas = 0
    for i in range(ini + 2, len(linhas)):
        ln = linhas[i]
        if not ln.startswith("|"):
            break
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        n_linhas += 1
        nome, ext = c[0], num(c[col["ext"]])
        lat_i, lon_i, lat_f, lon_f = (num(c[col[k]]) for k in ("lat_i", "lon_i", "lat_f", "lon_f"))
        interv = c[col["interv"]] if len(c) > col["interv"] else ""
        herdado = False
        if interv:
            herdada = interv
        else:
            interv, herdado = (herdada or ""), bool(herdada)
        props = dict(base, camada="devolvido", nome=nome, rodovia=None, km=None, intervencao=interv,
                     intervencao_herdada=herdado, pagina=pg[i], extensao_declarada_km=ext)
        if None in (lat_i, lon_i, lat_f, lon_f):
            log(f"[devolvido] {nome}: coordenada ausente; ignorado")
            continue
        a, b = (lat_i, lon_i), (lat_f, lon_f)
        reta = haversine(*a, *b)
        razao = round(reta / ext, 3) if ext else None
        props["reta_km"] = round(reta, 3)
        props["razao"] = razao
        props["desenho"] = "2 pontos (início e fim); o traçado OSM, quando aceito, é acrescentado no mapa"
        chave = (nome, a, b)
        repetida = chave in vistos
        vistos.add(chave)
        if repetida:
            props["observacao"] = "original: linha repetida"
            log(f"[devolvido] {nome}: original: linha repetida (mantida)")
        txt_c = {"início": (c[col["lat_i"]], c[col["lon_i"]]), "fim": (c[col["lat_f"]], c[col["lon_f"]])}
        for k, cc in (("início", a), ("fim", b)):
            pr_ = ckm.precisao(casas=min(ckm.casas_txt(txt_c[k][0]), ckm.casas_txt(txt_c[k][1])))
            feats.append(ponto(cc, dict(props, papel=k, rotulo=f"{nome} – {k}", prec=pr_)))
        log(f"[devolvido] {nome}: ext. {ext} km, reta {props['reta_km']} km, razão {razao}, "
            f"intervenção{' (herdada)' if herdado else ''}: {interv or '-'}")
    log(f"Tabela de trechos devolvidos: {n_linhas} linhas")
    return feats


# ---------------------------------------------------------------- Anexo 4
def anexo4():
    linhas = (CONTRATO / f"{SLUG4}.md").read_text(encoding="utf-8").splitlines()
    pg = paginas(linhas)
    feats = []
    ini = next(i for i, ln in enumerate(linhas) if ln.startswith("| Código | Rodovia | Cobrança | Localização | Longitude"))
    n_linhas = 0
    for i in range(ini + 2, len(linhas)):
        ln = linhas[i]
        if not ln.startswith("|"):
            break
        n_linhas += 1
        cod, rod, cob, loc, lon_t, lat_t = [x.strip() for x in ln.strip().strip("|").split("|")]
        lon, lat = num(lon_t), num(lat_t)
        if lon is None or lat is None:
            log(f"[portico] {cod} ({rod}): sem coordenada no original ({lon_t}); não desenhado. "
                f"Nota (1): coordenadas definidas pelo traçado final.")
            continue
        props = dict(
            doc=SLUG4, camada="portico", nome=f"Pórtico {cod}", codigo=cod,
            rodovia=rod.replace("SP-", "SP ").replace("SP ", "SP-"), km=loc,
            cobranca=cob, pagina=pg[i], papel="pórtico", rotulo=f"Pórtico {cod}",
            prec=ckm.precisao(casas=min(ckm.casas_txt(lat_t), ckm.casas_txt(lon_t))),
        )
        feats.append(ponto((lat, lon), props))
        log(f"[portico] {cod}: {rod}, km {loc}, {cob}, ({lat}, {lon}), p. {pg[i]}")
    log(f"Tabela de pórticos: {n_linhas} linhas, {len(feats)} pontos")
    for i, ln in enumerate(linhas):
        m = re.match(r"\| (P\d\d) \| (Osasco|Barueri|Itapevi) \|", ln)
        if m:
            log(f"[praça existente sem coordenada no original] {m.group(1)} {m.group(2)} "
                f"(item 1.2, p. {pg[i]}); não inventada")
    return feats


# ---------------------------------------------------------------- Anexo 7: bases da PM Rodoviária
RE_LAT = re.compile(r"Latitude\s*:?\s*-\s*(\d+[.,]\d+)", re.I)
RE_LON = re.compile(r"Longitude\s*:?\s*-\s*(\d+[.,]\d+)", re.I)


def anexo7_pm():
    """Tabela do item 3.2.1 ii: coordenadas em texto na célula 'Município'. Devolve (feições, pagina)."""
    arq = CONTRATO / f"{SLUG7}.md"
    if not arq.exists():
        return [], None
    linhas = arq.read_text(encoding="utf-8").splitlines()
    pg = paginas(linhas)
    ini = next((i for i, ln in enumerate(linhas) if ln.startswith("| Município | Instalação | Intervenção")), None)
    if ini is None:
        log("[pmrv] tabela das bases da PM Rodoviária não encontrada no Anexo 7")
        return [], None
    grupos = {}
    for i in range(ini + 2, len(linhas)):
        if not linhas[i].startswith("|"):
            break
        c = ckm.celulas(linhas[i])
        mlat, mlon = RE_LAT.search(c[0]), RE_LON.search(c[0])
        mun = re.split(r"\s*\(", c[0])[0].strip()
        if not (mlat and mlon):
            log(f"[pmrv] {mun} {c[1]}: sem coordenada reconhecida; não desenhado")
            continue
        lat, lon = -num(mlat.group(1)), -num(mlon.group(1))
        grupos.setdefault((lat, lon), []).append({"prec": ckm.precisao(casas=min(ckm.casas_txt(mlat.group(1)), ckm.casas_txt(mlon.group(1)))), "mun": mun, "inst": c[1], "interv": c[2], "obs": c[3] if len(c) > 3 else "",
                                                  "texto": c[0], "pag": pg[i]})
    feats = []
    for (lat, lon), its in grupos.items():
        mun = its[0]["mun"]
        rot = " / ".join(x["inst"] for x in its) + f" – {mun}"
        h = f"<b>{esc(rot)}</b><br>"
        for x in its:
            h += f"<b>{esc(x['inst'])}</b>: {esc(x['interv'])}<br>"
        h += (f"Coordenada do contrato (texto da célula): {esc(its[0]['texto'])}<br>"
              f"{link_pg(SLUG7, its[0]['pag'], 'Anexo 7, item 3.2.1 ii')}")
        feats.append(ponto((lat, lon), {"doc": SLUG7, "camada": "pmrv", "rotulo": rot, "html": h,
                                        "pagina": its[0]["pag"], "papel": "base", "prec": its[0]["prec"]}))
        log(f"[pmrv] {rot}: ({lat}, {lon}), p. {its[0]['pag']}")
    log(f"Bases da PM Rodoviária: {len(feats)} marcadores para {sum(len(v) for v in grupos.values())} linhas da tabela")
    return feats, (feats[0]["properties"]["pagina"] if feats else None)


# ---------------------------------------------------------------- Saída
def fc(feats):
    return {"type": "FeatureCollection", "features": feats}


def escreve_geojson(slug, feats):
    GEO.mkdir(parents=True, exist_ok=True)
    limpas = [dict(f, properties={k: v for k, v in f["properties"].items() if k != "html"}) for f in feats]
    (GEO / f"{slug}.geojson").write_text(
        json.dumps(fc(limpas), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def link_pg(slug, pagina, texto=None):
    t = texto or f"{FONTE.get(slug, slug)}, p. {pagina}"
    return f'p. {pagina} do PDF &middot; <a href="../../contrato/{slug}#pg{pagina}" target="_top">{esc(t)}</a>'


def link_mencao(m):
    anc = ("#" + m["ancora"][1:]) if m["ancora"] else ""
    return (f'<a href="../../contrato/{m["doc"]}{anc}" target="_top">'
            f'{esc(m["doc_curto"])}, pg. {m["pagina"]}</a>')


def fmt(v, casas=3):
    return f"{v:.{casas}f}".replace(".", ",")


# ---------------------------------------------------------------- HTML
HTML = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITULO__</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
<style>
html,body{height:100%;margin:0;font-family:system-ui,Segoe UI,Arial,sans-serif}
#topo{padding:6px 10px;background:#f4f4f4;border-bottom:1px solid #ccc;font-size:13px;line-height:1.35}
#topo b{font-size:15px}
#mapa{position:absolute;top:__ALTURA__px;bottom:0;left:0;right:0}
.legenda{background:#fff;padding:6px 9px;border-radius:5px;box-shadow:0 0 6px rgba(0,0,0,.35);font-size:12px;line-height:1.5;max-height:40vh;overflow:auto}
.legenda i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;vertical-align:middle;border:2px solid}
.legenda .l{display:inline-block;width:18px;height:0;border-top:4px solid;margin-right:6px;vertical-align:middle}
.legenda .ref{display:inline-block;width:18px;height:0;border-top:3px solid;margin-right:6px;vertical-align:middle;opacity:.8}
.legenda small{color:#555}
.leaflet-popup-content{font-size:12.5px}
.painel{background:#fff;padding:7px 9px;border-radius:5px;box-shadow:0 0 6px rgba(0,0,0,.4);font-size:12px;line-height:1.4;max-width:330px}
.painel textarea{width:100%;box-sizing:border-box;font:11px monospace}
.painel button{margin-top:3px}
.leaflet-control-attribution{max-width:55%;font-size:10px}
</style>
</head>
<body>
<div id="topo"><b>__TITULO__</b><br>__FONTES__<br><small>Referências externas (OpenStreetMap ligado; DER-SP desligado, ligue no controle de camadas) vêm de outras fontes, ficam em cinza sob as camadas do contrato e não corrigem o contrato.</small></div>
<div id="mapa"></div>
<script>
var DADOS = __DADOS__;
var CAMADAS = __CAMADAS__;
var EXT = __EXT__;
var LEGENDA = __LEGENDA__;
var REFJS = __REFJS__;
var mapa = L.map('mapa', {preferCanvas: true});
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>'}).addTo(mapa);
if (EXT.der) mapa.attributionControl.addAttribution('Referência DER-SP (CC-BY-4.0): DER-SP &ndash; Departamento de Estradas de Rodagem do Estado de São Paulo, Dados Abertos (dadosabertos.sp.gov.br)');
if (EXT.osm || DADOS.features.some(function(f){return f.properties.camada==='devolvido_osm';})) mapa.attributionControl.addAttribution('Traçado OSM: dados &copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a> (ODbL)');
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
var grupos = {}, ctl = {}, todos = [];
CAMADAS.forEach(function(c){
  grupos[c.id] = L.layerGroup();
  ctl['<span style="color:'+c.cor+'">'+(c.tipo==='linha'?'&#9473;':'&#9679;')+'</span> '+c.nome] = grupos[c.id];
});
mapa.createPane('ref'); mapa.getPane('ref').style.zIndex = 380;
mapa.createPane('faixas'); mapa.getPane('faixas').style.zIndex = 400;
mapa.createPane('linhas'); mapa.getPane('linhas').style.zIndex = 420;
mapa.createPane('pontos'); mapa.getPane('pontos').style.zIndex = 620;
var cor = {}; CAMADAS.forEach(function(c){cor[c.id] = c});
var marcasArrastaveis = [];
DADOS.features.forEach(function(f){
  var p = f.properties, c = cor[p.camada], lyr;
  var corf = p.cor || c.cor;
  if (f.geometry.type === 'Point') {
    var fim = p.papel === 'fim', raio = p.raio || 7;
    if (p.arrastavel) {
      var ll0 = L.latLng(f.geometry.coordinates[1], f.geometry.coordinates[0]);
      var ic = L.divIcon({className: 'mk', iconSize: [18, 18], iconAnchor: [9, 9],
        html: '<div style="width:13px;height:13px;margin:2px;background:'+corf+';border:2px solid #fff;transform:rotate(45deg);box-shadow:0 0 3px #000"></div>'});
      lyr = L.marker(ll0, {draggable: true, icon: ic, pane: 'pontos'});
      lyr.on('dragend', function(){ mostraCorrecao(p, lyr.getLatLng()); });
      todos.push(ll0);
    } else {
      lyr = L.geoJSON(f, {pointToLayer: function(ft, ll){
        return L.circleMarker(ll, {pane: 'pontos', radius: raio, color: corf, weight: p.peso || 2, fillColor: fim ? '#fff' : corf, fillOpacity: fim ? .9 : .8, bubblingMouseEvents: false});
      }});
      if (!p.sem_enquadrar) todos.push(L.latLng(f.geometry.coordinates[1], f.geometry.coordinates[0]));
    }
  } else {
    lyr = L.geoJSON(f, {pane: p.painel || 'linhas', style: {color: corf, weight: p.peso || 5, opacity: p.opac || .8, dashArray: p.dash || null, bubblingMouseEvents: false}});
    if (!p.sem_enquadrar) lyr.eachLayer(function(l){ if (l.getBounds) { todos.push(l.getBounds().getSouthWest()); todos.push(l.getBounds().getNorthEast()); } });
  }
  lyr.bindPopup(p.html, {maxWidth: 400});
  if (p.rotulo) lyr.bindTooltip(esc(p.rotulo), {sticky: true});
  lyr.addTo(grupos[p.camada]);
});
CAMADAS.forEach(function(c){ if (c.ligada !== false) grupos[c.id].addTo(mapa); });
var REF = {
  der: {nome: 'Referência: traçado DER-SP (SRE)', cor: '#b5b5b5', fonte: 'DER-SP, Sistema Rodoviário Estadual (CC-BY-4.0)', ligada: false},
  osm: {nome: 'Referência: traçado OSM das rodovias', cor: '#8c8c8c', fonte: '© OpenStreetMap contributors (ODbL)', ligada: true}
};
function popupRef(k, p){
  var h = '<b>'+esc(REF[k].nome)+'</b><br>';
  if (k === 'der') {
    h += esc(p.rodovia)+', km '+String(p.km_ini).replace('.',',')+' a '+String(p.km_fim).replace('.',',')+'<br>';
    h += (p.municipio ? esc(p.municipio)+'<br>' : '');
    h += 'Administrador: '+esc(p.administrador)+'; conservador: '+esc(p.conservador)+'<br>';
    if (p.inicio_contrato) h += 'Contrato no DER: '+esc(p.inicio_contrato)+' a '+esc(p.fim_contrato)+'<br>';
  } else {
    h += esc(p.ref)+(p.nome ? ' &middot; '+esc(p.nome) : '')+'<br>';
  }
  return h+'<i>Referência externa; não corrige o contrato. Fonte: '+esc(REF[k].fonte)+'</i>';
}
['der','osm'].forEach(function(k){
  if (!EXT[k]) return;
  var lyr = L.geoJSON(EXT[k], {pane: 'ref', style: function(f){
    var p = f.properties, ctx = k === 'der' && p.grupo === 'contexto';
    if (k === 'der') return {color: REF[k].cor, weight: ctx ? 3 : 4, opacity: ctx ? .6 : .9};
    return {color: REF[k].cor, weight: 3, opacity: .85};
  }, onEachFeature: function(f, l){ l.bindPopup(popupRef(k, f.properties)); }});
  if (REF[k].ligada) lyr.addTo(mapa);
  ctl['<span style="color:'+REF[k].cor+'">&#9473;</span> '+REF[k].nome+(REF[k].ligada ? '' : ' (desligado)')] = lyr;
});
L.control.layers(null, ctl, {collapsed: false}).addTo(mapa);
if (todos.length) mapa.fitBounds(L.latLngBounds(todos).pad(0.08)); else mapa.setView([-23.55,-46.8], 11);
var leg = L.control({position: 'bottomleft'});
leg.onAdd = function(){
  var d = L.DomUtil.create('div', 'legenda');
  d.innerHTML = LEGENDA;
  return d;
};
leg.addTo(mapa);
// ---- painel de avaliação (só no mapa de avaliação: REFJS != null)
function f7(v){ return v.toFixed(7); }
function fkm(v){ return v.toFixed(3).replace('.', ','); }
function kmDeCoordenada(lat, lon){
  var melhor = null, kx = 111320 * Math.cos(lat * Math.PI / 180), ky = 110574;
  Object.keys(REFJS).forEach(function(rod){
    var R = REFJS[rod];
    for (var i = 0; i < R.pts.length - 1; i++) {
      var ax = (R.pts[i][0] - lon) * kx, ay = (R.pts[i][1] - lat) * ky;
      var bx = (R.pts[i+1][0] - lon) * kx, by = (R.pts[i+1][1] - lat) * ky;
      var dx = bx - ax, dy = by - ay, d2 = dx*dx + dy*dy, t = d2 ? Math.max(0, Math.min(1, -(ax*dx + ay*dy) / d2)) : 0;
      var px = ax + t*dx, py = ay + t*dy, dist = Math.sqrt(px*px + py*py);
      if (!melhor || dist < melhor.dist) melhor = {rod: rod, dist: dist, s: R.s[i] + t * (R.s[i+1] - R.s[i])};
    }
  });
  if (!melhor) return null;
  var cal = REFJS[melhor.rod].cal, s = melhor.s, km;
  if (cal.length < 2) return null;
  if (s <= cal[0][1]) km = cal[0][0] + (s - cal[0][1]) / 1000;
  else if (s >= cal[cal.length-1][1]) km = cal[cal.length-1][0] + (s - cal[cal.length-1][1]) / 1000;
  else for (var j = 0; j < cal.length - 1; j++) if (s >= cal[j][1] && s <= cal[j+1][1]) { km = cal[j][0] + (s - cal[j][1]) / (cal[j+1][1] - cal[j][1]) * (cal[j+1][0] - cal[j][0]); break; }
  melhor.km = km;
  return melhor;
}
function copiarTexto(txt){
  if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(txt); return; }
  var ta = document.getElementById('jsontxt'); ta.select(); document.execCommand('copy');
}
var painelEl = null;
function mostraCorrecao(p, ll){
  var k = kmDeCoordenada(ll.lat, ll.lng);
  var NL = String.fromCharCode(10);
  var txt = ['{',
    '  "id": "' + p.idm + '",',
    '  "rodovia": "' + p.rod + '",',
    '  "km": ' + p.km.toFixed(3) + ',',
    '  "lat": ' + f7(ll.lat) + ',',
    '  "lon": ' + f7(ll.lng) + ',',
    '  "autor": "",',
    '  "data": "' + new Date().toISOString().slice(0, 10) + '",',
    '  "nota": "",',
    '  "usar_na_calibracao": false',
    '}'].join(NL);
  painelEl.innerHTML = '<b>Posição proposta para ' + esc(p.rod) + ' km ' + fkm(p.km) + '</b><br>lat ' + f7(ll.lat) + ', lon ' + f7(ll.lng) +
    (k ? '<br>Pela calibração, este ponto fica no km ' + fkm(k.km) + ' da ' + esc(k.rod) + ' (a ' + k.dist.toFixed(0) + ' m da linha OSM) [verificar]' : '') +
    '<br>Trecho JSON para dados/contrato/correcoes-km.json (preencha autor e nota):<textarea id="jsontxt" rows="10" readonly>' + esc(txt) + '</textarea>' +
    '<button type="button" id="copiar">copiar</button> <span id="copiado"></span>';
  document.getElementById('copiar').onclick = function(){ copiarTexto(txt); document.getElementById('copiado').textContent = 'copiado'; };
}
if (REFJS) {
  var pn = L.control({position: 'topleft'});
  pn.onAdd = function(){
    var d = L.DomUtil.create('div', 'painel');
    d.innerHTML = '<b>Painel de avaliação</b><br>Clique no mapa: lat/lon e km calculado. Arraste uma marca roxa (só em km): proposta de correção.';
    L.DomEvent.disableClickPropagation(d);
    painelEl = d;
    return d;
  };
  pn.addTo(mapa);
  mapa.on('click', function(e){
    var k = kmDeCoordenada(e.latlng.lat, e.latlng.lng);
    painelEl.innerHTML = '<b>Ponto clicado</b><br>lat ' + f7(e.latlng.lat) + ', lon ' + f7(e.latlng.lng) +
      (k ? '<br>Km calculado mais próximo: <b>' + esc(k.rod) + ' km ' + fkm(k.km) + '</b> (a ' + k.dist.toFixed(0) + ' m da linha OSM) [verificar]' : '');
  });
}
</script>
</body>
</html>
"""


def pct_nome_casado():
    """Lê a coluna "Nome casado" da tabela de ruas do relatório das camadas externas."""
    out = {}
    if not REL_EXT.exists():
        return out
    for ln in REL_EXT.read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if ln.startswith("|") and len(c) == 8 and re.fullmatch(r"\d+%", c[5]):
            out[c[0]] = int(c[5][:-1])
    return out


def carrega_externas(quais):
    """Camadas externas de referência (opcionais): DER-SP e OSM das rodovias."""
    out = {}
    arq = {"der": "der-sre-recorte.geojson", "osm": "osm-rodovias.geojson"}
    for k in quais:
        p = GEO / arq[k]
        if not p.exists():
            continue
        feats = json.loads(p.read_text(encoding="utf-8"))["features"]
        if feats:
            out[k] = {"type": "FeatureCollection", "features": feats}
    return out


def ruas_aceitas():
    """Traçados OSM de ruas aceitos (nome do trecho -> feição)."""
    p = GEO / "osm-ruas-devolvidos.geojson"
    if not p.exists():
        return {}
    pct = pct_nome_casado()
    out = {}
    for f in json.loads(p.read_text(encoding="utf-8"))["features"]:
        if f["properties"].get("aceito"):
            f["properties"]["nome_casado_pct"] = pct.get(f["properties"]["nome"])
            out[f["properties"]["nome"]] = f
    return out


def popup_contrato(p):
    """HTML do popup de um ponto do contrato (Anexos 2 e 4)."""
    h = f"<b>{esc(p.get('rotulo') or p['nome'])}</b><br>"
    if p.get("codigo"):
        h += f"Código: {esc(p['codigo'])}<br>"
    if p.get("rodovia"):
        h += f"Rodovia: {esc(p['rodovia'])}<br>"
    if p.get("km"):
        h += f"Km: {esc(p['km'])}<br>"
    if p.get("extensao_declarada_km") is not None:
        h += f"Extensão declarada: {fmt(p['extensao_declarada_km'])} km<br>"
    if p.get("reta_km") is not None and p["camada"] != "devolvido":
        h += f"Reta início–fim: {fmt(p['reta_km'])} km<br>"
    if p.get("cobranca"):
        h += f"Cobrança: {esc(p['cobranca'])}<br>"
    if p.get("intervencao"):
        h += f"Intervenção: {esc(p['intervencao'])}" + (" <i>(valor da linha acima, célula mesclada)</i>" if p.get("intervencao_herdada") else "") + "<br>"
    if p["camada"] == "devolvido":
        h += "Coordenada: do contrato.<br>" + ("<i>Sem traçado OSM aceito: só início e fim.</i><br>" if not p.get("traco_osm") else "")
    if p.get("prec"):
        h += f"Precisão da coordenada: {esc(p['prec']['txt'])}<br>"
    if p.get("alerta"):
        h += f"<b style='color:#b00'>Alerta: {esc(p['alerta'])}</b><br>"
    if p.get("observacao"):
        h += esc(p["observacao"]) + "<br>"
    return h + link_pg(p["doc"], p["pagina"])


def popup_rua(p_contrato, rua):
    rp = rua["properties"]
    h = f"<b>{esc(p_contrato['nome'])}</b> (trecho devolvido ao município)<br>"
    if p_contrato.get("extensao_declarada_km") is not None:
        h += f"Extensão declarada: {fmt(p_contrato['extensao_declarada_km'])} km<br>"
    h += f"Comprimento pelo OSM: {rp['comprimento_osm_m']} m<br>"
    if p_contrato.get("intervencao"):
        h += f"Intervenção: {esc(p_contrato['intervencao'])}<br>"
    h += f"{esc(TXT_OSM_RUA)}"
    if rp.get("nome_casado_pct") is not None:
        h += f"; nome casado em {rp['nome_casado_pct']}% do caminho"
    h += f". Nome no OSM: {esc(rp['nome_osm'])}.<br><i>Traçado de referência: não corrige o contrato.</i><br>"
    return h + link_pg(p_contrato["doc"], p_contrato["pagina"])


def monta_contrato(feats):
    """Põe o html nos pontos e acrescenta os traçados OSM das ruas aceitas (no lugar das retas)."""
    ruas = ruas_aceitas()
    com_osm = {n for n in ruas}
    saida, usados = [], set()
    for f in feats:
        p = f["properties"]
        if p["camada"] == "devolvido":
            p["traco_osm"] = p["nome"] in com_osm
        out = dict(f, properties=dict(p, html=popup_contrato(p)))
        saida.append(out)
        if p["camada"] == "devolvido" and p["nome"] in com_osm and p["nome"] not in usados:
            usados.add(p["nome"])
            rua = ruas[p["nome"]]
            saida.append({"type": "Feature", "geometry": rua["geometry"],
                          "properties": {"doc": p["doc"], "camada": "devolvido_osm", "rotulo": p["nome"],
                                         "pagina": p["pagina"], "papel": "traçado OSM",
                                         "html": popup_rua(p, rua), "peso": 5, "opac": .85}})
    return saida


def legenda_html(camadas, extra=""):
    h = "<b>Legenda</b><br>"
    for c in camadas:
        if c["tipo"] == "linha":
            h += f'<span class="l" style="border-color:{c["cor"]}"></span>{esc(c["nome"])}<br>'
        else:
            h += f'<i style="background:{c["cor"]};border-color:{c["cor"]}"></i>{esc(c["nome"])}<br>'
    h += extra
    h += ('<hr style="margin:4px 0"><b>Referências externas</b><br>'
          '<span class="ref" style="border-color:#8c8c8c"></span>traçado OSM das rodovias (ligado)<br>'
          '<small>&nbsp;&nbsp;&nbsp;© OpenStreetMap contributors (ODbL)</small><br>'
          '<span class="ref" style="border-color:#b5b5b5"></span>traçado DER-SP (desligado por padrão)<br>'
          '<small>&nbsp;&nbsp;&nbsp;DER-SP, Sistema Rodoviário Estadual (CC-BY-4.0)</small>')
    return h


def escreve_mapa(slug, titulo, feats, fontes_txt, camadas, ext=("der", "osm"), legenda_extra="", altura=62, refjs=None):
    MAPAS.mkdir(parents=True, exist_ok=True)
    usadas = {f["properties"]["camada"] for f in feats}
    cams = [dict(id=k, nome=v[0], cor=v[1], tipo=v[2], ligada=(v[3] if len(v) > 3 else True))
            for k, v in camadas.items() if k in usadas]
    dados = json.dumps(fc(feats), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    ext_j = json.dumps(carrega_externas(ext), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    leg = json.dumps(legenda_html(cams, legenda_extra), ensure_ascii=False).replace("</", "<\\/")
    h = (HTML.replace("__TITULO__", esc(titulo)).replace("__FONTES__", fontes_txt)
         .replace("__ALTURA__", str(altura))
         .replace("__DADOS__", dados)
         .replace("__EXT__", ext_j)
         .replace("__LEGENDA__", leg)
         .replace("__REFJS__", json.dumps(refjs, ensure_ascii=False, separators=(",", ":")) if refjs else "null")
         .replace("__CAMADAS__", json.dumps(cams, ensure_ascii=False)))
    (MAPAS / f"{slug}.htm").write_text(h, encoding="utf-8")


def fontes_contrato(feats, docs):
    partes = []
    for d in docs:
        ps = sorted({f["properties"]["pagina"] for f in feats if f["properties"].get("doc") == d})
        if ps:
            partes.append(f"{FONTE[d]}, p. " + ", ".join(str(p) for p in ps))
    return "Fonte: Contrato nº 0548/ARTESP/2025, " + "; ".join(partes)


# ---------------------------------------------------------------- trechos em km sobre o OSM
def coord_marcador(ms, extremo, calc):
    """Posição do marcador: coordenada do contrato, se houver; senão a calculada. -> (lat, lon, origem)."""
    for m in ms:
        c = m["coord_ini_contrato"] if extremo == "ini" else m["coord_fim_contrato"]
        if c:
            return c["lat"], c["lon"], "contrato"
    if calc and "lat" in calc:
        return calc["lat"], calc["lon"], "calculada"
    return None


def feats_trechos(mencoes, cals, cor_por, rot_trecho):
    """Feições (linhas dos trechos e marcadores) para um conjunto de menções.

    cor_por(m) -> cor da linha; rot_trecho(ms) -> rótulo do trecho. Agrupa menções iguais
    (rodovia, km início, km fim) e marcadores no mesmo km."""
    feats, cams = [], {}
    faixas, pontos = {}, {}
    for m in mencoes:
        if not m["desenhar"] or not m["rodovia"]:
            continue
        if m["tipo"] == "faixa":
            faixas.setdefault((m["rodovia"], m["km_ini"], m["km_fim"]), []).append(m)
        else:
            pontos.setdefault((m["rodovia"], m["km_ini"]), []).append(m)
    marcadores = {}   # (rod, km) -> {"ini": [(m,trecho)], "fim": [...], "ponto": [...]}

    def marca(rod, km, papel, m, rot):
        marcadores.setdefault((rod, km), {"ini": [], "fim": [], "ponto": []})[papel].append((m, rot))
    ordem = sorted(faixas.items(), key=lambda kv: -(kv[0][2] - kv[0][1]))
    for (rod, k1, k2), ms in ordem:
        c = cals[rod]
        sub = c.subtraco(k1, k2)
        rot = rot_trecho(ms)
        ext_osm = ms[0]["extensao_osm_km"]
        cor = cor_por(ms[0])
        h = f"<b>{esc(rod)}, km {fmt(k1)} a {fmt(k2)}</b>"
        if rot:
            h += f" – {esc(rot)}"
        h += "<br>"
        ext_decl = next((m["extensao_declarada_km"] for m in ms if m["extensao_declarada_km"] is not None), None)
        if ext_decl is not None:
            h += f"Extensão declarada: {fmt(ext_decl)} km<br>"
        h += f"Diferença de km: {fmt(k2 - k1)} km<br>Extensão medida no OSM: {fmt(ext_osm)} km <b>[verificar]</b><br>"
        if ms[0].get("rota_osm"):
            r = ms[0]["rota_osm"]
            h += (f"Rota OSM entre as coordenadas do contrato: {fmt(r['extensao_m'] / 1000)} km; distância contratual "
                  f"{fmt(r['contratual_km'])} km ({esc(r['contratual_base'])}); diferença {r['dif_m']:+.0f} m ({fmt(r['dif_pct'], 1)}%).<br>")
        elif ms[0].get("margem_trecho_m") is not None:
            h += f"<b>Margem de erro: ± {ms[0]['margem_trecho_m']:.0f} m</b> (discordância dos controles que cercam as pontas) [verificar]<br>"
        if any(m.get("parcial") for m in ms):
            h += "<i>Trecho parcial: parte do km fica além das pontas da linha OSM; só a parte sobre a linha é desenhada.</i><br>"
        h += "Traçado: OpenStreetMap (ODbL), linha de referência de scripts/contrato_km.py; posição pelo km é calculada, não vem do contrato.<br>"
        h += "Mencionado em: " + "; ".join(sorted({link_mencao(m) for m in ms})) + "."
        extensao = k2 - k1
        feats.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": sub},
                      "properties": {"camada": f"tr_{rod}", "rotulo": f"{rod} km {fmt(k1)}–{fmt(k2)}"
                                     + (f" ({rot})" if rot else ""), "html": h, "cor": cor,
                                     "peso": 9 if extensao > 15 else 7 if extensao > 4 else 5,
                                     "opac": .55 if extensao > 4 else .75, "papel": "trecho"}})
        marca(rod, k1, "ini", ms[0], rot)
        marca(rod, k2, "fim", ms[0], rot)
    for (rod, km), ms in pontos.items():
        marca(rod, km, "ponto", ms[0], rot_trecho(ms))
    # marcadores
    for (rod, km), d in sorted(marcadores.items()):
        c = cals[rod]
        todos = []
        for papel in ("ini", "fim", "ponto"):
            for m, rot in d[papel]:
                todos.append((papel, m, rot))
        # menções do mesmo km (para links e coordenadas do contrato)
        todas = [m for m in mencoes if m["rodovia"] == rod and m["desenhar"]
                 and ((m["tipo"] == "faixa" and (m["km_ini"] == km or m["km_fim"] == km)) or (m["tipo"] == "ponto" and m["km_ini"] == km))]
        calc = c.coordenada(km)
        pos = None
        for m in todas:
            cc = None
            if m["tipo"] == "faixa" and m["km_ini"] == km:
                cc = m["coord_ini_contrato"]
            elif m["tipo"] == "faixa" and m["km_fim"] == km:
                cc = m["coord_fim_contrato"]
            elif m["tipo"] == "ponto":
                cc = m["coord_ini_contrato"]
            if cc:
                pos = (cc["lat"], cc["lon"], "contrato")
                break
        if pos is None and "lat" in calc:
            pos = (calc["lat"], calc["lon"], "calculada")
        if pos is None:
            continue
        h = f"<b>{esc(rod)}, km {fmt(km)}</b><br>"
        if pos[2] == "contrato":
            h += f"Coordenada do contrato: {pos[0]:.6f}, {pos[1]:.6f}<br>"
            if "lat" in calc:
                dist = haversine(pos[0], pos[1], calc["lat"], calc["lon"]) * 1000
                h += f"Calculada pela calibração: {calc['lat']:.6f}, {calc['lon']:.6f} (a {dist:.0f} m) <b>[verificar]</b><br>"
            else:
                h += "Calculada pela calibração: fora da linha OSM.<br>"
        else:
            h += f"Coordenada calculada pela calibração sobre o OSM: {pos[0]:.7f}, {pos[1]:.7f} <b>[verificar]</b>; o contrato não traz coordenada para este km.<br>"
            if calc.get("margem_m") is not None:
                h += f"<b>Margem de erro: ± {calc['margem_m']:.0f} m</b><br>"
        papeis = []
        for papel, m, rot in todos:
            nome = {"ini": "início de", "fim": "fim de", "ponto": "ponto"}[papel]
            papeis.append(f"{nome} {esc(rod)} km {fmt(m['km_ini'])}" + (f"–{fmt(m['km_fim'])}" if m["km_fim"] is not None else "")
                          + (f" ({esc(rot)})" if rot else ""))
        h += "<br>".join(sorted(set(papeis))) + "<br>"
        h += "Mencionado em: " + "; ".join(sorted({link_mencao(m) for m in todas})) + "."
        fim_so = d["fim"] and not d["ini"] and not d["ponto"]
        ficha = bool(todas) and all(m["doc"].startswith(FICHAS_PREF) for m in todas)
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(pos[1], 6), round(pos[0], 6)]},
                      "properties": {"camada": "marcadores_fichas" if ficha else "marcadores", "rotulo": f"{rod} km {fmt(km)}", "html": h,
                                     "papel": "fim" if fim_so else "ini", "raio": 4 if ficha else (6 if d["ponto"] and not (d["ini"] or d["fim"]) else 7),
                                     "cor": COR_ROD[rod] if rod in COR_ROD else "#444"}})
    return feats


def camadas_trechos(rodovias, tabela=False):
    cam = {}
    for r in rodovias:
        cam[f"tr_{r}"] = (f"Trechos em km – {r}", COR_ROD.get(r, "#444"), "linha")
    cam["marcadores"] = ("Início, fim e pontos em km (marcador vazado = só fim)", "#444", "ponto")
    cam["marcadores_fichas"] = ("Pontos em km das fichas e tabelas de dados (Apêndices A.1 e E; desligada por padrão)", "#888", "ponto", False)
    return cam


def mapa_trechos_geral(saida, cals):
    ms = [m for m in saida["mencoes"] if m["rodovia"]]
    feats = feats_trechos(ms, cals, lambda m: COR_ROD[m["rodovia"]], lambda mm: "; ".join(sorted({x["rotulo"] for x in mm if x["rotulo"]})[:3]))
    rods = [r for r in ("SP-270", "SP-280", "SP-029")]
    cam = camadas_trechos(rods)
    escreve_mapa("trechos-km", "Trechos e pontos em km do contrato, sobre o traçado do OpenStreetMap", feats,
                 "Fonte: menções de km em mnrn/contrato (Anexos 2, 4 e 7 e Apêndice I); km → posição calculado pela calibração (scripts/contrato_km.py) [verificar].",
                 cam, legenda_extra="<small>Cor da linha = rodovia. Clique para ver o km, a coordenada e o link da menção.</small><br>")
    return feats


def mapas_por_tabela(saida, cals):
    """Um mapa por tabela com faixas de km de rodovia resolvida. Devolve a lista para mapas-tabelas.json."""
    for velho in MAPAS.glob("*-t[0-9]*-trechos.htm"):
        velho.unlink()
    por_tab = {}
    for m in saida["mencoes"]:
        if m["onde"] == "tabela" and m["tipo"] == "faixa" and m["rodovia"] and m["desenhar"]:
            por_tab.setdefault(m["tabela_id"], []).append(m)
    lista = []
    for tid, ms in sorted(por_tab.items()):
        rodovias = sorted({m["rodovia"] for m in ms})
        rotulos = []
        for m in ms:
            if m["rotulo"] and m["rotulo"] not in rotulos:
                rotulos.append(m["rotulo"])
        cores = {r: PALETA[i % len(PALETA)] for i, r in enumerate(rotulos)}
        feats = feats_trechos(ms, cals, lambda m: cores.get(m["rotulo"], COR_ROD[m["rodovia"]]),
                              lambda mm: " / ".join(sorted({x["rotulo"] for x in mm if x["rotulo"]})))
        cam = camadas_trechos(rodovias)
        itens = "".join(f'<span class="l" style="border-color:{cores[r]}"></span>{esc(r)}<br>' for r in rotulos)
        slug = ms[0]["doc"]
        pag = ms[0]["pagina"]
        htm = f"{tid}-trechos"
        escreve_mapa(htm, f"{FONTE.get(slug, slug)} – trechos em km da tabela (p. {pag})", feats,
                     f"Fonte: Contrato nº 0548/ARTESP/2025, {FONTE.get(slug, slug)}, p. {pag}; km → posição calculado sobre o traçado OSM [verificar].",
                     cam, legenda_extra=("<small>Cor = linha da tabela:</small><br>" + itens))
        lista.append({"slug": slug, "contem": ms[0]["tabela_contem"], "htm": f"{htm}.htm", "pagina": pag,
                      "tabela_id": tid,
                      "legenda": "Mapa interativo dos trechos em km desta tabela, sobre o traçado do OpenStreetMap (ODbL). "
                                 "A posição pelo km é calculada (calibração com as coordenadas do contrato) [verificar]; "
                                 "a camada do DER-SP fica desligada por padrão."})
        log(f"[tabela] {tid} (p. {pag}): {len(ms)} faixas, {len(rotulos)} linhas rotuladas -> {htm}.htm")
    return lista


# ---------------------------------------------------------------- mapa de avaliação
CAM_AVAL = {
    "faixa_incerteza": ("Faixa de incerteza (± margem) das marcas só em km", "#7b3fa0", "linha"),
    "trecho_km": ("Trechos só em km (calculados sobre o OSM)", "#7b3fa0", "linha"),
    "trecho_coord": ("Trechos com coordenadas início–fim (rota OSM)", "#d62728", "linha"),
    "c_baixa": ("Coordenadas do contrato – menor precisão (< 7 casas)", "#e07b00", "ponto"),
    "c_alta": ("Coordenadas do contrato – alta precisão (≥ 7 casas)", "#0b6e4f", "ponto"),
    "marca_km": ("Marcas só em km (calculadas; arraste para corrigir)", "#7b3fa0", "ponto"),
    "corrigida": ("Posições corrigidas pelo usuário", "#0057d9", "ponto"),
}


def doc_existe(slug):
    return (CONTRATO / f"{slug}.md").exists()


def link_ficha(c):
    """Link para a página do documento de origem (e a âncora de bloco, se houver)."""
    slug = c["fonte"]
    if not doc_existe(slug):
        return f"fonte: {esc(slug)} (dados em dados/contrato; sem página no site)"
    anc = c.get("ancora") or ""
    alvo = f"#{anc[1:]}" if anc.startswith("^") else (f"#pg{c['pagina']}" if c.get("pagina") else "")
    pg = f"p. {c['pagina']} do PDF &middot; " if c.get("pagina") else ""
    return f'{pg}<a href="../../contrato/{slug}{alvo}" target="_top">{esc(slug)}</a>'


def feat_ponto(lat, lon, camada, props):
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 7), round(lat, 7)]},
            "properties": dict(props, camada=camada)}


def feats_coordenadas_contrato(f2, f4, f7, pontos):
    """Todas as coordenadas escritas no contrato, em duas camadas por classe de precisão."""
    out = []
    for f in f2 + f4 + f7:
        p = f["properties"]
        lon, lat = f["geometry"]["coordinates"]
        pr = p.get("prec")
        if not pr:
            continue
        h = f"<b>{esc(p.get('rotulo') or p['nome'])}</b><br>"
        if p.get("rodovia") and p.get("km"):
            h += f"{esc(p['rodovia'])}, km {esc(p['km'])}<br>"
        elif p.get("rodovia"):
            h += f"Rodovia: {esc(p['rodovia'])}<br>"
        h += (f"Coordenada do contrato: {lat:.7f}, {lon:.7f}<br>Precisão: {esc(pr['txt'])}<br>Origem: contrato<br>"
              + link_pg(p["doc"], p["pagina"]))
        out.append(feat_ponto(lat, lon, "c_alta" if pr["alta"] else "c_baixa",
                              {"rotulo": p.get("rotulo") or p["nome"], "html": h, "raio": 4 if pr["alta"] else 5}))
    for c in pontos:
        pr = c["prec"]
        km = ""
        if c.get("km") is not None:
            km = f"km {fmt(c['km'])}" + (f"–{fmt(c['km_fim'])}" if c.get("km_fim") is not None else "") + "<br>"
        h = (f"<b>{esc(c['id'])}</b><br>{esc(c.get('rotulo') or '')}<br>"
             f"{esc(c['rodovia'] or '')} {km}"
             f"Coordenada do contrato: {c['lat']:.7f}, {c['lon']:.7f}<br>Precisão: {esc(pr['txt'])} (pelo valor gravado)<br>Origem: contrato<br>"
             + link_ficha(c))
        out.append(feat_ponto(c["lat"], c["lon"], "c_alta" if pr["alta"] else "c_baixa",
                              {"rotulo": c["id"], "html": h, "raio": 3 if pr["alta"] else 4}))
    return out


def linha_feature(coords, camada, rotulo, html, **kw):
    return {"type": "Feature", "geometry": {"type": "LineString", "coordinates": coords},
            "properties": dict({"camada": camada, "rotulo": rotulo, "html": html}, **kw)}


def feats_trechos_avaliacao(saida, cals, ruas):
    """Trechos com coordenadas início–fim (rota OSM) e trechos só em km (calculados)."""
    out = []
    mencoes = [m for m in saida["mencoes"] if m["rodovia"] and m["tipo"] == "faixa" and m["desenhar"]]
    grupos = {}
    for m in mencoes:
        grupos.setdefault((m["rodovia"], m["km_ini"], m["km_fim"], bool(m["rota_osm"])), []).append(m)
    for (rod, k1, k2, com_coord), ms in sorted(grupos.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])):
        c = cals[rod]
        m0 = ms[0]
        onde = "; ".join(sorted({link_mencao(m) for m in ms}))
        if com_coord:
            r = m0["rota_osm"]
            sub = c.subtraco_s(r["s_ini_m"], r["s_fim_m"])
            h = (f"<b>{esc(rod)}, km {fmt(k1)} a {fmt(k2)}</b> – trecho com coordenadas de início e fim no contrato<br>"
                 f"Rota OSM entre as duas coordenadas, pela linha da rodovia.<br>"
                 f"Distância contratual: {fmt(r['contratual_km'])} km ({esc(r['contratual_base'])})<br>"
                 f"Distância pela rota OSM: {fmt(r['extensao_m'] / 1000)} km<br>"
                 f"<b>Diferença: {r['dif_m']:+.0f} m ({fmt(r['dif_pct'], 1)}%)</b> [verificar]<br>"
                 f"Início a {r['dist_ini_linha_m']:.0f} m e fim a {r['dist_fim_linha_m']:.0f} m da linha OSM.<br>"
                 f"Origem das coordenadas: contrato ({esc(m0['coord_ini_contrato']['prec']['txt'])}).<br>"
                 f"Mencionado em: {onde}.")
            out.append(linha_feature(sub, "trecho_coord", f"{rod} km {fmt(k1)}–{fmt(k2)}", h, peso=6, opac=.7))
        else:
            sub = c.subtraco(k1, k2)
            mg = m0["margem_trecho_m"]
            ext = m0["extensao_osm_km"]
            h = (f"<b>{esc(rod)}, km {fmt(k1)} a {fmt(k2)}</b> – trecho só em km (sem coordenadas no contrato)<br>"
                 f"Posições calculadas pela calibração <b>[verificar]</b>.<br>"
                 f"Diferença de km: {fmt(k2 - k1)} km; extensão medida no OSM: {fmt(ext)} km<br>")
            decl = next((m["extensao_declarada_km"] for m in ms if m["extensao_declarada_km"] is not None), None)
            if decl is not None:
                h += f"Extensão declarada: {fmt(decl)} km (dif. {ext * 1000 - decl * 1000:+.0f} m)<br>"
            h += (f"<b>Margem de erro: ± {mg:.0f} m</b> (maior das margens das duas pontas)<br>" if mg is not None else "")
            if m0.get("parcial"):
                h += "<i>Trecho parcial: parte do km passa da ponta da linha OSM.</i><br>"
            h += f"Mencionado em: {onde}."
            out.append(linha_feature(sub, "trecho_km", f"{rod} km {fmt(k1)}–{fmt(k2)} (calculado)", h,
                                     peso=4, opac=.55, dash="8 6"))
    return out


def feats_marcas(saida, cals):
    """Marcas só em km: marcador arrastável na posição calculada (ou corrigida) e faixa de incerteza."""
    marcas = {}
    for m in saida["mencoes"]:
        if not m["rodovia"] or not m["desenhar"]:
            continue
        pares = [("ini", m["km_ini"], m["so_km_ini"], m["coord_ini_calculada"], m["correcao_ini"])]
        if m["km_fim"] is not None:
            pares.append(("fim", m["km_fim"], m["so_km_fim"], m["coord_fim_calculada"], m["correcao_fim"]))
        for papel, km, so_km, calc, corr in pares:
            if not (so_km or corr):
                continue
            marcas.setdefault((m["rodovia"], round(km, 3)), {"ms": [], "calc": calc, "corr": corr})["ms"].append((papel, m))
    out = []
    for (rod, km), d in sorted(marcas.items()):
        calc, corr, ms = d["calc"], d["corr"], d["ms"]
        c = cals[rod]
        idm = f"{rod}@{km:.3f}"
        onde = "; ".join(sorted({link_mencao(m) for _, m in ms}))
        papeis = "; ".join(sorted({f"{'início' if p == 'ini' else 'fim'} de {rod} km {fmt(m['km_ini'])}"
                                   + (f"–{fmt(m['km_fim'])}" if m['km_fim'] is not None else "") for p, m in ms}))
        if "lat" not in calc and not corr:
            continue
        if corr:
            lat, lon = corr["lat"], corr["lon"]
            h = (f"<b>{esc(rod)}, km {fmt(km)}</b> – posição <b>corrigida pelo usuário</b><br>"
                 f"lat {lat:.7f}, lon {lon:.7f}<br>Autor: {esc(corr.get('autor') or '-')}; data: {esc(corr.get('data') or '-')}<br>"
                 f"Nota: {esc(corr.get('nota') or '-')}<br>"
                 f"Entra na calibração: {'sim' if corr.get('usar_na_calibracao') else 'não'}<br>")
            if "lat" in calc:
                h += f"Posição calculada era: {calc['lat']:.7f}, {calc['lon']:.7f}<br>"
            h += f"{esc(papeis)}<br>Mencionado em: {onde}."
            out.append(feat_ponto(lat, lon, "corrigida", {"rotulo": f"{rod} km {fmt(km)} (corrigida)", "html": h,
                                                        "arrastavel": True, "idm": idm, "rod": rod, "km": km}))
            continue
        mg = calc.get("margem_m")
        iv = calc.get("intervalo_km")
        h = (f"<b>Marca só em km: {esc(rod)}, km {fmt(km)}</b><br>"
             f"Posição <b>calculada</b> (não é do contrato) [verificar]: {calc['lat']:.7f}, {calc['lon']:.7f}<br>")
        if mg is not None:
            h += (f"<b>Margem de erro: ± {mg:.0f} m</b> – discordância dos controles que cercam o km "
                  f"({fmt(iv[0])} e {fmt(iv[1])}): |distância OSM − 1.000 × diferença de km|"
                  f"{' (extrapolado: par mais próximo)' if calc['modo'] == 'extrapolado' else ''}<br>")
        else:
            h += "Margem de erro: sem dois pontos de controle na rodovia.<br>"
        h += f"{esc(papeis)}<br>Mencionado em: {onde}.<br><i>Arraste o marcador para propor uma correção.</i>"
        out.append(feat_ponto(calc["lat"], calc["lon"], "marca_km",
                              {"rotulo": f"{rod} km {fmt(km)} (calculado" + (f", ± {mg:.0f} m)" if mg is not None else ")"),
                               "html": h, "arrastavel": True, "idm": idm, "rod": rod, "km": km}))
        if mg is not None and mg >= 1:
            s = calc["s_m"]
            sub = c.subtraco_s(s - mg, s + mg)
            if sub:
                out.append(linha_feature(sub, "faixa_incerteza", f"± {mg:.0f} m",
                                         f"<b>Faixa de incerteza</b> de {esc(rod)} km {fmt(km)}: ± {mg:.0f} m ao longo da linha OSM [verificar].",
                                         peso=14, opac=.35, painel="faixas", sem_enquadrar=True))
    return out


def feats_ruas_avaliacao(f2, ruas):
    """Ruas devolvidas com traçado OSM aceito: rota OSM, extensão declarada × medida."""
    out = []
    vistos = set()
    for f in f2:
        p = f["properties"]
        if p["camada"] != "devolvido" or p["nome"] in vistos or p["nome"] not in ruas:
            continue
        vistos.add(p["nome"])
        rua = ruas[p["nome"]]
        rp = rua["properties"]
        osm_m = rp["comprimento_osm_m"]
        decl = p.get("extensao_declarada_km")
        h = f"<b>{esc(p['nome'])}</b> – trecho devolvido ao município, com coordenadas de início e fim no contrato<br>"
        if decl:
            dif = osm_m - decl * 1000
            h += (f"Distância contratual: {fmt(decl)} km (extensão declarada)<br>Distância pela rota OSM: {fmt(osm_m / 1000)} km<br>"
                  f"<b>Diferença: {dif:+.0f} m ({fmt(dif / (decl * 1000) * 100, 1)}%)</b> [verificar]<br>")
        else:
            h += (f"Distância contratual: não declarada (reta entre as coordenadas: {fmt(p['reta_km'])} km)<br>"
                  f"Distância pela rota OSM: {fmt(osm_m / 1000)} km<br>")
        h += (f"{esc(TXT_OSM_RUA)}" + (f"; nome casado em {rp['nome_casado_pct']}% do caminho" if rp.get("nome_casado_pct") is not None else "")
              + f".<br>Origem das coordenadas: contrato ({esc(p['prec']['txt'])}).<br>" + link_pg(p["doc"], p["pagina"]))
        out.append(linha_feature(rua["geometry"]["coordinates"], "trecho_coord", p["nome"], h, peso=5, opac=.8))
    return out


def mapa_avaliacao(saida, cals, f2, f4, f7, pontos, ruas):
    feats = (feats_coordenadas_contrato(f2, f4, f7, pontos) + feats_ruas_avaliacao(f2, ruas)
             + feats_trechos_avaliacao(saida, cals, ruas) + feats_marcas(saida, cals))
    refjs = {rod: c.referencia_js() for rod, c in cals.items() if c.linha is not None}
    extra = ("<small>Marcas roxas (só em km): arraste para propor correção. Clique em qualquer ponto: lat/lon e km calculado. "
             "Faixa roxa translúcida = incerteza (± margem) da posição calculada.</small><br>")
    escreve_mapa("avaliacao-km", "Mapa de avaliação: coordenadas, trechos e marcas em km do contrato", feats,
                 "Reúne todas as coordenadas do contrato (Anexos 2, 4, 7 e fichas/tabelas de dados), os trechos e as marcas só em km. "
                 "Posições pelo km são calculadas (scripts/contrato_km.py) [verificar].",
                 CAM_AVAL, legenda_extra=extra, refjs=refjs)
    return feats


# ---------------------------------------------------------------- página de análise
PAGINA =RAIZ / "mnrn" / "trechos-km-do-contrato.md"
ORDEM_ROD = {"SP-270": 0, "SP-280": 1, "SP-029": 2}
BASE = ("anexo-02-sistema-rodoviario", "anexo-04-estrutura-tarifaria")


def lit(m, n):
    """Texto literal curto para célula de tabela (sem '|' nem marcas de título)."""
    t = re.sub(r"(\s*\|\s*)+", " · ", m["trecho_literal"]).strip(" ·").lstrip("# ")
    return t[:n].replace("|", "/")


def wl(m, rotulo=None):
    """Wikilink para a menção (dentro de tabela: o | do alias vai escapado)."""
    alvo = m["doc"] + ("#" + m["ancora"] if m["ancora"] else "")
    return f"[[{alvo}\\|{rotulo or m['doc_curto'] + ', pg. ' + str(m['pagina'])}]]"


def prec_curto(pr):
    if not pr:
        return "precisão não informada"
    if pr["tipo"] == "GMS":
        return f"GMS, {pr['gms_seg']} casa(s) no segundo (≈{pr['casas']:.1f} casas)".replace(".", ",") + (", alta precisão" if pr["alta"] else ", menor precisão")
    if pr["tipo"] == "corrigida":
        return "corrigida pelo usuário"
    return f"{pr['casas']} casas, " + ("alta precisão" if pr["alta"] else "menor precisão")


def cel_coord(contr, calc, corr=None):
    """Célula de tabela: coordenada, origem e precisão ou margem."""
    partes = []
    if corr:
        partes.append(f"{corr['lat']:.7f}, {corr['lon']:.7f} (corrigida pelo usuário)")
    if contr:
        partes.append(f"{contr['lat']:.7f}, {contr['lon']:.7f} (contrato; {prec_curto(contr.get('prec'))})")
    if not contr and not corr:
        if calc and "lat" in calc:
            mg = f" ± {calc['margem_m']:.0f} m" if calc.get("margem_m") is not None else ""
            partes.append(f"{calc['lat']:.7f}, {calc['lon']:.7f} (calculada{mg}) [verificar]")
        elif calc:
            partes.append("fora da linha OSM (calculada) [verificar]")
    elif calc and "lat" in calc:
        partes.append(f"calculada: {calc['lat']:.7f}, {calc['lon']:.7f} [verificar]")
    return "<br>".join(partes) if partes else "-"


def pagina_md(saida, cals, tabs):
    ms = saida["mencoes"]
    osm = saida["osm"]
    est = saida["estatisticas"]
    corr = saida.get("correcoes", [])
    faixas, pontos, sem_rod = {}, {}, []
    for m in ms:
        if not m["rodovia"]:
            sem_rod.append(m)
        elif m["tipo"] == "faixa":
            faixas.setdefault((m["rodovia"], m["km_ini"], m["km_fim"]), []).append(m)
        else:
            pontos.setdefault((m["rodovia"], m["km_ini"]), []).append(m)
    n_ficha = sum(1 for k, v in pontos.items() if all(x["doc"].startswith(FICHAS_PREF) for x in v))
    com_coord = {k: v for k, v in faixas.items() if v[0]["rota_osm"]}
    so_km = {k: v for k, v in faixas.items() if not v[0]["rota_osm"]}
    margens = []
    for m in ms:
        if m["rodovia"] and m["desenhar"]:
            for so, cc in ((m["so_km_ini"], m["coord_ini_calculada"]), (m.get("so_km_fim"), m["coord_fim_calculada"])):
                if so and cc and cc.get("margem_m") is not None:
                    margens.append(cc["margem_m"])
    mg_max = max(margens) if margens else 0
    mg_med = float(__import__("statistics").median(margens)) if margens else 0
    L = []
    a = L.append
    a("# Trechos em km do contrato sobre o traçado OSM")
    a("")
    a(f"**Resumo**: Levantamento das menções de km de rodovia no texto do contrato e dos documentos ingeridos. "
      f"São {len(faixas)} trechos únicos (faixas de km) e {len(pontos)} pontos únicos em km de SP-270, SP-280 e SP-029. "
      f"A página mostra o km inicial e o final, as coordenadas com a sua precisão, o traçado sobre o OpenStreetMap, a margem de erro das posições calculadas e o link de cada menção.")
    a("")
    a("**Fontes**: Contrato nº 0548/ARTESP/2025 (páginas geradas em `mnrn/contrato/`: [[anexo-02-sistema-rodoviario]], "
      "[[anexo-04-estrutura-tarifaria]], [[anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao]], "
      "[[apendice-i-adequacoes-geometricas]], as fichas do Apêndice A.1 e as tabelas dos Apêndices A.2 e E); traçado de referência: OpenStreetMap "
      f"(© OpenStreetMap contributors, ODbL 1.0; consulta de {osm['data_consulta']}). "
      "Tabelas desta página geradas por `scripts/contrato_mapas.py` (dados em `dados/contrato/trechos-km.json`).")
    a("")
    a("**Última atualização**: 2026-11-26")
    a("")
    a("---")
    a("")
    a("## Método e limites")
    a("")
    a("- **Varredura**: o script lê as páginas de `mnrn/contrato/` (tabelas e texto) e acha faixas (\"km 10,940 ao km 34,065\", \"entre o km X e o km Y\", colunas \"km início\" e \"km fim\") e pontos (\"km 21,820\", \"km 012+000m\").")
    a("- **Rodovia**: vem da célula, da linha ou da mesma oração. Se a rodovia não aparece, a menção fica como \"rodovia não indicada\" e não é desenhada. Se a linha cita duas rodovias antes do km, a menção fica como \"ambígua\" e não é desenhada.")
    a("- **Precisão da coordenada**: conta as casas decimais escritas no contrato (graus decimais) ou a casa dos segundos (GMS). Alta precisão = 7 casas decimais ou mais; GMS com centésimos de segundo equivale a cerca de 5,6 casas. Nos arquivos de dados, a precisão vem do valor gravado (zeros finais não contam).")
    a("- **Heurística**: onde o contrato dá coordenadas, elas têm preferência. Trecho com coordenadas de início e fim: a rota OSM liga as duas coordenadas (pela linha da rodovia; nas ruas, pela rota já calculada) e a página mostra a distância contratual, a distância pela rota e a diferença. O problema está nas marcas só em km, sem coordenada: elas recebem posição calculada e margem de erro.")
    a("- **Traçado OSM**: uma linha contínua por rodovia, montada com as ways OSM `motorway` e `trunk` (sem ramos). Em pista dupla, a linha segue uma só pista: a de sentido igual ao do km crescente. Se só a outra pista forma um caminho contínuo, a linha usa essa pista e é invertida (fonte: dados/contrato/relatorio-calibracao-km.txt).")
    a("- **Km para coordenada**: interpolação linear por partes entre pontos de controle (pontos do contrato com km e coordenada). Fora da faixa dos pontos, 1 km vale 1.000 m a partir do ponto de controle mais próximo.")
    a("- **Ordem dos pontos de controle**: (0) correções do usuário marcadas para a calibração; (1) coordenadas de alta precisão dos Anexos 2 e 4; (2) coordenadas de alta precisão de outras fontes, se a fonte concordar com a base (resíduo mediano e MAD de até 150 m; cada ponto, resíduo de até 300 m); (3) coordenadas de menor precisão, só quando não há ponto de alta precisão a menos de 1 km em km. Todo ponto a mais de 300 m da linha, fora de ordem ou a menos de 50 m (em km) de outro ponto usado é descartado e registrado.")
    a("- **Origem da coordenada**: \"contrato\" é a coordenada escrita no contrato (na mesma linha ou na ficha do ponto). \"calculada\" vem da calibração: é uma estimativa, nunca uma coordenada do contrato, e leva [verificar]. \"corrigida pelo usuário\" vem de `dados/contrato/correcoes-km.json`.")
    a("- O OSM é editado por voluntários e muda a qualquer momento. Nenhum dado externo corrige o contrato (fonte: dados/contrato/geo/README.md).")
    a("")
    a("## Margem de erro das posições calculadas")
    a("")
    a("Uma marca só em km não tem coordenada. A posição calculada herda a discordância dos dois pontos de controle que cercam o km:")
    a("")
    a("**margem (m) = | distância OSM entre os dois controles − 1.000 × diferença de km entre eles |**")
    a("")
    a("- Se o contrato diz que os dois controles distam 3,980 km e a linha OSM mede 3.981 m entre eles, a margem é de 1 m.")
    a("- Se a linha OSM mede 4.559 m para 3,565 km, a margem é de 994 m: a régua estica ou encolhe, e o km calculado pode errar até esse valor.")
    a("- Fora da faixa dos controles (extrapolação), a margem é a do par de controles mais próximo.")
    a("- Num trecho só em km, a margem do trecho é a maior das margens das duas pontas.")
    a(f"- Nas marcas só em km desta página: margem máxima de {mg_max:.0f} m e mediana de {mg_med:.0f} m ({len(margens)} posições) [verificar].")
    a("- No mapa, a faixa roxa translúcida sobre a linha OSM mostra a posição calculada ± a margem.")
    a("")
    a("## Mapa de avaliação")
    a("")
    a("Este mapa reúne, ao mesmo tempo, todas as coordenadas do contrato (por classe de precisão), os trechos com coordenadas de início e fim (rota OSM), os trechos e as marcas só em km (posições calculadas, com faixa de incerteza), o traçado OSM (ligado) e o traçado do DER-SP (desligado). Use o controle de camadas para ligar e desligar cada grupo.")
    a("")
    a('<iframe src="assets/contrato/mapas/avaliacao-km.htm" width="100%" height="700px" frameborder="0"></iframe>')
    a("")
    a("*Legenda*: verde = coordenadas do contrato com 7 casas decimais ou mais; laranja = menos de 7 casas; vermelho = trecho com coordenadas de início e fim (rota OSM); roxo = marca só em km, calculada (losango arrastável), trecho só em km (tracejado) e faixa de incerteza (translúcida); azul = posição corrigida pelo usuário; cinza = traçado OSM (© OpenStreetMap contributors, ODbL). Posições pelo km são calculadas [verificar].")
    a("")
    a("## Como corrigir uma posição")
    a("")
    a("1. Abra o mapa de avaliação acima.")
    a("2. Ligue a camada \"Marcas só em km\" no controle de camadas.")
    a("3. Arraste a marca roxa até a posição correta. Use o zoom para ajustar.")
    a("4. Leia o painel \"Posição proposta\": ele mostra lat e lon com 7 casas e o trecho JSON.")
    a("5. Clique em \"copiar\".")
    a("6. Abra o arquivo `dados/contrato/correcoes-km.json`.")
    a("7. Cole o trecho JSON dentro da lista, entre os colchetes, separado dos outros por vírgula.")
    a("8. Preencha `autor` e `nota`.")
    a("9. Troque `usar_na_calibracao` para `true` se a posição deve ajustar a régua km-coordenada. Mantenha `false` para só mostrar a posição.")
    a("10. Rode `uv run python -X utf8 scripts/contrato_mapas.py`.")
    a("11. Recarregue o mapa. A posição passa a ter a origem \"corrigida pelo usuário\" (marcador azul).")
    a("")
    a("Formato de cada correção (campos): `id` (rodovia@km, como \"SP-280@16.655\"), `rodovia`, `km`, `lat`, `lon`, `autor`, `data` (AAAA-MM-DD), `nota`, `usar_na_calibracao` (true ou false). A correção vale para toda menção da mesma rodovia e do mesmo km.")
    a("")
    if corr:
        a("Correções registradas:")
        a("")
        a("| Rodovia | Km | Lat | Lon | Autor | Data | Nota | Entra na calibração |")
        a("|---|---:|---:|---:|---|---|---|---|")
        for c in corr:
            a(f"| {c['rodovia']} | {fmt(c['km'])} | {c['lat']:.7f} | {c['lon']:.7f} | {c.get('autor') or '-'} | {c.get('data') or '-'} | {c.get('nota') or '-'} | {'sim' if c['usar_na_calibracao'] else 'não'} |")
        a("")
    else:
        a("Nenhuma correção registrada até agora (`dados/contrato/correcoes-km.json` está com a lista vazia).")
        a("")
    a("## Trechos com coordenadas de início e fim")
    a("")
    a("Rota OSM entre as duas coordenadas do contrato. \"Distância contratual\" é a extensão declarada ou, sem ela, a diferença de km. A diferença é a rota OSM menos a distância contratual [verificar].")
    a("")
    a("| Rodovia | Km inicial | Km final | Coordenada inicial (origem; precisão) | Coordenada final (origem; precisão) | Distância contratual (km) | Rota OSM (km) | Diferença (m; %) | Onde é mencionado |")
    a("|---|---:|---:|---|---|---:|---:|---:|---|")
    for (rod, k1, k2), grp in sorted(com_coord.items(), key=lambda kv: (ORDEM_ROD[kv[0][0]], kv[0][1], kv[0][2])):
        g = grp[0]
        r = g["rota_osm"]
        onde = "; ".join(dict.fromkeys(wl(m) + (f" ({m['rotulo']})" if m["rotulo"] else "") for m in grp))
        a(f"| {rod} | {fmt(k1)} | {fmt(k2)} | {cel_coord(g['coord_ini_contrato'], g['coord_ini_calculada'], g['correcao_ini'])} "
          f"| {cel_coord(g['coord_fim_contrato'], g['coord_fim_calculada'], g['correcao_fim'])} | {fmt(r['contratual_km'])} ({r['contratual_base']}) "
          f"| {fmt(r['extensao_m'] / 1000)} | {r['dif_m']:+.0f} m; {fmt(r['dif_pct'], 1)}% | {onde} |")
    a("")
    a("As ruas dos trechos devolvidos aos municípios (Anexo 2, seção 6) também têm coordenadas de início e fim; a rota OSM delas e a diferença para a extensão declarada estão nos popups do mapa de avaliação.")
    a("")
    a("## Trechos só em km")
    a("")
    a("Sem coordenada no contrato para uma ou para as duas pontas. A margem do trecho é a maior das margens das pontas calculadas. \"Medida no OSM\" é a extensão ao longo da linha OSM [verificar].")
    a("")
    a("| Rodovia | Km inicial | Km final | Coordenada inicial (origem) | Coordenada final (origem) | Extensão declarada (km) | Medida no OSM (km) | Margem do trecho (± m) | Onde é mencionado |")
    a("|---|---:|---:|---|---|---:|---:|---:|---|")
    for (rod, k1, k2), grp in sorted(so_km.items(), key=lambda kv: (ORDEM_ROD[kv[0][0]], kv[0][1], kv[0][2])):
        g = grp[0]
        decl = next((m["extensao_declarada_km"] for m in grp if m["extensao_declarada_km"] is not None), None)
        ext = g["extensao_osm_km"]
        obs = " (parcial)" if any(m.get("parcial") for m in grp) else ""
        mg = g["margem_trecho_m"]
        onde = "; ".join(dict.fromkeys(wl(m) + (f" ({m['rotulo']})" if m["rotulo"] else "") for m in grp))
        a(f"| {rod} | {fmt(k1)} | {fmt(k2)} | {cel_coord(g['coord_ini_contrato'], g['coord_ini_calculada'], g['correcao_ini'])} "
          f"| {cel_coord(g['coord_fim_contrato'], g['coord_fim_calculada'], g['correcao_fim'])} "
          f"| {fmt(decl) if decl is not None else '-'} | {fmt(ext) + obs if ext is not None else '-'} | {('± ' + format(mg, '.0f')) if mg is not None else '-'} | {onde} |")
    a("")
    a("(fonte: documentos do contrato nas páginas indicadas; calibração em dados/contrato/relatorio-calibracao-km.txt)")
    a("")
    a("### Faixas sem rodovia resolvida (não desenhadas)")
    a("")
    a("| Onde | Texto literal | Motivo |")
    a("|---|---|---|")
    for m in [m for m in sem_rod if m["tipo"] == "faixa"]:
        a(f"| {wl(m)} | {lit(m, 110)} | {m.get('motivo', '')} |")
    a("")
    a("## Menções pontuais em km")
    a("")
    a(f"Abaixo estão {len(pontos) - n_ficha} pontos únicos fora das fichas. Os outros {n_ficha} pontos estão nas fichas e tabelas de dados (Apêndices A.1, A.2 e E); o resumo deles vem depois. A lista completa está em `dados/contrato/trechos-km.json`.")
    a("")
    a("| Rodovia | Km | Coordenada (origem; precisão ou margem) | Onde é mencionado |")
    a("|---|---:|---|---|")
    for (rod, km), grp in sorted(pontos.items(), key=lambda kv: (ORDEM_ROD[kv[0][0]], kv[0][1])):
        if all(x["doc"].startswith(FICHAS_PREF) for x in grp):
            continue
        g = next((x for x in grp if x["coord_ini_contrato"] or x["correcao_ini"]), grp[0])
        onde = "; ".join(dict.fromkeys(wl(m) + (f" ({m['rotulo']})" if m["rotulo"] else "") for m in grp))
        a(f"| {rod} | {fmt(km)} | {cel_coord(g['coord_ini_contrato'], g['coord_ini_calculada'], g['correcao_ini'])} | {onde} |")
    a("")
    a("### Menções pontuais sem rodovia resolvida (não desenhadas)")
    a("")
    a("| Onde | Km | Texto literal | Motivo |")
    a("|---|---:|---|---|")
    for m in [m for m in sem_rod if m["tipo"] == "ponto" and not m["doc"].startswith(FICHAS_PREF)]:
        a(f"| {wl(m)} | {fmt(m['km_ini'])} | {lit(m, 100)} | {m.get('motivo', '')} |")
    a("")
    a("### Fichas e tabelas de dados (Apêndices A.1, A.2 e E)")
    a("")
    a("| Documento | Menções com rodovia | Menções sem rodovia |")
    a("|---|---:|---:|")
    for d in sorted({m["doc"] for m in ms if m["doc"].startswith(FICHAS_PREF)}):
        a(f"| [[{d}]] | {sum(1 for m in ms if m['doc'] == d and m['rodovia'])} | {sum(1 for m in ms if m['doc'] == d and not m['rodovia'])} |")
    a("")
    a("(fonte: páginas geradas dos apêndices; os pontos dos Apêndices A.2 e E vêm dos arquivos de dados em `dados/contrato/tabelas/`)")
    a("")
    a("## Precisão e calibração")
    a("")
    a("| Rodovia | Pontos do contrato com km e coordenada | Com alta precisão (≥ 7 casas) | Controles usados | Pares consecutivos | Pares em atenção | Discordância máxima (m) | Discordância mediana (m) |")
    a("|---|---:|---:|---:|---:|---:|---:|---:|")
    for rod, e in est.items():
        a(f"| {rod} | {e['controles']} | {e['alta_precisao']} | {e['usados']} | {e['pares']} | {e['pares_atencao']} | {e['margem_max_m']:.0f} | {e['margem_mediana_m']:.1f} |")
    a("")
    for rod in cals:
        cd = saida["calibracao"][rod]
        a(f"### {rod}")
        a("")
        a(f"- Linha OSM: {fmt(cd['comprimento_m'] / 1000)} km. Critério: {cd['criterio']}.")
        usados = [p for p in cd["controles"] if p["usado"]]
        a(f"- Pontos de controle: {len(cd['controles'])} no total; {len(usados)} usados; {len(cd['controles']) - len(usados)} descartados.")
        a("")
        if cd["grupos_secundarios"]:
            a("| Fonte e classe de precisão | Pontos a até 300 m da linha | Resíduo mediano (m) | MAD (m) | Fonte admitida | Pontos usados |")
            a("|---|---:|---:|---:|---|---:|")
            for f, g in cd["grupos_secundarios"].items():
                a(f"| {f.replace(' | ', ' – ')} | {g['n']} | {g['mediana_m']:+.0f} | {g['mad_m']:.0f} | {'sim' if g['admitida'] else 'não'}{'' if g['teste_de_residuo'] else ' (base, sem teste)'} | {g['usados']} |")
            a("")
        a("Pontos de controle dos Anexos 2 e 4 e descartes:")
        a("")
        a("| Ponto | Km declarado | Posição na linha (m) | Distância à linha (m) | Precisão | Situação |")
        a("|---|---:|---:|---:|---|---|")
        for p in cd["controles"]:
            if p["fonte"] not in BASE:
                continue
            sit = (f"usado ({p['classe_uso']})" if p["usado"] else f"descartado: {p['motivo']}")
            a(f"| {p['id']} | {fmt(p['km'])} | {p['s_m']:.0f} | {p['dist_m']:.0f} | {prec_curto(p['prec'])} | {sit} |")
        a("")
        a("Pares consecutivos de controles usados em que um dos pontos é dos Anexos 2 e 4 (a lista completa está no relatório):")
        a("")
        a("| De (km) | Até (km) | Diferença de km | Distância no OSM (m) | Razão | Discordância (m; %) |")
        a("|---:|---:|---:|---:|---:|---:|")
        for pr in cd["pares"]:
            if pr["de_id"].startswith(("A2 ", "A4 ")) or pr["para_id"].startswith(("A2 ", "A4 ")):
                a(f"| {fmt(pr['km_de'])} | {fmt(pr['km_para'])} | {fmt(pr['delta_km'])} | {pr['delta_s_m']:.0f} | {fmt(pr['razao'])} | {pr['discordancia_m']:.0f}; {pr['discordancia_pct'] * 100:.1f}% |")
        a("")
        a("(fonte: dados/contrato/relatorio-calibracao-km.txt; Anexos 2 e 4 do contrato; OSM)")
        a("")
    a("## Pontos de atenção ou lacunas")
    a("")
    a("**Pares consecutivos de controles em que a diferença de km e a distância OSM diferem em mais de 10% ou mais de 300 m** [verificar]:")
    a("")
    a("| Rodovia | De (km) | Até (km) | Pontos | Diferença de km (m) | Distância OSM (m) | Discordância (m; %) |")
    a("|---|---:|---:|---|---:|---:|---:|")
    n_at = 0
    for rod in cals:
        for pr in saida["calibracao"][rod]["pares"]:
            if pr["atencao"]:
                n_at += 1
                a(f"| {rod} | {fmt(pr['km_de'])} | {fmt(pr['km_para'])} | {pr['de_id']} → {pr['para_id']} | {pr['delta_km'] * 1000:.0f} | {pr['delta_s_m']:.0f} | {pr['discordancia_m']:.0f}; {pr['discordancia_pct'] * 100:.1f}% |")
    a("")
    a(f"São {n_at} pares. Pares com menos de 150 m entre os pontos podem acusar mais de 10% só por ruído de 10 a 70 m na coordenada.")
    a("")
    cs = {p["id"]: p for p in saida["calibracao"]["SP-280"]["controles"]}
    p8, p9 = cs.get("A4 Pórtico P08"), cs.get("A4 Pórtico P09")
    if p8 and p9 and p8["usado"] and p9["usado"]:
        import math as _m
        reta = haversine(p8["lat"], p8["lon"], p9["lat"], p9["lon"])
        a(f"- **Conferência SP-280, P08 × P09**: o contrato dá km {fmt(p8['km'])} e km {fmt(p9['km'])} (diferença de {fmt(p9['km'] - p8['km'])} km). "
          f"As coordenadas ficam a {fmt(reta)} km em linha reta e a {fmt((p9['s_m'] - p8['s_m']) / 1000)} km pela linha OSM, "
          f"uma discordância de {abs(p9['s_m'] - p8['s_m'] - 1000 * (p9['km'] - p8['km'])):.0f} m. Esse par não é discordante (fonte: Anexo 4, pg. 2; OSM) [verificar].")
    for rod in cals:
        cd = saida["calibracao"][rod]
        for f, g in cd["grupos_secundarios"].items():
            if not g["admitida"]:
                a(f"- **{rod}, {f.replace(' | ', ' – ')}**: {g['n']} pontos têm resíduo mediano de {g['mediana_m']:+.0f} m (MAD {g['mad_m']:.0f} m) em relação à calibração da base. A fonte não entrou na calibração. As fontes consultadas não explicam a causa [verificar].")
        for p in cd["controles"]:
            if p["fonte"] in BASE and not p["usado"]:
                a(f"- **{rod}, {p['id']}** (km {fmt(p['km'])}): descartado da calibração ({p['motivo']}) [verificar].")
    a("- Trechos que passam da ponta da linha OSM aparecem como parciais (por exemplo, o início da SP-280 e o fim da faixa do Apêndice I na SP-029) [verificar].")
    a("- Esta página não explica a causa de nenhuma diferença. Veja também [[quilometragem-contrato-e-der]], que compara o km do contrato com o DER-SP.")
    a("")
    a("## Mapas junto das tabelas")
    a("")
    a("O conversor põe um mapa logo depois de cada tabela com faixas de km:")
    a("")
    for t in tabs:
        if t["tabela_id"] == "anexo-07-bases-pmrv":
            continue
        a(f"- [[{t['slug']}#^pg{t['pagina']}|{FONTE.get(t['slug'], t['slug'])}, pg. {t['pagina']}]]: `{t['htm']}`")
    a("")
    a("## Páginas relacionadas")
    a("")
    a("- [[quilometragem-contrato-e-der]]")
    a("- [[contrato-concessao-nova-raposo]]")
    a("- [[anexo-02-sistema-rodoviario]]")
    a("- [[anexo-04-estrutura-tarifaria]]")
    a("- [[apendice-i-adequacoes-geometricas]]")
    a("")
    PAGINA.write_text("\n".join(L), encoding="utf-8")
    return {"margem_max": mg_max, "margem_mediana": mg_med, "n_marcas": len(margens), "pares_atencao": n_at}


# ---------------------------------------------------------------- principal
def main():
    log("RELATÓRIO DOS MAPAS DE COORDENADAS (gerado por scripts/contrato_mapas.py)")
    log()
    log("== Anexo 2 ==")
    f2 = anexo2()
    log()
    log("== Anexo 4 ==")
    f4 = anexo4()
    log()
    log("== Anexo 7: bases da Polícia Militar Rodoviária ==")
    f7, pag7 = anexo7_pm()
    log()
    log("== Contagem por camada (feições de pontos) ==")
    for nome, fs in (("Anexo 2", f2), ("Anexo 4", f4), ("Anexo 7", f7)):
        for cam in CAMADAS:
            sub = [f for f in fs if f["properties"]["camada"] == cam]
            if sub:
                log(f"{nome} / {cam}: {len(sub)} pontos")
    alertas = [f for f in f2 + f4 + f7 if "alerta" in f["properties"]]
    log()
    log(f"== Alertas de coordenada fora da caixa (lat {LAT_MIN} a {LAT_MAX}, lon {LON_MIN} a {LON_MAX}) ==")
    if not alertas:
        log("Nenhum.")
    for f in alertas:
        log(f"{f['properties']['rotulo']}: {f['properties']['alerta']}")

    escreve_geojson(SLUG2, f2)
    escreve_geojson(SLUG4, f4)
    if f7:
        escreve_geojson("anexo-07-bases-pmrv", f7)

    # km -> coordenada e levantamento de trechos (lê os GeoJSON acima)
    saida, cals = ckm.executa()
    log()
    log("== Mapas com o contrato sobre o traçado OSM ==")
    m2 = monta_contrato(f2)
    m4 = monta_contrato(f4)
    n_osm = sum(1 for f in m2 if f["properties"]["camada"] == "devolvido_osm")
    n_dev = len({f["properties"]["nome"] for f in f2 if f["properties"]["camada"] == "devolvido"})
    log(f"Trechos devolvidos: {n_dev} nomes; {n_osm} com traçado OSM aceito; {n_dev - n_osm} só com início e fim")
    escreve_mapa(SLUG2, "Anexo 2 – trechos do sistema rodoviário e trechos devolvidos aos municípios", m2,
                 fontes_contrato(f2, [SLUG2]), CAMADAS)
    escreve_mapa(SLUG4, "Anexo 4 – pórticos do Sistema Automático Livre", m4, fontes_contrato(f4, [SLUG4]), CAMADAS)
    escreve_mapa("contrato-visao-geral", "Contrato 0548/ARTESP/2025 – visão geral das coordenadas", m2 + m4,
                 fontes_contrato(f2 + f4, [SLUG2, SLUG4]), CAMADAS)
    if f7:
        escreve_mapa("anexo-07-bases-pmrv", "Anexo 7, item 3.2.1 ii – bases da Polícia Militar Rodoviária", f7,
                     fontes_contrato(f7, [SLUG7]) + " (coordenadas em texto na tabela)", CAMADAS, ext=("der", "osm"))
    antigo = MAPAS / "trechos-km.htm"
    if antigo.exists():
        antigo.unlink()   # substituído por avaliacao-km.htm
    feats_t = mapa_avaliacao(saida, cals, f2, f4, f7, ckm.pontos_do_contrato_todos(), ruas_aceitas())
    tabs = mapas_por_tabela(saida, cals)
    if f7:
        tabs.append({"slug": SLUG7, "contem": ["Município", "Instalação", "Intervenção"], "htm": "anexo-07-bases-pmrv.htm",
                     "pagina": pag7, "tabela_id": "anexo-07-bases-pmrv",
                     "legenda": "Mapa das bases da Polícia Militar Rodoviária, nas coordenadas em texto desta tabela (do contrato). "
                                "A camada OSM de referência está ligada; a do DER-SP, desligada."})
    resumo_pagina = pagina_md(saida, cals, tabs)
    log(f"Página: margem máxima {resumo_pagina['margem_max']:.0f} m, mediana {resumo_pagina['margem_mediana']:.0f} m em {resumo_pagina['n_marcas']} posições; pares em atenção: {resumo_pagina['pares_atencao']}")
    MAPAS_TABELAS.write_text(json.dumps(tabs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    log()
    log(f"Mapa trechos-km: {len(feats_t)} feições; mapas-tabelas.json: {len(tabs)} entradas")
    log(f"Menções de km: {len(saida['mencoes'])}; faixas únicas: {saida['n_trechos_unicos']}; pontos únicos: {saida['n_pontos_unicos']}")
    log("Calibração e menções: veja dados/contrato/relatorio-calibracao-km.txt e dados/contrato/trechos-km.json")
    RELATORIO.write_text("\n".join(relatorio) + "\n", encoding="utf-8")
    print("\n".join(relatorio[-14:]))


if __name__ == "__main__":
    main()
