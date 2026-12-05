"""Tira do HTML os sinais da loja. (Dono: Claude A)"""
import html as html_lib
import json
import re
import statistics
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from .acesso import baixar
from .limpeza import REDES, pertence

# A ordem importa: a primeira que casar vence.
PLATAFORMAS = [
    ("VTEX", ("vtexassets.com", "vteximg.com", "vtexcommercestable")),
    ("Salesforce Commerce Cloud", ("demandware.static", "demandware.store")),
    ("Shopify", ("cdn.shopify.com", "myshopify.com", "shopify.theme")),
    ("Nuvemshop", ("tiendanube", "nuvemshop", "d26lpennugtm8s.cloudfront.net")),
    ("Tray", ("tcdn.com.br", "traycorp")),
    ("Loja Integrada", ("lojaintegrada", "awsli.com.br")),
    ("Wake", ("fbitsstatic", "fbits.net")),
    ("Bagy", ("bagy.com.br", "cdn.bagy")),
    ("WooCommerce", ("woocommerce",)),
    ("Magento", ("mage/cookies", "magento_")),
    ("Yampi", ("yampi",)),
    ("CartPanda", ("cartpanda",)),
    ("Hotmart", ("hotmart.com",)),
    ("Kiwify", ("kiwify",)),
    ("Eduzz", ("eduzz.com",)),
    ("Monetizze", ("monetizze",)),
    ("Braip", ("braip.com",)),
    ("Wix", ("wixstatic.com",)),
    ("Linx Commerce", ("linxecommerce", "linxcommerce")),  # Colcci (A3.1)
]
PAGAMENTOS = {
    "Appmax": ("appmax",), "Mercado Pago": ("mercadopago", "mercado pago"), "PagBank/PagSeguro": ("pagseguro", "pagbank"),
    "Pagar.me": ("pagar.me", "pagarme"), "Stripe": ("js.stripe.com",),
    # "Coleção Cielo" (Vivara) é joia: só domínio, gateway (Braspag) ou o antifraude da Cielo.
    "Cielo": (re.compile(r"cielo\.com\.br|cieloecommerce|braspag|antifraude cielo"),),
    "Asaas": ("asaas",), "Pagaleve": ("pagaleve",), "Boleto": ("boleto",),
    # Palavra inteira: "pixelId" e "Web Pixels" não são Pix; "Reivindique" não é Vindi; a chave de recurso
    # "ShopifyPaypalV4VisibilityTracking" existe em toda loja Shopify, com ou sem PayPal.
    "PayPal": (re.compile(r"(?<![a-z])paypal(?!v\d)"),), "Vindi": (re.compile(r"\bvindi\b"),),
    "Pix": (re.compile(r"\bpix\b"),),
}


def _achar(marca, bruto: str) -> tuple[int, int] | None:
    """Posição da marca no código (texto simples ou regex), ou None."""
    if isinstance(marca, re.Pattern):
        return (m.start(), m.end()) if (m := marca.search(bruto)) else None
    return (i, i + len(marca)) if (i := bruto.find(marca)) >= 0 else None
MARKETING = {
    "Meta Pixel": ("connect.facebook.net", "fbq("), "Google Ads": ("googleadservices", "gtag/js?id=aw-"),
    "Google Analytics": ("google-analytics.com", "gtag/js?id=g-"), "Google Tag Manager": ("googletagmanager.com",),
    "TikTok Pixel": ("analytics.tiktok.com",), "RD Station": ("rdstation",), "Klaviyo": ("klaviyo",),
    "Atendimento Zendesk": ("zdassets.com",),
}
POLITICAS = {
    "privacidade": ("privacidade", "privacy"), "troca e devolução": ("troca", "devolu", "reembolso", "refund"),
    "termos": ("termos", "terms"), "entrega": ("entrega", "frete", "shipping"),
    "sobre": ("quem somos", "quem-somos", "sobre", "about"), "contato": ("contato", "fale conosco", "fale-conosco", "contact"),
}
DIGITAIS = {
    "curso": r"\bcursos? online\b|\bvideoaulas?\b|\baulas online\b", "e-book": r"\be-?books?\b",
    "mentoria": r"\bmentoria\b", "área de membros": r"área de membros", "acesso imediato": r"acesso imediato",
    "infoproduto": r"\binfoprodutos?\b", "software": r"\bsaas\b|teste gr[aá]tis|\bsoftware\b",
    "assinatura": r"\bassinatura (mensal|anual)\b|\bplano (mensal|anual)\b",
}
_PRECO = re.compile(r"R\$\s?(\d{1,3}(?:\.\d{3})+,\d{2}|\d+,\d{2})")
# Valores em R$ que não são preço de produto: parcela ("3 x de R$ 26,66"), frete, cashback, economia.
_NAO_PRECO = re.compile(
    r"(?i)\d{1,2}\s?x\s?(?:de\s?)?R\$\s?[\d.,]+"
    r"|(?:frete gr[aá]tis|compras|pedidos|acima)\s+(?:acima\s+|a\s+partir\s+)?de\s+R\$\s?[\d.,]+"
    r"|adicione\s+(?:mais\s+)?R\$\s?[\d.,]+|R\$\s?[\d.,]+\s+(?:ao carrinho|em produtos|para (?:ter|ganhar) frete)"
    r"|(?:economize|ganhe|cashback(?: de)?|desconto de|cupom de|b[oô]nus de|faltam(?: apenas)?)\s+R\$\s?[\d.,]+")
