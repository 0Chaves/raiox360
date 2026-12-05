"""Baixa páginas e diagnostica: ok, bloqueada, quebrada ou erro. (Dono: Claude A)

Não contorna CAPTCHA, login nem proteção anti-robô: marca como bloqueada e segue com fontes públicas.
"""
import ipaddress
import socket
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit

import httpx

from .. import config

CABECALHOS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0 Safari/537.36 RaioX360/0.1",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}
LIMITE = 2_500_000
ROBO = ("<title>just a moment...", "attention required! | cloudflare", "px-captcha", "captcha-delivery.com",
        "request unsuccessful. incapsula")
ESTACIONADO = ("domain is for sale", "este domínio está à venda", "domínio à venda", "buy this domain", "sedoparking",
               "hugedomains.com", "sorry, this shop is currently unavailable", "esta loja está indisponível",
               "loja desativada", "this account has been suspended", "<title>account suspended",
               "welcome to nginx!", "apache2 ubuntu default page", "<title>index of /")


@dataclass
class Baixado:
    url: str
    status: int | None = None
    texto: str = ""
    erro: str = ""  # dns | privado | conexao | certificado | tempo | outro
    cadeia: list[str] = field(default_factory=list)


def novo_cliente() -> httpx.Client:
    return httpx.Client(headers=CABECALHOS, timeout=config.TIMEOUT_SITE, follow_redirects=False)


def _problema_no_host(host: str) -> str:
    """Protege contra endereço interno vindo da planilha (SSRF) e já identifica domínio inexistente."""
    try:
        infos = socket.getaddrinfo(host, None)
    except (OSError, UnicodeError):
        return "dns"
    if config.PERMITIR_LOCAL:
        return ""
    publicos = all(ipaddress.ip_address(i[4][0].split("%")[0]).is_global for i in infos)
    return "" if publicos else "privado"


def baixar(url: str, cliente: httpx.Client) -> Baixado:
    cadeia: list[str] = []
    for _ in range(7):  # redirecionamentos seguidos à mão, para conferir cada salto
        try:
            host = urlsplit(url).hostname or ""
        except ValueError:
            return Baixado(url, erro="outro: endereço malformado", cadeia=cadeia)
        if problema := (_problema_no_host(host) if host else "dns"):
            return Baixado(url, erro=problema, cadeia=cadeia)
        try:
            with cliente.stream("GET", url) as r:
                if r.is_redirect and r.headers.get("location"):
                    cadeia.append(url)
                    url = urljoin(url, r.headers["location"])
                    continue
                corpo = b""
                for pedaco in r.iter_bytes():
                    corpo += pedaco
                    if len(corpo) > LIMITE:
                        break
                try:
                    texto = corpo.decode(r.charset_encoding or "utf-8", errors="replace")
                except LookupError:
                    texto = corpo.decode("utf-8", errors="replace")
                return Baixado(url, r.status_code, texto, cadeia=cadeia)
        except httpx.TimeoutException:
            return Baixado(url, erro="tempo", cadeia=cadeia)
        except httpx.ConnectError as erro:
            mensagem = str(erro).lower()
            return Baixado(url, erro="certificado" if "certificate" in mensagem or "ssl" in mensagem else "conexao", cadeia=cadeia)
        except (httpx.HTTPError, httpx.InvalidURL, ValueError) as erro:
            return Baixado(url, erro=f"outro: {type(erro).__name__}", cadeia=cadeia)
    return Baixado(url, erro="outro: redirecionamento em laço", cadeia=cadeia)


def diagnosticar(b: Baixado) -> tuple[str, str]:
    if b.erro:
        return {
            "dns": ("quebrada", "o domínio não existe ou não resolve (DNS)"),
            "privado": ("bloqueada", "endereço de rede interna: não acessamos"),
            "conexao": ("quebrada", "o servidor recusou ou derrubou a conexão"),
            "certificado": ("erro", "certificado de segurança inválido"),
            "tempo": ("erro", "o site não respondeu a tempo"),
        }.get(b.erro, ("erro", b.erro))
    amostra = b.texto[:80_000].lower()
    if b.status in (401, 403, 407, 429):
        return "bloqueada", f"acesso negado pelo site (HTTP {b.status})"
    if any(m in amostra for m in ROBO):
        return "bloqueada", "proteção contra robôs pediu verificação humana"
    if b.status in (404, 410):
        return "quebrada", f"a página não existe (HTTP {b.status})"
    if b.status and b.status >= 400:
        return "quebrada", f"o servidor respondeu com erro (HTTP {b.status})"
    if marca := next((m for m in ESTACIONADO if m in amostra), None):
        return "quebrada", f"domínio estacionado ou loja fora do ar ({marca.removeprefix('<title>')})"
    return "ok", ""


def variantes(url: str) -> list[str]:
    partes = urlsplit(url)
    outro = partes.netloc.removeprefix("www.") if partes.netloc.startswith("www.") else "www." + partes.netloc
    lista = [url]
    if partes.path.strip("/") or partes.query:
        lista.append(f"{partes.scheme}://{partes.netloc}")
    lista += [f"https://{outro}", f"http://{partes.netloc}"]
    return list(dict.fromkeys(lista))


def abrir(candidatas: list[str], cliente: httpx.Client) -> tuple[str, str, Baixado | None, list[str]]:
    """Tenta cada candidata e suas variações. Para no primeiro ok; senão devolve o diagnóstico mais informativo."""
    peso = {"bloqueada": 3, "erro": 2, "quebrada": 1}
    melhor = None
    tentativas: list[str] = []
    sem_dns: set[str] = set()
    for candidata in [c for c in candidatas if c][:4]:
        for url in variantes(candidata):
            host = urlsplit(url).netloc
            if host in sem_dns:
                continue
            baixado = baixar(url, cliente)
            status, motivo = diagnosticar(baixado)
            tentativas.append(f"tentei {url}: {status}")
            if status == "ok":
                return status, motivo, baixado, tentativas
            if baixado.erro == "dns":
                sem_dns.add(host)
            if melhor is None or peso[status] > peso[melhor[0]]:
                melhor = (status, motivo, baixado)
            if status == "bloqueada" or baixado.erro in ("tempo", "privado"):
                break  # insistir não ajuda
    if melhor is None:
        return "quebrada", "nenhum endereço para tentar", None, tentativas
    return (*melhor, tentativas)
