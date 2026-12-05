"""Testes do módulo A. Cada ruído novo das 100 URLs vira uma linha aqui."""
import codecs

import httpx
import pytest

from app.coleta import coletar
from app.coleta.acesso import Baixado, diagnosticar
from app.coleta.extracao import achar_cnpjs, cnpj_valido
from app.coleta.limpeza import limpar
from app.coleta.social import links_de_site


@pytest.mark.parametrize("entrada,url,tipo", [
    ("  HTPS://WWW.Loja.com.br/?utm_source=x&fbclid=1 ", "https://www.loja.com.br", "site"),
    ("hxxps://loja[.]com[.]br", "https://loja.com.br", "site"),
    ("Loja X - www.lojax.com.br (melhor preço!)", "https://www.lojax.com.br", "site"),
    ("loja .com.br", "https://loja.com.br", "site"),
    ("https//loja.com.br/produtos/", "https://loja.com.br/produtos", "site"),
    ("https://www.google.com/url?q=https%3A%2F%2Floja.com.br%2F&sa=D", "https://loja.com.br", "site"),
    ("https://l.instagram.com/?u=https%3A%2F%2Floja.com.br&e=AT0", "https://loja.com.br", "site"),
    ("https://vpn.empresa.com/proxy/https://loja.com.br/ofertas", "https://loja.com.br/ofertas", "site"),
    ("https://loja-com-br.translate.goog/?_x_tr_sl=auto", "https://loja.com.br", "site"),
    ("contato@minhaloja.com.br", "https://minhaloja.com.br", "site"),
    ("@loja.fitness", "https://www.instagram.com/loja.fitness", "rede_social"),
    ("https://www.instagram.com/lojaxyz/?igsh=abc", "https://www.instagram.com/lojaxyz", "rede_social"),
    ("linktr.ee/lojaxyz", "https://linktr.ee/lojaxyz", "agregador"),
    ("https://wa.me/5551999999999", "https://wa.me/5551999999999", "whatsapp"),
    ("sem endereço nenhum", "", "invalida"),
    ("", "", "invalida"),
])
def test_limpeza(entrada, url, tipo):
    alvo = limpar(entrada)
    assert (alvo.url, alvo.tipo) == (url, tipo)


@pytest.mark.parametrize("entrada,url,tipo,nota", [
    # formatos da pág. 20 do kit
    ("https://www.lojaexemplo.com.br/", "https://www.lojaexemplo.com.br", "site", None),
    ("LOJAEXEMPLO.COM.BR/?utm_source=ig", "https://lojaexemplo.com.br", "site", "removi parâmetros de rastreio (utm_source)"),
    ("www.lojaexemplo.com.br/produto/123", "https://www.lojaexemplo.com.br/produto/123", "site", None),
    ("instagram.com/lojaexemplo", "https://instagram.com/lojaexemplo", "rede_social", None),
    ("lojaexemplo-oficial.shop", "https://lojaexemplo-oficial.shop", "site", None),
    # ruídos vistos nas 100 (id entre parênteses)
    ("HTTPS://WWW.MARISA.COM.BR", "https://www.marisa.com.br", "site", "padronizei maiúsculas e minúsculas"),  # (5)
    ("https://melissa.com.br/#home", "https://melissa.com.br", "site", "removi o trecho #home"),  # (18)
    ("https://www.hopelingerie.com.br/?utm_source=instagram&utm_medium=bio&utm_campaign=bf26",
     "https://www.hopelingerie.com.br", "site", "removi parâmetros de rastreio (utm_campaign, utm_medium, utm_source)"),  # (20)
    ("http://maxtitanium.com.br", "http://maxtitanium.com.br", "site", None),  # (32): as variações tentam https
    ("dafiti.com.br/", "https://dafiti.com.br", "site", None),  # (12)
    ("loja.goodvibres.com.br", "https://loja.goodvibres.com.br", "site", None),  # (83)
    ("https://www.instagram.com/oboticario/", "https://www.instagram.com/oboticario", "rede_social", None),  # (85)
    ("@sallve", "https://www.instagram.com/sallve", "rede_social", "a entrada era um @: tratei como perfil do Instagram"),  # (86)
    ("atendimento@insiderstore.com.br", "https://insiderstore.com.br", "site", "só havia um e-mail: usei o domínio dele"),  # (87)
    ("KABUM.COM.BR/?utm_source=google&utm_medium=cpc", "https://kabum.com.br", "site", "removi parâmetros de rastreio (utm_medium, utm_source)"),  # (88)
    ("minha-loja.invalid/produto?id=1&utm_source=fb", "https://minha-loja.invalid/produto?id=1", "site", "removi parâmetros de rastreio (utm_source)"),  # (99)
])
def test_ruidos_do_kit_e_da_planilha(entrada, url, tipo, nota):
    alvo = limpar(entrada)
    assert (alvo.url, alvo.tipo) == (url, tipo)
    if nota:
        assert nota in alvo.limpezas, alvo.limpezas


@pytest.mark.parametrize("entrada,tipo", [
    ("www.magazineluiza.com.br", "site"),  # (1): é a própria empresa, não um vendedor
    ("https://www.amazon.com.br/", "site"),
    ("https://www.magazineluiza.com.br/black-friday", "site"),
    ("https://www.mercadolivre.com.br/loja/lojaxyz", "marketplace"),
    ("https://loja.mercadolivre.com.br/lojaxyz", "marketplace"),
    ("https://shopee.com.br/lojaxyz", "marketplace"),
    ("https://www.amazon.com.br/s?me=A1B2C3", "marketplace"),
    ("https://www.enjoei.com.br/@lojaxyz", "marketplace"),
    ("https://www.magazinevoce.com.br/magazinelojaxyz/", "marketplace"),
])
def test_marketplace_so_com_vendedor(entrada, tipo):
    assert limpar(entrada).tipo == tipo