# Itens de menu que não dizem o que a loja vende: conta, ajuda, institucional, campanhas e promoções.
_NAO_CATEGORIA = re.compile(
    r"(?i)\b(entr(ar|e)|login|cadastr|minha conta|conta\b|carrinho|sacola|ajuda|atendimento|pedidos?|cliente|"
    r"ver (tudo|todos|todas|mais)|saiba mais|todos os|home|in[ií]cio|blog|artigos|not[ií]cias|nossas lojas|lojas f[ií]sicas|"
    r"\bapp\b|cart[aã]o|cep|favoritos|lista de desejos|sobre|quem somos|contato|fale conosco|trocas?|devolu|rastre|frete|"
    r"promo|oferta|liquida|black|natal|lan[cç]amento|novidade|outlet|sale\b|cupo|desconto|mais vendid|presente|"
    r"cyber|semana|dia d|exclusiv|leve|pague|gr[aá]tis|seja|parceir|afiliad|revend|influenc|trabalhe|imprensa|"
    r"pol[ií]tica|termos|privacidade|acessibilidade|whatsapp|telefone|instagram|facebook|tiktok|youtube|empresas?\b|"
    r"pular|conte[uú]do|menu|busca|pesquis|rodap|clique|perguntas|d[uú]vidas|informa[cç]|tamanhos?\b|pagamento|"
    r"corporativ|servi[cç]o|inspire|necessidades|como funciona|indique|por produtos|\bmeus?\b|\bminhas?\b|\bsair\b|"
    r"logout|mapa d|regulamento|seguran|sustentab|encontr|senha|bem[- ]?vind|perfil|nota fiscal|download|cota[cç]|"
    r"endere[cç]os?\b|\blogo\b|"  # lote final: Zattini ("Endereços") e Centauro ("logo da centauro")
    r"mais categorias|todas as|sess[aã]o|@|hot[eé]is|eventos?\b|lista de casamento|clube|vitrine|achadinhos|"
    r"pre[cç]o especial|^produtos$|^nossos produtos$|p[aá]gina inicial|identifica|garantia|boleto|consultar|"
    r"click|retire|compare|personalize|^categorias?$|^lojas?$|^departamentos?$|^marcas$|^comprar$)")
_NAO_PRODUTO = re.compile(r"(?i)^(comprar|ver|adicionar|saiba|confira|veja|mais)\b|produto indispon[ií]vel|esgotado")
_CAMINHO_PRODUTO = re.compile(r"(?i)/(products?|produtos?|p)/[^/?#]+|/[^/?#]+/p/?$|-p-\d+")
_CAMINHO_CATEGORIA = re.compile(r"(?i)/(collections|colecoes|categorias?|c|departamentos?)/([^/?#]+)")


def _texto_curto(texto: str) -> str:
    t = re.sub(r"\s+", " ", texto).strip(" >›»|-–·•")
    if m := re.fullmatch(r"(?i)(.+?) categorias? \1", t):  # "Outros pets Categorias Outros pets"
        return m.group(1)
    palavras = t.split(" ")
    if len(palavras) >= 3 and palavras[0].lower() == palavras[-1].lower():  # "Cachorro Categorias Cachorro"
        return palavras[0]
    metade = len(palavras) // 2
    if len(palavras) % 2 == 0 and metade and [p.lower() for p in palavras[:metade]] == [p.lower() for p in palavras[metade:]]:
        return " ".join(palavras[:metade])  # "Maquiagem Maquiagem"
    return t


