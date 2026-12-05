"""Sai de um perfil de rede social ou de um agregador de links e chega ao site da marca. (Dono: Claude A)

Só usa o que a página pública entrega, sem login. Ordem de prova: link declarado na bio (metadados públicos do
perfil) > link na página com nome parecido com o perfil > palpite pelo nome confirmado pelo link de volta.
"""
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from ..modelos import Alvo
from .acesso import baixar, diagnosticar
from .limpeza import AGREGADORES, ENCURTADORES, REDES, WHATSAPP, _candidatos, dominio_raiz, limpar, pertence

PERFIL_VAZIO = "a página pública do perfil veio vazia: a rede só mostra a bio com login ou JavaScript"


def bio_publica(pagina: str) -> str:
    """Texto que a rede expõe sem login nos metadados (og:description, description, og:title, twitter:description)."""
    sopa = BeautifulSoup(pagina[:300_000], "html.parser")
    partes = []
    for chave in ("og:description", "description", "twitter:description", "og:title"):
        tag = sopa.find("meta", attrs={"property": chave}) or sopa.find("meta", attrs={"name": chave})
        if tag and tag.get("content"):
            partes.append(tag["content"].strip())
    return " | ".join(dict.fromkeys(partes))


def sites_na_bio(bio: str) -> list[str]:
    """Endereços escritos na bio que podem ser o site (ou um encurtador que leva a ele)."""
    saida = []
    for achado in _candidatos(bio):
        alvo = limpar(achado)
        if alvo.tipo == "site" and alvo.url and not pertence(alvo.dominio, IGNORAR):
            saida.append(alvo.url)
    return list(dict.fromkeys(saida))

IGNORAR = tuple(REDES) + AGREGADORES + WHATSAPP + (
    "google.com", "goo.gl", "apple.com", "gstatic.com", "googleapis.com", "cdninstagram.com", "fbcdn.net", "meta.com",
    "cloudflare.com", "w3.org", "schema.org", "android.com", "microsoft.com", "spotify.com", "gravatar.com",
    "googletagmanager.com", "google-analytics.com", "sentry.io", "meta.ai")


def _enderecos(pagina: str) -> list[str]:
    texto = pagina.replace("\\/", "/").replace("\\u0026", "&").replace("&amp;", "&")
    return list(dict.fromkeys(re.findall(r"https?://[^\s\"'<>\\)]+", texto)))


def links_de_site(pagina: str) -> list[str]:
    """Endereços externos que podem ser o site da marca."""
    saida = {}
    for url in _enderecos(pagina):
        alvo = limpar(url)  # desembrulha l.instagram.com/?u=...
        host = alvo.dominio
        if not host or pertence(host, IGNORAR) or re.search(r"(cdn|static|assets|fonts|analytics|pixel)", host):
            continue
        if re.search(r"(?i)\.(js|css|png|jpe?g|gif|svg|webp|ico|woff2?|json|mp4)$", urlsplit(alvo.url).path):
            continue
        saida.setdefault(dominio_raiz(host), alvo.url)
    return list(saida.values())


def _chave(texto: str) -> str:
    base = re.sub(r"[^a-z0-9]", "", texto.lower())
    return re.sub(r"(oficial|official|store|loja|br)$", "", base) or base


def _parecido(url: str, usuario: str) -> bool:
    nome = _chave(dominio_raiz(urlsplit(url).hostname or "").split(".")[0])
    quem = _chave(usuario)
    return len(quem) >= 3 and len(nome) >= 3 and (quem in nome or nome in quem)


def site_do_perfil(alvo: Alvo, cliente) -> tuple[str, str, list[str]]:
    """Devolve (site, como foi achado, avisos). Site vazio quando não há prova suficiente."""
    avisos: list[str] = []
    pagina = baixar(alvo.url, cliente)
    status, motivo = diagnosticar(pagina)
    if status == "ok":
        bio = bio_publica(pagina.texto) if alvo.tipo == "rede_social" else ""
        for url in sites_na_bio(bio):
            destino = url
            if pertence(urlsplit(url).hostname or "", ENCURTADORES):  # curt.link, bit.ly: seguir até o site
                seguido = baixar(url, cliente)
                destino = seguido.url if seguido.cadeia else ""
                if pertence((urlsplit(destino).hostname or "").removeprefix("www."), IGNORAR):
                    destino = ""
            if destino:
                return destino, "link declarado na bio do perfil (metadados públicos)", avisos
        candidatos = links_de_site(pagina.texto)
        if alvo.tipo == "rede_social":
            for url in _enderecos(pagina.texto):  # linktree na bio
                if pertence((urlsplit(url).hostname or "").removeprefix("www."), AGREGADORES):
                    interna = baixar(url, cliente)
                    if diagnosticar(interna)[0] == "ok":
                        candidatos = links_de_site(interna.texto) + candidatos
                    break
        candidatos.sort(key=lambda u: not _parecido(u, alvo.usuario))
        if candidatos and (alvo.tipo == "agregador" or _parecido(candidatos[0], alvo.usuario)):
            return candidatos[0], f"link encontrado no {alvo.rede or 'agregador de links'}", avisos
        if alvo.tipo == "rede_social" and not bio:
            avisos.append(PERFIL_VAZIO)
        elif not candidatos:
            avisos.append("a bio pública do perfil não tem link de site")
    else:
        avisos.append(f"não consegui ler o perfil: {motivo}")
    # Palpite pelo nome do perfil: só vale se o site apontar de volta para ele.
    if alvo.rede and alvo.usuario:
        nomes = dict.fromkeys([re.sub(r"[^a-z0-9-]", "", alvo.usuario.lower()), _chave(alvo.usuario)])
        for nome in [n for n in nomes if len(n) >= 3]:
            for final in (".com.br", ".com"):
                site = baixar(f"https://{nome}{final}", cliente)
                estado = diagnosticar(site)[0]
                if estado == "bloqueada":
                    avisos.append(f"candidato pelo nome bloqueia robôs, ligação com o perfil não confirmada: {site.url}")
                if estado != "ok":
                    continue
                if re.search(rf"(?i){alvo.rede}\.com/@?{re.escape(alvo.usuario)}(?![\w.])", site.texto):
                    return site.url, "palpite pelo nome, confirmado: o site aponta de volta para o perfil", avisos
                avisos.append(f"candidato não confirmado: {site.url}")
    return "", "", avisos
