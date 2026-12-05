"""Fontes públicas fora do site: base do CNPJ, registro do domínio, arquivo da web e reputação. (Dono: Claude A)"""
import os
import re
import ssl
import threading
import time
from datetime import date
from urllib.parse import quote, urlsplit

import httpx

from .. import config
from ..coleta.limpeza import dominio_raiz, pertence
from ..modelos import Checagem, Coleta, Dominio, Empresa, Enriquecimento, Reputacao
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


WAYBACK = "Wayback Machine"
WAYBACK_CDX = os.getenv("WAYBACK_CDX_URL") or "https://web.archive.org/cdx/search/cdx"
TIMEOUT_WAYBACK = 8.0
# Disjuntor: o Archive recusa conexões quando acha que consultamos demais. Depois de 3 falhas seguidas, paramos de
# consultar por 10 minutos (respeita o limite deles e poupa ~6 s por loja no lote).
_WAYBACK_FALHAS_PARA_PAUSAR, _WAYBACK_PAUSA_S = 3, 600
_wayback = {"falhas": 0, "pausa_ate": 0.0}
_wayback_trava = threading.Lock()


def _data(ts: str) -> str:
    return f"{ts[6:8]}/{ts[4:6]}/{ts[:4]}"


def consultar_wayback(dominio: str, cliente: httpx.Client, fora_do_ar: bool = False) -> Checagem:
    """Primeira captura do domínio no Internet Archive; em loja fora do ar, também a última com o site respondendo.

    Termos do Internet Archive: acesso "para estudo e pesquisa", sem sobrecarregar os servidores. Por isso 1 consulta
    por loja (2 se fora do ar), só datas de captura, com tempo limite. Uso em produção pede confirmação com o Archive.
    """
    hoje = date.today().isoformat()
    lista = f"https://web.archive.org/web/*/{dominio}"
    with _wayback_trava:
        pausado = time.time() < _wayback["pausa_ate"]
    if pausado:
        return Checagem(fonte=WAYBACK, detalhe="consulta falhou (o Archive recusou conexões seguidas; pausa de 10 min "
                        "para respeitar o limite dele): não verificado", url=lista, consultado_em=hoje)

    def pedir(**extra) -> list[list[str]]:
        params = {"url": dominio, "output": "json", "fl": "timestamp,statuscode", **extra}
        try:
            resposta = cliente.get(WAYBACK_CDX, params=params, timeout=TIMEOUT_WAYBACK)
        except httpx.TransportError:  # o Archive recusa conexão de vez em quando: uma nova tentativa
            resposta = cliente.get(WAYBACK_CDX, params=params, timeout=TIMEOUT_WAYBACK)
        resposta.raise_for_status()
        return (resposta.json() or [])[1:]  # a primeira linha é o cabeçalho

    try:
        primeira = pedir(limit=1)
        ultima = pedir(limit=-1, filter="statuscode:200") if primeira and fora_do_ar else []
    except (httpx.HTTPError, ValueError) as erro:
        recusado = isinstance(erro, httpx.TransportError) or (
            isinstance(erro, httpx.HTTPStatusError) and erro.response.status_code in (429, 503))
        if recusado:
            with _wayback_trava:
                _wayback["falhas"] += 1
                if _wayback["falhas"] >= _WAYBACK_FALHAS_PARA_PAUSAR:
                    _wayback["pausa_ate"], _wayback["falhas"] = time.time() + _WAYBACK_PAUSA_S, 0
        return Checagem(fonte=WAYBACK, detalhe=f"consulta falhou ({type(erro).__name__}): não verificado", url=lista,
                        consultado_em=hoje)
    with _wayback_trava:
        _wayback["falhas"] = 0
    if not primeira:
        return Checagem(fonte=WAYBACK, resultado="não consta", detalhe="nenhuma captura do domínio no arquivo da web",
                        url=lista, consultado_em=hoje)
    ts = primeira[0][0]
    anos = (date.today() - date(int(ts[:4]), int(ts[4:6]), int(ts[6:8]))).days // 365
    detalhe = f"primeira captura em {_data(ts)}" + (f" (há {anos} ano{'s' if anos != 1 else ''})" if anos else " (há menos de 1 ano)")
    url = f"https://web.archive.org/web/{ts}/{dominio}"
    if ultima:
        detalhe += f"; última com o site respondendo em {_data(ultima[0][0])}"
        url = f"https://web.archive.org/web/{ultima[0][0]}/{dominio}"
    elif fora_do_ar:
        detalhe += "; nenhuma captura com o site respondendo"
    return Checagem(fonte=WAYBACK, resultado="consta", detalhe=detalhe, url=url, consultado_em=hoje)