def test_endereco_final_sem_porta_nem_afiliado():
    from app.coleta.limpeza import normalizar
    assert normalizar("https://www.dafiti.com.br:443/") == "https://www.dafiti.com.br"
    assert normalizar("https://www.kabum.com.br:443/?aw_affid=1&sv1=affiliate&sv_campaign_id=2&awc=x") == "https://www.kabum.com.br"
    assert normalizar("http://loja.com.br:8080/x") == "http://loja.com.br:8080/x"


def test_pagina_interna_inexistente_cai_na_raiz(loja):
    c = coletar(f"{loja}/produto/12345")  # (65): página interna; a loja falsa dá 404 nela
    assert c.status == "ok" and c.url_final == loja


PAGINA_MENU = """<html><head><script type="application/ld+json">
{"@context":"https://schema.org","@graph":[
 {"@type":"Product","name":"Whey Protein Baunilha 900g","category":"Suplementos > Proteínas"},
 {"@type":"BreadcrumbList","itemListElement":[{"position":1,"name":"Home"},{"position":2,"item":{"name":"Termogênicos"}}]}]}
</script></head><body>
<a href="#main">Pular para o conteúdo principal</a>
<nav><a href="/conta">Entrar</a><a href="/carrinho">Carrinho</a><a href="/collections/creatina">Creatina</a>
<a href="/collections/black-friday">Black Friday até 60% OFF</a><a href="/ofertas">Ofertas</a><a href="/c/vitaminas">Vitaminas</a>
<a href="/todos">Ver todos</a><a href="/racao">Cachorro Categorias Cachorro</a><a href="/conta/dados">Meus dados</a>
<a href="/mapa">Mapa do Site</a><a href="/lojas">Encontre uma loja</a><a href="/maquiagem">Maquiagem Maquiagem</a></nav>
<a href="/p/vitaminas">Vitaminas</a>
<a href="/categorias/pre-treino-1tsu4"></a>
<a href="/products/creatina-300g">Creatina Monohidratada 300g</a><a href="/products/x">Comprar</a>
<a href="/tenis-corrida-azul-123/p">Tênis Corrida Azul</a>
<a href="https://outra.com/collections/fora">Fora</a>
</body></html>"""


def test_categorias_e_produtos_da_pagina():
    from app.coleta.extracao import extrair
    d = extrair(PAGINA_MENU, "https://www.loja.com.br/")
    assert {"Creatina", "Vitaminas", "Cachorro", "Proteínas", "Termogênicos", "pre treino", "Maquiagem"} <= set(d["categorias"])
    assert not {"Entrar", "Carrinho", "Ofertas", "Ver todos", "Black Friday até 60% OFF", "Fora", "Meus dados",
                "Mapa do Site", "Encontre uma loja"} & set(d["categorias"])
    assert "Vitaminas" not in d["produtos_amostra"]  # link de menu com /p/ não vira produto
    assert not any("Pular" in c for c in d["categorias"])
    assert d["produtos_amostra"][:1] == ["Whey Protein Baunilha 900g"]
    assert {"Creatina Monohidratada 300g", "Tênis Corrida Azul"} <= set(d["produtos_amostra"])
    assert "Comprar" not in d["produtos_amostra"]


def test_precos_sem_parcela_frete_ou_cashback():
    from app.coleta.extracao import extrair
    # trechos reais: beide (id 65), lojamaismu (71) e zissou (56)
    pagina = """<p>CALÇA PRETA R$79,99 -20% Comprando 4 ou mais R$219,99 3 x de R$26,66 sem juros</p>
    <p>De R$83,88 R$58,10 3% OFF NO PIX ou R$59,90 em 3 x de R$19,97</p>
    <p>Colchão R$ 17.990,00 ou R$ 16.730,70 no PIX ou 10 x de R$ 1.799,00</p>
    <p>Frete grátis acima de R$ 299,00. Ganhe R$ 20,00 de cashback.</p>
    <p>MINHA SACOLA Faltam R$ 5,00 para você ganhar Frete grátis</p>"""  # sephora (23)
    precos = sorted(extrair(pagina, "https://loja.com.br")["precos"])
    assert precos == [58.1, 59.9, 79.99, 83.88, 219.99, 16730.7, 17990.0]


def test_faixa_de_preco():
    from app.coleta.extracao import faixa_de_preco
    assert faixa_de_preco([]) == (None, None)
    assert faixa_de_preco([79.99, 58.1, 219.99]) == (58.1, 219.99)
    muitos = [2.0] + [float(p) for p in range(50, 88)] + [99999.0]  # 40 preços: corta 2 de cada ponta
    assert faixa_de_preco(muitos) == (51.0, 86.0)


