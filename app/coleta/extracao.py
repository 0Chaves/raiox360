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
]
PAGAMENTOS = {
    "Appmax": ("appmax",), "Mercado Pago": ("mercadopago", "mercado pago"), "PagBank/PagSeguro": ("pagseguro", "pagbank"),
    "Pagar.me": ("pagar.me", "pagarme"), "Stripe": ("js.stripe.com",), "PayPal": ("paypal",), "Cielo": ("cielo",),
    "Asaas": ("asaas",), "Vindi": ("vindi",), "Pagaleve": ("pagaleve",), "Pix": (" pix", ">pix"), "Boleto": ("boleto",),
}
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
    t = texto.upper()
    achados = re.findall(r"(?<![0-9A-Z])[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}\s?/\s?[0-9A-Z]{4}\s?-\s?\d{2}(?!\d)", t)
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


def extrair(pagina: str, url: str) -> dict:
    bruto = pagina.lower()
    sopa = BeautifulSoup(pagina, "html.parser")
    titulo = sopa.title.get_text(" ", strip=True) if sopa.title else ""
    meta = sopa.find("meta", attrs={"name": "description"}) or sopa.find("meta", attrs={"property": "og:description"})
    precos = _precos_json(sopa)
    links = []
    for a in sopa.find_all("a", href=True):
        try:
            links.append((urljoin(url, a["href"].strip()), a.get_text(" ", strip=True).lower()))
        except ValueError:
            pass
    for tag in sopa(["script", "style", "noscript", "svg", "template"]):
        tag.decompose()
    texto = re.sub(r"\s+", " ", sopa.get_text(" ")).strip()
    precos += [_numero(p) for p in _PRECO.findall(texto)]

    host = urlsplit(url).netloc
    redes, politicas, uteis, emails, telefones = {}, [], [], [], []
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
                if partes.netloc == host and nome in ("sobre", "contato", "privacidade", "troca e devolução"):
                    uteis.append(destino.split("#")[0])
    emails += re.findall(r"\b[\w.+-]+@[\w-]+\.(?:com|net|org|br|shop|store)(?:\.br)?\b", texto)
    telefones += re.findall(r"\(\d{2}\)\s?9?\d{4}[- ]?\d{4}", texto)
    minusculo = f"{titulo} {texto}".lower()
    descontos = [int(d) for d in re.findall(r"(\d{2})\s?%\s?(?:off|de desconto)", minusculo)]
    return {
        "titulo": titulo[:200],
        "descricao": (meta.get("content", "") if meta else "").strip()[:500],
        "texto": texto,
        "plataforma": next((nome for nome, marcas in PLATAFORMAS if any(m in bruto for m in marcas)), ""),
        "pagamentos": [n for n, marcas in PAGAMENTOS.items() if any(m in bruto for m in marcas)],
        "marketing": [n for n, marcas in MARKETING.items() if any(m in bruto for m in marcas)],
        "cnpjs": achar_cnpjs(f"{texto} {pagina}"),
        "emails": list(dict.fromkeys(emails))[:5],
        "telefones": list(dict.fromkeys(telefones))[:5],
        "whatsapp": "wa.me/" in bruto or "api.whatsapp.com" in bruto,
        "redes": redes,
        "politicas": list(dict.fromkeys(politicas)),
        "precos": [p for p in precos if 1 < p < 1_000_000],
        "maior_desconto": max(descontos, default=None),
        "sinais_digitais": [n for n, padrao in DIGITAIS.items() if re.search(padrao, minusculo)],
        "links_uteis": list(dict.fromkeys(uteis))[:4],
    }


def juntar(base: dict, outra: dict) -> None:
    """Soma o que a página extra trouxe de novo."""
    for chave in ("pagamentos", "marketing", "cnpjs", "emails", "telefones", "politicas", "sinais_digitais"):
        base[chave] = list(dict.fromkeys(base[chave] + outra[chave]))
    base["redes"] = {**outra["redes"], **base["redes"]}
    base["precos"] += outra["precos"]
    base["whatsapp"] = base["whatsapp"] or outra["whatsapp"]
    base["plataforma"] = base["plataforma"] or outra["plataforma"]
    base["maior_desconto"] = max(filter(None, [base["maior_desconto"], outra["maior_desconto"]]), default=None)
    base["texto"] = f"{base['texto'][:4000]} | {outra['texto'][:1500]}"


def preco_mediano(precos: list[float]) -> float | None:
    return round(statistics.median(precos), 2) if precos else None


def _locs(xml: str) -> list[str]:
    return [html_lib.unescape(u) for u in re.findall(r"<loc>\s*(?:<!\[CDATA\[)?\s*([^<\]]+?)\s*(?:\]\]>)?\s*</loc>", xml)]


def contar_produtos(raiz: str, cliente) -> int | None:
    """Estimativa pelo sitemap. None quando não dá para saber."""
    mapa = baixar(urljoin(raiz, "/sitemap.xml"), cliente)
    if mapa.status != 200 or "<loc" not in mapa.texto:
        return None
    enderecos = _locs(mapa.texto)
    if "<sitemapindex" in mapa.texto:
        total = 0
        for filho in [u for u in enderecos if re.search(r"(?i)produ[ct]", u)][:5]:
            parte = baixar(filho, cliente)
            if parte.status == 200:
                total += len(_locs(parte.texto))
        return total or None
    return sum(bool(re.search(r"(?i)/(produtos?|products?|productos)/|/p/?$", u)) for u in enderecos) or None
