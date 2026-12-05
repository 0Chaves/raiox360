"""Testes do módulo B."""
import json
from types import SimpleNamespace

import httpx
import pytest

from app import config, llm
from app.coleta import coletar
from app.coleta.extracao import cnpj_valido
from app.inteligencia import avaliar, enriquecer, provas, reputacao
from app.inteligencia.pontuacao import avaliar_por_regras, prioridade
from app.inteligencia.produtos import catalogo
from app.modelos import Alvo, Coleta, Dominio, Empresa, Enriquecimento, Evidencia, Reputacao


def test_matriz_do_desafio():
    assert prioridade(80, 20, 70, "ok", False) == "A"
    assert prioridade(30, 20, 70, "ok", False) == "B"
    assert prioridade(80, 70, 70, "ok", False) == "C"  # fica abaixo de potencial baixo e risco baixo
    assert prioridade(30, 70, 70, "ok", False) == "D"
    assert prioridade(80, 20, 40, "ok", False) == "R"  # sem verificação externa não há A
    assert prioridade(80, 20, 70, "ok", True) == "D"
    assert prioridade(80, 20, 70, "quebrada", False) == "R"


def test_loja_avaliada_por_regras(loja):
    c = coletar(loja)
    extra = enriquecer(c)
    a = avaliar(c, extra)
    assert extra.empresa and extra.empresa.situacao == "ATIVA"
    assert (a.segmento, a.prioridade, a.origem) == ("G", "A", "regras")
    assert all([a.vale_a_pena, a.quem_cuida, a.trabalho, a.confiavel])
    assert a.produtos and [p.produto for p in a.produtos] == [f.produto for f in a.fit[:len(a.produtos)]]
    assert a.voz_do_cliente.startswith("Não verificada")


OFICIAIS = ["Pagamentos (cartão, Pix e boleto)", "Antifraude com IA", "Recuperação de carrinho abandonado",
            "Recuperação de negados no cartão", "Recuperação de Pix", "Store Credits (cashback)", "Assinaturas",
            "Recuperação de chargeback", "Checkout e link de pagamento", "Antecipação, split e Compra Protegida"]
SINAIS_QUE_EXISTEM = {"loja", "plataforma", "catalogo", "gateway", "ja_appmax", "anuncios", "whatsapp", "ticket_alto",
                      "ticket_medio", "ticket_baixo", "pix", "pix_a_confirmar", "parcelamento", "desconto", "varios_recebedores",
                      "sem_plataforma", "assinatura", "digital", "so_social", "so_marketplace", "grande", "pequena",
                      "loja_nova", "contestacao", "consumivel", "recompra", "visado"}


def _loja_de(**campos) -> Coleta:
    return Coleta(alvo=Alvo(entrada="x", url="https://x.com.br", tipo="site"), status="ok", url_final="https://x.com.br", **campos)


def _confere(fit):
    assert sorted(f.produto for f in fit) == sorted(OFICIAIS)
    assert [f.nota for f in fit] == sorted((f.nota for f in fit), reverse=True)
    for f in fit:
        assert f.nota == max(0, min(100, sum(int(s.split()[0]) for s in f.sinais))), f  # a nota é a soma dos sinais
        assert f.porque


def test_catalogo_tem_os_dez_produtos_oficiais():
    assert [p["nome"] for p in catalogo()] == OFICIAIS
    for p in catalogo():
        assert p["o_que_faz"] and p["abordagem"] and p["sinais"]
        assert set(p["sinais"]) <= SINAIS_QUE_EXISTEM, p["nome"]  # nome errado de sinal nunca pontuaria
        assert all(isinstance(pontos, int) and logica for pontos, logica in p["sinais"].values())


def test_nota_do_fit_se_explica_pelos_sinais(loja):
    c = coletar(loja)
    a = avaliar_por_regras(c, enriquecer(c))
    _confere(a.fit)
    notas = {f.produto: f.nota for f in a.fit}
    assert notas["Recuperação de carrinho abandonado"] > notas["Assinaturas"]
    carrinho = next(f for f in a.fit if f.produto == "Recuperação de carrinho abandonado")
    assert any("Meta Pixel" in s for s in carrinho.sinais) and "anúncio" in carrinho.porque