@pytest.mark.parametrize("entrada,url", [
    ("https://vpn.empresa.com/proxy/https://loja.com.br/ofertas", "https://loja.com.br/ofertas"),
    ("https://vpn.empresa.com.br/proxy/http/loja.com.br/ofertas", "http://loja.com.br/ofertas"),  # Fortinet
    ("https://gp.empresa.com/https-443/loja.com.br/ofertas", "https://loja.com.br/ofertas"),  # Palo Alto
    ("https://gp.empresa.com/https-443/www.loja.com.br/", "https://www.loja.com.br"),
    ("https://gp.empresa.com/http-8080/loja.com.br/", "http://loja.com.br:8080"),
    ("https://vpn.empresa.com/ofertas,DanaInfo=loja.com.br,SSL+", "https://loja.com.br/ofertas"),  # Pulse/Ivanti
    ("https://vpn.empresa.com/,DanaInfo=www.loja.com.br+", "http://www.loja.com.br"),
    # Cisco WebVPN: "https://loja.com.br" em ROT13 e hexadecimal
    ("https://vpn.empresa.com/+CSCO+00" + codecs.encode("https://loja.com.br", "rot13").encode().hex().upper()
     + "++/ofertas", "https://loja.com.br/ofertas"),
    ("https://nam02.safelinks.protection.outlook.com/?url=https%3A%2F%2Floja.com.br%2F&data=x", "https://loja.com.br"),
    ("https://urldefense.com/v3/__https://loja.com.br/ofertas__;!!abc", "https://loja.com.br/ofertas"),
    ("https://gateway.zscaler.net/auD?origurl=https%3A%2F%2Floja.com.br", "https://loja.com.br"),  # Zscaler
])
def test_link_de_vpn_vira_a_loja(entrada, url):
    """O enunciado: lojas "atrás de VPN" que precisam de limpeza. Lemos o endereço da loja escrito no link."""
    alvo = limpar(entrada)
    assert alvo.url == url
    assert not any("empresa" in a or "zscaler" in a for a in alvo.alternativas)


def test_dois_sites_na_mesma_entrada_nao_se_misturam():
    """Visto na tela: Magalu bloqueou e a coleta caiu na Fast Shop, com o nome do Magalu."""
    alvo = limpar("www.magazineluiza.com.br https://www.fastshop.com.br/")
    assert alvo.url == "https://www.magazineluiza.com.br" and alvo.alternativas == []
    assert any("mais de um site (fastshop.com.br)" in n for n in alvo.limpezas)
    mesma = limpar("https://loja.com.br/produto ou loja.com.br")  # mesma loja: segue como alternativa
    assert mesma.alternativas == ["https://loja.com.br"]
    perfil = limpar("loja.com.br instagram.com/loja")  # perfil da loja não é "outro site"
    assert not any("mais de um site" in n for n in perfil.limpezas)


MAIS_DE_UM = "mais de um site"


@pytest.mark.parametrize("entrada,tipo,url,alternativas,nota", [
    # Dois sites na mesma entrada, com qualquer separador: só o primeiro, e a nota avisa
    ("www.magazineluiza.com.br https://www.fastshop.com.br/", "site", "https://www.magazineluiza.com.br", [], MAIS_DE_UM),
    ("www.magazineluiza.com.br, www.fastshop.com.br", "site", "https://www.magazineluiza.com.br", [], MAIS_DE_UM),
    ("magazineluiza.com.br; fastshop.com.br", "site", "https://magazineluiza.com.br", [], MAIS_DE_UM),
    ("magazineluiza.com.br | fastshop.com.br", "site", "https://magazineluiza.com.br", [], MAIS_DE_UM),
    ("magazineluiza.com.br e fastshop.com.br", "site", "https://magazineluiza.com.br", [], MAIS_DE_UM),
    ("magazineluiza.com.br / fastshop.com.br", "site", "https://magazineluiza.com.br", [], MAIS_DE_UM),
    ("magazineluiza.com.br\nfastshop.com.br", "site", "https://magazineluiza.com.br", [], MAIS_DE_UM),
    ("https://www.magazineluiza.com.br/https://www.fastshop.com.br/", "site", "https://www.magazineluiza.com.br", [], MAIS_DE_UM),
    ("shopee.com.br/lojax mercadolivre.com.br/loja/lojax", "marketplace", "https://shopee.com.br/lojax", [], MAIS_DE_UM),
    # Mesma loja: o segundo endereço vira alternativa, sem aviso
    ("loja.com.br/produto?id=1 loja.com.br/outro", "site", "https://loja.com.br/produto?id=1", ["https://loja.com.br/outro"], ""),
    ("hopelingerie.com.br hopeoficial.com.br", "site", "https://hopelingerie.com.br", ["https://hopeoficial.com.br"], ""),
    # Site com perfil, WhatsApp ou encurtador: o site manda
    ("loja.com.br instagram.com/loja", "site", "https://loja.com.br", ["https://instagram.com/loja"], ""),
    ("instagram.com/loja loja.com.br", "site", "https://loja.com.br", ["https://instagram.com/loja"], ""),
    ("@loja loja.com.br", "site", "https://loja.com.br", [], ""),
    ("wa.me/5511999998888 loja.com.br", "site", "https://loja.com.br", ["https://wa.me/5511999998888"], ""),
    ("bit.ly/abc123 loja.com.br", "site", "https://loja.com.br", [], MAIS_DE_UM),
    # Só perfis, agregador
    ("instagram.com/farmrio tiktok.com/@farmrio", "rede_social", "https://instagram.com/farmrio", ["https://tiktok.com/@farmrio"], ""),
    ("linktr.ee/loja", "agregador", "https://linktr.ee/loja", [], ""),
    # E-mail, pontuação e embalagem em volta
    ("Contato: vendas@lojabacana.com.br", "site", "https://lojabacana.com.br", [], "e-mail"),
    ("www.loja.com.br.", "site", "https://www.loja.com.br", [], ""),
    ('"https://loja.com.br"', "site", "https://loja.com.br", [], ""),
    ("<https://loja.com.br>", "site", "https://loja.com.br", [], ""),
    ("https://loja.com.br,", "site", "https://loja.com.br", [], ""),
    ("ftp://loja.com.br", "site", "https://loja.com.br", [], ""),
    # Sem endereço que dê para analisar
    ("contato@gmail.com", "invalida", "", [], ""),
    ("(11) 99999-8888", "invalida", "", [], ""),
    ("Loja do João, sem site", "invalida", "", [], ""),
    ("javascript:alert(1)", "invalida", "", [], ""),
    ("loja", "invalida", "", [], ""),
    ("", "invalida", "", [], ""),
])
def test_bateria_de_entradas(entrada, tipo, url, alternativas, nota):
    alvo = limpar(entrada)
    assert (alvo.tipo, alvo.url, alvo.alternativas) == (tipo, url, alternativas)
    notas = " | ".join(alvo.limpezas)
    assert (nota in notas) if nota else (MAIS_DE_UM not in notas)