WAYBACK_COPIA = "Wayback Machine (cópia arquivada)"


def copia_arquivada(dominio: str, cliente: httpx.Client) -> tuple[Checagem, list[str]] | None:
    """Loja que recusa robôs: lê a última cópia da página inicial no Internet Archive, sem tocar no site.

    Os dados são de uma data passada e não do site ao vivo: saem como "não verificado", com a data e o endereço da
    cópia. Respeita a pausa do Archive (mesmo disjuntor da consulta de datas). Devolve a checagem e os CNPJs da cópia.
    """
    from ..coleta.extracao import extrair  # aqui dentro: a coleta não depende da inteligência

    with _wayback_trava:
        if time.time() < _wayback["pausa_ate"]:
            return None
    try:
        linhas = []
        for host in (dominio, f"www.{dominio}"):  # a cópia costuma estar no endereço com www (petlove, probiotica)
            params = {"url": host, "output": "json", "fl": "timestamp,original", "filter": "statuscode:200", "limit": "-1"}
            if linhas := (cliente.get(WAYBACK_CDX, params=params, timeout=TIMEOUT_WAYBACK).json() or [])[1:]:
                break
        if not linhas:
            return None
        ts, original = linhas[0][0], linhas[0][1]
        endereco = f"https://web.archive.org/web/{ts}/{original}"
        resposta = cliente.get(f"https://web.archive.org/web/{ts}id_/{original}", timeout=12)
        resposta.raise_for_status()
    except (httpx.HTTPError, ValueError, IndexError):
        return None
    dados = extrair(resposta.text, original)
    partes = []
    if dados["plataforma"]:
        partes.append(f"plataforma {dados['plataforma']}")
    if dados["categorias"]:
        partes.append("vendia: " + ", ".join(dados["categorias"][:6]))
    if dados["pagamentos"]:
        partes.append("pagamentos: " + ", ".join(dados["pagamentos"][:5]))
    if dados["cnpjs"]:
        partes.append("CNPJ " + ", ".join(dados["cnpjs"][:2]))
    if not partes:
        return None
    detalhe = (f"o site recusa robôs; na cópia de {_data(ts)} (não é o site ao vivo): " + "; ".join(partes))
    return Checagem(fonte=WAYBACK_COPIA, detalhe=detalhe, url=endereco, consultado_em=date.today().isoformat()), dados["cnpjs"]


PROCON = "Procon-SP (Evite esses sites)"
PROCON_PAGINA = "https://sistemas.procon.sp.gov.br/evitesite/list/evitesites.php"
PROCON_LISTA = "https://sistemas.procon.sp.gov.br/evitesite/list/evitesite.php"
_procon: dict = {"quando": 0.0, "lista": None}
_procon_trava = threading.Lock()


def _cliente_procon() -> httpx.Client:
    # O servidor do Procon só aceita uma cifra antiga (AES128-SHA) e corta a conexão no aperto de mão TLS, antes de
    # qualquer pedido: é configuração do servidor, não proteção contra robôs. O certificado continua conferido.
    contexto = ssl.create_default_context()
    contexto.set_ciphers("DEFAULT:@SECLEVEL=1")
    return httpx.Client(verify=contexto, timeout=15, headers={"User-Agent": "RaioX360/0.1"})