def test_perfil_sem_site_puxa_link_de_pagamento():
    a = avaliar_por_regras(Coleta(alvo=Alvo(entrada="@lojinha", tipo="rede_social"), status="sem_site"), Enriquecimento())
    _confere(a.fit)
    assert a.fit[0].produto == "Checkout e link de pagamento" == a.produtos[0].produto


def test_clube_de_assinatura_puxa_assinaturas():
    c = _loja_de(titulo="Clube do Café", texto="Clube de assinatura: receba café todo mês." + " ." * 120)
    a = avaliar_por_regras(c, Enriquecimento())
    _confere(a.fit)
    assert a.fit[0].produto == "Assinaturas"


def test_meta_pixel_nao_conta_como_pix_no_texto():
    c = _loja_de(plataforma="Shopify", pagamentos=["Pix"], texto="Usamos o Meta Pixel.")
    pix = next(f for f in avaliar_por_regras(c, Enriquecimento()).fit if f.produto == "Recuperação de Pix")
    assert any("sem confirmação" in s for s in pix.sinais) and not any("o texto da página cita Pix" in s for s in pix.sinais)


def test_lead_barrado_nao_recebe_oferta():
    c = _loja_de(plataforma="Shopify", texto="O melhor cassino on-line." + " ." * 120)
    a = avaliar_por_regras(c, Enriquecimento())
    _confere(a.fit)
    assert a.prioridade == "D" and not a.produtos and all(f.nota == 0 and "ofertar" in f.porque for f in a.fit)


def test_url_quebrada_nao_ganha_fit():
    a = avaliar_por_regras(Coleta(alvo=Alvo(entrada="x"), status="quebrada", motivo="domínio não existe"), Enriquecimento())
    assert a.fit == [] and a.produtos == []


def test_item_nao_encontrado_sozinho_nao_leva_a_c_nem_d():
    grande = dict(plataforma="VTEX", produtos_estimados=5000, marketing=["Meta Pixel", "Google Ads"], texto="Eletro." + " ." * 200)
    antigo = Enriquecimento(dominio=Dominio(dominio="x.com.br", idade_dias=4000))
    a = avaliar_por_regras(_loja_de(**grande), antigo)  # sem CNPJ, políticas nem contato nas páginas lidas
    assert a.risco < 50 and a.prioridade == "R" and a.confiavel.startswith("Não dá para afirmar")
    assert a.risco == 15 + sum(s.peso for s in a.sinais if s.eixo == "risco")  # o teto também aparece como sinal
    assert len([s for s in a.sinais if s.eixo == "risco" and s.peso > 0]) == 4  # os itens continuam à mostra
    pequena = avaliar_por_regras(_loja_de(texto=grande["texto"]), antigo)
    assert pequena.potencial < 55 and pequena.prioridade == "R"
    novo = avaliar_por_regras(_loja_de(**grande), Enriquecimento(dominio=Dominio(dominio="x.com.br", idade_dias=30)))
    assert novo.risco >= 50 and novo.prioridade == "C"  # com um risco de verdade junto, pesa
    pouco = avaliar_por_regras(_loja_de(**grande, cnpjs=["11.222.333/0001-81"], emails=["a@x.com.br"]), antigo)
    assert pouco.prioridade == "A" and not any(s.eixo == "risco" and s.peso < 0 for s in pouco.sinais)  # abaixo do teto


def _com_fonte(a):
    assert a.sinais and all(s.fonte for s in a.sinais), [s.descricao for s in a.sinais if not s.fonte]
    for f in a.fit:
        assert all(" [fonte: " in s and not s.endswith("[fonte: ]") for s in f.sinais), f


def test_todo_sinal_diz_onde_se_prova(loja):
    c = coletar(loja)
    _com_fonte(avaliar_por_regras(c, enriquecer(c)))
    voz = Reputacao(verificada=True, nota=5.0, avaliacoes=1500, respondidas_pct=40, positivas_pct=99,
                    temas_negativos=["golpe", "cobrança indevida"], fontes=["https://exemplo.org/loja"])
    novo = Dominio(dominio="x.com.br", idade_dias=30, registrado_em="2026-11-05")
    ruim = avaliar_por_regras(_loja_de(texto="Réplicas de relógio." + " ." * 200, maior_desconto=80),
                              Enriquecimento(dominio=novo, reputacao=voz))
    _com_fonte(ruim)
    assert next(s for s in ruim.sinais if s.descricao.startswith("Domínio")).fonte.endswith("/x.com.br")
    assert next(s for s in ruim.sinais if "golpe" in s.descricao).fonte == "https://exemplo.org/loja"
    perfil = Coleta(alvo=Alvo(entrada="@lojinha", url="https://instagram.com/lojinha", tipo="rede_social"), status="sem_site",
                    redes={"instagram": "https://instagram.com/lojinha"})
    _com_fonte(avaliar_por_regras(perfil, Enriquecimento()))
    _com_fonte(avaliar_por_regras(_loja_de(texto="O melhor cassino." + " ." * 200), Enriquecimento()))