def test_caminho_comum_nao_vira_vpn():
    assert limpar("https://loja.com.br/http-status/pagina").url == "https://loja.com.br/http-status/pagina"
    assert limpar("https://loja.com.br/produto,azul+grande").url == "https://loja.com.br/produto,azul+grande"


def _wayback(respostas: dict):
    """Cliente falso do CDX: limit=1 dá a primeira captura, limit=-1 a última."""
    pedidos = []

    def responder(req):
        pedidos.append(dict(req.url.params))
        item = respostas.get(req.url.params.get("limit"))
        return item if isinstance(item, httpx.Response) else httpx.Response(200, json=item or [])
    return httpx.Client(transport=httpx.MockTransport(responder)), pedidos


def test_wayback_primeira_e_ultima_captura():
    from app.inteligencia.fontes import consultar_wayback
    cab = ["timestamp", "statuscode"]
    cliente, pedidos = _wayback({"1": [cab, ["20140127031902", "200"]], "-1": [cab, ["20230510120000", "200"]]})
    no_ar = consultar_wayback("loja.com.br", cliente)
    assert no_ar.resultado == "consta" and no_ar.detalhe.startswith("primeira captura em 27/01/2014 (há ")
    assert no_ar.url == "https://web.archive.org/web/20140127031902/loja.com.br" and len(pedidos) == 1
    fora = consultar_wayback("loja.com.br", cliente, fora_do_ar=True)
    assert "última com o site respondendo em 10/05/2023" in fora.detalhe
    assert fora.url.endswith("/20230510120000/loja.com.br") and pedidos[-1]["filter"] == "statuscode:200"


def test_copia_arquivada_da_loja_que_recusa_robos(monkeypatch):
    from app.inteligencia import fontes
    monkeypatch.setattr(fontes, "_wayback", {"falhas": 0, "pausa_ate": 0.0})
    html = ('<html><body><nav><a href="/hardware">Hardware</a><a href="/monitores">Monitores</a></nav>'
            "<footer>Pix e boleto. Terabyte LTDA CNPJ: 07.993.973/0001-18</footer></body></html>")

    def responder(req):
        if "cdx" in req.url.path:
            if req.url.params["url"] == "loja.com.br":
                return httpx.Response(200, json=[])
            return httpx.Response(200, json=[["timestamp", "original"], ["20261202185750", "https://www.loja.com.br/"]])
        assert "20261202185750id_" in req.url.path  # a página arquivada crua, nunca o site da loja
        return httpx.Response(200, text=html)

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    checagem, cnpjs = fontes.copia_arquivada("loja.com.br", cliente)
    assert checagem.resultado == "não verificado" and "cópia de 02/12/2026 (não é o site ao vivo)" in checagem.detalhe
    assert checagem.url == "https://web.archive.org/web/20261202185750/https://www.loja.com.br/"
    assert cnpjs == ["07993973000118"]
    vazio = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, json=[])))
    assert fontes.copia_arquivada("loja.com.br", vazio) is None


def test_wayback_pausa_depois_de_recusas_seguidas(monkeypatch):
    from app.inteligencia import fontes
    monkeypatch.setattr(fontes, "_wayback", {"falhas": 0, "pausa_ate": 0.0})
    pedidos = []

    def recusa(req):
        pedidos.append(req)
        raise httpx.ConnectError("recusou")
    cliente = httpx.Client(transport=httpx.MockTransport(recusa))
    for _ in range(3):
        assert fontes.consultar_wayback("loja.com.br", cliente).resultado == "não verificado"
    assert len(pedidos) == 6  # 3 lojas, 2 tentativas cada
    pausada = fontes.consultar_wayback("outra.com.br", cliente)
    assert len(pedidos) == 6 and "pausa de 10 min" in pausada.detalhe  # na pausa, nem tenta
    assert pausada.detalhe.startswith("consulta falhou")  # vira aviso "falha": não vai ao cache


def test_wayback_sem_captura_e_falha(monkeypatch):
    from app.inteligencia import fontes
    from app.inteligencia.fontes import consultar_wayback
    monkeypatch.setattr(fontes, "_wayback", {"falhas": 0, "pausa_ate": 0.0})
    vazio, _ = _wayback({"1": []})
    assert consultar_wayback("nova.com.br", vazio).resultado == "não consta"
    tentativas = iter([httpx.ConnectError("recusou"), httpx.Response(200, json=[["timestamp"], ["20200101000000"]])])

    def instavel(req):
        item = next(tentativas)
        if isinstance(item, Exception):
            raise item
        return item
    volta = consultar_wayback("loja.com.br", httpx.Client(transport=httpx.MockTransport(instavel)))
    assert volta.resultado == "consta"  # conexão recusada uma vez: a segunda tentativa vale
    caiu, _ = _wayback({"1": httpx.Response(503)})
    falha = consultar_wayback("loja.com.br", caiu)
    assert falha.resultado == "não verificado" and "HTTPStatusError" in falha.detalhe and falha.url