def lista_procon() -> list[dict] | None:
    """A lista inteira, como a própria página pública carrega: 1 pedido a cada 6 horas, guardado na memória."""
    with _procon_trava:
        if _procon["lista"] is not None and time.time() - _procon["quando"] < 6 * 3600:
            return _procon["lista"]
        try:
            with _cliente_procon() as cliente:  # sem jtSorting o servidor responde vazio
                resposta = cliente.post(PROCON_LISTA, params={"action": "list", "jtStartIndex": 0, "jtPageSize": 5000,
                                                              "jtSorting": "strSite ASC"})
                resposta.raise_for_status()
                dados = resposta.json()
        except (httpx.HTTPError, ValueError):
            return None
        if dados.get("Result") != "OK":
            return None
        _procon["lista"] = [{"site": (r.get("strSite") or "").strip().lower().removeprefix("www."),
                             "empresa": (r.get("strEmpresa") or "").strip(), "cnpj": re.sub(r"\D", "", r.get("strCNPJ") or ""),
                             "desde": r.get("dtInclusao") or "", "no_ar": r.get("strSituacao") == "1"}
                            for r in dados.get("Records") or []]
        _procon["quando"] = time.time()
        return _procon["lista"]


def consultar_procon(dominio: str, cnpjs: list[str], lista: list[dict] | None) -> Checagem:
    """Site na lista do Procon-SP, pelo domínio ou pelo CNPJ do responsável (o mesmo dono com outro site)."""
    hoje = date.today().isoformat()
    if lista is None:
        return Checagem(fonte=PROCON, detalhe="a lista não respondeu: não verificado", url=PROCON_PAGINA, consultado_em=hoje)
    for item in lista:
        if dominio and item["site"] and dominio_raiz(item["site"]) == dominio:
            como = f"{item['site']} está na lista"
        elif item["cnpj"] and item["cnpj"] in cnpjs:
            como = f"o CNPJ {item['cnpj']}, achado neste site, é o responsável por {item['site']}, que está na lista"
        else:
            continue
        situacao = "no ar" if item["no_ar"] else "fora do ar"
        return Checagem(fonte=PROCON, resultado="consta", url=PROCON_PAGINA, consultado_em=hoje,
                        detalhe=f"{como} desde {item['desde']} ({item['empresa']}, CNPJ {item['cnpj']}; "
                                f"{situacao} na data da inclusão)")
    return Checagem(fonte=PROCON, resultado="não consta", url=PROCON_PAGINA, consultado_em=hoje,
                    detalhe=f"nem o domínio nem o CNPJ estão entre os {len(lista)} sites da lista")


SAFE_BROWSING = "Google Safe Browsing"
WEB_RISK_URL = "https://webrisk.googleapis.com/v1/uris:search"
AMEACAS = {"MALWARE": "programa malicioso", "SOCIAL_ENGINEERING": "golpe ou phishing",
           "UNWANTED_SOFTWARE": "programa indesejado", "SOCIAL_ENGINEERING_EXTENDED_COVERAGE": "golpe (cobertura ampliada)"}


