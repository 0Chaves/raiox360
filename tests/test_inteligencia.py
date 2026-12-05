"""Testes do módulo B."""
import json
import threading
import time
from datetime import datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import config, db, llm, pipeline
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
    assert pouco.prioridade == "A" and not any(s.descricao.startswith("Itens não encontrados") for s in pouco.sinais)  # abaixo do teto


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


def _completa(empresa=None, **extra):
    """Loja que, sem alerta de política, é prioridade A."""
    campos = dict(plataforma="VTEX", produtos_estimados=5000, politicas=["privacidade", "troca e devolução"], emails=["a@x.com.br"],
                  cnpjs=[MATRIZ], texto="Bem-vindo à loja." + " ." * 200)
    campos.update(extra)
    return avaliar_por_regras(_loja_de(**campos), Enriquecimento(empresa=empresa or _cnpj(MATRIZ, "ATIVA")))


def test_politica_acerta_e_mostra_o_trecho_e_o_endereco():
    assert _completa().prioridade == "A" and not _completa().alertas_politica
    farmacia = _completa(titulo="Drogaria Fictícia")
    alerta = farmacia.alertas_politica[0]
    assert (alerta.situacao, farmacia.prioridade, farmacia.produtos) == ("proibido", "D", [])
    assert "Drogaria" in alerta.evidencia and alerta.fonte == "https://x.com.br"
    assert _completa(texto="O melhor cassino on-line." + " ." * 200).prioridade == "D"  # termo inequívoco vale no texto
    armas = _completa(empresa=_cnpj(MATRIZ, "ATIVA").model_copy(update={"atividade": "Comércio varejista de armas e munições"}))
    assert armas.prioridade == "D" and armas.alertas_politica[0].fonte.endswith(MATRIZ)
    for titulo, situacao in (("Joalheria Aurora", "zona cinzenta"), ("Concessionária de veículos e seminovos", "zona cinzenta"),
                             ("Compre ingressos para shows", "restrito")):
        a = _completa(titulo=titulo)
        assert [x.situacao for x in a.alertas_politica] == [situacao], titulo
        assert a.prioridade == "C" and "política" in a.confiavel and a.produtos, titulo
    caro = _completa(preco_mediano=12000)
    assert [x.situacao for x in caro.alertas_politica] == ["restrito"] and caro.prioridade == "C"
    declarado = _completa(descricao="O seu sex shop, com pacote discreto")
    assert declarado.prioridade == "C" and declarado.alertas_politica[0].situacao == "zona cinzenta"
    citado = _completa(texto="Menu: Serviços Financeiros. Medicamentos antipulgas." + " ." * 200)
    assert len(citado.alertas_politica) == 2 and citado.prioridade == "A" and citado.risco == _completa().risco


def test_politica_nao_acusa_a_toa():
    limpa = _completa(titulo="Loja de suplementos", texto=(
        "Whey sem anabolizantes, sem hormônios e livre de transgênicos. Produtos de primeira linha. Peças para carros novos. "
        "Semijoias e semi-joias. Praia do Cassino, Rio Grande. Tarifa zero. As apostas da estação. Não vendemos cigarro eletrônico."
        + " ." * 200))
    assert limpa.alertas_politica == [] and limpa.prioridade == "A", limpa.alertas_politica
    for titulo in ("iPhones seminovos", "Ofertas com preços explosivos", "Loja do Grupo Casino"):
        assert _completa(titulo=titulo).alertas_politica == [], titulo
    rodape = _completa(texto="Av. Atlântica, 100 - Cassino - Rio Grande/RS. Evite cartões clonados. Combate à pirataria. "
                             "Encontre nas lojas e farmácias perto de você. Ideal para quem utiliza medicamentos." + " ." * 200)
    assert rodape.alertas_politica == [], rodape.alertas_politica
    banhada = _completa(titulo="Joias banhadas a ouro 18K | Loja Fictícia Joias")
    assert [x.situacao for x in banhada.alertas_politica] == ["zona cinzenta"] and banhada.prioridade == "A"
    pingente = _completa(produtos_amostra=["Pingente cruz banhado a ouro 18k"])
    assert pingente.prioridade == "A" and pingente.risco == _completa().risco
    geral = _completa(titulo="Loja de departamentos", categorias=["Patinete elétrico", "Medicamentos veterinários", "Fogos de artifício"],
                      texto="Moda, casa, joias e empréstimo pessoal." + " ." * 200)
    assert {x.situacao for x in geral.alertas_politica} == {"zona cinzenta"} and geral.prioridade == "A"
    assert geral.risco < 50 and geral.risco == max(0, 15 + sum(s.peso for s in geral.sinais if s.eixo == "risco"))
    quebrada = Coleta(alvo=Alvo(entrada="x.com.br", url="https://x.com.br", tipo="site"), status="quebrada", titulo="Cassino")
    assert avaliar_por_regras(quebrada, Enriquecimento()).alertas_politica == []