LISTA_PROCON = [  # formato de lista_procon(), com linhas reais de 05/12/2026
    {"site": "123importados.com", "empresa": "Online Intermediações e Comércio Ltda", "cnpj": "35912902000189",
     "desde": "05/05/2023", "no_ar": False},
    {"site": "gelniche.com.br", "empresa": "X", "cnpj": "11222333000181", "desde": "01/02/2024", "no_ar": True},
]


def test_procon_por_dominio_e_por_cnpj():
    from app.inteligencia.fontes import consultar_procon
    pelo_site = consultar_procon("123importados.com", [], LISTA_PROCON)
    assert pelo_site.resultado == "consta" and "desde 05/05/2023" in pelo_site.detalhe and "fora do ar" in pelo_site.detalhe
    pelo_dono = consultar_procon("outrosite.com.br", ["35912902000189"], LISTA_PROCON)
    assert pelo_dono.resultado == "consta" and "responsável por 123importados.com" in pelo_dono.detalhe
    assert consultar_procon("loja.com.br", ["00000000000191"], LISTA_PROCON).resultado == "não consta"
    assert consultar_procon("loja.com.br", [], None).resultado == "não verificado"


def test_procon_na_loja_que_redireciona_usa_a_entrada(monkeypatch):
    """id 91: 123importados.com redireciona para site de outro dono; a consulta é do domínio da planilha."""
    from app.inteligencia import fontes
    from app.modelos import Alvo, Coleta
    monkeypatch.setattr(fontes, "lista_procon", lambda: LISTA_PROCON)
    monkeypatch.setattr(fontes, "consultar_wayback", lambda *a, **k: fontes.Checagem(fonte="Wayback Machine"))
    monkeypatch.setattr(fontes, "consultar_dominio", lambda *a: None)
    monkeypatch.setattr(fontes, "pesquisar", lambda *a: fontes.Reputacao())
    c = Coleta(alvo=Alvo(entrada="123importados.com", url="https://123importados.com", tipo="site"), status="quebrada",
               url_final="https://apostas-de-outro-dono.example/")
    procon = next(x for x in fontes.enriquecer(c).checagens if x.fonte.startswith("Procon"))
    assert procon.resultado == "consta"


def test_safe_browsing_sem_chave_e_com_web_risk(monkeypatch):
    from app.inteligencia.fontes import consultar_safe_browsing
    pedidos = []

    def responder(req):
        pedidos.append(req.url)
        perigoso = "golpe" in req.url.params["uri"]
        return httpx.Response(200, json={"threat": {"threatTypes": ["SOCIAL_ENGINEERING"]}} if perigoso else {})
    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    monkeypatch.delenv("WEB_RISK_KEY", raising=False)
    sem = consultar_safe_browsing("https://loja.com.br/", cliente)
    assert sem.resultado == "não verificado" and not pedidos  # sem acesso comercial permitido: não consulta
    assert sem.url == "https://transparencyreport.google.com/safe-browsing/search?url=https%3A%2F%2Floja.com.br%2F"
    monkeypatch.setenv("WEB_RISK_KEY", "chave-de-teste")
    assert consultar_safe_browsing("https://loja.com.br/", cliente).resultado == "não consta"
    golpe = consultar_safe_browsing("https://golpe.com.br/", cliente)
    assert golpe.resultado == "consta" and "golpe ou phishing" in golpe.detalhe
    falhou = consultar_safe_browsing("https://x.com.br/", httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(403))))
    assert falhou.resultado == "não verificado" and "chave-de-teste" not in falhou.detalhe


def test_nota_exibida_pela_loja():
    from app.coleta.extracao import extrair
    loja = ('<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"X",'
            '"aggregateRating":{"@type":"AggregateRating","ratingValue":"9,4","bestRating":"10","reviewCount":"1532"}}'
            '</script>')
    dados = extrair(loja, "https://loja.com.br/")
    assert dados["avaliacao_no_site"] == {"nota": 4.7, "quantidade": 1532, "url": "https://loja.com.br/"}
    prova = [e for e in dados["evidencias"] if e["campo"] == "avaliacao_no_site"][0]
    assert prova["valor"] == "4.7/5" and "Organization" in prova["trecho"] and "1532" in prova["trecho"]
    # Nota de produto não é nota da loja, nem em JSON-LD nem em microdados
    produto = ('<script type="application/ld+json">{"@type":"Product","name":"Perfume","aggregateRating":'
               '{"ratingValue":4.9,"reviewCount":80}}</script><div itemscope itemtype="https://schema.org/Product">'
               '<div itemprop="aggregateRating" itemscope><meta itemprop="ratingValue" content="5"></div></div>')
    assert extrair(produto, "https://loja.com.br/")["avaliacao_no_site"] is None
    micro = ('<div itemscope itemtype="https://schema.org/Store"><div itemprop="aggregateRating" itemscope>'
             '<span itemprop="ratingValue">4.6</span><span itemprop="ratingCount">210</span></div></div>')
    assert extrair(micro, "https://loja.com.br/")["avaliacao_no_site"]["nota"] == 4.6
    assert extrair('<script type="application/ld+json">{"@type":"Store","aggregateRating":{"ratingValue":"7"}}'
                   '</script>', "https://loja.com.br/")["avaliacao_no_site"] is None  # 7 de 5: inválida
    # Serviço de avaliação por JavaScript: vira prova do serviço, sem nota (trechos reais: fastshop, colcci, hering)
    selos = ('<link rel="preconnect" href="https://rate.trustvox.com.br"/>'
             '<script>{"EbitStoreID":"","EbitIsEnabled":false}</script><svg data-icon="ebitda"></svg>')
    dados = extrair(selos, "https://loja.com.br/")
    assert dados["avaliacao_no_site"] is None
    assert [e["valor"] for e in dados["evidencias"] if e["campo"] == "selo_de_avaliacao"] == ["Trustvox"]


