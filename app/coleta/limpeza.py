"""Transforma o que veio na planilha em um endereço acessível. (Dono: Claude A)"""
import base64
import codecs
import re
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit

from ..modelos import Alvo

REDES = {
    "instagram.com": "instagram", "facebook.com": "facebook", "fb.com": "facebook", "tiktok.com": "tiktok",
    "youtube.com": "youtube", "youtu.be": "youtube", "x.com": "x", "twitter.com": "x", "linkedin.com": "linkedin",
    "pinterest.com": "pinterest", "kwai.com": "kwai", "threads.net": "threads", "threads.com": "threads", "t.me": "telegram",
}
AGREGADORES = ("linktr.ee", "linktree.com", "beacons.ai", "bio.link", "linkr.bio", "lnk.bio", "solo.to", "taplink.cc",
               "bio.site", "campsite.bio", "linkbio.co", "msha.ke", "linklist.bio", "direct.me")
WHATSAPP = ("wa.me", "whatsapp.com", "wa.link")
MARKETPLACES = ("mercadolivre.com.br", "mercadolibre.com", "shopee.com.br", "amazon.com.br", "magazineluiza.com.br",
                "magazinevoce.com.br", "olx.com.br", "elo7.com.br", "aliexpress.com", "enjoei.com.br")
# Marketplace só quando o endereço aponta para um vendedor lá dentro. A página inicial do marketplace (magazineluiza.com.br,
# amazon.com.br) é a própria empresa, analisada como site.
MARKETPLACE_SEMPRE_VENDEDOR = ("shopee.com.br", "elo7.com.br", "magazinevoce.com.br", "enjoei.com.br")
CAMINHO_DE_VENDEDOR = {"loja", "lojas", "perfil", "pagina", "stores", "store", "shop", "sp", "lojista", "vendedor",
                       "seller", "sellers", "parceiro"}
RASTREIO = {"fbclid", "gclid", "ttclid", "msclkid", "igsh", "igshid", "mc_cid", "mc_eid", "srsltid", "_ga",
            "gad_source", "gbraid", "wbraid", "ref", "ref_src", "hsa_acc",
            "awc", "aw_affid", "sv1", "sv_campaign_id", "utm", "afiliado", "affiliate_id", "aff_id", "click_id"}
PARAMETROS_DESTINO = {"url", "u", "q", "target", "redirect", "redirect_url", "redirect_uri", "dest", "destination",
                      "link", "to", "next", "continue", "out", "r", "origurl"}
ENCURTADORES = ("bit.ly", "tinyurl.com", "cutt.ly", "goo.gl", "t.co", "encurtador.com.br", "rebrand.ly", "is.gd",
                "ow.ly", "shorturl.at", "s.id", "abre.ai", "l.ead.me", "tiny.cc", "rb.gy", "curt.link", "lnkd.in")
REDIRECIONADORES = ("google.", "l.instagram.com", "l.facebook.com", "lm.facebook.com", "safelinks", "urldefense",
                    "vpn", "proxy", "gateway", "redirect", "away.", "out.", "/url", "/l.php",
                    ",danainfo=", "/+csco+", "/https-", "/http-")

_COM_ESQUEMA = re.compile(r"(?i)(?:https?://|www\.)[^\s<>\"'|]+")
_DOMINIO_SOLTO = re.compile(r"(?i)(?<![\w.@-])(?:[a-z0-9à-ú](?:[a-z0-9à-ú-]*[a-z0-9à-ú])?\.)+[a-z]{2,24}(?![\w@])(?:/[^\s<>\"'|]*)?")
_EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")


def pertence(host: str, dominios) -> str | None:
    return next((d for d in dominios if host == d or host.endswith("." + d)), None)


def dominio_raiz(host: str) -> str:
    partes = host.lower().removeprefix("www.").split(".")
    composto = len(partes) >= 3 and len(partes[-1]) == 2 and partes[-2] in {"com", "net", "org", "co", "art", "eco", "app", "dev", "log", "blog"}
    return ".".join(partes[-3:] if composto else partes[-2:])


def _marca(host: str) -> str:
    nome = re.sub(r"[^a-z0-9]", "", dominio_raiz(host).split(".")[0])
    return re.sub(r"(oficial|official|store|loja|br)$", "", re.sub(r"^loja", "", nome)) or nome


def mesma_marca(host_a: str, host_b: str) -> bool:
    """Dois endereços parecem do mesmo dono: mesmo domínio raiz ou um nome contém o outro (hopelingerie -> hopeoficial)."""
    if dominio_raiz(host_a) == dominio_raiz(host_b):
        return True
    a, b = _marca(host_a), _marca(host_b)
    return len(a) >= 3 and len(b) >= 3 and (a in b or b in a)