def test_relato_de_entrega_so_pesa_quando_a_reputacao_nao_segura():
    def com(nota, respondidas, tema="atraso ou não recebimento de pedidos"):
        voz = Reputacao(verificada=True, nota=nota, respondidas_pct=respondidas, temas_negativos=[tema],
                        fontes=["https://exemplo.org/loja"])
        a = avaliar_por_regras(_loja_de(), Enriquecimento(reputacao=voz))
        return next(s for s in a.sinais if "golpe" in s.descricao)

    boa = com(8.1, 94.8, "multa do Procon por não entrega")
    assert boa.peso == 0 and "não pesam" in boa.descricao and "Procon" in boa.evidencia and boa.fonte
    assert com(7.5, 70).peso == 0 and com(8.0, None).peso == 0
    assert com(7.4, 99).peso == com(8.5, 60).peso == com(None, 95).peso == 20  # sem nota, não dá para dizer que é boa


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
FONTE = "https://exemplo.invalid/loja/reclamacoes"


def resposta_da_busca(fontes):
    """O que a API Messages devolve com a ferramenta web_search: os resultados da busca e, no fim, o texto da IA."""
    return {"content": [{"type": "web_search_tool_result", "content": [{"url": u} for u in fontes]}, {"type": "text", "text": ACHADO}]}


@pytest.fixture(autouse=True)
def busca_guardada_limpa(monkeypatch):
    """Cada teste começa sem busca guardada, sem contagem e sem teto: o banco e o processo são um só para a sessão inteira."""
    with Session(db.engine) as sessao:
        sessao.execute(delete(db.BuscaGuardada))
        sessao.commit()
    reputacao._contagem.update(chamadas=0, do_cache=0)
    monkeypatch.setenv("RAIOX_BUSCA_MAX", "0")


def busca_simulada(monkeypatch, fontes=None):
    """Troca a rede da busca (Anthropic) por uma resposta simulada. Devolve as chamadas feitas e os ajustes do teste."""
    chamadas, ajustes = [], {"status": 200, "atraso": 0.0, "fontes": [FONTE] if fontes is None else fontes}
    original = httpx.Client

    def responder(pedido):
        chamadas.append(pedido)
        time.sleep(ajustes["atraso"])
        if ajustes["status"] != 200:
            return httpx.Response(ajustes["status"], json={})
        return httpx.Response(200, json=ajustes.get("resposta") or resposta_da_busca(ajustes["fontes"]))

    transporte = httpx.MockTransport(responder)

    class Simulado:  # o httpx de verdade, menos o Client: a coleta e as outras fontes não são afetadas
        Client = staticmethod(lambda **opcoes: original(transport=transporte))

        def __getattr__(self, nome):
            return getattr(httpx, nome)

    monkeypatch.setattr(llm, "httpx", Simulado())
    monkeypatch.setattr(llm, "_dormir", lambda segundos: None)
    monkeypatch.setattr(config, "BUSCA", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "chave-falsa")
    return chamadas, ajustes


def test_busca_de_reputacao_com_resposta_simulada(monkeypatch):
    _, ajustes = busca_simulada(monkeypatch)
    achado = reputacao.pesquisar("Loja", "loja.com.br", None)
    assert (achado.verificada, achado.nota, achado.fontes) == (True, 6.4, [FONTE])
    ajustes["fontes"].clear()  # a IA "respondeu" sem consultar nada
    monkeypatch.setenv("RAIOX_BUSCA_VALIDADE_H", "0")  # a primeira resposta ficou guardada: manda perguntar de novo
    assert not reputacao.pesquisar("Loja", "loja.com.br", None).verificada


