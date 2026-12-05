"""Fit de cada lead com o portfólio Appmax, explicado sinal a sinal. (Dono: Claude B)

Produtos, pontos e a lógica que liga cada sinal a cada produto estão em conhecimento/produtos_appmax.json.
A nota de um produto é a soma dos pontos dos sinais que o lead tem, limitada a 0 e 100. Sem sinal observado, é zero.
"""
import json
import re
from datetime import date

from ..config import RAIZ
from ..modelos import Coleta, Enriquecimento, Fit, Recomendacao, Sinal
from .provas import empresa_vigente, endereco_cnpj, endereco_dominio, endereco_reputacao, endereco_site, prova

CATALOGO = RAIZ / "conhecimento" / "produtos_appmax.json"
ANUNCIOS = {"Meta Pixel", "Google Ads", "TikTok Pixel"}
PLATAFORMAS_GRANDES = {"VTEX", "Salesforce Commerce Cloud"}
ENTRADAS_SOCIAIS = ("rede_social", "agregador", "whatsapp")
# sinal do fit -> campo das evidências da coleta que o prova
CAMPOS = {"plataforma": "plataforma", "catalogo": "catalogo", "gateway": "pagamento", "ja_appmax": "pagamento",
          "pix_a_confirmar": "pagamento", "anuncios": "marketing", "whatsapp": "contato", "desconto": "desconto",
          "ticket_alto": "preco", "ticket_medio": "preco", "ticket_baixo": "preco"}
PIX = r"\bpix\b"
PARCELAS = r"\b\d{1,2}\s?x (?:de|sem juros)\b|\bat[eé] \d{1,2}\s?x\b|\bparcele em\b"
ASSINATURA = (r"clube de assinatura|assinatura (?:mensal|anual|recorrente)|plano (?:mensal|anual)|cobran[cç]a recorrente"
              r"|assine e (?:economize|receba|ganhe)")
VARIOS_RECEBEDORES = r"marketplace|vendido e entregue por|seja um (?:vendedor|afiliado)|programa de afiliados|venda conosco|coprodu[cç][aã]o"


def _arquivo() -> dict:
    return json.loads(CATALOGO.read_text(encoding="utf-8"))


def catalogo() -> list[dict]:
    return _arquivo()["produtos"]


def _achar(padrao: str, texto: str) -> str:
    achado = re.search(padrao, texto, re.I)
    return " ".join(achado.group(0).split()) if achado else ""


def _recente(data: str, dias: int) -> bool:
    try:
        return (date.today() - date.fromisoformat(data[:10])).days < dias
    except ValueError:
        return False


def _frase(texto: str) -> str:
    return texto[:1].upper() + texto[1:] + "."


