"""Testes do módulo A. Cada ruído novo das 100 URLs vira uma linha aqui."""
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


def test_quebrada_bloqueada_e_endereco_interno(loja, monkeypatch):
    assert coletar("https://nao-existe.invalid").status == "quebrada"
    assert coletar(f"{loja}/bloqueada").status == "bloqueada"
    from app import config
    monkeypatch.setattr(config, "PERMITIR_LOCAL", False)
    assert coletar(loja).status == "bloqueada"  # não acessa rede interna