def test_pedido_da_busca_leva_a_ferramenta_de_busca_e_a_chave(monkeypatch):
    chamadas, _ = busca_simulada(monkeypatch)
    reputacao.pesquisar("Loja", "loja.com.br", None)
    pedido, corpo = chamadas[0], json.loads(chamadas[0].content)
    assert pedido.headers["x-api-key"] == "chave-falsa" and pedido.headers["anthropic-version"] == "2023-06-01"
    assert corpo["model"] == config.modelo_de("anthropic")
    assert corpo["tools"][0]["name"] == "web_search" and corpo["tools"][0]["type"].startswith("web_search")
    assert "Loja" in corpo["messages"][0]["content"] and "loja.com.br" in corpo["messages"][0]["content"]


def test_valor_antigo_em_raiox_busca_avisa_em_vez_de_calar(monkeypatch):
    monkeypatch.setattr(config, "BUSCA", "openai")  # .env de antes da troca para a Anthropic
    resumo = reputacao.pesquisar("Loja", "loja.com.br", None).resumo
    assert "RAIOX_BUSCA=openai" in resumo and "anthropic" in resumo
    monkeypatch.setattr(config, "BUSCA", "nenhuma")
    assert reputacao.pesquisar("Loja", "loja.com.br", None).resumo == "Busca de reputação desligada."


def test_busca_repetida_sai_do_cache_e_nao_gasta_a_chave(monkeypatch):
    chamadas, _ = busca_simulada(monkeypatch)
    antes = reputacao.contagem()
    primeira = reputacao.pesquisar("Loja Fictícia", "loja.com.br", None)
    segunda = reputacao.pesquisar("  loja fictícia ", "LOJA.com.br", None)  # mesma pergunta, outra grafia
    depois = reputacao.contagem()
    assert primeira.verificada and segunda == primeira
    assert len(chamadas) == 1
    assert (depois["chamadas"] - antes["chamadas"], depois["do_cache"] - antes["do_cache"]) == (1, 1)
    reputacao.pesquisar("Outra Loja", "outra.com.br", None)  # outra pergunta é paga de novo
    assert len(chamadas) == 2


def test_teto_de_buscas_pagas_protege_a_chave(monkeypatch):
    chamadas, _ = busca_simulada(monkeypatch)
    monkeypatch.setenv("RAIOX_BUSCA_MAX", "2")
    reputacao.pesquisar("Loja A", "a.com.br", None)
    reputacao.pesquisar("Loja B", "b.com.br", None)
    with pytest.raises(llm.ErroDeIA, match="RAIOX_BUSCA_MAX"):
        reputacao.pesquisar("Loja C", "c.com.br", None)
    assert len(chamadas) == 2  # a terceira nem saiu
    assert reputacao.pesquisar("Loja A", "a.com.br", None).verificada  # o que já está guardado não conta
    monkeypatch.setenv("RAIOX_BUSCA_MAX", "0")
    assert reputacao.pesquisar("Loja C", "c.com.br", None).verificada  # 0 tira o teto
    assert len(chamadas) == 3


def test_teto_padrao_e_valor_ruim_no_env(monkeypatch):
    monkeypatch.delenv("RAIOX_BUSCA_MAX")
    assert reputacao.limite_de_buscas() == reputacao.TETO_PADRAO == 150
    monkeypatch.setenv("RAIOX_BUSCA_MAX", "muitas")
    assert reputacao.limite_de_buscas() == reputacao.TETO_PADRAO
    monkeypatch.setenv("RAIOX_BUSCA_MAX", "-3")
    assert reputacao.limite_de_buscas() == reputacao.TETO_PADRAO  # lixo no .env nunca tira o teto: só o 0, escrito de propósito
    monkeypatch.setenv("RAIOX_BUSCA_MAX", "0")
    assert reputacao.limite_de_buscas() == 0