def test_fonte_usa_a_evidencia_que_a_coleta_guardou():
    ev = Evidencia(campo="plataforma", valor="VTEX", url="https://x.com.br/produto/1", trecho="vtexassets.com")
    a = avaliar_por_regras(_loja_de(plataforma="VTEX", evidencias=[ev]), Enriquecimento())
    sinal = next(s for s in a.sinais if s.descricao.startswith("Plataforma"))
    assert sinal.fonte == ev.url and "vtexassets.com" in sinal.evidencia
    pagamentos = next(f for f in a.fit if f.produto == "Pagamentos (cartão, Pix e boleto)")
    assert any(s.endswith(f"[fonte: {ev.url}]") for s in pagamentos.sinais)
    cnpj = Evidencia(campo="cnpj", url="https://x.com.br/termos")
    b = avaliar_por_regras(_loja_de(evidencias=[cnpj]), Enriquecimento(empresa=_cnpj(MATRIZ, "BAIXADA")))
    assert cnpj.url in next(s for s in b.sinais if s.critico).evidencia


FILIAL, MATRIZ = "11222333000262", "11222333000181"


def _cnpj(cnpj, situacao):
    return Empresa(cnpj=cnpj, razao_social="X LTDA", situacao=situacao, abertura="2015-01-01", porte="DEMAIS", capital_social=5_000_000)


def test_filial_parada_nao_barra_sem_olhar_a_matriz():
    loja_ = _loja_de(plataforma="VTEX", produtos_estimados=5000, cnpjs=[FILIAL], politicas=["privacidade", "troca e devolução"],
                     emails=["a@x.com.br"], texto="Chocolates." + " ." * 200)
    sem = avaliar_por_regras(loja_, Enriquecimento(empresa=_cnpj(FILIAL, "BAIXADA")))
    assert sem.prioridade == "R" and sem.produtos and not any(s.critico for s in sem.sinais)
    assert "matriz não foi conferida" in sem.confiavel and not sem.divergencias
    viva = avaliar_por_regras(loja_, Enriquecimento(empresa=_cnpj(FILIAL, "BAIXADA"), matriz=_cnpj(MATRIZ, "ATIVA")))
    assert viva.prioridade == "A" and not any(s.critico for s in viva.sinais)
    assert FILIAL in viva.divergencias[0] and MATRIZ in viva.divergencias[0]
    _com_fonte(sem), _com_fonte(viva)
    morta = avaliar_por_regras(loja_, Enriquecimento(empresa=_cnpj(FILIAL, "BAIXADA"), matriz=_cnpj(MATRIZ, "BAIXADA")))
    assert morta.prioridade == "D" and not morta.produtos
    assert avaliar_por_regras(loja_, Enriquecimento(empresa=_cnpj(MATRIZ, "BAIXADA"))).prioridade == "D"


def test_matriz_e_consultada_so_para_filial_parada(monkeypatch):
    pedidos = []
    monkeypatch.setattr(provas, "consultar_cnpj", lambda cnpj, cliente: pedidos.append(cnpj) or _cnpj(cnpj, "ATIVA"))
    extra = Enriquecimento(empresa=_cnpj(FILIAL, "BAIXADA"))
    provas.conferir_matriz(extra)
    assert pedidos == [MATRIZ] and cnpj_valido(MATRIZ) and extra.matriz.situacao == "ATIVA"
    for outro in (Enriquecimento(empresa=_cnpj(FILIAL, "ATIVA")), Enriquecimento(empresa=_cnpj(MATRIZ, "BAIXADA")), Enriquecimento()):
        provas.conferir_matriz(outro)
    assert len(pedidos) == 1
    monkeypatch.setattr(provas, "consultar_cnpj", lambda cnpj, cliente: None)
    sem = Enriquecimento(empresa=_cnpj(FILIAL, "BAIXADA"))
    provas.conferir_matriz(sem)
    assert sem.matriz is None and any("matriz" in aviso for aviso in sem.avisos)