def consultar_safe_browsing(url_site: str, cliente: httpx.Client) -> Checagem:
    """Lista de sites perigosos do Google.

    A API Safe Browsing é só para uso não comercial; para uso comercial o Google indica o Web Risk (pago, com projeto
    no Google Cloud). Sem chave do Web Risk (WEB_RISK_KEY): "não verificado" com o endereço do relatório público,
    que não automatizamos.
    """
    hoje = date.today().isoformat()
    relatorio = f"https://transparencyreport.google.com/safe-browsing/search?url={quote(url_site, safe='')}"
    chave = os.getenv("WEB_RISK_KEY", "").strip()
    if not chave:
        return Checagem(fonte=SAFE_BROWSING, detalhe="sem acesso permitido para uso comercial (Web Risk sem chave): "
                        "conferir à mão no relatório público", url=relatorio, consultado_em=hoje)
    try:
        resposta = cliente.get(WEB_RISK_URL, params=[("uri", url_site), ("key", chave)] +
                               [("threatTypes", t) for t in list(AMEACAS)[:3]], timeout=TIMEOUT_WAYBACK)
        resposta.raise_for_status()
        ameacas = (resposta.json().get("threat") or {}).get("threatTypes") or []
    except (httpx.HTTPError, ValueError) as erro:
        detalhe = f"consulta ao Web Risk falhou ({type(erro).__name__}): não verificado"
        return Checagem(fonte=SAFE_BROWSING, detalhe=detalhe.replace(chave, "***"), url=relatorio, consultado_em=hoje)
    if ameacas:
        return Checagem(fonte=SAFE_BROWSING, resultado="consta", consultado_em=hoje, url=relatorio,
                        detalhe="marcado como " + ", ".join(AMEACAS.get(a, a) for a in ameacas) + " (Web Risk)")
    return Checagem(fonte=SAFE_BROWSING, resultado="não consta", detalhe="nenhuma ameaça na lista (Web Risk)",
                    url=relatorio, consultado_em=hoje)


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
    # Loja que não abriu: o url_final pode ser o site de outro dono (domínio que redireciona): vale a entrada.
    host = urlsplit((coleta.url_final if coleta.status == "ok" else "") or coleta.alvo.url).hostname or ""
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
        if proprio:  # também na loja fora do ar: a última captura diz até quando ela existiu
            arquivo = consultar_wayback(proprio, cliente, fora_do_ar=coleta.status == "quebrada")
            extra.checagens.append(arquivo)
            if arquivo.detalhe.startswith("consulta falhou"):  # aviso "falha": o raio-x não vai ao cache
                extra.avisos.append(f"falha ao consultar o Wayback Machine: {arquivo.detalhe}")
        cnpjs = list(coleta.cnpjs)
        arquivo_ok = proprio and extra.checagens and extra.checagens[-1].resultado == "consta"  # o Archive respondeu
        if arquivo_ok and coleta.status == "bloqueada" and (copia := copia_arquivada(proprio, cliente)):
            checagem, cnpjs_da_copia = copia
            extra.checagens.append(checagem)
            extra.avisos.append(f"dados da cópia arquivada no Wayback ({checagem.url}), não do site ao vivo")
            for cnpj in cnpjs_da_copia[:2]:  # o CNPJ da cópia vai à base pública; a fonte diz de onde ele veio
                try:
                    if empresa := consultar_cnpj(cnpj, cliente):
                        empresa.fonte = f"BrasilAPI (CNPJ achado na cópia do Wayback: {checagem.url})"
                        extra.empresa = extra.empresa or empresa
                        cnpjs.append(cnpj)
                        break
                except Exception as erro:
                    extra.avisos.append(f"falha ao consultar o CNPJ: {type(erro).__name__}")
        if proprio or cnpjs:
            procon = consultar_procon(proprio, cnpjs, lista_procon())
            extra.checagens.append(procon)
            if procon.resultado == "não verificado":
                extra.avisos.append("falha ao consultar a lista do Procon-SP")
        if site := (coleta.url_final if coleta.status == "ok" else "") or (f"https://{proprio}/" if proprio else ""):
            extra.checagens.append(consultar_safe_browsing(site, cliente))
    if coleta.status != "quebrada":
        try:
            extra.reputacao = pesquisar(nome_para_busca(coleta, extra.empresa) or proprio, proprio, extra.empresa)
        except Exception as erro:
            extra.avisos.append(f"falha na busca de reputação: {type(erro).__name__}: {str(erro)[:150]}")
            extra.reputacao = Reputacao(resumo="A busca de reputação falhou.")
    return extra