def test_erro_de_rede_nao_fica_guardado(monkeypatch):
    chamadas, ajustes = busca_simulada(monkeypatch)
    ajustes["status"] = 400
    with pytest.raises(llm.ErroDeIA):
        reputacao.pesquisar("Loja", "loja.com.br", None)
    ajustes["status"] = 200
    assert reputacao.pesquisar("Loja", "loja.com.br", None).verificada  # tentou de novo
    assert reputacao.pesquisar("Loja", "loja.com.br", None).verificada  # agora saiu do cache
    assert len(chamadas) == 2


def test_busca_sobrecarregada_tenta_de_novo_e_nao_guarda_o_erro(monkeypatch):
    chamadas, ajustes = busca_simulada(monkeypatch)
    ajustes["status"] = 529
    with pytest.raises(llm.ErroDeIA, match="529"):
        reputacao.pesquisar("Loja", "loja.com.br", None)
    assert len(chamadas) == llm.TENTATIVAS  # tentou três vezes antes de desistir
    ajustes["status"] = 200
    assert reputacao.pesquisar("Loja", "loja.com.br", None).verificada
    assert len(chamadas) == llm.TENTATIVAS + 1  # o erro não ficou guardado


def test_busca_que_para_no_teto_de_tokens_diz_o_motivo_e_nao_fica_guardada(monkeypatch):
    chamadas, ajustes = busca_simulada(monkeypatch)
    ajustes["resposta"] = {"stop_reason": "max_tokens", "content": [
        {"type": "thinking", "thinking": "..."}, {"type": "web_search_tool_result", "content": [{"url": FONTE}]}]}
    with pytest.raises(llm.ErroDeIA, match="RAIOX_BUSCA_MAX_TOKENS"):
        reputacao.pesquisar("Loja", "loja.com.br", None)
    assert json.loads(chamadas[0].content)["max_tokens"] >= 8000  # com 2000 o haiku 5.5 parava antes de escrever o JSON
    ajustes["resposta"] = None
    assert reputacao.pesquisar("Loja", "loja.com.br", None).verificada  # o erro não ficou guardado
    assert len(chamadas) == 2


def test_busca_que_bateu_no_teto_mas_escreveu_o_json_vale(monkeypatch):
    _, ajustes = busca_simulada(monkeypatch)
    ajustes["resposta"] = {**resposta_da_busca([FONTE]), "stop_reason": "max_tokens"}
    assert reputacao.pesquisar("Loja", "loja.com.br", None).verificada


def test_resposta_sem_fontes_nao_fica_guardada(monkeypatch):
    chamadas, ajustes = busca_simulada(monkeypatch, fontes=[])
    assert not reputacao.pesquisar("Loja", "loja.com.br", None).verificada
    assert not reputacao.pesquisar("Loja", "loja.com.br", None).verificada
    assert len(chamadas) == 2  # a IA não consultou nada: a próxima rodada pergunta de novo
    ajustes["fontes"].append(FONTE)
    assert reputacao.pesquisar("Loja", "loja.com.br", None).verificada
    assert reputacao.pesquisar("Loja", "loja.com.br", None).verificada
    assert len(chamadas) == 3


def test_validade_zero_renova_a_busca(monkeypatch):
    chamadas, _ = busca_simulada(monkeypatch)
    reputacao.pesquisar("Loja", "loja.com.br", None)
    monkeypatch.setenv("RAIOX_BUSCA_VALIDADE_H", "0")
    reputacao.pesquisar("Loja", "loja.com.br", None)
    assert len(chamadas) == 2  # 0 hora: não reaproveita nada
    monkeypatch.delenv("RAIOX_BUSCA_VALIDADE_H")
    reputacao.pesquisar("Loja", "loja.com.br", None)
    assert len(chamadas) == 2  # a resposta renovada ficou guardada


def test_busca_guardada_vence_depois_da_validade(monkeypatch):
    chamadas, _ = busca_simulada(monkeypatch)
    reputacao.pesquisar("Loja", "loja.com.br", None)
    with Session(db.engine) as sessao:
        for registro in sessao.scalars(select(db.BuscaGuardada)):
            registro.criado_em = datetime.now() - timedelta(hours=reputacao.VALIDADE_PADRAO_H + 1)
        sessao.commit()
    reputacao.pesquisar("Loja", "loja.com.br", None)
    assert len(chamadas) == 2


