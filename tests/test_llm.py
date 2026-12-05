"""Testes da conversa com a Anthropic (app/llm.py): formato do pedido, tentativas, erros e segredo. (Dono: Claude B)"""
import json
import re
from pathlib import Path

import httpx
import pytest
from pydantic import BaseModel

from app import config, llm

CHAVE = "sk-ant-chave-so-de-teste-123"
PROVEDOR = config.Provedor("anthropic", config.ANTHROPIC_URL, CHAVE, "claude-teste")
RAIZ = Path(__file__).resolve().parent.parent
OI = [{"role": "user", "content": "Oi"}]


class Ping(BaseModel):
    ok: bool
    frase: str


def texto(conteudo: str) -> dict:
    return {"content": [{"type": "text", "text": conteudo}], "stop_reason": "end_turn"}


def anthropic_simulada(monkeypatch, *respostas):
    """Troca a rede da IA por respostas simuladas, na ordem (a última se repete). Devolve os pedidos e as esperas feitas."""
    pedidos, esperas, fila = [], [], list(respostas)
    original = httpx.Client

    def responder(pedido):
        pedidos.append(pedido)
        item = fila.pop(0) if len(fila) > 1 else fila[0]
        if isinstance(item, Exception):
            raise item
        return item if isinstance(item, httpx.Response) else httpx.Response(200, json=item)

    transporte = httpx.MockTransport(responder)

    class Simulado:  # o httpx de verdade, menos o Client: a coleta e as outras fontes não são afetadas
        Client = staticmethod(lambda **opcoes: original(transport=transporte))

        def __getattr__(self, nome):
            return getattr(httpx, nome)

    monkeypatch.setattr(llm, "httpx", Simulado())
    monkeypatch.setattr(llm, "_dormir", esperas.append)
    return pedidos, esperas


def test_pedido_no_formato_da_anthropic(monkeypatch):
    pedidos, _ = anthropic_simulada(monkeypatch, texto('{"ok": true}'))
    resposta = llm.conversar(PROVEDOR, [{"role": "system", "content": "Seja breve."}, *OI])
    assert resposta.content == '{"ok": true}'
    pedido = pedidos[0]
    assert (pedido.method, str(pedido.url)) == ("POST", config.ANTHROPIC_URL)
    assert pedido.headers["x-api-key"] == CHAVE and pedido.headers["anthropic-version"] == "2023-06-01"
    corpo = json.loads(pedido.content)
    assert corpo["model"] == "claude-teste" and corpo["max_tokens"] == llm.MAX_TOKENS
    assert corpo["system"] == "Seja breve."
    assert corpo["messages"] == OI  # o system vai à parte, na Anthropic


def test_sem_system_o_campo_nem_vai(monkeypatch):
    pedidos, _ = anthropic_simulada(monkeypatch, texto("oi"))
    llm.conversar(PROVEDOR, OI)
    assert "system" not in json.loads(pedidos[0].content)


def test_texto_de_varios_blocos_e_juntado(monkeypatch):
    anthropic_simulada(monkeypatch, {"content": [{"type": "text", "text": "um "}, {"type": "server_tool_use", "name": "x"},
                                                 {"type": "text", "text": "dois"}]})
    assert llm.conversar(PROVEDOR, OI).content == "um dois"


def test_estruturado_valida_e_pede_correcao_uma_vez(monkeypatch):
    pedidos, _ = anthropic_simulada(monkeypatch, texto("não é json"), texto('{"ok": true, "frase": "oi"}'))
    assert llm.estruturado(PROVEDOR, "Você é um teste.", "Responda.", Ping) == Ping(ok=True, frase="oi")
    segundo = json.loads(pedidos[1].content)["messages"]
    assert [m["role"] for m in segundo] == ["user", "assistant", "user"]  # a Anthropic exige começar e alternar
    assert "validação" in segundo[2]["content"]


def test_json_cortado_pelo_teto_de_tokens_diz_o_motivo_e_nao_pede_correcao(monkeypatch):
    pedidos, _ = anthropic_simulada(monkeypatch, {"content": [{"type": "text", "text": '{"ok": tr'}], "stop_reason": "max_tokens"})
    with pytest.raises(llm.ErroDeIA, match="LLM_MAX_TOKENS"):
        llm.estruturado(PROVEDOR, "Você é um teste.", "Responda.", Ping)
    assert len(pedidos) == 1  # pedir correção bateria no mesmo teto
    assert llm.MAX_TOKENS >= 8000  # o haiku 5.5 pensa antes de responder: com 2000 ele parava antes do texto


def test_erro_de_chave_nao_repete_e_nao_vaza_a_chave(monkeypatch):
    erro_da_api = {"type": "error", "error": {"type": "authentication_error", "message": f"invalid x-api-key {CHAVE}"}}
    pedidos, esperas = anthropic_simulada(monkeypatch, httpx.Response(401, json=erro_da_api))
    with pytest.raises(llm.ErroDeIA) as caiu:
        llm.conversar(PROVEDOR, OI)
    assert len(pedidos) == 1 and esperas == []
    assert "401" in str(caiu.value) and "authentication_error" in str(caiu.value)
    assert CHAVE not in str(caiu.value)