def _categoria_valida(texto: str) -> bool:
    t = _texto_curto(texto)
    return (3 <= len(t) <= 35 and len(t.split()) <= 5 and not _NAO_CATEGORIA.search(t)
            and not re.search(r"\d{2,}|R\$|%", t) and any(c.isalpha() for c in t))


def _de_slug(slug: str) -> str:
    """'jeans-para-altas-1tsu4' -> 'jeans para altas' (tira o código aleatório do fim)."""
    slug = re.sub(r"(?i)\.html?$", "", slug)
    partes = [p for p in re.split(r"[-_]+", slug) if p]
    if partes and len(partes[-1]) >= 4 and re.search(r"\d", partes[-1]) and re.search(r"[a-z]", partes[-1], re.I):
        partes = partes[:-1]
    return _texto_curto(" ".join(p for p in partes if not p.isdigit()))


def categorias_e_produtos(sopa, url: str) -> tuple[list[str], list[str]]:
    """O que a loja vende: categorias do menu e dos links de coleção; amostra de produtos do JSON-LD e dos links."""
    categorias, produtos = [], []
    for bloco in sopa.find_all("script", type="application/ld+json"):
        try:
            dados = json.loads(bloco.string or "")
        except (ValueError, RecursionError):
            continue
        pilha = dados if isinstance(dados, list) else [dados]
        while pilha:
            no = pilha.pop()
            if isinstance(no, list):
                pilha += no
            elif isinstance(no, dict):
                tipo = str(no.get("@type", ""))
                if "Product" in tipo and isinstance(no.get("name"), str):
                    produtos.append(_texto_curto(html_lib.unescape(no["name"]))[:90])
                    if isinstance(no.get("category"), str):
                        categorias.append(no["category"].split(">")[-1])
                if "BreadcrumbList" in tipo:
                    itens = no.get("itemListElement")
                    for item in (itens if isinstance(itens, list) else [])[1:]:
                        if not isinstance(item, dict):
                            continue
                        interno = item.get("item")
                        nome = item.get("name") or (interno.get("name") if isinstance(interno, dict) else None)
                        if isinstance(nome, str):
                            categorias.append(nome)
                pilha += [v for v in no.values() if isinstance(v, (dict, list))]
    menus = sopa.find_all(["nav", "header"]) + sopa.find_all(class_=re.compile(r"(?i)menu|categor|departament"))
    for menu in menus[:40]:
        for a in menu.find_all("a")[:200]:
            categorias.append(a.get_text(" ", strip=True))
    host = urlsplit(url).netloc
    for a in sopa.find_all("a", href=True)[:3000]:
        try:
            destino = urljoin(url, a["href"])
            partes = urlsplit(destino)
        except ValueError:
            continue
        if partes.netloc and partes.netloc != host:
            continue
        texto = _texto_curto(a.get_text(" ", strip=True))
        if m := _CAMINHO_CATEGORIA.search(partes.path):
            categorias.append(texto if _categoria_valida(texto) else _de_slug(m.group(2)))
        elif _CAMINHO_PRODUTO.search(partes.path) and 6 <= len(texto) <= 90 and not re.search(r"R\$|^\W*$", texto):
            produtos.append(texto)
    vistas, saida_cat = set(), []
    for c in categorias:
        c = _texto_curto(html_lib.unescape(c))
        if _categoria_valida(c) and c.lower() not in vistas:
            vistas.add(c.lower())
            saida_cat.append(c)
    vistos, saida_prod = set(vistas), []  # nome igual a uma categoria é link de menu, não produto
    for p in produtos:
        p = re.sub(r"(?i)\s*produto indispon[ií]vel\s*$", "", p).strip()
        if p and p.lower() not in vistos and len(p) >= 4 and not _NAO_PRODUTO.search(p):
            vistos.add(p.lower())
            saida_prod.append(p)
    return saida_cat[:15], saida_prod[:10]


