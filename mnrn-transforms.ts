import { readFileSync } from "fs"
import path from "path"
import { QuartzTransformerPluginInstance } from "./quartz/plugins/types"

/**
 * Ajustes de renderização do site MNRN. Rodam só no build do Quartz;
 * os arquivos em mnrn/ não mudam (os agentes continuam usando os caminhos raw/).
 *
 * 1. Escapa o "$" de moedas (R$, US$). O plugin obsidian-flavored-markdown ativa
 *    sempre a sintaxe de matemática $...$, e dois "R$" na mesma linha viravam fórmula.
 * 2. Remove o prefixo da pasta local "raw/" (e subpastas, como "fila/") das
 *    referências a fontes, porque essa pasta não existe no site.
 *
 * 3. Nas páginas com `termos_do_contrato: true` no frontmatter (as páginas geradas
 *    de mnrn/contrato/), liga cada termo definido do contrato à sua definição no
 *    Anexo 16. Faz o mesmo com as abreviaturas do Anexo 16 (CCO, DER, SGA...).
 *    Termos e abreviaturas vêm de dados/contrato/termos.json (gerado por
 *    scripts/contrato_para_md.py). O .md não muda: só o HTML ganha os links.
 *    Pula títulos, links, código, negrito e âncoras de bloco. Casa o termo mais
 *    longo primeiro (PRAZO DA CONCESSÃO antes de CONCESSÃO) e aceita o plural (S/ES).
 *
 * 4. Âncoras de bloco logo depois de um link recebem um word joiner (ver o laço abaixo).
 *
 * 5. Botão "← Voltar" e retorno à posição de leitura (externalResources, no fim do arquivo).
 *    O SPA do Quartz volta à página anterior, mas não à rolagem. O script guarda o scrollY
 *    no history.state antes de cada clique em link interno, restaura a posição no popstate
 *    e mostra um botão fixo que chama history.back(). Estilo em quartz/styles/custom.scss.
 *
 * Blocos de código cercados (``` ou ~~~, como os diagramas Mermaid) e o
 * frontmatter YAML ficam intactos.
 */

const FENCE = /^\s{0,3}(`{3,}|~{3,})/
const INLINE_CODE = /(`[^`]*`)/
const CURRENCY_DOLLAR = /(?<=[A-Z])\$/g
const RAW_PREFIX = /(^|[\s(`"'[])raw\/(?:[^/\s`]+\/)*/g

const TERMOS_JSON = path.join(process.cwd(), "dados", "contrato", "termos.json")
const MARCA_TERMOS = /^termos_do_contrato:\s*true\s*$/m
// trechos que não recebem link de termo: wikilinks, links, código, negrito, HTML, URLs, âncora de bloco
const PROTEGIDO =
  /(\[\[[^\]]*\]\]|\[[^\]]*\]\([^)]*\)|`[^`]*`|\*\*[^*]+\*\*|<[^>]+>|https?:\/\/\S+|\s\^[A-Za-z0-9-]+$)/

type Termos = { regex: RegExp; mapa: Map<string, string> }
let termos: Termos | null | undefined

function carregarTermos(): Termos | null {
  if (termos !== undefined) return termos
  try {
    const dados = JSON.parse(readFileSync(TERMOS_JSON, "utf8"))
    // abreviaturas primeiro, termos depois: em chave repetida (LI, LO, LP...) o termo vence
    const mapa = new Map<string, string>([
      ...Object.entries<string>(dados.abreviaturas ?? {}),
      ...Object.entries<string>(dados.termos ?? {}),
    ])
    if (mapa.size === 0) return (termos = null)
    const chaves = [...mapa.keys()]
      .sort((a, b) => b.length - a.length)
      .map((k) => k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
    const regex = new RegExp(
      `(?<![\\p{L}\\p{N}_])(${chaves.join("|")})((?:E?S)?)(?![\\p{L}\\p{N}_])`,
      "gu",
    )
    termos = { regex, mapa }
  } catch {
    termos = null
  }
  return termos
}

function linkarTermos(line: string, t: Termos): string {
  if (/^\s*(#|!\[|\|?\s*-{3})/.test(line)) return line
  // em linha de tabela o "|" do alias precisa de escape (\|), senão divide a célula
  const barra = line.startsWith("|") ? "\\" : ""
  return line
    .split(PROTEGIDO)
    .map((part, i) =>
      i % 2 === 1
        ? part
        : part.replace(t.regex, (m, termo: string) => {
            const alvo = t.mapa.get(termo)
            return alvo ? `[[${alvo}${barra}|${m}]]` : m
          }),
    )
    .join("")
}

function escapeCurrency(line: string): string {
  return line
    .split(INLINE_CODE)
    .map((part, i) => (i % 2 === 1 ? part : part.replace(CURRENCY_DOLLAR, () => "\\$")))
    .join("")
}

export function transformMnrnSource(src: string): string {
  const lines = src.split("\n")
  let start = 0
  let comTermos: Termos | null = null
  if (lines[0]?.trim() === "---") {
    const end = lines.findIndex((line, idx) => idx > 0 && line.trim() === "---")
    if (end > 0) {
      start = end + 1
      if (MARCA_TERMOS.test(lines.slice(1, end).join("\n"))) comTermos = carregarTermos()
    }
  }

  let fence: string | null = null
  for (let i = start; i < lines.length; i++) {
    const match = lines[i].match(FENCE)
    if (fence) {
      if (match && match[1][0] === fence[0] && match[1].length >= fence.length) fence = null
      continue
    }
    if (match) {
      fence = match[1]
      continue
    }
    lines[i] = escapeCurrency(lines[i]).replace(RAW_PREFIX, "$1")
    if (comTermos) lines[i] = linkarTermos(lines[i], comTermos)
    // "...[[link]] ^id": sem texto entre o link e a âncora, o Quartz põe o id no parágrafo
    // anterior. Um word joiner (U+2060, invisível) mantém a âncora no parágrafo certo.
    lines[i] = lines[i].replace(/([\])*_`])( \^[A-Za-z0-9-]+)(\r?)$/, "$1\u2060$2$3")
  }
  return lines.join("\n")
}