def test_a_mesma_pergunta_ao_mesmo_tempo_gasta_uma_chamada(monkeypatch):
    chamadas, ajustes = busca_simulada(monkeypatch)
    ajustes["atraso"] = 0.4  # dá tempo de os outros fios chegarem enquanto o primeiro espera a resposta
    resultados = []
    fios = [threading.Thread(target=lambda: resultados.append(reputacao.pesquisar("Loja", "loja.com.br", None))) for _ in range(4)]
    for fio in fios:
        fio.start()
    for fio in fios:
        fio.join()
    assert len(chamadas) == 1
    assert len(resultados) == 4 and all(r.verificada for r in resultados)


def test_busca_guardada_sobrevive_a_outra_versao_do_codigo(loja, monkeypatch):
    chamadas, _ = busca_simulada(monkeypatch)
    primeira = pipeline.analisar(loja, usar_cache=False)
    monkeypatch.setattr(pipeline, "VERSAO", "outra-versao")  # o raio-x inteiro perde o cache, a busca paga não
    segunda = pipeline.analisar(loja, usar_cache=False)
    assert primeira.enriquecimento.reputacao.verificada and segunda.enriquecimento.reputacao.verificada
    assert len(chamadas) == 1

# --- B2.3: lentes Comercial e Suporte -------------------------------------------------------------------------------
def _loja_lente(**campos):
    base = dict(alvo=Alvo(entrada="x.com.br", url="https://x.com.br", dominio="x.com.br", tipo="site"), status="ok",
                plataforma="Shopify", produtos_estimados=300, preco_mediano=299.9, preco_minimo=29.9, preco_maximo=899.0,
                categorias=["Tênis", "Moletons"], produtos_amostra=["Tênis Run"], redes={"instagram": "https://i/x"},
                marketing=["Meta Pixel"], politicas=["trocas e devoluções"])
    base.update(campos)
    return Coleta(**base)


def test_lente_comercial_vem_dos_dados_e_diz_quando_infere():
    c = _loja_lente()
    e = Enriquecimento(empresa=Empresa(cnpj="1", porte="EMPRESA DE PEQUENO PORTE", capital_social=150000, abertura="2017-03-10"))
    com = avaliar_por_regras(c, e).comercial
    assert com.o_que_vende.startswith("Tênis, Moletons") and "Tênis Run" in com.o_que_vende
    assert "R$ 29,90 a R$ 899,00" in com.faixa_de_preco and "ticket médio" in com.faixa_de_preco
    assert "inferido" in com.para_quem and "não verificado" in com.para_quem
    assert "cerca de 300 produtos" in com.tamanho_estimado and "empresa de pequeno porte" in com.tamanho_estimado
    assert "estimado" in com.tamanho_estimado and "instagram" in com.presenca_digital and "Shopify" in com.presenca_digital


def test_lente_comercial_sem_dado_fica_vazia_e_sem_site_nao_inventa():
    vazio = avaliar_por_regras(_loja_lente(categorias=[], produtos_amostra=[], preco_mediano=None, preco_minimo=None,
                                           preco_maximo=None, produtos_estimados=None, redes={}, marketing=[], plataforma="",
                                           descricao=""), Enriquecimento()).comercial
    assert vazio.faixa_de_preco == "" and vazio.para_quem == "" and vazio.tamanho_estimado == "" and vazio.presenca_digital == ""
    fora = avaliar_por_regras(_loja_lente(status="quebrada", motivo="DNS"), Enriquecimento())
    assert fora.comercial.o_que_vende == "" and fora.pontos_de_atencao == []


def test_pontos_de_atencao_cobrem_integracao_volume_cliente_e_duvidas():
    c = _loja_lente(plataforma="VTEX", produtos_estimados=5000, preco_mediano=900.0, politicas=[])
    e = Enriquecimento(reputacao=Reputacao(verificada=True, temas_negativos=["atraso na entrega"]))
    texto = " | ".join(avaliar_por_regras(c, e).pontos_de_atencao)
    assert "Integração: VTEX pede time especializado" in texto
    assert "Volume de pedidos: estimado alto" in texto
    assert "ticket alto" in texto and "Trocas e devoluções: política não encontrada" in texto
    assert "atraso na entrega" in texto