def cnpj_valido(valor: str) -> bool:
    """Aceita o CNPJ numérico e o alfanumérico (a conta usa o código do caractere menos 48)."""
    d = re.sub(r"[^0-9A-Z]", "", valor.upper())
    if len(d) != 14 or not d[12:].isdigit() or len(set(d)) == 1:
        return False

    def digito(parte, pesos):
        resto = sum((ord(c) - 48) * p for c, p in zip(parte, pesos)) % 11
        return 0 if resto < 2 else 11 - resto

    pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    return digito(d[:12], pesos) == int(d[12]) and digito(d[:13], [6] + pesos) == int(d[13])


def achar_cnpjs(texto: str) -> list[str]:
    # Rodapé dentro de JSON (VTEX: Electrolux, Hope, PB Kids) traz a barra escapada: 13.986.197/0001-21.
    t = texto.upper().replace("\\U002F", "/").replace("\\/", "/")
    # O hífen às vezes falta (Zissou: 24.878.066/000147); o dígito verificador confere do mesmo jeito.
    achados = re.findall(r"(?<![0-9A-Z])[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}\s?/\s?[0-9A-Z]{4}\s?-?\s?\d{2}(?!\d)", t)
    achados += re.findall(r"(?<!\d)\d{8}/\d{4}-\d{2}(?!\d)", t)
    achados += re.findall(r"CNPJ\W{0,20}?(\d{14})(?!\d)", t)
    limpos = (re.sub(r"[^0-9A-Z]", "", a) for a in achados)
    return list(dict.fromkeys(c for c in limpos if cnpj_valido(c)))


def _numero(texto: str) -> float:
    return float(texto.replace(".", "").replace(",", "."))


def _precos_json(sopa) -> list[float]:
    precos = []

    def andar(no):
        if isinstance(no, dict):
            if "price" in no:
                try:
                    precos.append(float(str(no["price"]).replace(",", ".")))
                except ValueError:
                    pass
            for v in no.values():
                andar(v)
        elif isinstance(no, list):
            for v in no:
                andar(v)

    for bloco in sopa.find_all("script", type="application/ld+json"):
        try:
            andar(json.loads(bloco.string or ""))
        except (ValueError, RecursionError):
            pass
    return precos


# Serviço de avaliação que a loja exibe. A nota deles chega por JavaScript: registramos o serviço, não a nota.
# Só o domínio: "ebit" solto casa com "EbitIsEnabled":false e com "ebitda".
SELOS_DE_AVALIACAO = {
    "Trustvox": ("trustvox.com.br",), "Konfidency": ("konfidency.com.br",), "Judge.me": ("judge.me/", "cdn.judge.me"),
    "Stamped": ("stamped.io",), "Trustpilot": ("trustpilot.com",), "Yotpo": ("yotpo.com",), "Ebit": ("ebit.com.br",),
    "Reclame Aqui (selo ou link)": ("reclameaqui.com.br",), "Google Avaliações do Consumidor": ("merchantwidget", "surveyoptin"),
}
_DONO_PRODUTO = {"product", "productgroup", "offer", "aggregateoffer", "itemlist", "listitem", "review"}


def _numero_solto(valor) -> float | None:
    try:
        return float(str(valor).replace(",", ".").strip())
    except ValueError:
        return None


def nota_da_loja(sopa: BeautifulSoup) -> dict | None:
    """Nota da própria loja (AggregateRating de Organization, Store, WebSite...) nos dados estruturados.

    Nota de produto não conta: um perfume com 4,9 não diz nada da loja. Escala levada para 0 a 5 pelo bestRating.
    """
    achadas: list[tuple[str, dict]] = []

    def andar(no, dono: str) -> None:
        if isinstance(no, dict):
            tipo = no.get("@type", "")
            tipo = (tipo[0] if isinstance(tipo, list) and tipo else tipo) or dono
            nota = no.get("aggregateRating")
            if isinstance(nota, dict):
                achadas.append((str(tipo), nota))
            for chave, v in no.items():
                if chave != "aggregateRating":
                    andar(v, str(tipo))
        elif isinstance(no, list):
            for v in no:
                andar(v, dono)

    for bloco in sopa.find_all("script", type="application/ld+json"):
        try:
            andar(json.loads(bloco.string or ""), "")
        except (ValueError, RecursionError):
            pass
    for item in sopa.find_all(attrs={"itemprop": "aggregateRating"}):  # microdados
        dono = item.find_parent(attrs={"itemscope": True})
        tipo = (dono.get("itemtype", "") if dono else "").rstrip("/").rsplit("/", 1)[-1]
        campos = {p["itemprop"]: p.get("content") or p.get_text(strip=True) for p in item.find_all(attrs={"itemprop": True})}
        achadas.append((tipo, campos))
    for tipo, nota in achadas:
        if tipo.lower() in _DONO_PRODUTO:
            continue
        valor, melhor = _numero_solto(nota.get("ratingValue")), _numero_solto(nota.get("bestRating", 5)) or 5
        if valor is None or not 0 < valor <= melhor:
            continue
        quantidade = _numero_solto(nota.get("ratingCount") or nota.get("reviewCount") or "")
        return {"nota": round(valor * 5 / melhor, 2), "quantidade": int(quantidade) if quantidade else None,
                "trecho": f"dados estruturados da página: {tipo or 'sem tipo'} com ratingValue {nota.get('ratingValue')}"
                          f" de {melhor:g}" + (f", {int(quantidade)} avaliações" if quantidade else "")}
    return None