@pytest.mark.parametrize("trecho,cnpj", [
    ('"text":"Curitiba - PR CNPJ: 13.986.197\\u002F0001-21","blockClass"', "13986197000121"),  # Electrolux (VTEX)
    ('"text":"HOPE DO NORDESTE LTDA | CNPJ: 03.007.414\\u002F0001-30"', "03007414000130"),
    ('{"rodape":"CNPJ 64.731.433\\/0001-08"}', "64731433000108"),
    ("ZISSOU S.A. | CNPJ: 24.878.066/000147<br/>", "24878066000147"),  # sem o hífen
])
def test_cnpj_em_json_escapado_e_sem_hifen(trecho, cnpj):
    assert achar_cnpjs(trecho) == [cnpj]


def test_menu_que_nao_e_categoria_no_lote_final():
    from app.coleta.extracao import _categoria_valida
    assert not _categoria_valida("Endereços") and not _categoria_valida("logo da centauro")
    assert _categoria_valida("Feminino") and _categoria_valida("Academia e Fitness")


def test_padroes_corrigidos_na_conferencia_a31():
    """Conferência de 15 lojas contra o site (A3.1), trechos reais."""
    from app.coleta.extracao import extrair, faixa_de_preco, nome_do_endereco
    # Lupo: Shopify com 1 banner no VTEX de outra loja
    lupo = ('<img src="https://lojatrifil.vtexassets.com/assets/banner.png">'
            + '<link href="https://cdn.shopify.com/s/files/x.css">' * 5 + '<script>"lupo.myshopify.com"</script>')
    assert extrair(lupo, "https://www.lupo.com.br")["plataforma"] == "Shopify"
    # Vivara: "Coleção Cielo" é joia, não maquininha
    vivara = '<script>{"href":"/colecoes?colecao=cielo","alt":"Coleção Cielo","name":"Cielo"}</script>'
    assert "Cielo" not in extrair(vivara, "https://www.vivara.com.br")["pagamentos"]
    assert "Cielo" in extrair('<script src="https://h.online-metrix.net/braspag.js"></script>', "https://x.com.br")["pagamentos"]
    # Growth: os dois "preços" eram frete
    growth = ('<p>Frete grátis a partir de R$ 200,00* Consulte condições</p>'
              '<p>Adicione R$ 250,00 ao carrinho para ter FRETE GRÁTIS</p><p>Whey Protein R$ 89,90</p>')
    assert faixa_de_preco(extrair(growth, "https://www.gsuplementos.com.br/")["precos"]) == (89.9, 89.9)
    # Colcci: Linx Commerce
    colcci = '<script data-src="https://api.rocketsearch.com.br/sdk/linxecommerce/2.0.0/rocket-search.js"></script>'
    assert extrair(colcci, "https://www.colcci.com.br")["plataforma"] == "Linx Commerce"
    # Fast Shop: códigos no fim do endereço do sitemap
    assert nome_do_endereco("https://site.fastshop.com.br/fritadeira-air-fryer-dual-cesto-duplo-00c46250-ir00c46250pix-prd/p") \
        == "fritadeira air fryer dual cesto duplo"
    assert nome_do_endereco("https://loja.com.br/products/camiseta-preta-m") == "camiseta preta m"


def test_pagamento_sem_falso_positivo():
    """Trechos reais (insiderstore, lupo, beide) que listavam Pix, PayPal e Vindi sem a loja usar."""
    from app.coleta.extracao import extrair
    falsos = ('<script>const pixelId = "123";</script><!-- [Web Pixels Manager] -->'
              '<script>var f={"ShopifyPaypalV4VisibilityTracking":true}</script><p>Reivindique seu cupom</p>')
    assert extrair(falsos, "https://loja.com.br/")["pagamentos"] == []
    certos = '<p>Pague com Pix ou boleto.</p><img alt="PayPal" src="/paypal.svg"><p>Assinatura via Vindi</p>'
    assert set(extrair(certos, "https://loja.com.br/")["pagamentos"]) == {"Pix", "Boleto", "PayPal", "Vindi"}


def test_evidencias_da_loja(loja):
    c = coletar(loja)
    ev = {(e.campo, e.valor): e for e in c.evidencias}
    assert "cdn.shopify.com" in ev[("plataforma", "Shopify")].trecho and ev[("plataforma", "Shopify")].url == loja
    assert "11.222.333/0001-81" in ev[("cnpj", "11222333000181")].trecho
    assert ev[("politica", "privacidade")].url == f"{loja}/politica-de-privacidade"
    assert "Mercado Pago" in ev[("pagamento", "Mercado Pago")].trecho
    assert ("email", "contato@lojaficticia.com.br") in ev and ("rede", "instagram") in ev
    assert "189,90" in ev[("preco_minimo", "189.90")].trecho and "299,90" in ev[("preco_maximo", "299.90")].trecho
    assert ev[("produtos_estimados", "240")].url == f"{loja}/sitemap.xml"
    assert all(e.url for e in c.evidencias)  # toda prova aponta um endereço


