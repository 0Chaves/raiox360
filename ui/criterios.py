"""Os critérios da nota, para a aba "Critérios" da tela. (Dono: Claude C)

A nota é calculada em app/inteligencia/pontuacao.py (do B). Esta tabela espelha aquele código para quem lê a tela;
tests/test_fluxo.py confere que cada critério daqui ainda existe lá. A parte "no último lote" não espelha nada: soma
os sinais que o próprio algoritmo gravou em cada raio-x.
"""
import re
from collections import defaultdict

from app.inteligencia.lentes import DIGITAIS, ENTERPRISE, PRONTAS
from app.inteligencia.pontuacao import DOMINIO_ANTIGO_ANOS, PESO_DOMINIO_ANTIGO, TETO_INDICIOS, TETO_NAO_ACHADO
from app.inteligencia.produtos import ANUNCIOS
from app.modelos import RaioX

BASE = {"potencial": 20, "risco": 15}
NAO_ACHADO = f"(*) os itens marcados com * somam no máximo +{TETO_NAO_ACHADO} juntos"


def _lista(nomes) -> str:
    return ", ".join(sorted(nomes))


# (eixo, critério, quando conta, pontos)
CRITERIOS = [
    ("potencial", "Plataforma de grande operação", _lista(ENTERPRISE), "+25"),
    ("potencial", "Já vende em plataforma de e-commerce", _lista(PRONTAS), "+10"),
    ("potencial", "Já vende produto digital", _lista(DIGITAIS), "+10"),
    ("potencial", "Catálogo grande", "1000 produtos ou mais no sitemap", "+25"),
    ("potencial", "Catálogo médio", "200 a 999 produtos", "+15"),
    ("potencial", "Catálogo em formação", "30 a 199 produtos", "+8"),
    ("potencial", "Ticket alto", "preço típico de R$ 500 ou mais", "+12"),
    ("potencial", "Bom ticket", "preço típico de R$ 150 a R$ 499", "+7"),
    ("potencial", "Investe em anúncios", f"{_lista(ANUNCIOS)}: +8 cada", "até +16"),
    ("potencial", "Presença em várias redes", "3 redes sociais ou mais", "+8"),
    ("potencial", "Tem rede social", "1 ou 2 redes", "+4"),
    ("potencial", "Já usa meio de pagamento on-line", "algum além de Pix e boleto", "+5"),
    ("potencial", "Empresa de médio ou grande porte", "porte DEMAIS no CNPJ", "+18"),
    ("potencial", "Empresa de pequeno porte", "porte de pequena empresa no CNPJ", "+8"),
    ("potencial", "Capital social relevante", "R$ 1 milhão ou mais: +10; R$ 100 mil ou mais: +5", "+5 a +10"),
    ("potencial", "Muitos clientes avaliando", "reputação verificada: 1000 avaliações ou mais +12; 100 ou mais +6", "+6 a +12"),
    ("risco", "CNPJ com situação", "CNPJ do site não está ATIVA (baixada, inapta…): crítico, vira D", "+60"),
    ("risco", "CNPJ do site é de filial", "filial parada: matriz não ativa +60 (crítico); não conferida +25; ativa +10", "+10 a +60"),
    ("risco", "Empresa aberta há menos de 1 ano", "abertura do CNPJ", "+20"),
    ("risco", "Empresa com menos de 2 anos", "abertura do CNPJ", "+8"),
    ("risco", "Empresa ativa há mais de 5 anos", "CNPJ ativo e antigo", "-10"),
    ("risco", "MEI com catálogo muito grande", "MEI com 1000 produtos ou mais", "+8"),
    ("risco", "Nenhum CNPJ nas páginas visitadas", "página legível sem CNPJ (*)", "+20"),
    ("risco", "Domínio com menos de 6 meses", "registro do domínio (RDAP)", "+25"),
    ("risco", "Domínio com menos de 1 ano", "registro do domínio (RDAP)", "+10"),
    ("risco", "Domínio registrado há mais de", f"mais de {DOMINIO_ANTIGO_ANOS} anos", f"{PESO_DOMINIO_ANTIGO:+d}"),
    ("risco", "Sem política de privacidade visível", "links da página (*)", "+8"),
    ("risco", "Sem política de troca ou devolução visível", "links da página (*)", "+10"),
    ("risco", "Sem e-mail nem telefone", "páginas visitadas (*)", "+10"),
    ("risco", "Site sem HTTPS", "endereço final em http://", "+15"),
    ("risco", "Desconto agressivo", "desconto de 70% ou mais", "+15"),
    ("risco", "Política da Appmax", "proibido no título ou CNPJ +50 (crítico); restrito ou zona cinzenta +15 e pede análise (vira C); "
              f"só nas categorias ou produtos +10, no máximo +{TETO_INDICIOS} juntos; só citado no texto 0", "0 a +50"),
    ("risco", "Reputação ruim", "nota abaixo de 6", "+25"),
    ("risco", "Reputação regular", "nota de 6 a 7,4", "+10"),
    ("risco", "Boa reputação e reclamações respondidas", "nota 8 ou mais e 80% ou mais respondidas", "-10"),
    ("risco", "Reclamações sem resposta", "menos de 70% respondidas", "+15"),
    ("risco", "Quase só avaliação positiva", "98% ou mais positivas em 20 avaliações ou mais", "+10"),
    ("risco", "Relatos de golpe ou de não entrega", "não pesa (0) com nota 7,5 ou mais e 70% respondidas", "+20"),
]