def extrair(pagina: str, url: str) -> dict:
    bruto = pagina.lower()
    sopa = BeautifulSoup(pagina, "html.parser")
    titulo = sopa.title.get_text(" ", strip=True) if sopa.title else ""
    meta = sopa.find("meta", attrs={"name": "description"}) or sopa.find("meta", attrs={"property": "og:description"})
    precos = _precos_json(sopa)
    categorias, produtos_amostra = categorias_e_produtos(sopa, url)  # antes de tirar os <script> (JSON-LD)
    avaliacao = nota_da_loja(sopa)
    if avaliacao:
        avaliacao["url"] = url
    links = []
    for a in sopa.find_all("a", href=True):
        try:
            links.append((urljoin(url, a["href"].strip()), a.get_text(" ", strip=True).lower()))
        except ValueError:
            pass
    for tag in sopa(["script", "style", "noscript", "svg", "template"]):
        tag.decompose()
    texto = re.sub(r"\s+", " ", sopa.get_text(" ")).strip()
    sem_ruido = _NAO_PRECO.sub(" ", texto)
    trechos_de_preco: dict[float, str] = {}
    for m in _PRECO.finditer(sem_ruido):
        valor = _numero(m.group(1))
        precos.append(valor)
        trechos_de_preco.setdefault(valor, _recorte(sem_ruido, m.start(), m.end()))

    host = urlsplit(url).netloc
    redes, politicas, uteis, emails, telefones = {}, [], [], [], []
    ev_politicas: dict[str, tuple[str, str]] = {}
    for destino, rotulo in links:
        try:
            partes = urlsplit(destino)
            h = (partes.hostname or "").removeprefix("www.")
        except ValueError:
            continue
        if destino.startswith("mailto:"):
            emails.append(destino[7:].split("?")[0])
        elif destino.startswith("tel:"):
            telefones.append(destino[4:])
        elif d := pertence(h, REDES):
            if partes.path.strip("/") and not re.search(r"share|intent", partes.path):
                redes.setdefault(REDES[d], destino)
        chave = f"{partes.path.lower()} {rotulo}"
        for nome, marcas in POLITICAS.items():
            if any(m in chave for m in marcas):
                politicas.append(nome)
                ev_politicas.setdefault(nome, (destino.split("#")[0], rotulo or partes.path))
                if partes.netloc == host and nome in ("sobre", "contato", "privacidade", "troca e devolução"):
                    uteis.append(destino.split("#")[0])
    emails += re.findall(r"\b[\w.+-]+@[\w-]+\.(?:com|net|org|br|shop|store)(?:\.br)?\b", texto)
    telefones += re.findall(r"\(\d{2}\)\s?9?\d{4}[- ]?\d{4}", texto)
    minusculo = f"{titulo} {texto}".lower()
    descontos = [int(d) for d in re.findall(r"(\d{2})\s?%\s?(?:off|de desconto)", minusculo)]
    # A que tem mais marcas vence: a Lupo é Shopify (32 marcas), com 1 banner hospedado no VTEX de outra loja.
    contagem = {nome: sum(bruto.count(m) for m in marcas) for nome, marcas in PLATAFORMAS}
    plataforma = max((nome for nome, _ in PLATAFORMAS if contagem[nome]), key=lambda n: contagem[n], default="")
    pagamentos = [n for n, marcas in PAGAMENTOS.items() if any(_achar(m, bruto) for m in marcas)]
    marketing = [n for n, marcas in MARKETING.items() if any(m in bruto for m in marcas)]
    cnpjs = achar_cnpjs(f"{texto} {pagina}")
    emails = list(dict.fromkeys(emails))[:5]
    telefones = list(dict.fromkeys(telefones))[:5]
    whatsapp = "wa.me/" in bruto or "api.whatsapp.com" in bruto

    # Prova de cada dado: onde (url) e o trecho que mostra. Código da página quando o sinal está no HTML.
    evidencias: list[dict] = []

    def no_codigo(campo: str, valor: str, marcas) -> None:
        for marca in marcas:
            if achado := _achar(marca, bruto):
                evidencias.append(_evidencia(campo, valor, url, _recorte(pagina, *achado), "código da página"))
                return

    if plataforma:
        no_codigo("plataforma", plataforma, dict(PLATAFORMAS)[plataforma])
    for nome in pagamentos:
        no_codigo("pagamento", nome, PAGAMENTOS[nome])
    for nome in marketing:
        no_codigo("marketing", nome, MARKETING[nome])
    if whatsapp:
        no_codigo("whatsapp", "sim", ("wa.me/", "api.whatsapp.com"))
    for cnpj in cnpjs:
        padrao = r"\W{0,3}".join(re.escape(c) for c in cnpj)
        achado = re.search(padrao, texto, re.I) or re.search(padrao, pagina, re.I)
        fonte = texto if achado and achado.string is texto else pagina
        evidencias.append(_evidencia("cnpj", cnpj, url, _recorte(fonte, achado.start(), achado.end()) if achado else cnpj))
    for nome, (destino, rotulo) in ev_politicas.items():
        evidencias.append(_evidencia("politica", nome, destino, f"link na página: {rotulo}"))
    for email in emails:
        i = texto.find(email)
        evidencias.append(_evidencia("email", email, url, _recorte(texto, i, i + len(email)) if i >= 0 else f"mailto:{email}"))
    for telefone in telefones:
        i = texto.find(telefone)
        evidencias.append(_evidencia("telefone", telefone, url, _recorte(texto, i, i + len(telefone)) if i >= 0 else f"tel:{telefone}"))
    for rede, endereco in redes.items():
        evidencias.append(_evidencia("rede", rede, endereco, "link na página da loja"))
    if avaliacao:
        evidencias.append(_evidencia("avaliacao_no_site", f"{avaliacao['nota']:g}/5", url, avaliacao.pop("trecho")))
    for nome, marcas in SELOS_DE_AVALIACAO.items():
        no_codigo("selo_de_avaliacao", nome, marcas)
    return {
        "titulo": titulo[:200],
        "descricao": (meta.get("content", "") if meta else "").strip()[:500],
        "texto": texto,
        "plataforma": plataforma,
        "pagamentos": pagamentos,
        "marketing": marketing,
        "cnpjs": cnpjs,
        "emails": emails,
        "telefones": telefones,
        "whatsapp": whatsapp,
        "redes": redes,
        "politicas": list(dict.fromkeys(politicas)),
        "precos": [p for p in precos if 1 < p < 1_000_000],
        "maior_desconto": max(descontos, default=None),
        "sinais_digitais": [n for n, padrao in DIGITAIS.items() if re.search(padrao, minusculo)],
        "links_uteis": list(dict.fromkeys(uteis))[:4],
        "categorias": categorias,
        "produtos_amostra": produtos_amostra,
        "avaliacao_no_site": avaliacao,
        "evidencias": evidencias,
        "trechos_de_preco": {v: (url, t) for v, t in trechos_de_preco.items()},
    }