def _preparar(texto: str) -> tuple[str, list[str]]:
    original = re.sub(r"[​-‏⁠﻿]", "", texto).replace("\xa0", " ").strip()
    t = re.sub(r"(?i)\bhxxp", "http", original)
    t = re.sub(r"(?i)\s*[\[\(\{]\s*(?:\.|dot|ponto)\s*[\]\)\}]\s*", ".", t)
    t = t.replace("[:]", ":").replace("\\", "/")
    t = re.sub(r"(?i)\bh+t*p+(s?)\s*[:;]*\s*/+\s*", lambda m: f"http{m.group(1).lower()}://", t)
    t = re.sub(r"(?i)\bwww\s*[.,;]\s*", "www.", t)
    t = re.sub(r"(?i),(com|net|org)\b", r".\1", t)
    t = re.sub(r"(?i)\s+\.\s*(?=(?:com|net|org|br)\b)", ".", t)
    t = re.sub(r"(?i)(?<=\.)\s+(?=(?:com|net|org|br)\b)", "", t)
    if t == original:
        return t, []
    if t.lower() == original.lower():
        return t, ["padronizei maiúsculas e minúsculas"]
    return t, ["corrigi digitação ou ofuscação"]


def _candidatos(texto: str) -> list[str]:
    achados = [a.group(0) for a in _COM_ESQUEMA.finditer(texto)]
    achados += [a.group(0) for a in _DOMINIO_SOLTO.finditer(_COM_ESQUEMA.sub(" ", texto))]
    return [a.strip("<([{\"'").rstrip(".,;:!?)]}>\"'*") for a in achados]


def normalizar(url: str) -> str:
    if not re.match(r"(?i)^https?://", url):
        url = "https://" + url.lstrip("/")
    partes = urlsplit(url)
    host = (partes.hostname or "").strip(".")
    if not host or "." not in host:
        raise ValueError("sem domínio")
    esquema = partes.scheme.lower()
    padrao = {"https": 443, "http": 80}.get(esquema)
    porta = f":{partes.port}" if partes.port and partes.port != padrao else ""
    consulta = [(k, v) for k, v in parse_qsl(partes.query, keep_blank_values=True) if not _eh_rastreio(k)]
    return urlunsplit((esquema, host + porta, partes.path.rstrip("/"), urlencode(consulta), ""))


def _eh_rastreio(chave: str) -> bool:
    return chave.lower().startswith("utm_") or chave.lower() in RASTREIO


def _notas_de_ruido(achado: str) -> list[str]:
    """O que a padronização tirou do endereço, para aparecer no raio-x."""
    notas = []
    try:
        partes = urlsplit(achado if re.match(r"(?i)^https?://", achado) else "https://" + achado)
    except ValueError:
        return notas
    if rastreio := sorted({k for k, _ in parse_qsl(partes.query, keep_blank_values=True) if _eh_rastreio(k)}):
        notas.append(f"removi parâmetros de rastreio ({', '.join(rastreio)})")
    if partes.fragment:
        notas.append(f"removi o trecho #{partes.fragment}")
    return notas


def _base64(valor: str) -> str:
    if len(valor) < 12 or not re.fullmatch(r"[A-Za-z0-9+/_-]+={0,2}", valor):
        return ""
    try:
        texto = base64.urlsafe_b64decode(valor + "=" * (-len(valor) % 4)).decode("utf-8")
    except ValueError:
        return ""
    return texto if texto.startswith(("http://", "https://")) else ""


def _vpn_web(caminho: str) -> list[str]:
    """Loja escrita dentro do link de uma VPN pelo navegador (SSL-VPN). Só lê o endereço; não acessa a VPN."""
    # Palo Alto GlobalProtect: /https-443/loja.com.br/caminho
    if m := re.match(r"(?i)^/(https?)-(\d{1,5})/([a-z0-9.-]+\.[a-z]{2,24})(/.*)?$", caminho):
        esquema, porta, host, resto = m.groups()
        padrao = porta == ("443" if esquema.lower() == "https" else "80")
        return [f"{esquema}://{host}{'' if padrao else ':' + porta}{resto or ''}"]
    # Pulse Secure / Ivanti: /caminho,DanaInfo=loja.com.br,SSL+
    if m := re.search(r"(?i),danainfo=([a-z0-9.-]+\.[a-z]{2,24})((?:,[^,+/]*)*)\+?", caminho):
        esquema = "https" if ",ssl" in m.group(2).lower() else "http"
        return [f"{esquema}://{m.group(1)}{caminho[:m.start()]}"]
    # Cisco WebVPN: /+CSCO+<2 caracteres><hexadecimal de "esquema://host" em ROT13>++/caminho
    if m := re.search(r"(?i)/\+csco\+[0-9a-z]{2}((?:[0-9a-f]{2})+)\+\+(/[^\s]*)?", caminho):
        try:
            base = codecs.decode(bytes.fromhex(m.group(1)).decode("ascii"), "rot13")
        except ValueError:
            return []
        if base.lower().startswith(("http://", "https://")):
            return [base + (m.group(2) or "")]
    return []