def test_coleta_preenche_faixa(loja):
    c = coletar(loja)  # a loja falsa mostra R$ 299,90 e R$ 189,90
    assert (c.preco_minimo, c.preco_maximo) == (189.9, 299.9)


@pytest.mark.parametrize("url,nome", [
    ("https://loja.com.br/products/camiseta-preta-basica", "camiseta preta basica"),
    ("https://loja.vtex.com.br/tenis-corrida-x-123/p", "tenis corrida x"),
    ("https://loja.com.br/produtos/calca-wide-leg-1a2b3/", "calca wide leg"),
    ("https://loja.com.br/products/12345", ""),
])
def test_nome_do_produto_pelo_endereco(url, nome):
    from app.coleta.extracao import nome_do_endereco
    assert nome_do_endereco(url) == nome


def test_cnpj_numerico_e_alfanumerico():
    assert cnpj_valido("11.222.333/0001-81")
    assert not cnpj_valido("11.222.333/0001-80")
    assert cnpj_valido("12.ABC.345/01DE-35")
    assert achar_cnpjs("rodapé CNPJ: 11222333000181 fim") == ["11222333000181"]


@pytest.mark.parametrize("baixado,status", [
    (Baixado("x", erro="dns"), "quebrada"),
    (Baixado("x", 403, "Access denied"), "bloqueada"),
    (Baixado("x", 503, "<title>Just a moment...</title>"), "bloqueada"),
    (Baixado("x", 404, ""), "quebrada"),
    (Baixado("x", 200, "<p>This domain is for sale</p>"), "quebrada"),
    (Baixado("x", 200, "<p>loja normal</p>"), "ok"),
])
def test_diagnostico(baixado, status):
    assert diagnosticar(baixado)[0] == status


def test_link_na_bio():
    pagina = '{"url":"https:\\/\\/www.lojaxyz.com.br"} <a href="https://instagram.com/x">i</a> <script src="https://cdn.x.com/a.js">'
    assert links_de_site(pagina) == ["https://www.lojaxyz.com.br"]


def test_loja_completa(loja):
    c = coletar(f"{loja}/?utm_source=planilha")
    assert (c.status, c.plataforma, c.produtos_estimados) == ("ok", "Shopify", 240)
    assert c.cnpjs == ["11222333000181"] and c.whatsapp
    assert {"privacidade", "troca e devolução"} <= set(c.politicas)
    assert "Meta Pixel" in c.marketing and "instagram" in c.redes


@pytest.mark.parametrize("inicio,fim,status", [
    ("https://www.insectashoes.com", "https://www.fveap.org/", "quebrada"),  # domínio que virou de outro (planilha, id 22)
    ("https://123importados.com", "https://novelinhas.tv/", "quebrada"),
    ("https://www.hopelingerie.com.br", "https://www.hopeoficial.com.br/", "ok"),  # mesma marca, domínio novo
    ("https://www.maismu.com.br", "https://lojamaismu.com.br/", "ok"),
    ("https://www.electrolux.com.br/x", "https://loja.electrolux.com.br/", "ok"),
    ("https://bit.ly/abc", "https://www.lojaxyz.com.br/", "ok"),  # encurtador existe para redirecionar
])
def test_redirecionamento_para_outro_dono(inicio, fim, status):
    assert diagnosticar(Baixado(fim, 200, "<p>página</p>", cadeia=[inicio]))[0] == status


def test_embrulho_nao_vira_alternativa():
    alvo = limpar("https://www.google.com/url?q=https%3A%2F%2Fnao-existe.invalid%2F&sa=D")
    assert alvo.url == "https://nao-existe.invalid"
    assert not any("google." in a for a in alvo.alternativas)
    assert coletar("https://www.google.com/url?q=https%3A%2F%2Fnao-existe.invalid%2F&sa=D").status == "quebrada"


def test_dominio_que_aponta_para_ip_reservado(monkeypatch):
    from app import config
    from app.coleta import acesso
    monkeypatch.setattr(config, "PERMITIR_LOCAL", False)
    monkeypatch.setattr(acesso.socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("203.0.113.250", 0))])
    b = acesso.baixar("https://www.lustresgenesis.com.br", httpx.Client())  # planilha, id 77
    assert (b.erro, diagnosticar(b)[0]) == ("reservado", "quebrada")
    assert acesso._problema_no_host("127.0.0.1") == "privado"  # IP digitado continua bloqueado


def test_429_tenta_de_novo_uma_vez(monkeypatch):
    from app import config
    from app.coleta import acesso
    monkeypatch.setattr(config, "PERMITIR_LOCAL", True)
    monkeypatch.setattr(acesso.time, "sleep", lambda s: None)
    respostas = iter([httpx.Response(429, headers={"retry-after": "1"}), httpx.Response(200, text="<p>loja</p>")])
    cliente = httpx.Client(transport=httpx.MockTransport(lambda req: next(respostas)))
    b = acesso.baixar("http://127.0.0.1/", cliente)
    assert (b.status, diagnosticar(b)[0]) == (200, "ok")
    sempre = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(429)))
    assert diagnosticar(acesso.baixar("http://127.0.0.1/", sempre))[0] == "bloqueada"