// Script do botão "Voltar" (JS puro, inline). Idempotente: o guard evita rodar duas vezes.
const SCRIPT_VOLTAR = `
(function () {
  if (window.__mnrnVoltar) return;
  window.__mnrnVoltar = true;

  // Rolagem manual: o navegador não restaura sozinho; este script restaura.
  try { history.scrollRestoration = "manual"; } catch (e) {}

  var congelado = false;  // true durante a volta: ignora scroll da página antiga
  var timerScroll = null;
  var timerCongelar = null;

  function estado() {
    var s = history.state;
    return s && typeof s === "object" ? s : {};
  }
  function profundidade() { return estado().mnrnDepth || 0; }
  function gravar(campos) {
    var novo = Object.assign({}, estado(), campos);
    history.replaceState(novo, "", location.href);
  }

  // O SPA do Quartz chama pushState({}) e apagaria a profundidade.
  // Este wrapper soma 1 à profundidade da entrada atual em todo pushState.
  var pushOriginal = history.pushState;
  history.pushState = function (st, titulo, url) {
    var base = st && typeof st === "object" ? st : {};
    var novo = Object.assign({}, base, { mnrnDepth: profundidade() + 1 });
    return pushOriginal.call(this, novo, titulo, url);
  };

  // Entrada inicial desta aba: profundidade 0 (sem página anterior do site).
  if (estado().mnrnDepth === undefined) gravar({ mnrnDepth: 0 });

  // Cria o botão (de novo, se o micromorph removeu) e ajusta a visibilidade.
  function garantirBotao() {
    var b = document.getElementById("mnrn-voltar");
    if (!b) {
      b = document.createElement("button");
      b.type = "button";
      b.id = "mnrn-voltar";
      b.className = "mnrn-voltar";
      b.title = "Voltar ao ponto onde você estava";
      b.setAttribute("aria-label", "Voltar ao ponto onde você estava");
      b.textContent = "\\u2190 Voltar";
      b.addEventListener("click", function () { history.back(); });
      document.body.appendChild(b);
    }
    b.hidden = profundidade() <= 0;
  }

  // Antes de sair por link interno: guarda a posição exata (fase de captura).
  window.addEventListener("click", function (ev) {
    if (ev.defaultPrevented || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.button !== 0) return;
    var alvo = ev.target;
    var a = alvo && alvo.closest ? alvo.closest("a") : null;
    if (!a || !a.href || a.target === "_blank" || a.hasAttribute("download")) return;
    var u;
    try { u = new URL(a.href); } catch (e) { return; }
    if (u.origin !== location.origin) return;
    gravar({ mnrnScroll: window.scrollY });
  }, true);

  // Guarda a rolagem também sem clique (ex.: o leitor usa o voltar do navegador).
  window.addEventListener("scroll", function () {
    if (congelado) return;
    clearTimeout(timerScroll);
    timerScroll = setTimeout(function () {
      if (!congelado) gravar({ mnrnScroll: window.scrollY });
    }, 150);
  }, { passive: true });

  function irPara(y) {
    window.scrollTo({ top: y, left: 0, behavior: "instant" });
  }

  var caminhoAtual = location.pathname;
  var restauracao = null;  // posição pendente após o popstate

  function descongelar() {
    clearTimeout(timerCongelar);
    timerCongelar = setTimeout(function () { congelado = false; restauracao = null; }, 300);
  }

  window.addEventListener("popstate", function (ev) {
    congelado = true;
    clearTimeout(timerScroll);
    var st = ev.state && typeof ev.state === "object" ? ev.state : {};
    restauracao = typeof st.mnrnScroll === "number" ? st.mnrnScroll : 0;
    var mesmaPagina = location.pathname === caminhoAtual;
    caminhoAtual = location.pathname;
    garantirBotao();
    if (mesmaPagina) irPara(restauracao);
    // Reserva: se o SPA não navegar (ex.: navegação em curso), solta o congelamento.
    clearTimeout(timerCongelar);
    timerCongelar = setTimeout(function () { congelado = false; restauracao = null; }, 4000);
  });

  document.addEventListener("nav", function () {
    caminhoAtual = location.pathname;
    garantirBotao();
    if (restauracao !== null) {
      var y = restauracao;
      irPara(y);
      requestAnimationFrame(function () { irPara(y); });
      setTimeout(function () { irPara(y); }, 120);
      descongelar();
    }
  });

  // Carga direta ou recarga: restaura a posição guardada, se houver.
  try {
    var nav = performance.getEntriesByType("navigation")[0];
    var y0 = estado().mnrnScroll;
    if (nav && (nav.type === "reload" || nav.type === "back_forward") && typeof y0 === "number" && y0 > 0 && !location.hash) {
      window.addEventListener("load", function () { irPara(y0); });
    }
  } catch (e) {}

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", garantirBotao);
  } else {
    garantirBotao();
  }
})();
`

export const MnrnSiteTransforms: QuartzTransformerPluginInstance = {
  name: "MnrnSiteTransforms",
  textTransform: (_ctx, src) => transformMnrnSource(src),
  externalResources: () => ({
    js: [
      {
        loadTime: "afterDOMReady",
        contentType: "inline",
        spaPreserve: true,
        script: SCRIPT_VOLTAR,
      },
    ],
  }),
}
