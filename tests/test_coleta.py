"""Testes do módulo A. Cada ruído novo das 100 URLs vira uma linha aqui."""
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
    assert any("bio pode exigir login" in a for a in avisos)
    assert any(a.startswith("candidato pelo nome bloqueia") and "oboticario.com.br" in a for a in avisos)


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