def _embutidas(url: str) -> list[str]:
    """Endereços escondidos dentro de outro: redirecionador, proxy, VPN, tradutor."""
    partes = urlsplit(url)
    host = partes.hostname or ""
    achadas = []
    for chave, valor in parse_qsl(partes.query):
        valor = unquote(valor)
        if chave.lower() in PARAMETROS_DESTINO:
            if re.match(r"(?i)^(https?://|www\.)", valor):
                achadas.append(valor)
            elif decodificado := _base64(valor):
                achadas.append(decodificado)
    caminho = unquote(partes.path)
    achadas += [re.sub(r"(?i)^(https?):/+", r"\1://", a) for a in re.findall(r"(?i)https?:/+[^\s\"'<>]+", caminho)]
    achadas += re.findall(r"(?i)(?<=/)www\.[a-z0-9-]+(?:\.[a-z0-9-]+)+[^\s\"'<>]*", caminho)
    achadas[:0] = _vpn_web(partes.path)
    if host.endswith(".translate.goog"):
        original = host.removesuffix(".translate.goog").replace("--", "\0").replace("-", ".").replace("\0", "-")
        achadas.insert(0, f"https://{original}{partes.path}")
    if "urldefense" in host:
        achadas = [a.split("__")[0] for a in achadas]
    saida = []
    for a in achadas:
        try:
            saida.append(normalizar(a))
        except ValueError:
            pass
    return list(dict.fromkeys(saida))


def classificar(url: str) -> tuple[str, str, str]:
    """Devolve (tipo, rede, usuario)."""
    partes = urlsplit(url)
    host = (partes.hostname or "").removeprefix("www.")
    trechos = [t for t in partes.path.split("/") if t]
    if pertence(host, WHATSAPP):
        return "whatsapp", "whatsapp", ""
    if pertence(host, AGREGADORES):
        return "agregador", "", (trechos[0].lstrip("@") if trechos else "")
    if dominio := pertence(host, REDES):
        rede, usuario = REDES[dominio], ""
        if trechos:
            primeiro = trechos[0]
            if primeiro in ("stories", "company", "c", "user", "pages", "in") and len(trechos) > 1:
                usuario = trechos[1]
            elif primeiro not in ("p", "reel", "reels", "explore", "tv", "watch", "groups", "profile.php", "share", "channel", "video"):
                usuario = primeiro
        return "rede_social", rede, usuario.lstrip("@")
    if dominio := pertence(host, MARKETPLACES):
        sub = host.removesuffix(dominio).rstrip(".")
        consulta = {k.lower() for k, _ in parse_qsl(partes.query)}
        vendedor = (
            (sub and sub not in ("m", "lista", "produto", "busca"))  # loja.mercadolivre.com.br/x, perfil.mercadolivre...
            or (trechos and (trechos[0].lower() in CAMINHO_DE_VENDEDOR or trechos[0].startswith("@")))
            or (trechos and pertence(host, MARKETPLACE_SEMPRE_VENDEDOR))
            or bool(consulta & {"me", "seller", "seller_id", "sellerid"})  # amazon.com.br/s?me=...
        )
        if vendedor:
            return "marketplace", "", ""
    return "site", "", ""


