"""Orquestra a coleta de uma entrada. (Dono: Claude A)"""
from urllib.parse import urljoin, urlsplit

from ..modelos import Coleta
from .acesso import abrir, baixar, diagnosticar, novo_cliente
from .extracao import contar_produtos, extrair, faixa_de_preco, juntar, nome_do_endereco, preco_mediano
from .limpeza import chave_parceiro, dominio_raiz, limpar, normalizar
from .social import PERFIL_VAZIO, site_do_perfil


def coletar(entrada: str) -> Coleta:
    coleta = _coletar(entrada)
    if coleta.url_final:
        try:  # o redirecionamento pode trazer :443 e parâmetros de afiliado (kabum, id 88): mostrar limpo
            coleta.url_final = normalizar(coleta.url_final)
        except ValueError:
            pass
    # Só confia no destino quando a loja abriu: domínio que redireciona para outro dono fica com a chave da entrada.
    coleta.chave_parceiro = chave_parceiro(coleta.alvo, coleta.url_final if coleta.status == "ok" else "")
    return coleta


def _coletar(entrada: str) -> Coleta:
    alvo = limpar(entrada)
    if alvo.tipo == "invalida":
        return Coleta(alvo=alvo, status="invalida", motivo="não encontrei um endereço na entrada")
    if alvo.tipo == "whatsapp":
        return Coleta(alvo=alvo, status="sem_site", motivo="link de WhatsApp: não há site para analisar", whatsapp=True)
    with novo_cliente() as cliente:
        origem, avisos, redes = "entrada", [], {}
        candidatas = [alvo.url, *alvo.alternativas]
        if alvo.tipo in ("rede_social", "agregador"):
            if alvo.rede:
                redes[alvo.rede] = alvo.url
            site, origem, avisos = site_do_perfil(alvo, cliente)
            if not site:
                motivo = "não achei um site próprio a partir deste perfil"
                if PERFIL_VAZIO in avisos:
                    motivo = "a rede social não mostra este perfil sem login, e não achei site ligado a ele"
                if bloqueados := [a.rsplit(": ", 1)[-1] for a in avisos if a.startswith("candidato pelo nome bloqueia")]:
                    motivo += f" (o provável, {bloqueados[0]}, bloqueia robôs e não deu para confirmar a ligação)"
                return Coleta(alvo=alvo, status="sem_site", motivo=motivo, redes=redes, avisos=avisos)
            candidatas = [site]
        status, motivo, pagina, tentativas = abrir(candidatas, cliente)
        if status != "ok":
            return Coleta(alvo=alvo, status=status, motivo=motivo, url_final=pagina.url if pagina else "",
                          redes=redes, origem_do_site=origem, avisos=avisos + tentativas[-4:])
        dados = extrair(pagina.texto, pagina.url)
        visitadas = [pagina.url]
        partes = urlsplit(pagina.url)
        raiz = f"{partes.scheme}://{partes.netloc}/"
        dentro = bool(partes.path.strip("/")) and alvo.tipo != "marketplace"
        for url in ([raiz] if dentro else []) + dados["links_uteis"]:
            if len(visitadas) >= 5:
                break
            extra = baixar(url, cliente)
            if diagnosticar(extra)[0] == "ok":
                juntar(dados, extrair(extra.texto, extra.url))
                visitadas.append(extra.url)
        do_sitemap: list[str] = []
        produtos = None if alvo.tipo == "marketplace" else contar_produtos(raiz, cliente, do_sitemap)
        if not dados["produtos_amostra"]:  # loja em JavaScript: o sitemap ainda diz o que ela vende
            nomes = [n for n in (nome_do_endereco(u) for u in do_sitemap) if len(n) >= 4 and not n.isdigit()]
            dados["produtos_amostra"] = list(dict.fromkeys(nomes))[:10]

    if pagina.cadeia and dominio_raiz(urlsplit(pagina.cadeia[0]).hostname or "") != dominio_raiz(partes.hostname or ""):
        avisos.append(f"o endereço redirecionou para {partes.hostname}")
    if partes.scheme == "http":
        avisos.append("o site respondeu sem HTTPS")
    if len(dados["texto"]) < 200:
        avisos.append("quase sem texto: provável site montado em JavaScript")
    evidencias = dados.pop("evidencias")
    if alvo.tipo == "marketplace":
        avisos.append("loja dentro de marketplace: os sinais técnicos são do marketplace")
        dados["plataforma"], dados["marketing"], dados["cnpjs"], dados["politicas"] = "", [], [], []
        evidencias = [e for e in evidencias if e["campo"] not in ("plataforma", "marketing", "cnpj", "politica", "pagamento")]
    precos = dados.pop("precos")
    trechos = dados.pop("trechos_de_preco")
    dados["preco_minimo"], dados["preco_maximo"] = faixa_de_preco(precos)
    for campo in ("preco_minimo", "preco_maximo"):
        if (valor := dados[campo]) is not None:
            onde, trecho = trechos.get(valor, (pagina.url, "dados estruturados da página (JSON-LD)"))
            evidencias.append({"campo": campo, "valor": f"{valor:.2f}", "url": onde, "trecho": trecho})
    if produtos:
        evidencias.append({"campo": "produtos_estimados", "valor": str(produtos), "url": urljoin(raiz, "/sitemap.xml"),
                           "trecho": "endereços de produto contados no sitemap"})
    if dados["categorias"]:
        evidencias.append({"campo": "categorias", "valor": ", ".join(dados["categorias"][:5]), "url": pagina.url,
                           "trecho": "menu, links de coleção e dados estruturados da página"})
    dados["evidencias"] = evidencias[:60]
    dados.pop("links_uteis")
    dados["redes"] = {**dados["redes"], **redes}
    dados["texto"] = dados["texto"][:7000]
    return Coleta(alvo=alvo, status="ok", url_final=pagina.url, origem_do_site=origem, paginas=visitadas,
                  produtos_estimados=produtos, preco_mediano=preco_mediano(precos), avisos=avisos, **dados)
