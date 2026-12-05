"""Testes do módulo B."""
import json
from types import SimpleNamespace

import httpx
import pytest

from app import config, llm
from app.coleta import coletar
from app.inteligencia import avaliar, enriquecer, reputacao
from app.inteligencia.pontuacao import avaliar_por_regras, prioridade
from app.modelos import Alvo, Coleta, Enriquecimento, Reputacao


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
    assert "Integração nativa com Shopify" in [p.produto for p in a.produtos]
    assert a.voz_do_cliente.startswith("Não verificada")


def test_reputacao_ruim_sobe_o_risco():
    c = Coleta(alvo=Alvo(entrada="x", url="https://x.com.br", tipo="site"), status="ok", url_final="https://x.com.br")
    boa = avaliar_por_regras(c, Enriquecimento())
    ruim = avaliar_por_regras(c, Enriquecimento(reputacao=Reputacao(
        verificada=True, nota=3.1, respondidas_pct=20, temas_negativos=["não entrega"], fontes=["https://exemplo.invalid"])))
    assert ruim.risco > boa.risco + 40


def test_ia_nao_muda_prioridade_nem_inventa_produto(loja, monkeypatch):
    resposta = {"resumo": "Vende tênis.", "segmento": "G", "segmento_motivo": "cresce", "voz_do_cliente": "Todos amam",
                "motivo_vale_a_pena": "bom catálogo", "quem_cuida": "Time Growth", "trabalho": "Baixo", "motivo_confianca": "CNPJ ativo",
                "produtos": [{"produto": "Produto Inventado", "porque": "x", "abordagem": "y"},
                             {"produto": "antifraude appmax", "porque": "ticket", "abordagem": "z"}]}
    monkeypatch.setattr(config, "provedores_ativos", lambda: [config.Provedor("falso", "http://x", "k", "m")])
    monkeypatch.setattr(llm, "conversar", lambda p, m: SimpleNamespace(content=json.dumps(resposta)))
    c = coletar(loja)
    a = avaliar(c, enriquecer(c))
    assert a.origem == "falso" and a.prioridade == "A"
    assert [p.produto for p in a.produtos] == ["Antifraude Appmax"]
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