def chave_parceiro(alvo: Alvo, url_final: str = "") -> str:
    """Mesma chave para linhas do mesmo parceiro (A1.5).

    Sem rede, só com a entrada limpa: serve para agrupar antes de analisar. Com `url_final` (site confirmado pela
    coleta), usa o site, e o perfil que leva a ele cai na mesma chave do site.
      site        -> domínio raiz:            www.loja.com.br/produto/1, LOJA.COM.BR/?utm=x -> loja.com.br
      rede social -> rede:usuário:            instagram.com/Loja, @loja -> instagram:loja
      agregador   -> domínio:usuário:         linktr.ee/loja -> linktr.ee:loja
      marketplace -> domínio + loja no caminho, para vendedores diferentes não virarem um só
      whatsapp    -> whatsapp:número
    """
    url = url_final or alvo.url
    if not url:
        return ""
    partes = urlsplit(url)
    host = (partes.hostname or "").removeprefix("www.")
    tipo, rede, usuario = classificar(url)
    trechos = [t.lower() for t in partes.path.split("/") if t]
    if tipo == "whatsapp":
        numero = re.sub(r"\D", "", partes.path) or re.sub(r"\D", "", dict(parse_qsl(partes.query)).get("phone", ""))
        return f"whatsapp:{numero}" if numero else f"whatsapp:{host}{partes.path.lower()}"
    if tipo == "rede_social":
        return f"{rede}:{usuario.lower()}" if usuario else f"{host}/{'/'.join(trechos)}".rstrip("/")
    if tipo == "agregador":
        return f"{host}:{usuario.lower()}" if usuario else host
    if re.fullmatch(r"[\d.]+", host) or ":" in host:  # IP: não há domínio raiz
        return host
    raiz = dominio_raiz(host)
    if tipo == "marketplace" and trechos:
        return f"{raiz}/{'/'.join(trechos[:2])}"
    return raiz


def limpar(entrada: str) -> Alvo:
    texto, notas = _preparar(entrada or "")
    alvo = Alvo(entrada=entrada or "", limpezas=notas)
    if re.fullmatch(r"@[\w.]{2,30}", texto):
        usuario = texto[1:].rstrip(".")
        notas.append("a entrada era um @: tratei como perfil do Instagram")
        return alvo.model_copy(update={"tipo": "rede_social", "rede": "instagram", "usuario": usuario,
                                       "url": f"https://www.instagram.com/{usuario}", "dominio": "instagram.com", "limpezas": notas})
    achados = _candidatos(texto)
    if not achados:
        email = _EMAIL.search(texto)
        if email and not re.match(r"(?i)(gmail|hotmail|outlook|yahoo|icloud|live|bol|uol)\.", email.group(1)):
            achados = [email.group(1)]
            notas.append("só havia um e-mail: usei o domínio dele")
    urls = []
    for a in achados:
        try:
            urls.append(normalizar(a))
        except ValueError:
            pass
    if not urls:
        return alvo
    if achados[0] != texto:
        notas.append("extraí e padronizei o endereço")
    notas += _notas_de_ruido(achados[0])
    urls = list(dict.fromkeys(urls))
    sites = [u for u in urls if classificar(u)[0] in ("site", "marketplace")]
    # Site de verdade antes de encurtador: "bit.ly/x loja.com.br" analisa a loja.
    principal = next((u for u in sites if not pertence((urlsplit(u).hostname or "").removeprefix("www."), ENCURTADORES)),
                     sites[0] if sites else urls[0])
    alternativas = [u for u in urls if u != principal]
    for _ in range(3):  # redirecionador dentro de redirecionador
        dentro = _embutidas(principal)
        partes = urlsplit(principal)
        embrulho = (partes.hostname or "").endswith(".translate.goog") or any(
            m in f"{partes.hostname}{partes.path.lower()}" for m in REDIRECIONADORES)
        if dentro and embrulho:
            # O embrulho não entra nas alternativas: se o site de dentro não abrir, abrir o
            # redirecionador (Google, proxy) analisaria o site errado.
            notas.append(f"desembrulhei o endereço que estava dentro de {partes.hostname}")
            principal = dentro[0]
        else:
            if dentro and re.match(r"(?i)/+https?:", partes.path):
                # Dois endereços colados ("loja.com.br/https://outra.com.br"): o primeiro é só o domínio.
                principal = f"{partes.scheme}://{partes.netloc}"
            alternativas = dentro + alternativas
            break
    tipo, rede, usuario = classificar(principal)
    host = (urlsplit(principal).hostname or "").removeprefix("www.")
    # Alternativa é outro endereço da MESMA loja (se o primeiro não abrir). Outro site na mesma entrada é outra loja:
    # se virasse alternativa, o raio-x sairia com a entrada de uma e os dados da outra (magazineluiza + fastshop).
    outras = [u for u in alternativas if not mesma_marca(host, urlsplit(u).hostname or "")
              and classificar(u)[0] in ("site", "marketplace")]
    if outras:
        nomes = ", ".join(dict.fromkeys((urlsplit(u).hostname or "").removeprefix("www.") for u in outras))
        notas.append(f"a entrada tem mais de um site ({nomes}): analisei só o primeiro; cole um por linha")
        alternativas = [u for u in alternativas if u not in outras]
    return alvo.model_copy(update={"url": principal, "dominio": host, "tipo": tipo, "rede": rede, "usuario": usuario,
                                   "alternativas": [a for a in dict.fromkeys(alternativas) if a != principal][:4], "limpezas": notas})