def test_pontos_de_atencao_de_loja_pequena_e_produto_digital():
    pequena = " | ".join(avaliar_por_regras(_loja_lente(preco_mediano=39.9), Enriquecimento()).pontos_de_atencao)
    assert "tem integração pronta" in pequena and "estimado baixo a médio" in pequena and "ticket baixo" in pequena
    assert "Trocas e devoluções" not in pequena
    digital = " | ".join(avaliar_por_regras(_loja_lente(plataforma="Hotmart"), Enriquecimento()).pontos_de_atencao)
    assert "produto digital" in digital and "reembolso" in digital

# --- B2.5: canais, exemplos e tendência só com prova ---------------------------------------------------------------
def _achado_b25(**mudar):
    base = {"verificada": True, "nota": 6.1, "resumo": "r", "fontes": [],
            "canais": [{"nome": "Reclame Aqui", "url": "https://www.reclameaqui.com.br/empresa/x/", "periodo": "últimos 6 meses"},
                       {"nome": "Inventado", "url": "https://inventado.example/x"}],
            "exemplos": [{"texto": "Entrega   atrasou 15 dias", "sentimento": "negativo", "data": "2026-10-02",
                          "url": "https://www.reclameaqui.com.br/empresa/x/#r1"},
                         {"texto": "Prova inventada", "sentimento": "positivo", "data": "2026-11-01", "url": "https://falso.example/a"},
                         {"texto": "Sem endereço", "sentimento": "neutro", "data": "2026-11-01", "url": ""}],
            "tendencia": "piorando", "tendencia_base": "nota 7,1 no 1º semestre e 6,1 nos últimos 6 meses"}
    base.update(mudar)
    return json.dumps(base)


LIDAS = ["https://www.reclameaqui.com.br/empresa/x"]


def test_canais_e_exemplos_sem_pagina_lida_sao_descartados():
    r = reputacao._reputacao_de(_achado_b25(), LIDAS)
    assert [c.nome for c in r.canais] == ["Reclame Aqui"]
    assert [e.texto for e in r.exemplos] == ["Entrega atrasou 15 dias"]  # espaços limpos; falso e sem endereço fora


def test_tendencia_exige_base_e_dois_pontos_datados():
    um_ponto = reputacao._reputacao_de(_achado_b25(), LIDAS)  # 1 exemplo datado + 1 canal com período = 2
    assert um_ponto.tendencia == "piorando" and "6,1" in um_ponto.tendencia_base
    sem_base = reputacao._reputacao_de(_achado_b25(tendencia_base=""), LIDAS)
    assert sem_base.tendencia == "sem dados" and sem_base.tendencia_base == ""
    pouco = reputacao._reputacao_de(_achado_b25(canais=[]), LIDAS)  # só 1 ponto datado
    assert pouco.tendencia == "sem dados"
    sem_nada = reputacao._reputacao_de(json.dumps({"verificada": True, "resumo": "r"}), LIDAS)
    assert sem_nada.tendencia == "sem dados" and sem_nada.canais == [] and sem_nada.exemplos == []

# --- B2.6: opinião real x falsa -------------------------------------------------------------------------------------
def _rep(**campos):
    return Reputacao(verificada=True, **campos)


def test_autenticidade_nota_maxima_so_com_amostra_pequena_ou_grande():
    from app.inteligencia.autenticidade import alertas
    assert "amostra pequena" in alertas(_rep(nota=10, avaliacoes=4))[0]
    assert "raro em loja de verdade" in alertas(_rep(nota=9.9, avaliacoes=300))[0]
    assert alertas(_rep(nota=8.2, avaliacoes=300)) == []  # nota boa não é alerta
    assert alertas(Reputacao(nota=10, avaliacoes=300)) == []  # não verificada: nada a afirmar


