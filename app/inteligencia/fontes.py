"""Fontes públicas fora do site: base do CNPJ, registro do domínio e reputação. (Dono: Claude B)"""
import re
from datetime import date
from urllib.parse import urlsplit

import httpx

from .. import config
from ..coleta.limpeza import dominio_raiz, pertence
from ..modelos import Coleta, Dominio, Empresa, Enriquecimento, Reputacao
from .reputacao import pesquisar

# Domínios de plataforma: a idade e a reputação deles não são as da loja.
COMPARTILHADOS = ("myshopify.com", "lojavirtualnuvem.com.br", "nuvemshop.com.br", "lojaintegrada.com.br", "hotmart.com",
                  "kiwify.com.br", "eduzz.com", "wixsite.com", "mercadolivre.com.br", "shopee.com.br", "amazon.com.br",
                  "instagram.com", "facebook.com", "tiktok.com", "youtube.com", "linktr.ee", "beacons.ai", "yampi.com.br")


def consultar_cnpj(cnpj: str, cliente: httpx.Client) -> Empresa | None:
    resposta = cliente.get(f"{config.BRASILAPI_URL}/{cnpj}")
    if resposta.status_code != 200:
        return None
    d = resposta.json()
    return Empresa(
        cnpj=cnpj, razao_social=d.get("razao_social") or "", nome_fantasia=d.get("nome_fantasia") or "",
        situacao=(d.get("descricao_situacao_cadastral") or "").upper(), abertura=d.get("data_inicio_atividade") or "",
        porte=(d.get("porte") or "").upper(), mei=bool(d.get("opcao_pelo_mei")), capital_social=d.get("capital_social"),
        atividade=d.get("cnae_fiscal_descricao") or "", cidade=d.get("municipio") or "", uf=d.get("uf") or "",
        fonte="BrasilAPI (base pública do CNPJ)",
    )


def consultar_dominio(dominio: str, cliente: httpx.Client) -> Dominio | None:
    base = config.RDAP_BR_URL if dominio.endswith(".br") else config.RDAP_URL
    resposta = cliente.get(f"{base}/{dominio}")
    if resposta.status_code != 200:
        return None
    data = next((e.get("eventDate", "")[:10] for e in resposta.json().get("events", [])
                 if e.get("eventAction") == "registration"), "")
    if not data:
        return None
    return Dominio(dominio=dominio, registrado_em=data, idade_dias=(date.today() - date.fromisoformat(data)).days, fonte="RDAP")


def nome_para_busca(coleta: Coleta, empresa: Empresa | None) -> str:
    if empresa and (empresa.nome_fantasia or empresa.razao_social):
        return empresa.nome_fantasia or empresa.razao_social
    titulo = re.split(r"\s[|\-–—:•]\s|\|", coleta.titulo)[0].strip()
    if titulo.lower() in ("", "home", "início", "inicio", "loja", "bem-vindo"):
        titulo = ""
    return titulo or coleta.alvo.usuario


def enriquecer(coleta: Coleta) -> Enriquecimento:
    extra = Enriquecimento()
    if coleta.status == "invalida":
        return extra
    host = urlsplit(coleta.url_final or coleta.alvo.url).hostname or ""
    raiz = dominio_raiz(host) if "." in host and not host.replace(".", "").isdigit() else ""
    proprio = raiz if raiz and not pertence(raiz, COMPARTILHADOS) else ""
    with httpx.Client(timeout=config.TIMEOUT_SITE, follow_redirects=True, headers={"User-Agent": "RaioX360/0.1"}) as cliente:
        for cnpj in coleta.cnpjs[:2]:
            try:
                extra.empresa = consultar_cnpj(cnpj, cliente)
            except Exception as erro:
                extra.avisos.append(f"falha ao consultar o CNPJ: {type(erro).__name__}")
            if extra.empresa:
                break
        if proprio and coleta.status != "quebrada":
            try:
                extra.dominio = consultar_dominio(proprio, cliente)
            except Exception as erro:
                extra.avisos.append(f"falha ao consultar o domínio: {type(erro).__name__}")
    if coleta.status != "quebrada":
        try:
            extra.reputacao = pesquisar(nome_para_busca(coleta, extra.empresa) or proprio, proprio, extra.empresa)
        except Exception as erro:
            extra.avisos.append(f"falha na busca de reputação: {type(erro).__name__}: {str(erro)[:150]}")
            extra.reputacao = Reputacao(resumo="A busca de reputação falhou.")
    return extra
