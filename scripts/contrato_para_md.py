"""Converte os PDFs do Contrato nº 0548/ARTESP/2025 (zip em raw/) em páginas Markdown.

As páginas de mnrn/contrato/ são saída deste script. Não edite essas páginas à mão:
corrija o script e gere de novo. Plano: plano_contrato_integral.md.

Uso:
    uv run python -X utf8 scripts/contrato_para_md.py --criar-fontes   # só na 1ª vez
    uv run python -X utf8 scripts/contrato_para_md.py contrato anexo-16
    uv run python -X utf8 scripts/contrato_para_md.py contrato --debug 9,10
"""
from __future__ import annotations

import argparse
import collections
import csv
import dataclasses
import difflib
import json
import re
import statistics
import sys
import tomllib
import unicodedata
import zipfile
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).parent))
from extrair_txt import fix_cp850  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
ZIP = RAIZ / "raw" / "Lote 34 - Ecovias Raposo-Castelo.zip"
PASTA_ZIP = "Lote 34 - Contrato, Anexos e Apêndices/"
SAIDA_MD = RAIZ / "mnrn" / "contrato"
ASSETS = RAIZ / "mnrn" / "assets" / "contrato"
LEGENDA_MAPA_ANEXO = ("Mapa interativo das coordenadas deste anexo. Trechos devolvidos aos municípios usam o traçado do "
                      "OpenStreetMap (ODbL) quando a rota calculada é aceita; sem traçado aceito, o mapa mostra só início e "
                      "fim. As camadas de referência (OSM ligada, DER-SP desligada) têm a fonte indicada e não corrigem o contrato.")
DADOS = RAIZ / "dados" / "contrato"
FONTES = DADOS / "fontes.toml"
CKAN_CONJUNTO = "https://dadosabertos.artesp.sp.gov.br/dataset/editais-e-contratos-de-concessoes-rodoviarias"
CKAN_RECURSO = "Ecovias Raposo Castello - Contrato, anexos e apêndices (RAR)"