def test_autenticidade_rajada_de_elogios_e_texto_repetido():
    from app.inteligencia.autenticidade import alertas
    from app.modelos import Exemplo
    elogio = lambda t, d: Exemplo(texto=t, sentimento="positivo", data=d, url="https://x")
    rajada = alertas(_rep(exemplos=[elogio("ótima loja", "2026-11-01"), elogio("entrega rápida", "2026-11-02"),
                                    elogio("recomendo muito", "2026-11-03")]))
    assert any("Rajada de elogios: 3 exemplos" in a for a in rajada)
    espalhado = alertas(_rep(exemplos=[elogio("ótima loja", "2026-01-01"), elogio("entrega rápida", "2026-05-02"),
                                       elogio("recomendo muito", "2026-11-03")]))
    assert espalhado == []
    repetido = alertas(_rep(exemplos=[elogio("Produto chegou perfeito, recomendo!", "2026-01-01"),
                                      elogio("produto chegou perfeito, recomendo", "2026-06-01")]))
    assert any("Texto repetido: 1 par" in a for a in repetido)


def test_autenticidade_reclamacao_sem_resposta_e_ia_nao_define_alerta():
    from app.inteligencia.autenticidade import alertas
    assert "só 20%" in alertas(_rep(respondidas_pct=20))[0]
    assert alertas(_rep(respondidas_pct=90)) == []
    achado = json.dumps({"verificada": True, "resumo": "r", "alertas_autenticidade": ["inventado pela IA"], "respondidas_pct": 10})
    r = reputacao._reputacao_de(achado, ["https://www.reclameaqui.com.br/empresa/x"])
    assert r.alertas_autenticidade == ["Reclamação sem resposta: só 10% foram respondidas."]

# --- B2.7: divergências com as duas versões ------------------------------------------------------------------------
def test_divergencia_de_nota_mostra_as_duas_versoes_com_endereco():
    from app.inteligencia.divergencias import divergencias
    from app.modelos import AvaliacaoNoSite
    c = _loja_lente(avaliacao_no_site=AvaliacaoNoSite(nota=4.9, quantidade=800, url="https://x.com.br/avaliacoes"))
    fora = Reputacao(verificada=True, nota=5.5, fontes=["https://www.reclameaqui.com.br/empresa/x"])
    d = divergencias(c, Enriquecimento(reputacao=fora))
    assert len(d) == 1 and "4.9/5 (9.8/10)" in d[0] and "https://x.com.br/avaliacoes" in d[0]
    assert "5.5/10" in d[0] and "reclameaqui.com.br" in d[0]
    perto = Reputacao(verificada=True, nota=9.0, fontes=["https://r"])
    assert divergencias(c, Enriquecimento(reputacao=perto)) == []
    assert divergencias(c, Enriquecimento(reputacao=Reputacao(nota=2.0))) == []  # fora não verificada: nada a comparar


def test_divergencia_de_idade_declarada_contra_cnpj_e_dominio():
    from app.inteligencia.divergencias import ano_declarado, divergencias
    assert ano_declarado("Loja desde 2005 com tradição", 2026) == 2005
    assert ano_declarado("Há 15 anos no mercado", 2026) == 2011
    assert ano_declarado("desde 2005 e há 30 anos de história", 2026) == 1996
    assert ano_declarado("sem datas", 2026) is None
    c = _loja_lente(texto="Somos referência desde 2008 em calçados")
    e = Enriquecimento(empresa=Empresa(cnpj="11222333000181", razao_social="X LTDA", abertura="2021-05-03"),
                       dominio=Dominio(dominio="x.com.br", registrado_em="2022-01-10"))
    d = divergencias(c, e)
    assert any("desde 2008" in x and "2021-05-03" in x and "11222333000181" in x for x in d)
    assert any("domínio foi registrado em 2022-01-10" in x for x in d)
    ok = Enriquecimento(empresa=Empresa(cnpj="11222333000181", razao_social="X LTDA", abertura="2007-05-03"))
    assert [x for x in divergencias(c, ok) if x.startswith("Idade")] == []


def test_divergencia_de_nome_so_quando_nada_casa():
    from app.inteligencia.divergencias import divergencias
    c = _loja_lente(titulo="Moda Sol | Roupas", texto="x")
    c.alvo.dominio = "modasol.com.br"
    bate = Enriquecimento(empresa=Empresa(cnpj="1", razao_social="MODA SOL COMERCIO LTDA", nome_fantasia="MODASOL"))
    assert [x for x in divergencias(c, bate) if x.startswith("Nome")] == []
    nao = Enriquecimento(empresa=Empresa(cnpj="11222333000181", razao_social="ALFA IMPORTADORA LTDA", nome_fantasia="ALFA"))
    d = [x for x in divergencias(c, nao) if x.startswith("Nome")]
    assert len(d) == 1 and "Moda Sol" in d[0] and "ALFA" in d[0] and "conferir" in d[0]
    assert divergencias(c, Enriquecimento()) == []  # sem CNPJ lido, nada a comparar