def _recorte(texto: str, inicio: int, fim: int, folga: int = 60) -> str:
    """Trecho em volta do achado, em uma linha, com reticências quando cortado."""
    a, b = max(0, inicio - folga), min(len(texto), fim + folga)
    trecho = re.sub(r"\s+", " ", texto[a:b]).strip()
    return f"{'…' if a else ''}{trecho}{'…' if b < len(texto) else ''}"[:200]


def _evidencia(campo: str, valor: str, url: str, trecho: str, onde: str = "") -> dict:
    return {"campo": campo, "valor": str(valor), "url": url, "trecho": f"[{onde}] {trecho}" if onde else trecho}


def juntar(base: dict, outra: dict) -> None:
    """Soma o que a página extra trouxe de novo."""
    for chave in ("pagamentos", "marketing", "cnpjs", "emails", "telefones", "politicas", "sinais_digitais"):
        base[chave] = list(dict.fromkeys(base[chave] + outra[chave]))
    base["redes"] = {**outra["redes"], **base["redes"]}
    base["categorias"] = list(dict.fromkeys(base["categorias"] + outra["categorias"]))[:15]
    base["produtos_amostra"] = list(dict.fromkeys(base["produtos_amostra"] + outra["produtos_amostra"]))[:10]
    base["precos"] += outra["precos"]
    vistas = {(e["campo"], e["valor"]) for e in base["evidencias"]}
    base["evidencias"] += [e for e in outra["evidencias"] if (e["campo"], e["valor"]) not in vistas
                           and (e["campo"] != "plataforma" or not base["plataforma"])]
    base["trechos_de_preco"] = {**outra["trechos_de_preco"], **base["trechos_de_preco"]}
    base["avaliacao_no_site"] = base["avaliacao_no_site"] or outra["avaliacao_no_site"]
    base["whatsapp"] = base["whatsapp"] or outra["whatsapp"]
    base["plataforma"] = base["plataforma"] or outra["plataforma"]
    base["maior_desconto"] = max(filter(None, [base["maior_desconto"], outra["maior_desconto"]]), default=None)
    base["texto"] = f"{base['texto'][:4000]} | {outra['texto'][:1500]}"