def test_perfil_sem_bio_e_candidato_bloqueado(monkeypatch):
    """Planilha, instagram.com/oboticario: a bio não vem sem login e oboticario.com.br dá 403."""
    from app.coleta import social

    def falso(url, cliente):
        if "instagram.com" in url:
            return Baixado(url, 200, "<html><p>perfil sem links</p></html>")
        return Baixado(url, 403, "Access denied")

    monkeypatch.setattr(social, "baixar", falso)
    site, _, avisos = social.site_do_perfil(limpar("https://www.instagram.com/oboticario/"), None)
    assert site == ""
    assert social.PERFIL_VAZIO in avisos
    assert any(a.startswith("candidato pelo nome bloqueia") and "oboticario.com.br" in a for a in avisos)


def _perfil(descricao):
    return f'<html><head><meta property="og:title" content="Loja X (@lojax)"><meta property="og:description" content="{descricao}"></head></html>'


def test_site_declarado_na_bio_publica(monkeypatch):
    from app.coleta import social
    paginas = {"https://www.tiktok.com/@lojax": Baixado("https://www.tiktok.com/@lojax", 200,
                                                       _perfil("Moda feminina 👗 Compre em www.modaxyz.com.br ✨"))}
    monkeypatch.setattr(social, "baixar", lambda url, c: paginas.get(url, Baixado(url, erro="dns")))
    site, origem, _ = social.site_do_perfil(limpar("https://www.tiktok.com/@lojax"), None)
    assert site == "https://www.modaxyz.com.br" and "bio" in origem  # nome diferente do perfil: vale porque a bio declara


def test_encurtador_na_bio_e_whatsapp_ignorado(monkeypatch):
    from app.coleta import social
    paginas = {
        "https://www.tiktok.com/@lojax": Baixado("https://www.tiktok.com/@lojax", 200,
                                                 _perfil("Compre comigo: wa.link/abc ou curt.link/promo")),
        "https://curt.link/promo": Baixado("https://www.lojax.com.br/promo", 200, "<p>loja</p>", cadeia=["https://curt.link/promo"]),
    }
    monkeypatch.setattr(social, "baixar", lambda url, c: paginas.get(url, Baixado(url, erro="dns")))
    site, _, _ = social.site_do_perfil(limpar("https://www.tiktok.com/@lojax"), None)
    assert site == "https://www.lojax.com.br/promo"


def test_bio_sem_site_e_perfil_vazio_no_motivo(monkeypatch):
    from app.coleta import coletor, social
    vazio = lambda url, c: Baixado(url, 200, "<html><body>erro</body></html>") if "instagram" in url else Baixado(url, erro="dns")
    monkeypatch.setattr(social, "baixar", vazio)
    c = coletor.coletar("instagram.com/magazineluiza")  # (84): o Instagram devolve página de erro sem a bio
    assert c.status == "sem_site" and "sem login" in c.motivo


@pytest.mark.parametrize("grupo", [
    # a mesma loja escrita de jeitos diferentes; na planilha: ids 15 e 87, 3 e 88, 11 e 90, 39 e 89
    ["https://www.insiderstore.com.br/", "INSIDERSTORE.COM.BR/?utm_source=ig", "www.insiderstore.com.br/produto/123",
     "atendimento@insiderstore.com.br", "http://insiderstore.com.br"],
    ["https://www.kabum.com.br/", "KABUM.COM.BR/?utm_source=google&utm_medium=cpc"],
    ["https://www.netshoes.com.br/", "netshoes.com.br/"],
    ["www.petz.com.br", "https://www.petz.com.br/cachorro/racao"],
    ["instagram.com/LojaX", "@lojax", "https://www.instagram.com/lojax/?igsh=1"],
    ["https://www.electrolux.com.br/feminino/novidades", "loja.electrolux.com.br"],
])
def test_chave_parceiro_igual_para_variacoes(grupo):
    from app.coleta import chave_da_entrada
    assert len({chave_da_entrada(e) for e in grupo}) == 1, {e: chave_da_entrada(e) for e in grupo}


def test_chave_parceiro_separa_e_usa_site_confirmado():
    from app.coleta import chave_da_entrada
    from app.coleta.limpeza import chave_parceiro
    assert chave_da_entrada("www.insiderstore.com.br") == "insiderstore.com.br"
    assert chave_da_entrada("@sallve") == "instagram:sallve"
    assert chave_parceiro(limpar("@sallve"), "https://www.sallve.com.br/") == chave_da_entrada("sallve.com.br")
    assert chave_da_entrada("https://wa.me/5551999999999") == "whatsapp:5551999999999"
    assert chave_da_entrada("linktr.ee/LojaX") == "linktr.ee:lojax"
    vendedores = {chave_da_entrada(u) for u in ("https://www.mercadolivre.com.br/loja/a", "https://www.mercadolivre.com.br/loja/b")}
    assert len(vendedores) == 2
    assert chave_da_entrada("instagram.com/magazineluiza") != chave_da_entrada("magazineluiza.com.br")  # sem prova, não junta
    assert chave_da_entrada("sem endereço") == ""


def test_coleta_preenche_chave(loja):
    assert coletar(f"{loja}/?utm_source=x").chave_parceiro == "127.0.0.1"
    assert coletar("https://nao-existe.invalid/produto/1").chave_parceiro == "nao-existe.invalid"


def test_quebrada_bloqueada_e_endereco_interno(loja, monkeypatch):
    assert coletar("https://nao-existe.invalid").status == "quebrada"
    assert coletar(f"{loja}/bloqueada").status == "bloqueada"
    from app import config
    monkeypatch.setattr(config, "PERMITIR_LOCAL", False)
    assert coletar(loja).status == "bloqueada"  # não acessa rede interna