# --- B3.1: scripts.avaliar com o lote salvo ------------------------------------------------------------------------
def test_avaliar_com_lote_salvo_nao_usa_rede_e_ignora_linha_sem_julgamento(tmp_path, monkeypatch, capsys):
    from scripts import avaliar
    c = _loja_lente()
    raio = pipeline.RaioX(entrada="https://www.x.com.br/", coleta=c, avaliacao=avaliar_por_regras(c, Enriquecimento()))
    (tmp_path / "lote.json").write_text(json.dumps([raio.model_dump(mode="json")]), encoding="utf-8")
    (tmp_path / "g.csv").write_text(
        "url;loja;fatos;segmento;prioridade;produto\n"
        f"x.com.br;X;fatos;{raio.avaliacao.segmento};{'D' if raio.avaliacao.prioridade != 'D' else 'A'};\n"
        "outra.com.br;Y;fatos;;;\n"
        "ausente.com.br;Z;fatos;L;;\n", encoding="utf-8-sig")
    monkeypatch.setattr("sys.argv", ["avaliar", str(tmp_path / "g.csv"), "--lote", str(tmp_path / "lote.json")])
    assert avaliar.main() == 0
    saida = capsys.readouterr().out
    assert "segmento: 1/1 (100%)" in saida and "prioridade: 0/1 (0%)" in saida
    assert "ausente.com.br: não está no lote" in saida and "1 linha(s) ainda sem julgamento" in saida

# --- B3.1: calibração com o gabarito ---------------------------------------------------------------------------------
def test_dominio_antigo_reduz_o_risco_e_pode_ser_desligado(monkeypatch):
    from app.inteligencia import pontuacao
    c = _loja_lente()
    antigo = Enriquecimento(dominio=Dominio(dominio="x.com.br", registrado_em="1996-05-01", idade_dias=11000))
    novo = Enriquecimento(dominio=Dominio(dominio="x.com.br", registrado_em="2025-12-01", idade_dias=300))
    sinal = lambda e: [s for s in avaliar_por_regras(c, e).sinais if s.descricao.startswith("Domínio")]
    assert [(s.peso, s.fonte.endswith("x.com.br")) for s in sinal(antigo)] == [(-10, True)]
    assert [s.peso for s in sinal(novo)] == [10]  # domínio novo continua somando risco
    assert sinal(Enriquecimento(dominio=Dominio(dominio="x.com.br", registrado_em="2020-01-01", idade_dias=1000))) == []
    monkeypatch.setattr(pontuacao, "PESO_DOMINIO_ANTIGO", 0)
    assert sinal(antigo) == []


def test_so_da_loja_tira_pagina_de_outra_empresa():
    from app.inteligencia.reputacao import _so_da_loja
    from app.modelos import Reputacao
    r = Reputacao.model_validate({
        "verificada": True,
        "fontes": ["https://www.reclameaqui.com.br/empresa/renner/", "https://app.dealroom.co/companies/lucco_fit",
                   "https://www.livup.com.br/sobre"],
        "exemplos": [{"texto": "x", "sentimento": "negativo", "data": "2026-01-01", "url": "https://app.dealroom.co/companies/lucco_fit"}],
    })
    f = _so_da_loja(r, "Liv Up", "https://www.livup.com.br")
    assert f.fontes == ["https://www.reclameaqui.com.br/empresa/renner/", "https://www.livup.com.br/sobre"]
    assert f.exemplos == []
    assert _so_da_loja(r, "", "").fontes == r.fontes  # sem o que comparar, não mexe


def test_ramo_visado_nao_confunde_bolsa_camera_bag_com_camera():
    import json
    import re
    from app.config import RAIZ
    padrao = json.loads((RAIZ / "conhecimento" / "produtos_appmax.json").read_text(encoding="utf-8"))["ramos"]["visado"]["padrao"]
    assert not re.search(padrao, "bolsa camera bag brand")
    assert re.search(padrao, "câmera digital")
