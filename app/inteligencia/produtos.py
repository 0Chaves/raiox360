"""Qual produto Appmax combina com o lead, e por quê. (Dono: Claude B)"""
import json
import re

from ..config import RAIZ
from ..modelos import NOMES_SEGMENTO, Coleta, Recomendacao

CATALOGO = RAIZ / "conhecimento" / "produtos_appmax.json"
ANUNCIOS = {"Meta Pixel", "Google Ads", "TikTok Pixel"}
ENTERPRISE_E_PRONTAS = {"Shopify", "VTEX", "Nuvemshop", "Loja Integrada"}


def catalogo() -> list[dict]:
    return json.loads(CATALOGO.read_text(encoding="utf-8"))["produtos"]


def gatilhos(c: Coleta, segmento: str, risco: int) -> dict[str, str]:
    g = {}
    if c.plataforma == "Shopify":
        g["shopify"] = "a loja é Shopify"
    if c.plataforma in ENTERPRISE_E_PRONTAS:
        g["carteiras"] = f"a Appmax oferece carteira digital em {c.plataforma}"
    if (c.preco_mediano or 0) >= 200:
        g["ticket_alto"] = f"preço típico perto de R$ {c.preco_mediano:.0f}"
    if ANUNCIOS & set(c.marketing):
        g["anuncios"] = "paga por anúncio, então venda perdida é tráfego desperdiçado"
    if "assinatura" in c.sinais_digitais or re.search(r"(?i)\bassinatura\b|plano mensal|recorrente", c.texto):
        g["recorrencia"] = "há sinais de assinatura ou cobrança recorrente"
    if segmento == "D":
        g["digital"] = "vende produto digital"
    if segmento == "E":
        g["grande"] = "tem volume para rotear entre adquirentes"
    if c.alvo.tipo in ("rede_social", "agregador", "whatsapp") or (c.whatsapp and not c.plataforma):
        g["venda_social"] = "vende por rede social ou WhatsApp"
    if risco >= 35:
        g["risco"] = "há sinais de risco que pedem proteção"
    if c.status == "ok" and not c.plataforma:
        g["sem_plataforma"] = "sem plataforma conhecida"
    return g


def recomendar(c: Coleta, segmento: str, risco: int, quantos: int = 3) -> list[Recomendacao]:
    ativos = gatilhos(c, segmento, risco)
    pontuados = []
    for produto in catalogo():
        achados = [ativos[g] for g in produto["gatilhos"] if g in ativos]
        pontos = 3 * len(achados) + 2 * (segmento in produto["segmentos"]) + produto.get("base", 0)
        pontuados.append((pontos, produto, achados))
    pontuados.sort(key=lambda t: -t[0])
    saida = []
    for _, produto, achados in pontuados[:quantos]:
        porque = "; ".join(achados) or f"combina com o perfil {NOMES_SEGMENTO[segmento]}"
        saida.append(Recomendacao(produto=produto["nome"], porque=porque[:1].upper() + porque[1:] + ".", abordagem=produto["abordagem"]))
    return saida