PRIORIDADE = [
    ("D", "algum sinal crítico (CNPJ não ativo, produto proibido)"),
    ("R", "a loja não pôde ser analisada (bloqueada, quebrada, sem site)"),
    ("C ou D", "risco 50 ou mais: C se o potencial for 55 ou mais, senão D"),
    ("C", "o que a loja vende pede análise pela política da Appmax"),
    ("R", "faltam itens básicos e não dá para afirmar: revisar à mão"),
    ("A", "potencial 55 ou mais e 50% ou mais verificado (senão R)"),
    ("B", "potencial abaixo de 55 e 35% ou mais verificado (senão R)"),
]

VERIFICADO = [
    ("site lido", "40 (20 se a página tem pouco texto)"),
    ("CNPJ consultado", "25"),
    ("reputação com fonte", "25"),
    ("idade do domínio", "10"),
]


def tabela(eixo: str) -> list[dict]:
    return [{"critério": c, "pontos": p, "quando conta": q} for e, c, q, p in CRITERIOS if e == eixo]


def _grupo(descricao: str) -> str:
    """O nome do sinal sem o detalhe da loja: "Plataforma de grande operação (VTEX)" -> "Plataforma de grande operação"."""
    texto = re.sub(r"\s*\([^)]*\)", "", descricao).split(":")[0].split(";")[0]
    return texto.split(",")[0].strip() if texto.startswith("Política da Appmax") else texto.strip()


def no_lote(resultados: list[RaioX]) -> list[dict]:
    """Quantas lojas tiveram cada sinal no lote, e com quantos pontos (o algoritmo grava os sinais em cada raio-x)."""
    lojas, pontos = defaultdict(set), defaultdict(set)
    for r in resultados:
        if r.mesmo_parceiro_que:  # a cópia repete o sinal do parceiro
            continue
        for s in r.avaliacao.sinais:
            chave = (s.eixo, _grupo(s.descricao))
            lojas[chave].add(r.id or r.entrada)
            pontos[chave].add(s.peso)
    linhas = [{"eixo": e, "sinal": g, "pontos": ", ".join(f"{p:+d}" for p in sorted(pontos[(e, g)])), "lojas": len(ids)}
              for (e, g), ids in lojas.items()]
    return sorted(linhas, key=lambda x: (x["eixo"] != "potencial", -x["lojas"], x["sinal"]))


def conta(r: RaioX, eixo: str) -> dict:
    """A conta de uma loja num eixo: base + cada sinal gravado = nota (limitada a 0 a 100)."""
    sinais = sorted((s for s in r.avaliacao.sinais if s.eixo == eixo), key=lambda s: -abs(s.peso))
    soma = BASE[eixo] + sum(s.peso for s in sinais)
    return {"base": BASE[eixo], "sinais": sinais, "soma": soma, "nota": max(0, min(100, soma))}


def motivo_da_prioridade(r: RaioX) -> str:
    """Qual regra da prioridade levou à letra, na ordem do código (app/inteligencia/pontuacao.py)."""
    a = r.avaliacao
    if any(s.critico for s in a.sinais):
        return "D: há um sinal crítico (marcado com ⛔), que barra a loja."
    if r.coleta.status != "ok":
        return f"R: a loja não pôde ser analisada ({r.coleta.status})."
    if a.risco >= 50:
        return f"{a.prioridade}: risco {a.risco}, 50 ou mais; " + ("potencial 55 ou mais, então só com análise de risco." if a.potencial >= 55
                                                                     else "potencial abaixo de 55, então não prospectar.")
    if any(s.descricao.startswith("Política da Appmax pede análise") for s in a.sinais):
        return "C: o que a loja vende pede análise pela política da Appmax."
    if a.prioridade == "A":
        return f"A: potencial {a.potencial} (55 ou mais) e {a.confianca}% verificado (50% ou mais)."
    if a.prioridade == "B":
        return f"B: potencial {a.potencial} (abaixo de 55) e {a.confianca}% verificado (35% ou mais)."
    if a.potencial >= 55 and a.confianca < 50:
        return f"R: potencial {a.potencial} daria A, mas só {a.confianca}% foi verificado (precisa de 50%)."
    if a.potencial < 55 and a.confianca < 35:
        return f"R: só {a.confianca}% foi verificado (precisa de 35%)."
    return "R: falta conferir algo antes de decidir (itens básicos não encontrados ou matriz do CNPJ): revisar à mão."