def observar(c: Coleta, e: Enriquecimento, digital: bool) -> tuple[dict[str, str], dict[str, str]]:
    """O que se viu no lead e pode ligar a algum produto, e o endereço que prova cada coisa."""
    s: dict[str, str] = {}
    de: dict[str, str] = {}  # só o que não se prova pela própria página
    empresa, dominio, reputacao = empresa_vigente(e), e.dominio, e.reputacao
    base = endereco_cnpj(empresa.cnpj) if empresa else ""
    no_marketplace = c.alvo.tipo == "marketplace"
    pagina = c.status == "ok" and not no_marketplace  # a página de um marketplace não fala do lead
    if no_marketplace:
        s["so_marketplace"] = "o endereço é uma página dentro de um marketplace"
    if pagina:
        vende = (c.plataforma or (f"preço típico R$ {c.preco_mediano:.0f}" if c.preco_mediano else "")
                 or (f"{c.produtos_estimados} produtos no sitemap" if c.produtos_estimados else "")
                 or ", ".join(c.pagamentos[:2]))
        if vende:
            s["loja"] = f"vende on-line ({vende})"
        if c.plataforma and not digital:
            s["plataforma"] = f"usa a plataforma {c.plataforma} (código da página)"
        if (c.produtos_estimados or 0) >= 200:
            s["catalogo"] = f"catálogo de cerca de {c.produtos_estimados} produtos (sitemap)"
        if gateways := [p for p in c.pagamentos if p not in ("Pix", "Boleto", "Appmax")]:
            s["gateway"] = f"o código da página cita {', '.join(gateways[:3])}"
        if "Appmax" in c.pagamentos:
            s["ja_appmax"] = "o código da página já cita a Appmax: confirmar se é parceiro"
        if anuncios := sorted(ANUNCIOS & set(c.marketing)):
            s["anuncios"] = f"tem pixel de anúncio ({', '.join(anuncios)})"
        if c.whatsapp:
            s["whatsapp"] = "tem link de WhatsApp na página"
        if preco := c.preco_mediano:
            faixa = "ticket_alto" if preco >= 300 else "ticket_medio" if preco >= 100 else "ticket_baixo"
            s[faixa] = f"preço típico de R$ {preco:.0f} nas páginas lidas"
        if _achar(PIX, c.texto):
            s["pix"] = "o texto da página cita Pix"
        elif "Pix" in c.pagamentos:
            s["pix_a_confirmar"] = "a coleta marcou Pix no código, sem confirmação no texto lido"
        if trecho := _achar(PARCELAS, c.texto):
            s["parcelamento"] = f'a página anuncia parcelamento ("{trecho}")'
        if (c.maior_desconto or 0) >= 20:
            s["desconto"] = f"anuncia desconto de até {c.maior_desconto}%"
        if trecho := _achar(VARIOS_RECEBEDORES, c.texto):
            s["varios_recebedores"] = f'a página cita "{trecho}"'
        de_porte = bool(empresa and empresa.porte == "DEMAIS") or (c.produtos_estimados or 0) >= 1000  # tem sistema próprio
        if len(c.texto) >= 200 and not c.plataforma and not digital and c.alvo.tipo == "site" and not de_porte:
            s["sem_plataforma"] = "nenhuma plataforma de loja identificada nas páginas lidas"
    if pagina or c.status == "sem_site":
        if trecho := "assinatura" if "assinatura" in c.sinais_digitais else _achar(ASSINATURA, c.texto):
            s["assinatura"] = f'há sinal de assinatura na página ("{trecho}")'
    if digital:
        s["digital"] = f"vende produto digital ({', '.join(c.sinais_digitais) or c.plataforma})"
    if c.status == "sem_site" or (c.status == "ok" and c.alvo.tipo in ENTRADAS_SOCIAIS and not c.plataforma):
        s["so_social"] = "chegou por rede social, link ou WhatsApp, sem plataforma de loja identificada"
    grande = []
    if pagina and c.plataforma in PLATAFORMAS_GRANDES:
        grande.append(f"usa {c.plataforma}")
    if empresa and empresa.porte == "DEMAIS" and (empresa.capital_social or 0) >= 10_000_000:
        grande.append("capital social de R$ 10 milhões ou mais (BrasilAPI)")
    if (c.produtos_estimados or 0) >= 3000:
        grande.append(f"cerca de {c.produtos_estimados} produtos")
    if grande:
        s["grande"] = "operação grande: " + ", ".join(grande)
        if any("BrasilAPI" in parte for parte in grande):
            de["grande"] = base if len(grande) == 1 else f"{endereco_site(c)} · {base}"
    if empresa and (empresa.mei or "PEQUENO" in empresa.porte or "MICRO" in empresa.porte):
        s["pequena"] = f"empresa pequena no CNPJ ({(empresa.porte or 'MEI').lower()}, BrasilAPI)"
        de["pequena"] = base
    novidades = []
    if empresa and _recente(empresa.abertura, 730):
        novidades.append(("empresa com menos de 2 anos (BrasilAPI)", base))
    if dominio and dominio.idade_dias is not None and dominio.idade_dias < 365:
        novidades.append(("domínio com menos de 1 ano (RDAP)", endereco_dominio(dominio.dominio)))
    if novidades:
        s["loja_nova"] = " e ".join(texto for texto, _ in novidades)
        de["loja_nova"] = " · ".join(url for _, url in novidades)
    if reputacao.verificada:
        if tema := next((t for t in reputacao.temas_negativos if re.search(r"cobran|estorno|contest|n[aã]o reconhec", t, re.I)), ""):
            s["contestacao"] = f'clientes reclamam de "{tema}"'
            de["contestacao"] = endereco_reputacao(reputacao)
    onde = [(empresa.atividade if empresa else "", "atividade no CNPJ, BrasilAPI"),
            (" | ".join(c.categorias + c.produtos_amostra), "lido no site"),
            (f"{c.titulo} {c.descricao}" if pagina else "", "título e descrição do site")]
    for nome, ramo in _arquivo()["ramos"].items():
        for texto, origem in onde:
            if trecho := _achar(ramo["padrao"], texto):
                s[nome] = f'ramo {ramo["rotulo"]}: "{trecho}" ({origem})'
                if "BrasilAPI" in origem:
                    de[nome] = base
                break
    if "consumivel" in s and "recompra" not in s:
        s["recompra"] = s["consumivel"]
        if "consumivel" in de:
            de["recompra"] = de["consumivel"]
    return s, {nome: de.get(nome) or prova(c, CAMPOS.get(nome, ""))[0] for nome in s}


def calcular_fit(c: Coleta, e: Enriquecimento, sinais: list[Sinal], digital: bool) -> list[Fit]:
    """Todos os produtos, do maior para o menor fit. Lead barrado fica com zero em todos, com o motivo."""
    if barrado := next((s for s in sinais if s.critico), None):
        motivo = f"não ofertar: {barrado.descricao[:1].lower()}{barrado.descricao[1:]}"
        if barrado.evidencia:
            motivo += f" ({barrado.evidencia})"
        return [Fit(produto=p["nome"], nota=0, porque=_frase(motivo), sinais=[f"+0 {motivo} [fonte: {barrado.fonte}]"])
                for p in catalogo()]
    visto, onde = observar(c, e, digital)
    fit = []
    for produto in catalogo():
        achados = sorted(((pontos, visto[nome], logica, onde[nome]) for nome, (pontos, logica) in produto["sinais"].items()
                          if nome in visto), key=lambda t: -t[0])
        razoes = [_frase(f"{visto_}: {logica}") for pontos, visto_, logica, _ in achados if pontos > 0][:2]
        razoes += [_frase(f"contra, {visto_}: {logica}") for pontos, visto_, logica, _ in achados if pontos < 0]
        fit.append(Fit(produto=produto["nome"], nota=max(0, min(100, sum(t[0] for t in achados))),
                       porque=" ".join(razoes) or "Nenhum sinal observado liga a loja a este produto.",
                       sinais=[f"{pontos:+d} {visto_} [fonte: {fonte}]" for pontos, visto_, _, fonte in achados]))
    return sorted(fit, key=lambda f: -f.nota)  # no empate, vale a ordem do catálogo


def recomendar(fit: list[Fit], quantos: int = 3) -> list[Recomendacao]:
    """Os primeiros do fit com nota 25 ou mais; se nenhum chega lá, o primeiro que tenha algum sinal."""
    abordagem = {p["nome"]: p["abordagem"] for p in catalogo()}
    com_sinal = [f for f in fit if f.nota > 0]
    escolhidos = [f for f in com_sinal if f.nota >= 25][:quantos] or com_sinal[:1]
    return [Recomendacao(produto=f.produto, porque=f.porque, abordagem=abordagem.get(f.produto, "")) for f in escolhidos]