# Configuração por documento. Etapa 1 (piloto): contrato e Anexo 16 (alvo dos termos).
DOCS: dict[str, dict] = {
    "contrato": {
        "arquivo": "Contrato nº 0548-ARTESP-2025.pdf",
        "slug": "contrato-0548-artesp-2025",
        "titulo": "Contrato nº 0548/ARTESP/2025 – texto integral",
        "tipo": "contrato",
        "resumo": "Texto integral do contrato de concessão do Lote Nova Raposo (SP-270, SP-280 e SP-029), "
                  "assinado em 14/03/2025 entre o Estado de São Paulo e a Concessionária Ecovias Raposo-Castelo S.A.",
        "tabelas_ignorar": {114},
        "imagens_paginas": {118, 119},
    },
    "anexo-16": {
        "arquivo": "Anexo 16 - Glossário.pdf",
        "slug": "anexo-16-glossario",
        "titulo": "Anexo 16 – Glossário",
        "tipo": "glossario",
        "resumo": "Texto integral do Anexo 16 do contrato de concessão: definições dos termos em caixa alta "
                  "usados no EDITAL, no CONTRATO, nos ANEXOS e nos APÊNDICES.",
        "tabelas_ignorar": set(),
        "imagens_paginas": set(),
    },
    "anexo-01": {
        "arquivo": "Anexo 01 - Regulamento da concessão.pdf",
        "slug": "anexo-01-regulamento-da-concessao",
        "titulo": "Anexo 1 – Regulamento da Concessão",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 1 do contrato: o Decreto Estadual nº 68.695/2024, que autoriza a licitação dos lotes Rota Sorocabana e Nova Raposo, e o Regulamento da Concessão aprovado por ele. Trechos sobre a Rota Sorocabana (SP-264, acessos da SP-079, Av. Antônio Falci e outros) são de outro lote; o Lote Nova Raposo está no Artigo 3º do decreto e no Artigo 4º do regulamento.",
        "decreto": True,
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-10": {
        "arquivo": "Anexo 10 - Condições de devolução.pdf",
        "slug": "anexo-10-condicoes-de-devolucao",
        "titulo": "Anexo 10 – Condições de Devolução",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 10 do contrato de concessão: condições técnicas em que a concessionária deve devolver, ou transferir à sucessora, o sistema rodoviário ao fim da concessão (pavimento, obras de arte especiais, sinalização e demais estruturas).",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-13": {
        "arquivo": "Anexo 13 - Cronograma de integralizaçao do capital social.pdf",
        "slug": "anexo-13-cronograma-de-integralizacao-do-capital-social",
        "titulo": "Anexo 13 – Cronograma de Integralização do Capital Social",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 13 do contrato de concessão: cronograma de integralização do capital social da concessionária (valor já integralizado e capital mínimo a manter até o 7º ano).",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-15": {
        "arquivo": "Anexo 15 - Transição do Sistema Rodoviário.pdf",
        "slug": "anexo-15-transicao-do-sistema-rodoviario",
        "titulo": "Anexo 15 – Transição do Sistema Rodoviário",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 15 do contrato de concessão: regulamento da transição do sistema rodoviário para a concessionária (prazos do termo de transferência inicial, vistoria do sistema existente e do remanescente, passivos e reequilíbrio).",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-17": {
        "arquivo": "Anexo 17 - Condições técnicas necessárias à assinatura do Contrato.pdf",
        "slug": "anexo-17-condicoes-tecnicas-necessarias-a-assinatura-do-contrato",
        "titulo": "Anexo 17 – Condições Técnicas Necessárias à Assinatura do Contrato",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 17 do contrato de concessão: condições técnicas, comprovadas por atestados de experiência e vínculo profissional, que a adjudicatária deve atender para assinar o contrato.",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-23": {
        "arquivo": "Anexo 23 - Solução de divergências.pdf",
        "slug": "anexo-23-solucao-de-divergencias",
        "titulo": "Anexo 23 – Solução de Divergências",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 23 do contrato de concessão: procedimentos de solução de divergências (tratativas negociais, mediação, comitê de prevenção e solução de divergências, arbitragem e jurisdição judicial).",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "apendice-f": {
        "arquivo": "Apêndice F - Sistemas Digitais.pdf",
        "slug": "apendice-f-sistemas-digitais",
        "titulo": "Apêndice F – Sistemas Digitais",
        "tipo": "anexo",
        "resumo": "Texto integral do Apêndice F do contrato de concessão: sistemas digitais que a concessionária deve implantar e operar (demandas, projetos, ativos, pavimentos, tráfego, notificações, atendimento ao usuário e outros) e suas condições obrigatórias.",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "apendice-h": {
        "arquivo": "Apêndice H - Procedimento para a apresentação de projetos.pdf",
        "slug": "apendice-h-procedimento-para-a-apresentacao-de-projetos",
        "titulo": "Apêndice H – Procedimento para a Apresentação de Projetos",
        "tipo": "anexo",
        "resumo": "Texto integral do Apêndice H do contrato de concessão: procedimento para apresentação, revisão e aprovação de projetos, início e recebimento de obras (modelagem BIM, certificação, projetos funcionais e executivos, documentação as built).",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "apendice-i": {
        "arquivo": "Apêndice I - Adequações geométricas.pdf",
        "slug": "apendice-i-adequacoes-geometricas",
        "titulo": "Apêndice I – Adequações Geométricas",
        "tipo": "anexo",
        "resumo": "Texto integral do Apêndice I do contrato de concessão: adequações geométricas da pista existente (retroanálise da geometria, medidas mitigadoras e estruturais, locais de intervenção e velocidades diretrizes).",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-02": {
        "arquivo": "Anexo 02 - Sistema Rodoviário.pdf",
        "slug": "anexo-02-sistema-rodoviario",
        "titulo": "Anexo 2 – Sistema Rodoviário",
        "tipo": "anexo",
        "estrategia": {19: "lines_strict", 20: "lines_strict", 21: "lines_strict", 22: "lines_strict"},   # find_tables por página
        "juntar_colunas": {19: (1, 2)},   # tabela que começa na p.19: "exten" ficou partida em duas colunas
        # mapas das pp. 5-14: recorte da página (inclui os rótulos vetoriais) em JPEG reduzido
        "imagens_formato": "jpeg", "imagens_largura": 1600, "imagens_qualidade": 80,
        "limite_imagens": 6 * 1024 * 1024, "alt_imagem": "Mapa do original",
        "mapas": [{"depois_de": {"tabela": ["Lista de Trechos"]}, "htm": "anexo-02-sistema-rodoviario.htm"}],
        "resumo": "Texto integral do Anexo 2 do contrato de concessão: descrição do sistema rodoviário do Lote Nova Raposo (trechos e limites das rodovias SP-270, SP-280, SP-029 e do trecho Cotia – Embu das Artes, municípios atravessados e características do sistema).",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-03": {
        "arquivo": "Anexo 03 - Indicadores de Desempenho.pdf",
        "slug": "anexo-03-indicadores-de-desempenho",
        "titulo": "Anexo 3 – Indicadores de Desempenho",
        "tipo": "anexo",
        "estrategia": {6: "lines_strict", 7: "lines_strict", 8: "lines_strict"},   # find_tables por página
        "alcance_notas": 4,   # notas (1) a (7) ficam 2 a 3 páginas depois da chamada
        "regua_preta": {6},   # quadro 1.4 (1.1 a 1.4): linhas de texto da mesma célula vêm como linhas de tabela separadas; pp. 7-8 têm sublinhas de verdade (Índices)
        "resumo": "Texto integral do Anexo 3 do contrato de concessão: Índice de Qualidade e Desempenho (IQD) e indicadores de desempenho dos serviços prestados, que podem reduzir a receita tarifária devida à concessionária.",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-04": {
        "arquivo": "Anexo 04 - Estrutura Tarifária.pdf",
        "slug": "anexo-04-estrutura-tarifaria",
        "titulo": "Anexo 4 – Estrutura Tarifária",
        "tipo": "anexo",
        # quase todo parágrafo do PDF tem moldura e vira tabela falsa; só estas são tabelas de verdade
        "tabelas_manter": {(2, 2), (2, 4), (6, 0), (6, 1), (7, 1), (8, 0)},
        "mapas": [{"depois_de": {"tabela": ["Código", "Rodovia", "Cobrança"]}, "htm": "anexo-04-estrutura-tarifaria.htm",
                   "legenda": "Mapa interativo dos pórticos, nas coordenadas do contrato. Camadas de referência: traçado do OpenStreetMap (ODbL) ligado e traçado do DER-SP desligado por padrão; elas não corrigem o contrato."}],   # pórticos do item 1.3
        "resumo": "Texto integral do Anexo 4 do contrato de concessão: estrutura tarifária da concessão (tarifa quilométrica, categorias de veículos, reajuste anual e demais regras de cobrança).",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-09": {
        "arquivo": "Anexo 09 - Termos de transferência assinados.pdf",
        "slug": "anexo-09-termos-de-transferencia-assinados",
        "titulo": "Anexo 9 – Termos de Transferência Assinados",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 9 do contrato de concessão: folha reservada aos termos de transferência assinados, documentos a serem acostados oportunamente pelas partes.",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-11": {
        "arquivo": "Anexo 11 - Penalidades.pdf",
        "slug": "anexo-11-penalidades",
        "titulo": "Anexo 11 – Penalidades",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 11 do contrato de concessão: penalidades aplicáveis à concessionária (advertência, multa, suspensão e outras), infrações, valores e procedimento de aplicação.",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-20": {
        "arquivo": "Anexo 20 - Sistema Automático Livre.pdf",
        "slug": "anexo-20-sistema-automatico-livre",
        "titulo": "Anexo 20 – Adoção do Sistema Automático Livre",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 20 do contrato de concessão: adoção do sistema de cobrança automática de pedágio em fluxo livre (free flow), sem praças de pedágio com cancelas.",
        "tabelas_ignorar": {6, 13, 14},   # só molduras de parágrafo
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-22": {
        "arquivo": "Anexo 22 - Mecanismo de Compartilhamento do Risco de Demanda.pdf",
        "slug": "anexo-22-mecanismo-de-compartilhamento-do-risco-de-demanda",
        "titulo": "Anexo 22 – Mecanismo de Compartilhamento do Risco de Demanda",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 22 do contrato de concessão: mecanismo de compartilhamento do risco de demanda (demanda observada inferior a 98% ou superior a 108% da demanda estimada como evento de desequilíbrio).",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "apendice-c": {
        "arquivo": "Apêndice C - Fichas relativas aos indicadores de desempenho.pdf",
        "slug": "apendice-c-fichas-relativas-aos-indicadores-de-desempenho",
        "titulo": "Apêndice C – Fichas Relativas aos Indicadores de Desempenho",
        "tipo": "anexo",
        "resumo": "Texto integral do Apêndice C do contrato de concessão: fichas dos indicadores de desempenho (descrição, método de coleta, periodicidade e critérios de cálculo de cada indicador do Anexo 3).",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "apendice-g": {
        "arquivo": "Apêndice G - Níveis de serviço.pdf",
        "slug": "apendice-g-niveis-de-servico",
        "titulo": "Apêndice G – Níveis de Serviço",
        "tipo": "anexo",
        "resumo": "Texto integral do Apêndice G do contrato de concessão: níveis de serviço ideais a serem atendidos pela concessionária, com tolerâncias regradas nos Anexos 3 e 11.",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,   # None: detecta imagens com conteúdo (ignora o logotipo repetido)
    },
    "anexo-08": {
        "arquivo": "Anexo 08 - Acordo Tripartite.pdf",
        "slug": "anexo-08-acordo-tripartite",
        "titulo": "Anexo 8 – Acordo Tripartite",
        "tipo": "anexo",
        "clausulas_proprias": True,   # "Cláusula N" do próprio acordo: âncoras ^cN-N locais; títulos em ### e em "clausulas"
        "h2": [(r"Diretrizes para o Acordo Tripartite$", 2), (r"ACORDO TRIPARTITE$", 3)],
        "resumo": "Texto integral do Anexo 8 do contrato de concessão: minuta referencial do Acordo Tripartite entre os FINANCIADORES (ou seu agente fiduciário), o PODER CONCEDENTE, a ARTESP e a CONCESSIONÁRIA. Pela Cláusula 33.5 do contrato, a celebração é faculdade dos FINANCIADORES; o próprio anexo diz que a minuta é \"meramente referencial\" e que a assinatura é \"facultativa para os Credores\". Os campos das partes estão em branco (\"[▪]\", 23 vezes). Os três pacotes publicados pela ARTESP em 2025-10-10 não trazem acordo assinado [verificar].",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,
    },
    "apendice-d": {
        "arquivo": "Apêndice D - Contrato de Administração de contas.pdf",
        "slug": "apendice-d-contrato-de-administracao-de-contas",
        "titulo": "Apêndice D – Contrato de Administração de Contas",
        "tipo": "anexo",
        "clausulas_proprias": True,   # "Cláusula N" do próprio contrato de contas: âncoras ^cN-N locais
        "h2": [(r"INSTRUMENTO PARTICULAR DE CONTRATO DE ADMINISTRAÇÃO DE CONTAS$", 3), (r"ANEXO I\b", 3)],
        "titulo_dividido": {r"ANEXO I\b": 2},   # título em 2 linhas ("ANEXO I" + "MODELO DE TERMO DE ADESÃO"); o título do termo, em negrito, vem a seguir
        "resumo": "Texto integral do Apêndice D do contrato de concessão: minuta referencial do Contrato de Administração de Contas (nota de rodapé do próprio documento). O pacote \"Termo e Esclarecimentos\" da ARTESP traz a versão com manifesto de assinatura (\"São Paulo, 26 de Março de 2025\"; assinaturas em 26/03/2025 e 27/03/2025), ingerida em [[contrato-administracao-contas-assinado]]. Esta página reproduz a minuta do pacote do contrato, não a versão assinada.",
        "tabelas_ignorar": {14, 19},   # molduras de parágrafo (falso positivo)
        "imagens_paginas": None,
    },
    "anexo-18": {
        "arquivo": "Anexo 18 - Modelos de documentos.pdf",
        "slug": "anexo-18-modelos-de-documentos",
        "titulo": "Anexo 18 – Modelos de Documentos",
        "tipo": "anexo",
        "modelos": True,   # cada "N) MODELO DE ..." do índice vira ## no corpo
        "resumo": "Texto integral do Anexo 18 do contrato de concessão: 26 modelos de documentos que a licitante apresenta na licitação (esclarecimentos, proposta de preço, carta-fiança, declarações, termo de transferência inicial e outros), com os campos em branco do original.",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,
    },
    "anexo-19": {
        "arquivo": "Anexo 19 - Manual de Procedimentos da B3.pdf",
        "slug": "anexo-19-manual-de-procedimentos-da-b3",
        "titulo": "Anexo 19 – Manual de Procedimentos da B3",
        "tipo": "anexo",
        "titulos_maiusculos": True,   # títulos em maiúsculas, sem negrito
        "links_por_ancora": True,     # links cujo texto não é o endereço ("Manual de Navegação")
        "resumo": "Texto integral do Anexo 19 do contrato de concessão: Manual de Procedimentos da B3 para a Concorrência Internacional nº 02/2024 (credenciamento, entrega dos envelopes, garantia de proposta, sessão pública da licitação e remuneração da B3).",
        "tabelas_ignorar": set(),
        "imagens_paginas": None,
    },
    "anexo-05": {
        "arquivo": "Anexo 05 - Serviços correspondentes a funções operacionais.pdf",
        "slug": "anexo-05-servicos-correspondentes-a-funcoes-operacionais",
        "titulo": "Anexo 5 – Serviços Correspondentes a Funções Operacionais",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 5 do contrato de concessão: serviços correspondentes às funções operacionais que a concessionária deve prestar (atendimento ao usuário, inspeção de tráfego, pesagem, controle de arrecadação e demais serviços de operação).",
        "subtitulos_parenteses": True,   # "(a) Disposições Gerais" em linha própria é subtítulo, não início de parágrafo
        "tabelas_ignorar": set(),
        "imagens_paginas": None,
    },
    "anexo-06": {
        "arquivo": "Anexo 06 - Serviços de Conservação do Sistema Rodoviário.pdf",
        "slug": "anexo-06-servicos-de-conservacao-do-sistema-rodoviario",
        "titulo": "Anexo 6 – Serviços de Conservação do Sistema Rodoviário",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 6 do contrato de concessão: serviços de conservação do sistema rodoviário que a concessionária deve executar (pavimento, faixa de domínio, drenagem, sinalização, obras de arte e demais elementos).",
        "subtitulos_parenteses": True,   # "(a) Disposições Gerais" em linha própria é subtítulo, não início de parágrafo
        "tabelas_ignorar": set(),
        "imagens_paginas": None,
    },
    "anexo-07": {
        "arquivo": "Anexo 07 - Serviços correspondentes a funções de ampliação.pdf",
        "slug": "anexo-07-servicos-correspondentes-a-funcoes-de-ampliacao",
        "titulo": "Anexo 7 – Serviços Correspondentes a Funções de Ampliação",
        "tipo": "anexo",
        "resumo": "Texto integral do Anexo 7 do contrato de concessão: serviços correspondentes às funções de ampliação do sistema rodoviário (ciclo inicial de ampliações previstas, adequação de cronograma de investimentos e ampliações por nível de serviço).",
        "subtitulos_parenteses": True,   # "(a) Disposições Gerais" em linha própria é subtítulo, não início de parágrafo
        "tabelas_ignorar": set(),
        "imagens_paginas": None,
    },
}

RODAPES = [
    re.compile(r"^.{0,140}\(\d{10}\)\s+SEI\s+[\d./-]+\s*/\s*pg\.\s*\d+$"),
    re.compile(r"^Folhas? \d+ de \d+$"),
    re.compile(r"^Anexo 0?\d+ [–-] Lote Nova Raposo(?: Folha \d+ de \d+)?$"),   # cabeçalho das páginas em paisagem do Anexo 6
    re.compile(r"^AGÊNCIA ?REGULADORA DE SERVIÇOS PÚBLICOS DELEGADOS DE TRANSPORTE DO ESTADO DE SÃO PAULO$"),
    re.compile(r"^R(?:\.|ua) Iguatemi, 105.*FONE/FAX"),
    re.compile(r"^GED - \d+v\d+$"),
    re.compile(r"^Apêndice [A-Z] [–-] Lote Nova Raposo$"),
    # rodapé do Diário Oficial no Anexo 1 (decreto): código de verificação, nº da folha, assinatura digital
    re.compile(r"^Este documento pode ser verif"),
    re.compile(r"^em https://www\.doe\.sp\.gov\.br/autenticidade"),
    re.compile(r"^Documento assinado digitalmente conforme MP"),
    re.compile(r"^que institui a Infraestrutura de Chaves Públicas"),
    re.compile(r"^\d{1,2}/\d{1,2}$"),
]
RE_SUB = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){1,4})\.?\s")
RE_ROMANO = re.compile(r"^([ivxlc]+)[.)]\s")
RE_LETRA = re.compile(r"^([a-z])[.)]\s")
RE_CONS = re.compile(r"^([A-Z])\)\s")
# tipo "anexo": estrutura pela numeração (ver Conversor.anexo)
RE_N1 = re.compile(r"^(\d{1,2})\.\s+(\S.*)$")
RE_PAREN = re.compile(r"^\(([a-z]{1,4})\)\s")
RE_BULLET = re.compile(r"^[●•▪■◦]\s*")
RE_ART = re.compile(r"^Artigo\s+(\d+)\s*[º°o]?\s*[-–]")
RE_PARAG = re.compile(r"^§\s*(\d+)\s*[º°o]?\s*[-–]")
RE_PUNICO = re.compile(r"^Parágrafo único\s*[-–]")
RE_ROMANO_UP = re.compile(r"^([IVXLC]+)\s?[-–]\s")
RE_CAP = re.compile(r"^CAPÍTULO\s+[IVXLC]+(?![A-Za-z])")
MARCA_INI, MARCA_FIM = "\ue000", "\ue001"   # delimitam o sobrescrito no texto da linha (resolvido em resolver_notas)
RE_MARCA = re.compile(r"\s*(?:\(?\d{1,2}\)?\s*){1,3}")
LIMITE_IMAGENS = 2 * 1024 * 1024   # bytes; acima disso as imagens de um documento não são extraídas
ORD_UNI = {"PRIMEIRA": 1, "SEGUNDA": 2, "TERCEIRA": 3, "QUARTA": 4, "QUINTA": 5, "SEXTA": 6,
           "SÉTIMA": 7, "OITAVA": 8, "NONA": 9}
ORD_DEZ = {"DÉCIMA": 10, "VIGÉSIMA": 20, "TRIGÉSIMA": 30, "QUADRAGÉSIMA": 40, "QUINQUAGÉSIMA": 50}


# ---------------------------------------------------------------- utilidades
def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def norm(s: str) -> str:
    """Texto para comparação: NFC, minúsculas, espaços simples, sem pontuação de borda."""
    s = nfc(s).casefold().replace("–", "-").replace("—", "-")
    s = re.sub(r"\s*-\s*", "-", s)
    return re.sub(r"\s+", " ", s).strip(" .;:")


def limpa(t: str) -> str:
    """Texto sem os marcadores de nota de rodapé (para títulos usados como destino de link)."""
    return re.sub(MARCA_INI + r"\d+" + MARCA_FIM, "", t)


def slug_ascii(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def ordinal_clausula(titulo: str) -> int | None:
    m = re.match(r"CLÁUSULA\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ]+)(?:\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ]+))?", titulo)
    if not m:
        return None
    a, b = m.group(1), m.group(2)
    if a in ORD_UNI:
        return ORD_UNI[a]
    if a in ORD_DEZ:
        return ORD_DEZ[a] + ORD_UNI.get(b or "", 0)
    return None


def proxima_letra(c: str) -> str:
    return chr(ord(c) + 1)


def ler_pdf(arquivo: str) -> bytes:
    with zipfile.ZipFile(ZIP) as z:
        for e in z.infolist():
            nome = nfc(e.filename if e.flag_bits & 0x800 else fix_cp850(e.filename))
            if nome == PASTA_ZIP + nfc(arquivo):
                return z.read(e)
    raise FileNotFoundError(arquivo)


def escapar_md(t: str) -> str:
    """Evita que o texto do contrato vire sintaxe Markdown por acidente."""
    t = t.replace("*", r"\*")
    t = re.sub(r"_{2,}", lambda m: r"\_" * len(m.group()), t)   # campos em branco: "____" literal
    # colchetes do original ("[Cláusula 18.3.3]"); preserva os links [texto](url) criados pelo conversor
    t = re.sub(r"\[(?![^\[\]]*\]\()", r"\[", t)
    t = re.sub(r"(?<!\\)\](?!\()", r"\]", t)
    t = re.sub(r"<(?=[A-Za-z/!])", "&lt;", t)
    t = re.sub(r"^(\d+)([.)])(\s)", r"\1\\\2\3", t)
    t = re.sub(r"^([-+>#])", r"\\\1", t)
    return t


# ---------------------------------------------------------------- extração
@dataclass
class Linha:
    pag: int
    y: float          # linha de base
    topo: float
    base: float
    x0: float
    x1: float
    texto: str
    negrito: bool
    links: list = field(default_factory=list)
    anc_links: list = field(default_factory=list)   # (uri, texto âncora) dos links externos da linha
    segs: list = field(default_factory=list)   # (x0, texto) separados por vãos > 20 pt (colunas)
    mat: float = 0.0   # fração dos caracteres visíveis em fonte matemática (CambriaMath): fórmula escrita como texto


@dataclass
class Bloco:
    tipo: str         # par | titulo | tabela | imagem | marcador
    pag: int
    y: float
    texto: str = ""
    nivel: int = 0
    linhas: list = field(default_factory=list)
    ancora: str = ""
    quebras: bool = False
    cabecalho: bool = False   # tabela: a primeira linha do PDF é cabeçalho (negrito em toda célula preenchida)
    y1: float = 0             # tabela: base do bbox
    alt: float = 0            # tabela: altura da página
    pag_fim: int = 0          # tabela unida: última página que ela ocupa
    ancho: list = field(default_factory=list)   # tabela: largura (pt) de cada coluna da grade do PDF


def linhas_da_pagina(p: pymupdf.Page, excluir: list[pymupdf.Rect]) -> list[Linha]:
    chars = []
    for b in p.get_text("rawdict")["blocks"]:
        if b["type"] != 0:
            continue
        for ln in b["lines"]:
            cheios = [s for s in ln["spans"] if any(c["c"].strip() for c in s["chars"])]
            if not cheios:
                continue
            tam = max(s["size"] for s in cheios)
            base = next(s["origin"][1] for s in cheios if s["size"] >= 0.95 * tam)
            for s in ln["spans"]:
                neg = bool(s["flags"] & 16)
                mat = "math" in s["font"].lower()
                texto_s = "".join(c["c"] for c in s["chars"])
                # sobrescrito de nota de rodapé: corpo menor, só número ("1", "(2)", "(3) (4)"), linha de base mais alta
                # (ou, no começo da linha, o número que abre o texto da nota)
                sup = (not mat and bool(RE_MARCA.fullmatch(texto_s))
                       and ((s["size"] < 0.8 * tam and s["origin"][1] <= base - 1.5)
                            or (s is cheios[0] and s["size"] < 0.9 * tam)))
                for c in s["chars"]:
                    x0, y0, x1, y1 = c["bbox"]
                    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                    if any(r.contains(pymupdf.Point(cx, cy)) for r in excluir):
                        continue
                    chars.append((round(base if sup else c["origin"][1], 1), x0, x1, c["c"], neg, s["size"], y0, y1, mat, sup))   # sobrescrito: na linha de base do texto
    chars.sort(key=lambda c: (c[0], c[1]))
    grupos: list[list] = []
    for c in chars:
        if grupos and abs(grupos[-1][0][0] - c[0]) < 2.5:
            grupos[-1].append(c)
        else:
            grupos.append([c])
    links = [lk for lk in p.get_links() if lk.get("kind") == pymupdf.LINK_URI]
    out = []
    for g in grupos:
        # o "i" de largura zero da ligatura "fi" (x0 == x1) fica antes do caractere seguinte, que começa no mesmo x0
        g.sort(key=lambda c: c[1] - (0.05 if c[2] - c[1] < 0.3 else 0))
        txt, ant, segs = "", None, [[None, ""]]
        em_sup = False
        for c in g:
            if c[9] != em_sup and (c[3] != " " or em_sup):   # abre/fecha o marcador de nota de rodapé
                txt += MARCA_FIM if em_sup else MARCA_INI
                segs[-1][1] += MARCA_FIM if em_sup else MARCA_INI
                em_sup = c[9]
            if ant is not None and c[3] != " " and not em_sup:
                gap = c[1] - ant[2]
                if gap > 20 and segs[-1][1].strip():
                    segs.append([None, ""])
                if not txt.endswith(" ") and gap > 0.18 * c[5] and txt[-1:] != " ":
                    txt += " "
                    segs[-1][1] += " "
            if not (c[3] == " " and txt.endswith(" ")):
                txt += c[3]
                segs[-1][1] += c[3]
                if c[3] != " " and segs[-1][0] is None:
                    segs[-1][0] = c[1]
            if c[3] != " ":
                ant = c   # o vão é medido entre caracteres visíveis
        if em_sup:
            txt += MARCA_FIM
            segs[-1][1] += MARCA_FIM
        t = re.sub(r"\s+", " ", txt).strip()
        if not t:
            continue
        # número de subcláusula espaçado pela justificação: "2 4 . 2 ." -> "24.2."
        t = re.sub(r"^(\d(?: ?\d)?(?: ?\. ?\d(?: ?\d)?){1,4}) ?\.(?= )", lambda m: m.group(1).replace(" ", "") + ".", t)
        # número colado ao texto: "19.10.Após" -> "19.10. Após"
        t = re.sub(r"^(\d{1,2}(?:\.\d{1,2}){1,4})\.(?=[A-ZÀ-Ý])", r"\1. ", t)
        vis = [c for c in g if c[3].strip()]
        lin = Linha(p.number + 1, g[0][0], min(c[6] for c in vis), max(c[7] for c in vis),
                    min(c[1] for c in vis), max(c[2] for c in vis), nfc(t), all(c[4] for c in vis),
                    mat=sum(c[8] for c in vis) / len(vis))
        r = pymupdf.Rect(lin.x0, lin.topo, lin.x1, lin.base)
        lin.links = [lk["uri"] for lk in links if "sei/temp" not in lk["uri"] and not lk["uri"].startswith("bookmark:")
                     and r.intersects(lk["from"])]
        lin.anc_links = [(lk["uri"], re.sub(r"\s+", " ", p.get_textbox(lk["from"])).strip())
                         for lk in links if lk["uri"] in lin.links and r.intersects(lk["from"])]
        lin.segs = [(x, nfc(re.sub(r"\s+", " ", s).strip())) for x, s in segs if s.strip()]
        out.append(lin)
    return out


def eh_rodape(l: Linha, altura: float) -> bool:
    if l.texto == str(l.pag) and l.y > altura - 120 and l.x0 > 400:
        return True   # número da página sozinho no pé (Anexo 19)
    if not (l.y > altura - 70 or l.y < 95):
        return False
    return any(rx.match(l.texto) for rx in RODAPES)


def celula(t: str | None, vocab: set[str] = frozenset()) -> str:
    """Junta as linhas de uma célula. Emenda palavra partida sem hífen ("INTEGRALIZAÇÃ" + "O")
    quando a junção existe no vocabulário do documento e as partes não existem."""
    if not t:
        return ""
    partes = [nfc(s.strip()) for s in t.split("\n") if s.strip()]
    out = ""
    for s in partes:
        if not out:
            out = s
            continue
        w1 = re.findall(r"[^\W\d_]+$", out)
        w2 = re.findall(r"^[^\W\d_]+", s)
        if w1 and w2 and (w1[0] + w2[0]).casefold() in vocab and (
                (len(w2[0]) == 1 and len(w1[0]) > 3)   # "com" + "o" não vira "como"
                or w1[0].casefold() not in vocab or w2[0].casefold() not in vocab):
            out += s
        elif out.endswith("-") and not out.endswith(" -"):
            out += s
        else:
            out += " " + s
    return out


def cabecalho_negrito(p: pymupdf.Page, tabela) -> bool:
    """True se toda célula preenchida da primeira linha da tabela está em negrito."""
    try:
        celulas = [c for c in tabela.rows[0].cells if c]
    except Exception:
        return False
    spans = [s for b in p.get_text("dict")["blocks"] if b["type"] == 0
             for ln in b["lines"] for s in ln["spans"] if s["text"].strip()]
    achou = 0
    for c in celulas:
        r = pymupdf.Rect(c)
        dentro = [s for s in spans if r.contains(pymupdf.Point((s["bbox"][0] + s["bbox"][2]) / 2,
                                                                (s["bbox"][1] + s["bbox"][3]) / 2))]
        if not dentro:
            continue
        if not all(s["flags"] & 16 for s in dentro):
            return False
        achou += 1
    return achou > 0


LARGURA_FITA = 8.0   # pt
NUMERICA = re.compile(r"[-\d.,%\s/]+")
CONECTIVO = re.compile(r"(?:\b(?:de|da|do|das|dos|e|em|para|a|ao|à)|º)$", re.I)


def tabela_md(linhas: list[list[str]], cabecalho: bool = False, negritar: frozenset = frozenset()) -> str:
    n = max(len(r) for r in linhas)
    rows = [[escapar_md(c).replace("|", r"\|") for c in r] + [""] * (n - len(r)) for r in linhas]
    for k in negritar:   # linha de dados em negrito (subcabeçalho que não cabe como cabeçalho de duas linhas)
        rows[k] = [f"**{c}**" if c.strip() else c for c in rows[k]]
    if cabecalho:
        topo, dados = rows[0], rows[1:]
    else:
        topo, dados = [""] * n, rows   # sem cabeçalho no original: linha vazia (oculta no site)
    md = ["| " + " | ".join(topo) + " |", "|" + "---|" * n]
    md += ["| " + " | ".join(r) + " |" for r in dados]
    return "\n".join(md)


def ajustar_tabela(linhas: list[list[str]], cabecalho: bool, ancho: list | None = None
                   ) -> tuple[list[list[str]], frozenset, list[str]]:
    """Células mescladas do PDF deixam colunas e linhas quase vazias. Devolve (linhas, linhas em negrito, avisos).

    (0) descarta colunas e linhas totalmente vazias;
    (a) junta cada coluna "fita" (largura < LARGURA_FITA pt na grade do PDF, onde o texto transborda) à coluna da
        direita (a da esquerda, se for a última): resolve "SP-280" deslocado e a coluna quase vazia;
    (b) junta ao cabeçalho as linhas do topo que só continuam o texto dele ("Velocidades" / "diretrizes" / "(km/h)");
    (c) subcabeçalho (ex.: "Fase 1 (30 dias)" sob célula mesclada) fica como linha de dados em negrito.
    Células mescladas não são preenchidas para baixo; nenhuma palavra some."""
    avisos: list[str] = []
    n = max(map(len, linhas))
    linhas = [r + [""] * (n - len(r)) for r in linhas]
    ancho = list(ancho or [99.0] * n) + [99.0] * n
    uteis = [j for j in range(n) if any(r[j].strip() for r in linhas)]
    linhas = [[r[j] for j in uteis] for r in linhas]
    ancho = [ancho[j] for j in uteis]
    linhas = [r for r in linhas if any(c.strip() for c in r)]
    if len(linhas) < 3:
        return linhas, frozenset(), avisos
    j = 0
    while j < len(ancho) and len(ancho) > 2:
        if ancho[j] < LARGURA_FITA:
            alvo = j + 1 if j + 1 < len(ancho) else j - 1
            avisos.append(f"coluna {j + 1} é uma fita de {ancho[j]:.0f} pt: juntada à coluna {alvo + 1}")
            a, b = sorted((j, alvo))
            linhas = [r[:a] + [(r[a] + " " + r[b]).strip()] + r[b + 1:] for r in linhas]
            ancho = ancho[:a] + [ancho[a] + ancho[b]] + ancho[b + 1:]
            j = a   # confere a coluna resultante de novo
            continue
        j += 1
    k = 1
    while k < len(linhas) - 1:   # só no bloco do topo, antes da primeira linha com número
        r, ant = linhas[k], linhas[k - 1]
        if any(NUMERICA.fullmatch(c.strip()) for c in r if c.strip()):
            break
        cheias = {i for i, c in enumerate(r) if c.strip()}
        antes = {i for i, c in enumerate(ant) if c.strip()}
        rotulo = (k == 1 and cabecalho and not r[0].strip()   # rótulo em maiúsculas sob o cabeçalho ("GRUPO" / "ARTESP")
                  and all(r[i].strip().isupper() and len(r[i].strip()) <= 15 for i in cheias))
        if cheias and cheias <= antes and (rotulo or all(
                r[i].strip()[:1].islower() or r[i].strip()[:1] == "(" or CONECTIVO.search(ant[i].strip())
                for i in cheias)):
            avisos.append(f"linha {k + 1} junta-se à linha de cima (continuação do texto do cabeçalho)")
            linhas[k - 1] = [(a + " " + b).strip() for a, b in zip(ant, r)]
            del linhas[k]
            if rotulo:
                k = 2   # o rótulo fecha o cabeçalho: a linha de dados que vem agora não se junta a ele
        else:
            k += 1
    negrito = frozenset()
    if cabecalho and len(linhas) > 2 and not linhas[1][0].strip():
        novas = [i for i, c in enumerate(linhas[1]) if c.strip() and not linhas[0][i].strip()]
        if novas and not any(NUMERICA.fullmatch(c.strip()) for c in linhas[1] if c.strip()):
            negrito = frozenset({1})
            avisos.append("linha 2 é subcabeçalho: mantida como linha de dados em negrito")
    return linhas, negrito, avisos


# ---------------------------------------------------------------- documento
class Conversor:
    def __init__(self, chave: str, fontes: dict):
        self.chave = chave
        self.cfg = DOCS[chave]
        self.fonte = fontes[self.cfg["arquivo"]]
        self.doc = pymupdf.open(stream=ler_pdf(self.cfg["arquivo"]), filetype="pdf")
        self.relatorio: list[str] = []
        self.ancoras: dict[str, str] = {}      # id -> texto curto
        self.clausulas: dict[str, str] = {}    # "19" -> título do cabeçalho
        self.imagens: list[str] = []
        self.imagens_pend: list[tuple[str, bytes]] = []
        self.toc_corpo: dict[str, str] = {}    # entrada do índice -> título no corpo
        self.titulos: dict[str, str] = {}      # tipo "anexo": id do item -> texto exato do título (sem âncora ^id)
        self.h1_todos: list[str] = []          # tipo "anexo": todos os títulos "N. ..." na ordem do corpo
        self.h1: dict[str, str] = {}           # tipo "anexo": "3" -> texto do título "3. ..." (alvo do índice)
        self.notas_pg: dict[int, list[list[str]]] = collections.defaultdict(list)   # página -> [[nº, texto]]
        self.notas_md: dict[int, list[str]] = collections.defaultdict(list)       # página -> "[^pN-k]: texto"
        self.formulas_pend: list[tuple[str, bytes]] = []
        self.guardados: list[str] = []
        self.cab_doc: set[str] = set()   # células de cabeçalho das tabelas do documento (unir_tabelas)
        self.anexo_modo = self.cfg["tipo"] == "anexo"
        self.vocab = {w.casefold() for p in self.doc for w in re.findall(r"[^\W\d_]+", nfc(p.get_text()))}

    # itens de cada página, em ordem vertical
    def itens(self) -> list:
        itens = []
        for p in self.doc:
            n = p.number + 1
            excluir, tabelas = [], []
            if n not in self.cfg["tabelas_ignorar"]:
                manter = self.cfg.get("tabelas_manter")   # {(pág, índice)}: as demais são molduras de parágrafo (falso positivo)
                for k, t in enumerate(p.find_tables(strategy=self.cfg.get("estrategia", {}).get(n, "lines")).tables):
                    if manter is not None and (n, k) not in manter:
                        self.relatorio.append(f"tabela p.{n} #{k} ignorada: moldura de parágrafo ({t.row_count}x{t.col_count})")
                        continue
                    bruto = t.extract()
                    if n in self.cfg.get("regua_preta", ()):
                        bruto = self.mesclar_por_regua(p, t, bruto, n)
                    dados = [[celula(c, self.vocab) for c in row] for row in bruto]
                    if len(dados) == 1 and any(rx.match(" ".join(c for c in dados[0] if c)) for rx in RODAPES):
                        self.relatorio.append(f"tabela p.{n} #{k} ignorada: cabeçalho de página em moldura ({' '.join(c for c in dados[0] if c)})")
                        continue
                    ancho = []
                    for j in range(t.col_count):   # a menor célula da coluna dá a largura (células mescladas são mais largas)
                        ws = [r.cells[j][2] - r.cells[j][0] for r in t.rows if j < len(r.cells) and r.cells[j]]
                        ancho.append(min(ws) if ws else 99.0)
                    excluir.append(pymupdf.Rect(t.bbox))
                    tabelas.append(Bloco("tabela", n, t.bbox[1], linhas=dados, y1=t.bbox[3], alt=p.rect.height,
                                         cabecalho=cabecalho_negrito(p, t), ancho=ancho))
                    self.relatorio.append(f"tabela p.{n}: {t.row_count}x{t.col_count} | {dados[0][:3]}")
            lins = []
            for lin in linhas_da_pagina(p, excluir):
                if eh_rodape(lin, p.rect.height):
                    if lin.texto == str(n):
                        self.relatorio.append(f"número de página descartado: {n}")   # contrato_verificar.py desconta
                    continue
                if re.fullmatch(r"\d{1,2}", lin.texto) and lin.y < 60 and lin.texto != str(n):
                    # número solto no topo da página (Anexo 2, pp. 21-22): não é texto do documento
                    self.relatorio.append(f"número de página descartado: {lin.texto}")
                    self.relatorio.append(f"original: número solto no topo da p.{n} (\"{lin.texto}\"), descartado")
                    continue
                lins.append(lin)
            if self.cfg.get("links_por_ancora"):
                lins = [self.ligar_ancoras(l) for l in lins]
            lins, formulas = self.formulas(p, lins, n)
            itens.extend(self.extrair_notas(lins, n))
            itens.extend(formulas)
            itens.extend(tabelas)
            mat_tab = sorted({round(s["origin"][1]) for b in p.get_text("dict")["blocks"] if b["type"] == 0
                              for ln in b["lines"] for s in ln["spans"]
                              if "math" in s["font"].lower() and s["text"].strip()
                              and any(r.contains(pymupdf.Point(s["bbox"][0] + 1, s["origin"][1] - 2)) for r in excluir)})
            if mat_tab:
                self.relatorio.append(f"fórmulas em células de tabela, mantidas como texto: p.{n} ({len(mat_tab)} linhas)")
            infos = p.get_image_info(xrefs=True, hashes=True)
            sel = self.cfg["imagens_paginas"]
            for k, info in enumerate(infos, 1):
                if sel is not None and n not in sel:
                    continue
                if sel is None and not self.imagem_com_conteudo(info, p):
                    continue
                if self.cfg.get("imagens_formato") == "jpeg":
                    # recorte da página na área da imagem: os rótulos vetoriais desenhados sobre o mapa também saem
                    clip = pymupdf.Rect(info["bbox"]) & p.rect
                    dpi = round(72 * self.cfg.get("imagens_largura", 1600) / clip.width)
                    nome = f"{self.cfg['slug']}-p{n}-{k}.jpg"
                    pix = p.get_pixmap(clip=clip, dpi=dpi, colorspace=pymupdf.csRGB)
                    self.imagens_pend.append((nome, pix.tobytes("jpeg", jpg_quality=self.cfg.get("imagens_qualidade", 80))))
                    itens.append(Bloco("imagem", n, info["bbox"][1], texto=nome))
                    continue
                nome = f"{self.cfg['slug']}-p{n}-{k}.png"
                pix = pymupdf.Pixmap(self.doc, info["xref"])
                if pix.n - pix.alpha >= 4:
                    pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
                self.imagens_pend.append((nome, pix.tobytes("png")))
                itens.append(Bloco("imagem", n, info["bbox"][1], texto=nome))
        tot_fig = sum(len(b) for _, b in self.imagens_pend)
        tot_form = sum(len(b) for _, b in self.formulas_pend)
        limite = self.cfg.get("limite_imagens", LIMITE_IMAGENS)
        if tot_fig + tot_form > limite:
            msg = (f"IMAGENS NÃO EXTRAÍDAS: {len(self.imagens_pend)} figuras somam {tot_fig // 1024} KB e "
                   f"{len(self.formulas_pend)} fórmulas somam {tot_form // 1024} KB (limite {limite // 1024} KB): "
                   + ", ".join(n for n, _ in self.imagens_pend))
            self.relatorio.append(msg)
            print("  AVISO:", msg)
            novos = []
            for it in itens:
                if isinstance(it, Bloco) and it.tipo == "imagem":   # aviso visível no lugar da figura
                    novos.append(Bloco("aviso", it.pag, it.y, texto=f"Figura do original (p. {it.pag}) não reproduzida no site: veja o PDF original."))
                    self.relatorio.append(f"figura não reproduzida: p.{it.pag} ({it.texto})")
                else:
                    novos.append(it)
            itens, self.imagens_pend = novos, []
        if tot_form > limite:
            self.formulas_pend = []   # só o texto das fórmulas
            for it in itens:
                if isinstance(it, Bloco) and it.tipo == "formula":
                    it.texto = ""
        if self.imagens_pend or self.formulas_pend:
            (ASSETS / "img").mkdir(parents=True, exist_ok=True)
        for nome, dados in self.imagens_pend + self.formulas_pend:
            (ASSETS / "img" / nome).write_bytes(dados)
            self.imagens.append(nome)
            self.relatorio.append(f"imagem extraída: {nome} ({len(dados) // 1024} KB)")
        self.resolver_notas(itens)
        itens.sort(key=lambda it: (it.pag, it.y))
        return itens

    def mesclar_por_regua(self, p: pymupdf.Page, t, bruto: list[list], n: int) -> list[list]:
        """Células com várias linhas de texto vêm do PDF como uma linha de tabela por linha de texto (o fundo colorido
        é desenhado por linha). Só as réguas pretas horizontais (fios de altura ~0 que cobrem mais da metade da largura
        da tabela) separam linhas de verdade: junta as linhas entre duas réguas, coluna a coluna."""
        larg = t.bbox[2] - t.bbox[0]
        soma: dict[float, float] = collections.defaultdict(float)
        for d in p.get_drawings():
            r, f = d["rect"], d.get("fill")
            if f and max(f) < 0.2 and r.height < 1.5 and r.width > 5 and t.bbox[1] - 1 <= r.y0 <= t.bbox[3] + 1:
                soma[round(r.y0 * 2) / 2] += r.width
        ys = [y for y, w in soma.items() if w >= 0.5 * larg]
        if len(ys) < 2:
            return bruto
        novas, atual = [], None
        for i, row in enumerate(bruto):
            if atual is None:
                atual = [[c] if c else [] for c in row]
            else:
                for j, c in enumerate(row):
                    if c:
                        atual[j].append(c)
            fim = min(c[3] for c in t.rows[i].cells if c)   # a coluna mesclada (Tema) é mais alta que a linha
            if i == len(bruto) - 1 or any(abs(fim - y) < 1.5 for y in ys):
                novas.append(["\n".join(c) if c else "" for c in atual])
                atual = None
        if len(novas) != len(bruto):
            self.relatorio.append(f"tabela p.{n}: {len(bruto)} linhas do PDF juntadas em {len(novas)} pelas réguas pretas "
                                  "(célula de várias linhas de texto)")
        return novas

    @staticmethod
    def ligar_ancoras(l: Linha) -> Linha:
        """Link cujo texto não é o endereço ("Manual de Navegação"): vira [texto](url) na própria linha.
        Endereços e e-mails no texto ficam como estão (o GFM cria o link)."""
        for uri, txt in l.anc_links:
            txt = txt.strip().rstrip(".,;:")
            if (not uri.startswith("http") or len(txt) < 3 or "://" in txt or txt.lower().startswith("www.")
                    or "@" in txt or ("/" in txt and " " not in txt) or txt not in l.texto):
                continue
            l.texto = l.texto.replace(txt, f"[{txt}]({uri})", 1)
            l.links = [u for u in l.links if u != uri]
        return l

    def formulas(self, p: pymupdf.Page, lins: list[Linha], n: int) -> tuple[list[Linha], list[Bloco]]:
        """Fórmulas de destaque (fora de tabela): linhas em fonte matemática com "=", "∑", "≥" ou "≤", mais as linhas
        matemáticas curtas coladas a elas (numerador, denominador, limites do somatório). Cada grupo vira um recorte
        PNG da página, com o texto extraído logo abaixo. Variáveis soltas em frases não entram."""
        def nucleo(l: Linha) -> bool:
            return l.mat >= 0.5 and any(c in l.texto for c in "=∑≥≤≠")

        def curta(l: Linha) -> bool:
            return l.mat >= 0.9 and len(l.texto) <= 40
        grupos, atual, ant = [], [], None
        for l in sorted(lins, key=lambda l: l.y):
            if nucleo(l) or curta(l) or (atual and l.mat >= 0.5):   # continuação da fórmula na linha de baixo
                if atual and ant is not None and l.y - ant.y <= 24:
                    atual.append(l)
                else:
                    atual = [l]
                    grupos.append(atual)
            else:
                atual = []
            ant = l
        def atribuicao(l: Linha) -> bool:   # "PesoICRP = 0,45": valor de variável em lista, não é fórmula de destaque
            return bool(re.fullmatch(r"[^=]{1,25}=\s*[\d.,%]+", l.texto.strip()))
        grupos = [g for g in grupos if any(nucleo(l) and not atribuicao(l) for l in g)]
        if not grupos:
            return lins, []
        blocos, usadas = [], set()
        for k, g in enumerate(grupos, 1):
            r = pymupdf.Rect(min(l.x0 for l in g) - 4, min(l.topo for l in g) - 3,
                             max(l.x1 for l in g) + 4, max(l.base for l in g) + 3) & p.rect
            nome = f"{self.cfg['slug']}-p{n}-f{k}.png"
            self.formulas_pend.append((nome, p.get_pixmap(clip=r, dpi=150).tobytes("png")))
            # texto na ordem do fluxo do PDF (a mesma do .txt de referência): variáveis e expoentes ficam onde o PDF os põe
            txt = nfc(re.sub(r"\s+", " ", p.get_text("text", clip=r))).strip()
            blocos.append(Bloco("formula", n, min(l.y for l in g), texto=nome, linhas=g, ancora=txt))
            usadas |= {id(l) for l in g}
            self.relatorio.append(f"fórmula recortada: {nome} | {txt[:90]}")
        return [l for l in lins if id(l) not in usadas], blocos

    def extrair_notas(self, lins: list[Linha], n: int) -> list[Linha]:
        """Texto de nota de rodapé: linha que começa com um número sobrescrito (corpo menor), mais as linhas seguintes
        coladas a ela. Sai do fluxo do texto e vai para self.notas_pg; resolver_notas liga os números do texto."""
        out, i = [], 0
        padrao = re.compile(MARCA_INI + r"\s*\(?(\d{1,2})\)?\s*" + MARCA_FIM + r"\s*(.+)$")
        while i < len(lins):
            l = lins[i]
            m = padrao.match(l.texto)
            if not m:
                out.append(l)
                i += 1
                continue
            corpo, j = [dataclasses.replace(l, texto=m.group(2))], i + 1
            while (j < len(lins) and 0 < lins[j].y - lins[j - 1].y <= 16 and abs(lins[j].x0 - l.x0) < 6
                   and MARCA_INI not in lins[j].texto[:3]):
                corpo.append(lins[j])
                j += 1
            self.notas_pg[n].append([m.group(1), self.juntar(corpo)])
            self.relatorio.append(f"token colado descartado: {m.group(1)}{m.group(2).split()[0]}")
            i = j
        return out

    def guardar(self, texto: str) -> str:
        """Marcador que atravessa o escape do Markdown; converter() troca de volta pelo texto."""
        self.guardados.append(texto)
        return f"{MARCA_INI}{len(self.guardados) - 1}{MARCA_FIM}"

    def resolver_notas(self, itens: list) -> None:
        """Troca cada sobrescrito do texto por nota de rodapé GFM "[^pN-k]" (a definição sai no fim da página, em render);
        sobrescrito sem texto de nota na página (ou na seguinte) vira <sup>."""
        chaves, usadas = {}, set()
        solto = re.compile(MARCA_INI + "(.*?)" + MARCA_FIM)
        for n, notas in sorted(self.notas_pg.items()):
            for k, (num, txt) in enumerate(notas, 1):
                chaves.setdefault((n, num), f"p{n}-{k}")
        padrao = re.compile(r"(\S*)" + MARCA_INI + "(.*?)" + MARCA_FIM)

        for it in itens:
            if not isinstance(it, Linha) or MARCA_INI not in it.texto:
                continue

            def troca(m, it=it):
                prefixo, marca = m.group(1), m.group(2)
                saida = []
                for tok in re.findall(r"\(?\d{1,2}\)?", marca):
                    num = re.sub(r"\D", "", tok)
                    chave = next((chaves[(it.pag + d, num)] for d in range(self.cfg.get("alcance_notas", 1) + 1)
                                  if (it.pag + d, num) in chaves), None)   # nota na mesma página ou nas seguintes
                    if not tok.startswith("("):
                        self.relatorio.append(f"token colado descartado: {prefixo}{num}")
                    if chave:
                        usadas.add(chave)
                        saida.append(self.guardar(f"[^{chave}]"))
                        self.relatorio.append(f"nota de rodapé p.{it.pag}: ...{prefixo[-20:]}{tok} -> [^{chave}]")
                    else:
                        saida.append(self.guardar(f"<sup>{tok}</sup>"))
                        self.relatorio.append(f"sobrescrito sem texto de nota, mantido como sup: p.{it.pag}: ...{prefixo[-20:]}{tok}")
                return prefixo + "".join(saida)
            it.texto = padrao.sub(troca, it.texto)
        for n, notas in sorted(self.notas_pg.items()):
            for k, (num, txt) in enumerate(notas, 1):
                corpo = solto.sub(r"\1", escapar_md(txt))
                if f"p{n}-{k}" in usadas:
                    self.notas_md[n].append(f"[^p{n}-{k}]: " + corpo)
                    self.relatorio.append(f"nota de rodapé p.{n}: [^p{n}-{k}] = {txt[:70]}")
                else:   # chamada dentro de tabela (texto da célula): sem chamada no texto o GFM não mostraria a nota
                    self.notas_md[n].append(f"{num} {corpo}")
                    self.relatorio.append(f"nota sem chamada no texto (a chamada está em tabela), mantida como parágrafo: p.{n}: {num} {txt[:60]}")

    def imagem_com_conteudo(self, info: dict, p: pymupdf.Page) -> bool:
        """Descarta logotipo, brasão, QR code e fundos de caixas de texto (imagem com texto da página sobre ela): repetidos (mesmo digest em 3+ páginas), no cabeçalho/rodapé ou pequenos."""
        if not hasattr(self, "digests"):
            self.digests = collections.Counter(i["digest"] for pg in self.doc for i in pg.get_image_info(hashes=True))
        x0, y0, x1, y1 = info["bbox"]
        if len(p.get_text("words", clip=pymupdf.Rect(info["bbox"]))) >= 5:
            return False   # há texto da página sobre a imagem: ela é moldura/fundo de caixa de texto, não figura
        return not (self.digests[info["digest"]] >= 3 or y1 < 95 or y0 > p.rect.height - 70
                    or ((x1 - x0) < 100 and (y1 - y0) < 100) or (y1 - y0) < 20)   # faixas finas: barras de cabeçalho de tabela

    # sumário do PDF: links "_Toc" das primeiras páginas
    def sumario(self) -> tuple[list[tuple[str, int | None, float | None]], set[int]]:
        """Entradas do índice: (texto, página de destino, topo de destino). Os links são "named" (_Toc)."""
        ents, pags = [], set()
        for p in self.doc:
            for lk in p.get_links():
                dest = lk.get("nameddest") or lk.get("uri") or ""
                if "#_Toc" not in dest:
                    continue
                t = nfc(re.sub(r"\s+", " ", p.get_textbox(lk["from"])).strip())
                pags.add(p.number + 1)
                pg = lk.get("page")
                alvo_pag = pg + 1 if isinstance(pg, int) and pg >= 0 else None
                alvo_y = None
                if alvo_pag and lk.get("to") is not None:
                    alvo_y = self.doc[pg].rect.height - lk["to"].y   # destino vem em coordenada PDF (de baixo)
                # "CAPÍTULO VI – ... CLÁUSULA TRIGÉSIMA – ..." é um só link no índice
                partes = re.split(r"\s+(?=CLÁUSULA\s)", t) if t.startswith("CAPÍTULO") else [t]
                for k, parte in enumerate(partes):
                    ents.append((parte, alvo_pag, alvo_y if k == 0 else None))
        return ents, pags

    def converter(self) -> str:
        itens = self.itens()
        if self.cfg["tipo"] == "glossario":
            md = self.glossario(itens)
        elif self.cfg["tipo"] == "anexo":
            md = self.anexo(itens)
        else:
            md = self.contrato(itens)
        # notas de rodapé e <sup> entram depois do escape do Markdown (que protegeria "[" e "<")
        return re.sub(MARCA_INI + r"(\d+)" + MARCA_FIM, lambda m: self.guardados[int(m.group(1))], md)

    # -------------------------------------------------------- contrato principal
    def contrato(self, itens: list) -> str:
        toc, pags_toc = self.sumario()
        corpo = [it for it in itens if it.pag not in pags_toc]
        indice_txt = [it for it in itens if it.pag in pags_toc]
        titulos = self.casar_titulos(corpo, toc)
        blocos = self.paragrafos(corpo, titulos)
        self.numerar(blocos)
        md = []
        primeira_pag_corpo = min(it.pag for it in corpo if it.pag > 1)
        capa = [b for b in blocos if b.pag == 1]
        resto = [b for b in blocos if b.pag > 1]
        md += self.render(capa)
        # índice com links para os títulos
        md.append(self.marcador(2))
        cab = [it for it in indice_txt if isinstance(it, Linha) and norm(it.texto) == "índice"]
        md.append("## " + (cab[0].texto if cab else "ÍNDICE"))
        indice = []
        for t, _, _ in toc:
            m = RE_SUB.match(t)
            if m:
                resto_t = norm(t[m.end():])
                alvo = max((b for b in blocos if b.ancora and b.tipo == "par"),
                           key=lambda b: difflib.SequenceMatcher(None, norm(RE_SUB.sub("", b.texto)), resto_t).ratio())
                num = RE_SUB.match(alvo.texto).group(1)
                if num != m.group(1):
                    self.relatorio.append(f"original: o índice numera {m.group(1)}; o corpo numera {num} (p.{alvo.pag})")
                indice.append("    " + f"- [[{self.cfg['slug']}#^{alvo.ancora}|{escapar_md(t)}]]")
                continue
            nivel = 0 if t.startswith("CAPÍTULO") or t == "CONTRATO DE CONCESSÃO" else (1 if t.startswith("CLÁUSULA") else 2)
            corpo_t = self.toc_corpo.get(t)
            if not corpo_t:
                indice.append("  " * nivel + f"- {escapar_md(t)}")
                continue
            rotulo = corpo_t if norm(corpo_t).replace(" ", "") == norm(t).replace(" ", "") else t
            indice.append("  " * nivel + f"- [[#{corpo_t}|{escapar_md(rotulo)}]]")
        md.append("\n".join(indice))
        # as páginas 3 até a anterior ao corpo são o índice: ficam dentro da lista, sem marcador nem âncora
        md.append("")
        md += self.render(resto, ja=set(range(1, primeira_pag_corpo)))
        return "\n\n".join(x for x in md if x is not None).replace("\n\n\n", "\n\n")

    def casar_titulos(self, corpo: list, toc: list) -> dict[int, tuple[int, int, str]]:
        """Acha cada entrada do índice no corpo. Devolve {id(linha inicial): (n_linhas, nível, texto)}.

        Usa o destino do link (página e altura) quando existe; senão, procura em ordem pelo texto."""
        linhas = [it for it in corpo if isinstance(it, Linha)]
        achados, pos = {}, 0
        for ent, alvo_pag, alvo_y in toc:
            if RE_SUB.match(ent):
                continue  # o índice do PDF lista 19.20 e 19.21 como títulos; no corpo são subcláusulas
            alvo = norm(ent)
            melhor = None
            if alvo_pag is not None and alvo_y is not None:
                perto = [i for i in range(pos, len(linhas))
                         if linhas[i].pag == alvo_pag and abs(linhas[i].topo - alvo_y) < 16]
                candidatos = perto[:1]
            else:
                candidatos = []
            if not candidatos:
                candidatos = range(pos, min(pos + 900, len(linhas)))
            for i in candidatos:
                l0 = norm(linhas[i].texto)
                if l0[:6] != alvo[:6] or RE_SUB.match(linhas[i].texto):
                    continue
                acc = ""
                for k in range(4):
                    if i + k >= len(linhas):
                        break
                    acc = (acc + " " + linhas[i + k].texto).strip()
                    r = difflib.SequenceMatcher(None, norm(acc), alvo).ratio()
                    if r >= 0.85 and (melhor is None or r > melhor[2]):
                        melhor = (i, k + 1, r, acc)
                if melhor and melhor[2] > 0.97:
                    break
            if not melhor:
                self.relatorio.append(f"título do índice não achado no corpo: {ent}")
                continue
            i, k, r, acc = melhor
            nivel = 2 if ent.startswith("CAPÍTULO") or ent == "CONTRATO DE CONCESSÃO" else (3 if ent.startswith("CLÁUSULA") else 4)
            achados[id(linhas[i])] = (k, nivel, re.sub(r"\s+", " ", acc))
            self.toc_corpo[ent] = re.sub(r"\s+", " ", acc)
            if r < 0.999:
                self.relatorio.append(f"título com diferença índice/corpo ({r:.3f}): '{ent}' | corpo: '{acc}'")
            pos = i + k
        return achados

    def paragrafos(self, itens: list, titulos: dict) -> list[Bloco]:
        linhas = [it for it in itens if isinstance(it, Linha)]
        dys = [b.y - a.y for a, b in zip(linhas, linhas[1:]) if a.pag == b.pag and 5 < b.y - a.y < 40]
        passo = statistics.median(dys) if dys else 14.4
        x1s = sorted(l.x1 for l in linhas)
        margem = x1s[int(len(x1s) * 0.9)] if x1s else 540
        blocos: list[Bloco] = []
        cur: Bloco | None = None
        pular = 0
        for idx, it in enumerate(itens):
            if pular:
                pular -= 1
                continue
            if isinstance(it, Bloco):
                blocos.append(it)
                cur = None
                continue
            if id(it) in titulos:
                k, nivel, texto = titulos[id(it)]
                blocos.append(Bloco("titulo", it.pag, it.y, texto=texto, nivel=nivel))
                pular = k - 1
                cur = None
                continue
            novo = cur is None
            if cur is not None:
                ult = cur.linhas[-1]
                marcador = bool(RE_SUB.match(it.texto) or RE_ROMANO.match(it.texto) or RE_LETRA.match(it.texto)
                                or RE_CONS.match(it.texto))
                if self.anexo_modo and not marcador:
                    marcador = bool(RE_N1.match(it.texto) or RE_PAREN.match(it.texto) or RE_BULLET.match(it.texto)
                                    or RE_ART.match(it.texto) or RE_PARAG.match(it.texto) or RE_PUNICO.match(it.texto)
                                    or RE_ROMANO_UP.match(it.texto) or RE_CAP.match(it.texto))
                fecha = bool(re.search(r"[.;:!?]$", ult.texto))
                if it.pag != ult.pag:
                    # capa (pág. 1) e blocos de linhas com quebra (centrados) não se unem à página seguinte
                    novo = (cur.linhas[0].pag == 1 or (marcador and it.x0 <= cur.linhas[0].x0 + 40) or it.negrito != ult.negrito
                            or (fecha and ult.x1 < margem - 30))
                else:
                    dy = it.y - ult.y
                    novo = dy > 1.45 * passo or dy < 0 or (marcador and dy > 1.2 * passo)
                    if it.negrito != ult.negrito and dy > 1.2 * passo:
                        novo = True
                    # texto em espaço duplo: a linha anterior não fecha a frase
                    subt = bool(self.cfg.get("subtitulos_parenteses") and len(cur.linhas) == 1
                                and RE_PAREN.match(ult.texto) and len(ult.texto) <= 110)   # "(a) Disposições Gerais" em linha própria
                    if (novo and 0 < dy <= 2.1 * passo and not fecha and not marcador and not subt
                            and not (ult.negrito and not it.negrito and ult.x1 < margem - 60)
                            and not (self.anexo_modo and it.x0 - ult.x0 > 100)):
                        novo = False
                    if self.anexo_modo and not novo and (
                            RE_BULLET.match(it.texto)   # itens de lista em espaçamento simples
                            or (it.negrito and not ult.negrito and (RE_N1.match(it.texto) or RE_SUB.match(it.texto)))):   # título numerado colado ao texto
                        novo = True
                    if self.cfg.get("titulos_maiusculos") and not novo and not fecha and not marcador:
                        # título em maiúsculas ou negrito (1 ou 2 linhas) seguido de texto normal: outro parágrafo
                        if (all(l.negrito or l.texto.isupper() for l in cur.linhas)
                                and not (it.negrito or it.texto.isupper())):
                            novo = True
                    if self.anexo_modo and not novo:
                        # linha única em negrito curta seguida de texto normal, ou recuo grande (ementa): outro parágrafo
                        if ((ult.negrito and not it.negrito and len(cur.linhas) == 1)
                                or it.x0 - ult.x0 > 100):
                            novo = True
            if novo:
                cur = Bloco("par", it.pag, it.y, linhas=[it])
                blocos.append(cur)
            else:
                cur.linhas.append(it)
        for b in blocos:
            if b.tipo != "par":
                continue
            ns = {len(l.segs) for l in b.linhas}
            if not self.anexo_modo and len(b.linhas) >= 2 and len(ns) == 1 and min(ns) >= 2 and all(
                    abs(l.segs[k][0] - b.linhas[0].segs[k][0]) < 8 for l in b.linhas for k in range(len(l.segs))):
                b.tipo = "tabela"   # colunas lado a lado (ex.: testemunhas)
                b.linhas, b.texto = [[s for _, s in l.segs] for l in b.linhas], ""
                continue
            b.texto = self.juntar(b.linhas)
            if self.anexo_modo:
                b.quebras = b.pag == 1 or (self.cfg.get("modelos") and self.lista_de_campos(b))   # capa e campos de modelo: uma linha por linha
            elif len(b.linhas) >= 2 and all(l.x0 > 150 and l.x1 < 480 for l in b.linhas):
                b.quebras = True    # bloco centrado (capa, assinaturas): uma linha por linha
        return blocos if self.anexo_modo else self.listas_centradas(blocos)

    @staticmethod
    def lista_de_campos(b: Bloco) -> bool:
        """Modelo de documento: linhas curtas que terminam com ":" ou com o campo "[•]" ("Nome:", "Telefone: [•]")
        são campos a preencher; cada um fica na sua linha."""
        ls = b.linhas
        return (len(ls) >= 2 and all(len(l.texto) <= 60 for l in ls)
                and sum(bool(re.search(r"(?::|\[•\]|/ /)$", l.texto.strip())) for l in ls) >= 2)

    @staticmethod
    def juntar(linhas: list[Linha]) -> str:
        out = ""
        for l in linhas:
            t = l.texto
            if not out:
                out = t
            elif re.search(r"\S-$", out) and t[:1].isalnum():
                out += t
            elif re.search(r"https?://\S*[?&=/]$", out):
                out += t
            else:
                out += " " + t
        # sobras de texto justificado nos marcadores: "i i .", "v .", "a .", "G )"
        out = re.sub(r"^((?:[ivxlc] ?)+?) ?([.)])\s", lambda m: m.group(1).replace(" ", "") + m.group(2) + " ", out)
        out = re.sub(r"^([A-Za-z]) ([.)])\s", r"\1\2 ", out)
        # links externos do PDF
        uris = []
        for l in linhas:
            for u in l.links:
                if u not in uris:
                    uris.append(u)
        for u in uris:
            if u.startswith("mailto:") or re.search(re.escape(u.split("//")[-1].rstrip("/")), out):
                continue  # o texto já é o endereço: o GFM cria o link sozinho
            m = re.search(r"(?:Decreto|Lei)[^,;]{0,40}?nº\s*[\d.]+(?:/\d+)?(?:,\s*de\s+\d{1,2}º?\s+de\s+\w+\s+de\s+\d{4})?", out)
            if m and "](" not in m.group(0):
                out = out[:m.start()] + f"[{m.group(0)}]({u})" + out[m.end():]
        return out

    @staticmethod
    def listas_centradas(blocos: list[Bloco]) -> list[Bloco]:
        """Tabelas de uma coluna sem grade (ordem de prevalência na Cláusula 2.2) viram lista numerada."""
        out, i = [], 0
        def centrada(b):
            return (b.tipo == "par" and len(b.linhas) == 1 and b.linhas[0].x0 > 200 and len(b.texto) < 40
                    and not b.linhas[0].negrito)
        while i < len(blocos):
            j = i
            while j < len(blocos) and centrada(blocos[j]):
                j += 1
            if j - i >= 3:
                itens = blocos[i:j]
                texto = "\n".join(f"{k}. {escapar_md(b.texto)}" for k, b in enumerate(itens, 1))
                out.append(Bloco("lista", itens[0].pag, itens[0].y, texto=texto, linhas=[l for b in itens for l in b.linhas]))
                i = j
            else:
                out.append(blocos[i])
                i += 1
        return out

    def numerar(self, blocos: list[Bloco]) -> None:
        clausula = None
        sub = inciso = letra = None
        antes_cap1 = True
        for b in blocos:
            if b.tipo == "titulo":
                if b.texto.startswith("CAPÍTULO"):
                    antes_cap1 = False
                if b.texto.startswith("CLÁUSULA"):
                    clausula = ordinal_clausula(b.texto)
                    if clausula:
                        self.clausulas[str(clausula)] = b.texto
                    sub = inciso = letra = None
                continue
            if b.tipo != "par":
                continue
            t = b.texto
            m = RE_SUB.match(t)
            if m and clausula and m.group(1).split(".")[0] == str(clausula):
                sub, inciso, letra = m.group(1), None, None
                self.ancorar(b, "c" + sub.replace(".", "-"), f"Cláusula {sub}")
                continue
            if m and clausula:
                self.relatorio.append(f"original: número {m.group(1)} dentro da Cláusula {clausula} (p.{b.pag}); âncora com o número literal")
                sub, inciso, letra = m.group(1), None, None
                self.ancorar(b, "c" + sub.replace(".", "-"), f"Cláusula {sub}")
                continue
            if antes_cap1:
                m = RE_CONS.match(t)
                if m:
                    self.ancorar(b, "cons-" + m.group(1).lower(), f"Considerando {m.group(1)}")
                continue
            m = RE_ROMANO.match(t)
            ml = RE_LETRA.match(t)
            if m and not (ml and letra and ml.group(1) == proxima_letra(letra)):
                if sub:
                    inciso, letra = m.group(1), None
                    self.ancorar(b, f"c{sub.replace('.', '-')}-{inciso}", f"Cláusula {sub}, inciso {inciso}")
                continue
            if ml and sub:
                letra = ml.group(1)
                base = f"c{sub.replace('.', '-')}" + (f"-{inciso}" if inciso else "")
                rot = f"Cláusula {sub}" + (f", inciso {inciso}" if inciso else "") + f", alínea {letra}"
                self.ancorar(b, f"{base}-{letra}", rot)

    def ancorar(self, b: Bloco, aid: str, rotulo: str) -> None:
        base, k = aid, 2
        while aid in self.ancoras or aid in self.titulos:
            aid = f"{base}-{k}"
            k += 1
        if aid != base:
            self.relatorio.append(f"original: número repetido; âncora {base} -> {aid} (p.{b.pag})")
        self.ancoras[aid] = rotulo
        b.ancora = aid

    def marcador(self, k: int) -> str:
        """Início da página k do PDF: uma linha "pg. k ^pgk".

        O site estiliza o parágrafo por p[id^="pg"] (quartz/styles/custom.scss).
        No Obsidian, o snippet ocultar-ids-de-bloco.css esconde o ^pgk.
        A âncora é o alvo de [[doc#^pgk]]."""
        self.ancoras[f"pg{k}"] = f"pg. {k}"
        return f"pg. {k} ^pg{k}"

    def unir_tabelas(self, blocos: list[Bloco]) -> list[Bloco]:
        """Tabela que termina no pé de uma página e continua no topo da seguinte (mesmo nº de colunas)
        vira uma só, em quantas páginas for preciso. pag_fim guarda a última página ocupada."""
        out: list[Bloco] = []
        for b in blocos:
            a = out[-1] if out else None
            if (b.tipo == "tabela" and a is not None and a.tipo == "tabela" and a.alt and b.alt
                    and b.pag > (a.pag_fim or a.pag) and b.pag - (a.pag_fim or a.pag) == 1
                    and a.y1 > a.alt - 150 and b.y < 150
                    and max(map(len, a.linhas)) == max(map(len, b.linhas))):
                linhas = b.linhas
                d = 0
                if b.cabecalho and linhas and linhas[0] == a.linhas[0]:
                    d = 1   # cabeçalho repetido na página seguinte (pode ter várias linhas)
                    while d < len(linhas) - 1 and d < len(a.linhas) and linhas[d] == a.linhas[d]:
                        d += 1
                elif linhas:
                    # cabeçalho repetido com as linhas em outra divisão: só células que já são texto do cabeçalho de a
                    hdr = {c.strip() for r in a.linhas[:3] for c in r if c.strip()}
                    while (d < min(4, len(linhas) - 1) and any(c.strip() for c in linhas[d])
                           and all(c.strip() in hdr for c in linhas[d] if c.strip())):
                        d += 1
                if d:
                    # contrato_verificar.py desconta estas palavras da referência
                    self.relatorio.append(f"cabeçalho repetido descartado (p.{b.pag}): "
                                          + " | ".join(c for r in linhas[:d] for c in r if c.strip()))
                    linhas = linhas[d:]
                if linhas and a.linhas:   # linha partida entre páginas: continua a última célula preenchida
                    r0, ul = linhas[0], a.linhas[-1]
                    n0 = max(len(r0), len(ul))
                    r0, ul = r0 + [""] * (n0 - len(r0)), ul + [""] * (n0 - len(ul))
                    cheias = {i for i, c in enumerate(r0) if c.strip()}
                    if (not r0[0].strip() and cheias and ul[0].strip() and cheias <= {i for i, c in enumerate(ul) if c.strip()}
                            and not any(NUMERICA.fullmatch(r0[i].strip()) for i in cheias)):
                        self.relatorio.append(f"tabela p.{b.pag}: linha partida entre páginas, texto junto à linha de cima")
                        a.linhas[-1] = [(x + " " + y).strip() for x, y in zip(ul, r0)]
                        linhas = linhas[1:]
                a.linhas = a.linhas + linhas
                a.y1, a.pag_fim = b.y1, b.pag
                a.ancho = [min(x, y) for x, y in zip(a.ancho, b.ancho)]
            else:
                out.append(b)
        for t in out:   # cabeçalho repetido no meio da tabela (a página reimprime o cabeçalho depois de uma linha partida)
            if t.tipo == "tabela" and len(t.linhas) > 4 and (t.cabecalho or self.cab_doc):
                if t.cabecalho:
                    hdr = {c.strip() for r in t.linhas[:3] for c in r if c.strip()}
                    self.cab_doc |= hdr
                    ini = 3
                else:   # tabela que continua a anterior sem cabeçalho: vale o cabeçalho das tabelas do documento
                    hdr, ini = self.cab_doc, 0
                novas = t.linhas[:ini]
                for r in t.linhas[ini:]:
                    cheias = [c.strip() for c in r if c.strip()]
                    if len(cheias) >= 2 and all(c in hdr for c in cheias) and not any(NUMERICA.fullmatch(c) for c in cheias):
                        self.relatorio.append(f"cabeçalho repetido descartado (p.{t.pag}-{t.pag_fim or t.pag}): " + " | ".join(cheias))
                    else:
                        novas.append(r)
                t.linhas = novas
        return out

    def render(self, blocos: list[Bloco], ja: set[int] | None = None) -> list[str]:
        md, ja = [], ja if ja is not None else set()
        ult = max((b.pag_fim or b.pag for b in blocos), default=0)

        def marca(k: int) -> None:
            """Marcador da página k, antes dele as notas de rodapé das páginas anteriores (fim de cada página do PDF)."""
            for n in sorted(x for x in self.notas_md if x < k and self.notas_md[x]):
                md.extend(self.notas_md.pop(n))
            md.append(self.marcador(k))
            ja.add(k)
        for b in self.unir_tabelas(blocos):
            if b.pag not in ja:
                for k in range(max(ja, default=0) + 1, b.pag + 1):
                    if k not in ja:
                        marca(k)
            if b.tipo == "titulo":
                txt, nota = b.texto, ""
                m = re.search(MARCA_INI + r"(\d+)" + MARCA_FIM + r"$", txt)
                if m and self.guardados[int(m.group(1))].startswith("[^"):
                    # o Quartz põe o número da nota no id do título: a chamada sai do título e vem numa linha abaixo
                    txt, nota = txt[:m.start()].rstrip(), m.group(0)
                md.append("#" * b.nivel + " " + txt)
                if nota:
                    md.append("Nota do título:" + nota)
            elif b.tipo == "subtitulo":
                md.append("**" + escapar_md(b.texto) + "**")
            elif b.tipo == "par" and b.quebras:
                md.append("\\\n".join(escapar_md(self.juntar([l])) for l in b.linhas))
            elif b.tipo == "par" and self.anexo_modo and not b.ancora and all(l.negrito for l in b.linhas):
                md.append("**" + escapar_md(b.texto) + "**")   # parágrafo sem número, todo em negrito
            elif b.tipo == "par":
                md.append(escapar_md(b.texto) + (f" ^{b.ancora}" if b.ancora else ""))
            elif b.tipo == "indice":
                md.append(self.render_indice(b))
            elif b.tipo == "lista":
                md.append(b.texto)
            elif b.tipo == "termo":
                md.append(f"{b.texto} ^{b.ancora}")
            elif b.tipo == "tabela":
                linhas, negrito = b.linhas, frozenset()
                jc = self.cfg.get("juntar_colunas", {}).get(b.pag)
                if jc:   # coluna partida em duas no PDF (ex.: "exten"): junta numa só
                    a, c = jc
                    linhas = [r[:a] + [(r[a] + " " + r[c]).strip()] + r[c + 1:] if len(r) > c else r for r in linhas]
                    self.relatorio.append(f"tabela p.{b.pag}: colunas {a + 1} e {c + 1} juntadas em uma (coluna partida no original)")
                if self.anexo_modo:
                    linhas, negrito, avisos = ajustar_tabela(linhas, b.cabecalho, b.ancho)
                    self.relatorio += [f"tabela p.{b.pag}: {a}" for a in avisos]
                md.append(tabela_md(linhas, b.cabecalho, negrito))
                for k in range(b.pag + 1, (b.pag_fim or b.pag) + 1):   # marcadores das páginas unidas, após a tabela
                    if k not in ja:
                        marca(k)
                md.extend(self.mapas_apos(b))
            elif b.tipo == "aviso":
                md.append(f"> [!info] {b.texto}")
            elif b.tipo == "formula":
                if b.texto:
                    md.append(f"![Fórmula do original, p. {b.pag}](../assets/contrato/img/{b.texto})")
                md.append("Texto da fórmula: " + escapar_md(b.ancora))
            elif b.tipo == "imagem":
                tit = self.titulo_imagem(b.pag)
                if tit:   # título transcrito do quadro de título da imagem: heading pesquisável e texto alternativo
                    md.extend(self.cabecalho_imagem(tit))
                alt = tit["texto"] if tit else (
                    f"{self.cfg.get('alt_imagem', 'Figura do original' if self.anexo_modo else 'Fórmula do original')}, p. {b.pag}")
                md.append(f"![{alt}](../assets/contrato/img/{b.texto})")
        for n in sorted(x for x in self.notas_md if x <= ult):   # notas do fim do trecho
            md.extend(self.notas_md.pop(n))
        return md

    def titulo_imagem(self, pag: int):
        """Título transcrito (dados/contrato/titulos-imagens.json) da imagem da página pag, ou None.
        Devolve {"texto": "2.1.3.N título", "titulo", "num"}; N segue a ordem das páginas (numeração do wiki)."""
        arq = DADOS / "titulos-imagens.json"
        if not arq.exists():
            return None
        info = json.loads(arq.read_text(encoding="utf-8")).get(self.cfg["slug"])
        if not info:
            return None
        pags = sorted(int(k) for k in info["titulos"])
        if str(pag) not in info["titulos"]:
            return None
        num = f"{info['prefixo_numeracao']}.{pags.index(pag) + 1}"
        t = info["titulos"][str(pag)]
        return {"texto": f"{num} {t}", "titulo": t, "num": num, "info": info, "primeira": pag == pags[0]}

    def cabecalho_imagem(self, tit: dict) -> list[str]:
        out = []
        if tit["primeira"]:   # uma vez, antes da primeira imagem
            out.append(f"*{tit['info']['nota_wiki']} Legenda comum das imagens, transcrita do original: {tit['info']['legenda']}*")
        out.append(f"{tit['info']['nivel_heading']} {tit['texto']}")
        return out

    def mapas_apos(self, b: Bloco) -> list[str]:
        """Mapa interativo (iframe) logo depois da tabela indicada. Duas fontes:
        (1) cfg["mapas"][i]["depois_de"]["tabela"]: as primeiras células do cabeçalho;
        (2) dados/contrato/mapas-tabelas.json (gravado por contrato_mapas.py): slug + "contem" (textos que devem
            aparecer nas 3 primeiras linhas da tabela). Os .htm são gerados por contrato_mapas.py."""
        out = []
        lista = [dict(m, legenda=m.get("legenda", LEGENDA_MAPA_ANEXO)) for m in self.cfg.get("mapas", ())]
        arq = DADOS / "mapas-tabelas.json"
        if arq.exists():
            lista += [dict(m, depois_de={"contem": m["contem"]}) for m in
                      json.loads(arq.read_text(encoding="utf-8")) if m["slug"] == self.cfg["slug"]]
        topo = " ".join(" ".join(c.split()) for r in b.linhas[:3] for c in r).lower() if b.linhas else ""
        for m in lista:
            ref = m["depois_de"].get("tabela")
            cont = m["depois_de"].get("contem")
            if m.get("feito") or not b.linhas:
                continue
            if ref and [c.strip() for c in b.linhas[0][:len(ref)]] != ref:
                continue
            if cont and not all(" ".join(t.split()).lower() in topo for t in cont):
                continue
            if not ref and not cont:
                continue
            m["feito"] = True
            m_orig = next((x for x in self.cfg.get("mapas", ()) if x.get("htm") == m["htm"]), None)
            if m_orig is not None:
                m_orig["feito"] = True
            out.append(m["legenda"])
            out.append(f'<iframe src="../assets/contrato/mapas/{m["htm"]}" width="100%" height="600px" frameborder="0"></iframe>')
            self.relatorio.append(f"mapa interativo embutido após a tabela p.{b.pag}: {m['htm']}")
        return out

    # -------------------------------------------------------- anexos e apêndices de texto
    def anexo(self, itens: list) -> str:
        """Anexos e apêndices de texto (sem índice _Toc). A estrutura vem da numeração:

        "N. TÍTULO" -> ##; "N.N. Título curto" -> ###; níveis mais fundos -> ####;
        itens com texto corrido -> parágrafo com ^iN-N; incisos/alíneas -> ^iN-N-iv, ^iN-N-a, ^iN-N-iv-a.
        Título numerado não leva "^id" (o Quartz só aplica ^id em <p>/<li>): o id vai em self.titulos
        e contrato_links.py liga com [[slug#texto do título]]. Decreto (Anexo 1): ^art11, ^art11-p1, ^art11-pu."""
        por_pag: dict[int, list] = collections.defaultdict(list)
        for it in itens:
            if isinstance(it, Linha):
                por_pag[it.pag].append(it)
        pags_idx = {n for n, ls in por_pag.items()
                    if n > 1 and sum(bool(re.search(r"\.{5,}", l.texto)) for l in ls) >= 3}
        linhas_idx = sorted((it for it in itens if isinstance(it, Linha) and it.pag in pags_idx),
                            key=lambda l: (l.pag, l.y))
        outros = [it for it in itens if not (isinstance(it, Linha) and it.pag in pags_idx)]
        extra, entradas = [], []
        if linhas_idx:   # índice com linhas pontilhadas e número de página, sem links no PDF
            acc = ""
            for l in linhas_idx:
                if norm(l.texto) in ("índice", "sumário"):
                    extra.append(Bloco("titulo", l.pag, l.y, texto=l.texto.upper(), nivel=2))
                    continue
                m = re.match(r"^(.*?)\s*\.{2,}\s*(\d+)?\s*$", l.texto)
                if m:
                    entradas.append(((acc + " " + m.group(1)).strip(), m.group(2) or ""))
                    acc = ""
                else:
                    acc = (acc + " " + l.texto).strip()
            if acc:
                entradas.append((acc, ""))
            extra.append(Bloco("indice", linhas_idx[0].pag, linhas_idx[0].y + 1, linhas=entradas))
        titulos = self.titulos_modelos(outros, entradas) if self.cfg.get("modelos") else {}
        blocos = self.paragrafos(outros, titulos) + extra
        blocos.sort(key=lambda b: (b.pag, b.y))
        return "\n\n".join(self.render(self.numerar_anexo(blocos)))

    def titulos_modelos(self, itens: list, entradas: list[tuple[str, str]]) -> dict:
        """Anexo 18: cada "N) MODELO DE ..." do índice vira título (##) na página indicada. Devolve o dict de paragrafos()."""
        achados = {}
        for t, pg in entradas:
            m = re.match(r"(\d{1,2})\)\s", t)
            if not m or not pg:
                continue
            ls = [l for l in itens if isinstance(l, Linha) and l.pag == int(pg)]
            for i, l in enumerate(ls):
                if not l.texto.startswith(m.group(0)):
                    continue
                acc, melhor = "", None
                for k in range(i, min(i + 4, len(ls))):
                    acc = (acc + " " + ls[k].texto).strip()
                    r = difflib.SequenceMatcher(None, norm(acc), norm(t)).ratio()
                    if r >= 0.9 and (melhor is None or r > melhor[0]):
                        melhor = (r, k - i + 1, acc)
                if melhor:
                    achados[id(l)] = (melhor[1], 2, melhor[2])
                    self.h1.setdefault(m.group(1), melhor[2])
                    self.h1_todos.append(melhor[2])
                    if melhor[0] < 0.999:
                        self.relatorio.append(f"original: título do modelo difere do índice (p.{pg}): índice '{t}' | corpo '{melhor[2]}'")
                    break
            else:
                self.relatorio.append(f"título do modelo não achado no corpo: {t} (p.{pg})")
        return achados

    def id_livre(self, aid: str) -> str:
        base, k = aid, 2
        while aid in self.ancoras or aid in self.titulos:
            aid, k = f"{base}-{k}", k + 1
        if aid != base:
            self.relatorio.append(f"original: número repetido; id {base} -> {aid}")
        return aid

    def numerar_anexo(self, blocos: list[Bloco]) -> list[Bloco]:
        out: list[Bloco] = []
        item = art = None          # id do item corrente (base dos incisos) e do artigo do decreto
        decreto_ok = False
        prefixo = "dec-art"        # artigos do decreto; depois da linha "ANEXO" vêm os do regulamento (art1...)
        inciso = letra = None
        i = 0
        propria = self.cfg.get("clausulas_proprias")   # Anexo 8 e Apêndice D: cláusulas do próprio documento (^cN-N)
        while i < len(blocos):
            b = blocos[i]
            i += 1
            if b.tipo != "par" or b.pag == 1:
                out.append(b)
                continue
            t = b.texto
            if any(b.pag >= pg and re.match(rx, limpa(t)) for rx, pg in self.cfg.get("h2", ())):
                nl = next((n for rx, n in self.cfg.get("titulo_dividido", {}).items() if re.match(rx, limpa(t))), None)
                if nl and len(b.linhas) > nl:
                    # "ANEXO I" + "MODELO DE TERMO DE ADESÃO" é o título; o resto (em negrito) é o título do termo
                    cab = " – ".join(self.juntar([l]) for l in b.linhas[:nl])
                    resto = self.juntar(b.linhas[nl:])
                    while (i < len(blocos) and blocos[i].tipo == "par" and blocos[i].pag == b.pag
                           and len(blocos[i].linhas) <= 2 and all(l.negrito for l in blocos[i].linhas)):
                        resto += " " + blocos[i].texto
                        i += 1
                    out.append(Bloco("titulo", b.pag, b.y, texto=cab, nivel=2))
                    out.append(Bloco("subtitulo", b.pag, b.y + 0.1, texto=resto))
                    self.relatorio.append(f"original: título em várias linhas separado em título '{cab}' e título do termo '{resto}' (p.{b.pag})")
                else:
                    out.append(Bloco("titulo", b.pag, b.y, texto=t, nivel=2))
                item = inciso = letra = None
                continue
            if self.cfg.get("decreto") and not decreto_ok:
                decreto_ok = True   # Anexo 1: o decreto vem primeiro, depois o regulamento
                out.append(Bloco("titulo", b.pag, b.y - 1, texto="Decreto nº 68.695, de 11 de julho de 2024", nivel=2))
            if t.strip() == "ANEXO" and self.cfg.get("decreto"):
                prefixo, item, art = "reg-art", None, None
                out.append(Bloco("titulo", b.pag, b.y - 1, texto="Regulamento da Concessão", nivel=2))
            if RE_CAP.match(t):   # decreto: "CAPÍTULO IV" + título centrado na linha seguinte
                titulo = re.sub(r"^(CAPÍTULO\s+[IVXLC]+)\s+(?=\S)", r"\1 – ", t)
                if (i < len(blocos) and blocos[i].tipo == "par" and blocos[i].pag == b.pag
                        and len(blocos[i].linhas) <= 2 and not RE_ART.match(blocos[i].texto)):
                    titulo += " – " + blocos[i].texto
                    i += 1
                out.append(Bloco("titulo", b.pag, b.y, texto=titulo, nivel=3))
                item = art = inciso = letra = None
                continue
            m1 = RE_N1.match(t)
            if m1:
                resto = m1.group(2)
                maiuscula = resto == resto.upper() and re.search(r"[A-ZÁÉÍÓÚÂÊÔÃÕÇ]", resto)
                negrito = all(l.negrito for l in b.linhas) and not re.search(r"[.;:,]$", resto)
                if len(t) <= 200 and (maiuscula or negrito) and propria:
                    self.clausulas.setdefault(m1.group(1), limpa(t))   # título da cláusula, como no contrato
                    out.append(Bloco("titulo", b.pag, b.y, texto=t, nivel=3))
                    item, inciso, letra = "c" + m1.group(1), None, None
                    continue
                if len(t) <= 200 and (maiuscula or negrito):
                    aid = self.id_livre("i" + m1.group(1))
                    self.titulos[aid] = limpa(t)
                    self.h1.setdefault(m1.group(1), limpa(t))
                    self.h1_todos.append(limpa(t))
                    out.append(Bloco("titulo", b.pag, b.y, texto=t, nivel=2))
                    item, inciso, letra = aid, None, None
                    continue
                self.ancorar(b, ("c" if propria else "i") + m1.group(1), f"item {m1.group(1)}")
                item, inciso, letra = b.ancora, None, None
                out.append(b)
                continue
            m = RE_SUB.match(t)
            if m and propria:
                num = m.group(1)
                self.ancorar(b, "c" + num.replace(".", "-"), f"Cláusula {num}")
                item, inciso, letra = b.ancora, None, None
                out.append(b)
                continue
            if m:
                num, resto = m.group(1), t[m.end():].strip()
                if len(b.linhas) == 1 and len(resto) <= 90 and resto[:1].isupper() and not re.search(r"[.;:,]$", resto):
                    aid = self.id_livre("i" + num.replace(".", "-"))   # item que é título: sem ^id
                    self.titulos[aid] = limpa(t)
                    out.append(Bloco("titulo", b.pag, b.y, texto=t, nivel=min(num.count(".") + 2, 4)))
                else:
                    self.ancorar(b, "i" + num.replace(".", "-"), f"item {num}")
                    aid = b.ancora
                    out.append(b)
                item, inciso, letra = aid, None, None
                continue
            if (self.cfg.get("titulos_maiusculos") and len(t) <= 200 and not RE_BULLET.match(t)
                    and all(l.negrito or l.texto.isupper() for l in b.linhas)):
                nivel = 2 if re.match(r"(CAPÍTULO|ANEXO)\b", t) else 3
                neg = [l for l in b.linhas if l.negrito]
                if nivel == 2 and neg and len(neg) < len(b.linhas) and all(l.negrito for l in b.linhas[:len(neg)]):
                    # "CAPÍTULO 4" + título em negrito; a linha seguinte (sem negrito) é o subtítulo
                    t, sub = self.juntar(neg), self.juntar(b.linhas[len(neg):])
                    out.append(Bloco("titulo", b.pag, b.y, texto=t, nivel=2))
                    out.append(Bloco("subtitulo", b.pag, b.y + 0.1, texto=sub))
                    self.relatorio.append(f"original: título '{t}' separado do subtítulo '{sub}' (p.{b.pag})")
                else:
                    out.append(Bloco("titulo", b.pag, b.y, texto=t, nivel=nivel))
                mc = re.match(r"(CAPÍTULO \d+|ANEXO [A-Z])\b", t)
                if mc:
                    self.h1.setdefault(mc.group(1), limpa(t))   # alvo do índice ("CAPÍTULO 1 ... 5")
                item = inciso = letra = None
                continue
            ma, mp = RE_ART.match(t), RE_PARAG.match(t)
            if ma:
                self.ancorar(b, prefixo + ma.group(1), f"Artigo {ma.group(1)}")
                item = art = b.ancora
                inciso = letra = None
            elif mp or RE_PUNICO.match(t):
                self.ancorar(b, f"{art or 'x'}-" + (f"p{mp.group(1)}" if mp else "pu"), "Parágrafo")
                item, inciso, letra = b.ancora, None, None
            elif RE_BULLET.match(t):
                b.tipo, b.texto = "bullet", RE_BULLET.sub("", t)
            elif item:
                mpar = RE_PAREN.match(t)
                ml = RE_LETRA.match(t) or (mpar if mpar and len(mpar.group(1)) == 1 else None)
                mr = RE_ROMANO.match(t) or RE_ROMANO_UP.match(t) or (
                    mpar if mpar and re.fullmatch(r"[ivxlc]+", mpar.group(1)) else None)
                continua = bool(ml and letra and ml.group(1) == proxima_letra(letra))
                if mr and not continua:
                    inciso, letra = mr.group(1).lower(), None
                    self.ancorar(b, f"{item}-{inciso}", f"inciso {inciso} do item {item}")
                elif ml:
                    letra = ml.group(1)
                    self.ancorar(b, f"{item}-{inciso}-{letra}" if inciso else f"{item}-{letra}",
                                 f"alínea {letra} do item {item}")
            out.append(b)
        # marcadores de lista consecutivos (mesma página) viram uma lista Markdown
        res: list[Bloco] = []
        for b in out:
            if b.tipo == "bullet":
                linha = "- " + escapar_md(b.texto)
                if res and res[-1].tipo == "lista" and res[-1].pag == b.pag and res[-1].nivel == -1:
                    res[-1].texto += "\n" + linha
                else:
                    res.append(Bloco("lista", b.pag, b.y, texto=linha, nivel=-1))
            else:
                res.append(b)
        return res

    def render_indice(self, b: Bloco) -> str:
        """Índice do PDF (linhas pontilhadas): lista com link para o título "N. ..." e a página original.

        O alvo é o título do corpo de mesmo número; se o texto não bate, procura outro título de texto igual.
        Divergências entre índice e corpo (número ou texto) ficam no relatório e o rótulo do índice é mantido."""
        def corpo(t: str) -> str:
            return norm(re.sub(r"^\d{1,2}[.)]\s*", "", t))
        rows = []
        for t, pg in b.linhas:
            m = re.match(r"(\d{1,2})[.)]", t)
            mc = None if m else re.match(r"(CAPÍTULO \d+|ANEXO [A-Z])\b", t)
            if mc and self.h1.get(mc.group(1)):   # Anexo 19: "CAPÍTULO N ..." / "ANEXO A ..." do sumário
                alvo = self.h1[mc.group(1)]
                if not norm(alvo).startswith(norm(t)):   # o título do corpo pode trazer o subtítulo na linha de baixo
                    self.relatorio.append(f"original: índice diverge do corpo: o índice diz '{t}' (p. {pg}); o corpo diz '{alvo}'")
                rows.append(f"- [[#{alvo}|{escapar_md(t)}]]" + (f" (p. {pg})" if pg else ""))
                continue
            alvo = self.h1.get(m.group(1)) if m else None
            rot = (m.group(0) + " " + escapar_md(t[m.end():].strip())) if m else escapar_md(t)   # "1." fora de início de linha
            if m:
                txt = corpo(t)
                sim = lambda h: difflib.SequenceMatcher(None, txt, corpo(h)).ratio()
                if not alvo or sim(alvo) < 0.85:
                    outro = max(self.h1_todos, key=sim, default=None)
                    if outro and sim(outro) >= 0.85:
                        self.relatorio.append(f"original: índice diverge do corpo: o índice numera '{t}' (p. {pg}); o corpo numera '{outro}'")
                        alvo = outro
                    elif alvo:
                        self.relatorio.append(f"original: índice diverge do corpo: o índice diz '{t}' (p. {pg}); o corpo diz '{alvo}'")
            rows.append((f"- [[#{alvo}|{rot}]]" if alvo else f"- {rot}") + (f" (p. {pg})" if pg else ""))
        return "\n".join(rows)

    # -------------------------------------------------------- Anexo 16 (glossário)
    def glossario(self, itens: list) -> str:
        """Anexo 16: tabela termo/definição e lista de abreviaturas (nº, sigla, conceito).

        Cada termo vira um parágrafo com âncora (^t-...), alvo dos links de termos no site."""
        tabelas = [it for it in itens if isinstance(it, Bloco) and it.tipo == "tabela"]
        outros = [it for it in itens if not (isinstance(it, Bloco) and it.tipo == "tabela")]
        blocos = self.paragrafos(outros, {})
        for b in blocos:
            if (b.tipo == "par" and b.pag > 1 and len(b.linhas) == 1 and b.linhas[0].negrito
                    and b.texto.isupper() and len(b.texto) < 60):
                b.tipo, b.nivel = "titulo", 2
        saida, entradas = [], []
        for b in sorted(blocos + tabelas, key=lambda b: (b.pag, b.y)):
            if b.tipo != "tabela":
                saida.append(b)
                continue
            for row in b.linhas:
                num, cel = ("", row) if len(row) == 2 else (row[0], row[1:3])
                termo, defin = (cel + ["", ""])[:2]
                if norm(termo) == "termo definido" and norm(defin) == "conceito":
                    continue
                if not termo and not num and entradas:
                    entradas[-1].linhas[1] = (entradas[-1].linhas[1] + " " + defin).strip()   # linha partida entre páginas
                elif termo and not defin and entradas:
                    entradas[-1].linhas[0] = entradas[-1].linhas[0] + " " + termo          # termo partido entre páginas
                elif termo or defin:
                    e = Bloco("termo", b.pag, b.y, linhas=[termo, defin, num])
                    saida.append(e)
                    entradas.append(e)
        mapa, abrevs = {}, {}
        for e in entradas:
            termo, defin, num = e.linhas
            prefixo = "a-" if num else "t-"
            aid = prefixo + slug_ascii(termo)[:60]
            base, k = aid, 2
            while aid in self.ancoras:
                aid, k = f"{base}-{k}", k + 1
            self.ancoras[aid] = termo
            e.ancora = aid
            e.texto = (f"{num} " if num else "") + f"**{escapar_md(termo)}**: {escapar_md(defin)}"
            for alias in re.split(r"\s+ou\s+", termo):
                alias = alias.strip()
                if len(alias) > 1 and alias == alias.upper():
                    (abrevs if num else mapa).setdefault(alias, f"{self.cfg['slug']}#^{aid}")
        (DADOS / "termos.json").write_text(json.dumps({"termos": dict(sorted(mapa.items())),
                                                      "abreviaturas": dict(sorted(abrevs.items()))},
                                                     ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        self.relatorio.append(f"glossário: {sum(1 for e in entradas if not e.linhas[2])} termos, "
                              f"{sum(1 for e in entradas if e.linhas[2])} abreviaturas; {len(mapa)} formas para link")
        return "\n\n".join(self.render(saida))

    # -------------------------------------------------------- página final
    def pagina(self, corpo: str) -> str:
        f, bt = self.fonte, chr(96)
        if f.get("artesp_pdf"):
            origem = f"[{f['arquivo']}]({f['artesp_pdf']})"
        else:
            origem = f"{bt}{f['raw']}{bt}"
        confere = (f" Arquivo idêntico ao do pacote publicado pela ARTESP ([{f['artesp_recurso']}]({f['artesp_conjunto']}); "
                   f"SHA-256 conferido em {f['conferido_em']}).") if f.get("artesp_confere") else ""
        corpo, n_mask = mascarar(corpo)
        if n_mask:
            self.relatorio.append(f"dado pessoal omitido: {n_mask}")
        cab = [
            "---",
            f'title: "{self.cfg["titulo"]}"',
            "termos_do_contrato: true",
            "---",
            "",
            f"# {self.cfg['titulo']}",
            "",
            f"**Resumo**: {self.cfg['resumo']}",
            "",
            f"**Fontes**: {origem}, {self.doc.page_count} páginas, SHA-256 {bt}{f['sha256'][:16]}…{bt}.{confere}",
            "",
            f"**Última atualização**: {date.today().isoformat()}",
            "",
            "> [!note] Texto integral reproduzido do documento oficial; não editar à mão",
            f"> Página gerada por {bt}scripts/contrato_para_md.py{bt}. Cabeçalhos e rodapés repetidos foram removidos. "
            "Os marcadores \"pg. N\" indicam o início de cada página do PDF. Análises ficam em páginas próprias, "
            "como [[contrato-concessao-nova-raposo]]." + (f"\n> {nota_mascara(URL_PACOTE_CONTRATO)}" if n_mask else ""),
            "",
            "---",
            "",
        ]
        return "\n".join(cab) + corpo.strip() + "\n"


# ---------------------------------------------------------------- dados pessoais (decisão do usuário, 2026-11-26)
# As páginas publicadas omitem identificadores pessoais dos signatários (CPF, RG, e-mail pessoal, telefone celular,
# agência e conta bancária). Ficam os nomes, os cargos, a razão social, o CNPJ e os e-mails e endereços institucionais.
# O original continua público no pacote da ARTESP.
URL_CONJUNTO_ARTESP = "https://dadosabertos.artesp.sp.gov.br/dataset/editais-e-contratos-de-concessoes-rodoviarias"
URL_PACOTE_CONTRATO = ("https://dadosabertos.artesp.sp.gov.br/dataset/b2ac626a-6425-4c74-80ef-9e95a5409f5f/resource/"
                       "4371010d-1b39-461a-9e53-92c66fd40633/download/raposo-castello-contrato_anexos-e-apendices.rar")
URL_PACOTE_TERMO = ("https://dadosabertos.artesp.sp.gov.br/dataset/b2ac626a-6425-4c74-80ef-9e95a5409f5f/resource/"
                    "896203e5-6ae7-4d5a-b503-f63fbbf80c36/download/raposo-castello-termo-e-esclarecimentos.rar")
EMAILS_INSTITUCIONAIS = {"der", "protocolo", "protocolospi", "leiloes", "bradesco.bilateral", "dataroom", "novasconcessoes"}
_PESSOAIS = [
    (re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"), "[CPF omitido]"),
    (re.compile(r"(?<=\bCPF)((?:\s+n[ºo°]\.?)?\s*:?\s*)\d{11}\b"), r"\1[CPF omitido]"),
    (re.compile(r"(?<=\bCPE)((?:\s+n[ºo°]\.?)?\s*:?\s*)\d{11}\b"), r"\1[CPF omitido]"),
    (re.compile(r"(?<=\bRG)(\s+n[ºo°]\.?:?\\?\s*)\d[\d.\-xX]*(?:\s*[—–-]\s*SSP/[A-Z]{2})?"), r"\1[RG omitido]"),
    (re.compile(r"(?i:conta corrente)([^\d.;|]{0,40}?n[ºo°]\.?\s*)\d[\d.-]*"), r"conta corrente\1[conta omitida]"),
    (re.compile(r"(?i:ag[êe]ncia)(\s+n[ºo°]\.?)?(\s+)\d[\d.-]*"), r"agência\1\2[conta omitida]"),
    (re.compile(r"(?:\+55\s)?(?:\d{2}\s)?9\d{4}-\d{4}\b"), "[telefone omitido]"),
    # e-mail com o @ lido errado pelo OCR (Juliana.SilveiraDecorodovias.com.br)
    (re.compile(r"\b[A-Za-z]+\.[A-Za-z]+[^\s]{0,4}?(?:ecorodovias|conoroeste|ecoroeste|houer|ecovias)\.com\.br"), "[e-mail omitido]"),
]
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def mascarar(texto: str) -> tuple[str, int]:
    """Troca os identificadores pessoais por marcadores. Devolve (texto, quantidade de trocas)."""
    n = 0
    for rx, rep in _PESSOAIS:
        texto, k = rx.subn(rep, texto)
        n += k

    def email(m):
        nonlocal n
        if m.group(0).split("@")[0].lower() in EMAILS_INSTITUCIONAIS:
            return m.group(0)
        n += 1
        return "[e-mail omitido]"
    return _EMAIL.sub(email, texto), n


def nota_mascara(url_pacote: str) -> str:
    return ("Dados pessoais dos signatários (CPF, RG, e-mail pessoal, conta bancária) foram omitidos nesta página. "
            f"Consulte-os no documento original publicado pela ARTESP: [pacote do documento]({url_pacote}) "
            f"([conjunto de dados]({URL_CONJUNTO_ARTESP})).")


# ---------------------------------------------------------------- fontes.toml
def criar_fontes() -> None:
    if FONTES.exists():
        sys.exit(f"{FONTES} já existe; edite à mão.")
    linhas = list(csv.DictReader((DADOS / "checksums.csv").open(encoding="utf-8")))
    hoje = json.loads((DADOS / "pacote-artesp.json").read_text(encoding="utf-8"))["verificado_em"]
    out = ["# Origem de cada documento do contrato. O gerador escreve a linha **Fontes** a partir daqui.",
           "# Para trocar a origem raw/ pelo link da ARTESP, preencha artesp_pdf e gere de novo.",
           "# artesp_confere: o SHA-256 do arquivo no zip local é igual ao do RAR da ARTESP.", ""]
    for l in linhas:
        if not l["sha256_zip"]:
            continue
        out += ["[[documento]]",
                f'arquivo = "{l["arquivo"]}"',
                f'raw = "raw/Lote 34 - Ecovias Raposo-Castelo.zip › {PASTA_ZIP}{l["arquivo"]}"',
                f'artesp_conjunto = "{CKAN_CONJUNTO}"',
                f'artesp_recurso = "{CKAN_RECURSO}"' if l["sha256_artesp"] else 'artesp_recurso = ""',
                'artesp_pdf = ""',
                f'sha256 = "{l["sha256_zip"]}"',
                f'artesp_confere = {"true" if l["situacao"] == "igual" else "false"}',
                f'conferido_em = "{hoje}"', ""]
    FONTES.write_text("\n".join(out), encoding="utf-8", newline="\n")
    print("gravado", FONTES)


def ler_fontes() -> dict:
    d = tomllib.loads(FONTES.read_text(encoding="utf-8"))
    return {nfc(x["arquivo"]): x for x in d["documento"]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("docs", nargs="*")
    ap.add_argument("--criar-fontes", action="store_true")
    ap.add_argument("--debug", help="páginas para listar as linhas extraídas, ex.: 9,10")
    a = ap.parse_args()
    if a.criar_fontes:
        criar_fontes()
        return
    fontes = ler_fontes()
    ancoras_path = DADOS / "ancoras.json"
    todas = json.loads(ancoras_path.read_text(encoding="utf-8")) if ancoras_path.exists() else {}
    for chave in a.docs:
        cv = Conversor(chave, fontes)
        if a.debug:
            for n in map(int, a.debug.split(",")):
                for l in linhas_da_pagina(cv.doc[n - 1], []):
                    print(f"p{n} y{l.y:<6.0f}x{l.x0:<5.0f}{'B' if l.negrito else ' '}| {l.texto[:120]}")
            continue
        corpo = cv.converter()
        SAIDA_MD.mkdir(parents=True, exist_ok=True)
        destino = SAIDA_MD / f"{cv.cfg['slug']}.md"
        destino.write_text(cv.pagina(corpo), encoding="utf-8", newline="\n")
        todas[cv.cfg["slug"]] = {"ancoras": cv.ancoras, "clausulas": cv.clausulas}
        if cv.titulos:
            todas[cv.cfg["slug"]]["titulos"] = cv.titulos
        (DADOS / f"relatorio-{cv.cfg['slug']}.txt").write_text("\n".join(cv.relatorio) + "\n", encoding="utf-8", newline="\n")
        print(f"{chave}: {destino.relative_to(RAIZ)} ({destino.stat().st_size // 1024} KB), "
              f"{len(cv.ancoras)} âncoras, {len(cv.relatorio)} linhas no relatório")
    if not a.debug:
        ancoras_path.write_text(json.dumps(todas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