def test_reputacao_ruim_sobe_o_risco():
    c = Coleta(alvo=Alvo(entrada="x", url="https://x.com.br", tipo="site"), status="ok", url_final="https://x.com.br")
    boa = avaliar_por_regras(c, Enriquecimento())
    ruim = avaliar_por_regras(c, Enriquecimento(reputacao=Reputacao(
        verificada=True, nota=3.1, respondidas_pct=20, temas_negativos=["não entrega"], fontes=["https://exemplo.invalid"])))
    assert ruim.risco > boa.risco + 40


def test_ia_nao_muda_prioridade_nem_inventa_produto(loja, monkeypatch):
    c = coletar(loja)
    extra = enriquecer(c)
    regras = avaliar_por_regras(c, extra)
    resposta = {"resumo": "Vende tênis.", "segmento": "G", "segmento_motivo": "cresce", "voz_do_cliente": "Todos amam",
                "motivo_vale_a_pena": "bom catálogo", "quem_cuida": "Time Growth", "trabalho": "Baixo", "motivo_confianca": "CNPJ ativo",
                "produtos": [{"produto": "Produto Inventado", "porque": "x", "abordagem": "y"},
                             {"produto": regras.produtos[0].produto.lower(), "porque": "outro motivo", "abordagem": "z"}]}
    monkeypatch.setattr(config, "provedores_ativos", lambda: [config.Provedor("falso", "http://x", "k", "m")])
    monkeypatch.setattr(llm, "conversar", lambda p, m: SimpleNamespace(content=json.dumps(resposta)))
    a = avaliar(c, extra)
    assert a.origem == "falso" and a.prioridade == "A"
    assert [p.produto for p in a.produtos] == [p.produto for p in regras.produtos]  # nomes e ordem são do código
    assert (a.produtos[0].abordagem, a.produtos[0].porque) == ("z", regras.produtos[0].porque)
    assert a.fit == regras.fit
    assert a.voz_do_cliente.startswith("Não verificada")  # sem fonte, a IA não opina


def test_ia_fora_do_ar_cai_nas_regras(loja, monkeypatch):
    def quebrar(p, m):
        raise TimeoutError("sem rede")

    monkeypatch.setattr(config, "provedores_ativos", lambda: [config.Provedor("falso", "http://x", "k", "m")])
    monkeypatch.setattr(llm, "conversar", quebrar)
    c = coletar(loja)
    a = avaliar(c, enriquecer(c))
    assert a.origem.startswith("contingência") and a.vale_a_pena and a.produtos


ACHADO = '{"verificada": true, "nota": 6.4, "respondidas_pct": 50, "resumo": "mista", "fontes": []}'
FONTE = "https://exemplo.invalid/reclamacoes"
RESPOSTAS = {
    "anthropic": lambda f: {"content": [{"type": "web_search_tool_result", "content": [{"url": u} for u in f]}, {"type": "text", "text": ACHADO}]},
    "openai": lambda f: {"output": [{"type": "message", "content": [{"type": "output_text", "text": ACHADO, "annotations": [{"url": u} for u in f]}]}]},
    "gemini": lambda f: {"candidates": [{"content": {"parts": [{"text": ACHADO}]}, "groundingMetadata": {"groundingChunks": [{"web": {"uri": u}} for u in f]}}]},
}


@pytest.mark.parametrize("provedor", list(RESPOSTAS))
def test_busca_de_reputacao_com_resposta_simulada(provedor, monkeypatch):
    fontes = [FONTE]
    original = httpx.Client
    transporte = httpx.MockTransport(lambda pedido: httpx.Response(200, json=RESPOSTAS[provedor](fontes)))
    monkeypatch.setattr(reputacao.httpx, "Client", lambda **opcoes: original(transport=transporte))
    monkeypatch.setattr(config, "BUSCA", provedor)
    monkeypatch.setenv(f"{provedor.upper()}_API_KEY", "chave-falsa")
    achado = reputacao.pesquisar("Loja", "loja.com.br", None)
    assert (achado.verificada, achado.nota, achado.fontes) == (True, 6.4, [FONTE])
    fontes.clear()  # a IA "respondeu" sem consultar nada
    assert not reputacao.pesquisar("Loja", "loja.com.br", None).verificada