def preco_mediano(precos: list[float]) -> float | None:
    return round(statistics.median(precos), 2) if precos else None


def faixa_de_preco(precos: list[float]) -> tuple[float | None, float | None]:
    """Menor e maior preço vistos. Com 20 ou mais preços, descarta 5% de cada ponta (brinde, kit gigante, erro de leitura)."""
    if not precos:
        return None, None
    ordem = sorted(precos)
    corte = len(ordem) // 20 if len(ordem) >= 20 else 0
    ordem = ordem[corte:len(ordem) - corte]
    return round(ordem[0], 2), round(ordem[-1], 2)


def _locs(xml: str) -> list[str]:
    return [html_lib.unescape(u) for u in re.findall(r"<loc>\s*(?:<!\[CDATA\[)?\s*([^<\]]+?)\s*(?:\]\]>)?\s*</loc>", xml)]


def nome_do_endereco(url: str) -> str:
    """Nome legível a partir do endereço do produto: /products/camiseta-preta, /tenis-x-123/p."""
    trechos = [t for t in urlsplit(url).path.split("/") if t]
    if trechos and trechos[-1].lower() == "p":
        trechos = trechos[:-1]
    if not trechos:
        return ""
    # Códigos no fim do endereço não são nome: "...-cesto-duplo-00c46250-ir00c46250pix-prd" (Fast Shop, A3.1)
    partes = re.split(r"[-_]", re.sub(r"(?i)\.(html?|aspx|php)$", "", trechos[-1]))
    while len(partes) > 2 and (partes[-1].lower() in ("prd", "p", "sku") or
                               (len(partes[-1]) >= 7 and re.search(r"\d", partes[-1]) and re.search(r"[a-z]", partes[-1], re.I))):
        partes.pop()
    return _de_slug("-".join(partes))


def contar_produtos(raiz: str, cliente, amostra: list[str] | None = None) -> int | None:
    """Estimativa pelo sitemap. None quando não dá para saber. Se `amostra` vier, recebe alguns endereços de produto."""
    mapa = baixar(urljoin(raiz, "/sitemap.xml"), cliente)
    if mapa.status != 200 or "<loc" not in mapa.texto:
        return None
    enderecos = _locs(mapa.texto)
    if "<sitemapindex" in mapa.texto:
        total = 0
        for filho in [u for u in enderecos if re.search(r"(?i)produ[ct]", u)][:5]:
            parte = baixar(filho, cliente)
            if parte.status == 200:
                locs = _locs(parte.texto)
                total += len(locs)
                if amostra is not None and len(amostra) < 30:
                    amostra += locs[:30]
        return total or None
    produtos = [u for u in enderecos if re.search(r"(?i)/(produtos?|products?|productos)/|/p/?$", u)]
    if amostra is not None:
        amostra += produtos[:30]
    return len(produtos) or None