def test_limite_e_sobrecarga_repetem_com_espera(monkeypatch):
    pedidos, esperas = anthropic_simulada(monkeypatch, httpx.Response(429, headers={"retry-after": "3"}, json={}),
                                          httpx.Response(529, json={}), texto("ok"))
    assert llm.conversar(PROVEDOR, OI).content == "ok"
    assert len(pedidos) == 3 and esperas == [3.0, 2.0]  # obedece o retry-after; sem ele, 1 s, 2 s...


def test_espera_nunca_passa_de_10_segundos(monkeypatch):
    _, esperas = anthropic_simulada(monkeypatch, httpx.Response(429, headers={"retry-after": "120"}, json={}), texto("ok"))
    llm.conversar(PROVEDOR, OI)
    assert esperas == [10.0]


def test_desiste_depois_de_tres_tentativas(monkeypatch):
    pedidos, esperas = anthropic_simulada(monkeypatch, httpx.Response(503, json={}))
    with pytest.raises(llm.ErroDeIA, match="503"):
        llm.conversar(PROVEDOR, OI)
    assert len(pedidos) == llm.TENTATIVAS == 3 and len(esperas) == 2


def test_sem_conexao_repete(monkeypatch):
    pedidos, _ = anthropic_simulada(monkeypatch, httpx.ConnectError("sem rede"), texto("ok"))
    assert llm.conversar(PROVEDOR, OI).content == "ok" and len(pedidos) == 2


def test_tempo_esgotado_depois_de_enviar_nao_repete(monkeypatch):
    pedidos, esperas = anthropic_simulada(monkeypatch, httpx.ReadTimeout("devagar"))  # a chamada pode já ter sido cobrada
    with pytest.raises(llm.ErroDeIA, match="ReadTimeout"):
        llm.conversar(PROVEDOR, OI)
    assert len(pedidos) == 1 and esperas == []


def test_resposta_que_nao_e_json_vira_erro_claro(monkeypatch):
    anthropic_simulada(monkeypatch, httpx.Response(200, text="<html>proxy</html>"))
    with pytest.raises(llm.ErroDeIA, match="JSON"):
        llm.conversar(PROVEDOR, OI)


def test_modelos_que_a_chave_enxerga(monkeypatch):
    pedidos, _ = anthropic_simulada(monkeypatch, {"data": [{"id": "claude-b"}, {"id": "claude-a"}]})
    assert llm.modelos(PROVEDOR) == ["claude-a", "claude-b"]
    assert pedidos[0].method == "GET" and pedidos[0].url.path.endswith("/models")


def test_com_reserva_devolve_o_erro_sem_a_chave(monkeypatch):
    anthropic_simulada(monkeypatch, httpx.Response(401, json={"error": {"type": "authentication_error", "message": f"x {CHAVE}"}}))
    monkeypatch.setattr(config, "provedores_ativos", lambda: [PROVEDOR])
    achado, quem = llm.com_reserva("sistema", "usuario", Ping)
    assert achado is None and "ErroDeIA" in quem and "401" in quem and CHAVE not in quem


def test_so_a_anthropic_esta_disponivel(monkeypatch):
    assert list(config.PROVEDORES) == ["anthropic"]
    monkeypatch.setenv("ANTHROPIC_API_KEY", CHAVE)
    monkeypatch.setenv("LLM_PROVIDER_RESERVA", "")
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    ativos = config.provedores_ativos()
    assert [(p.nome, p.base_url, p.api_key) for p in ativos] == [("anthropic", config.ANTHROPIC_URL, CHAVE)]
    for antigo in ("openai", "gemini", "groq", "outro"):  # um .env antigo não liga nada por engano
        monkeypatch.setenv("LLM_PROVIDER", antigo)
        assert config.provedores_ativos() == []


def test_o_produto_nao_usa_a_openai():
    """A chave do time é da Anthropic: o código não importa o SDK da OpenAI nem chama a API dela."""
    codigo = [*RAIZ.glob("app/**/*.py"), *RAIZ.glob("scripts/*.py"), *RAIZ.glob("ui/*.py")]
    achados = [a.relative_to(RAIZ).as_posix() for a in codigo
               if re.search(r"^\s*(import|from)\s+openai\b|api\.openai\.com|OPENAI_API_KEY", a.read_text(encoding="utf-8"), re.M)]
    assert not achados, f"a OpenAI saiu do produto (a IA é a Anthropic), mas ainda aparece em: {achados}"
    requisitos = (RAIZ / "requirements.txt").read_text(encoding="utf-8")
    assert not re.search(r"^\s*openai\b", requisitos, re.I | re.M), "openai saiu do requirements.txt"


def test_uso_soma_tokens_e_buscas_da_resposta():
    from app import llm
    antes = llm.uso_atual()
    llm._somar_uso({"usage": {"input_tokens": 100, "output_tokens": 7, "server_tool_use": {"web_search_requests": 3}}})
    llm._somar_uso({"sem": "usage"})
    llm._somar_uso(None)  # medir nunca derruba
    depois = llm.uso_atual()
    assert depois["entrada"] - antes["entrada"] == 100 and depois["saida"] - antes["saida"] == 7
    assert depois["buscas"] - antes["buscas"] == 3 and depois["chamadas"] - antes["chamadas"] == 2
