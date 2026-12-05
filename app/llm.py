"""A IA do produto é a Anthropic, pela API Messages, direto por HTTP e sem SDK. (Dono: Claude B)

Toda chamada tem tempo limite. Falha passageira (sem conexão, 429, 5xx, 529 "sobrecarregada") é tentada de novo, até 3
vezes ao todo. Tempo esgotado depois de enviar o pedido não é: a chamada pode já ter sido cobrada e a chave tem limite.
A mensagem do erro diz o motivo e nunca traz a chave.
"""
import json
import os
import re
import threading
import time
from types import SimpleNamespace

import httpx
from pydantic import BaseModel

from . import config

VERSAO_DA_API = "2023-06-01"
MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS") or 8000)  # o haiku 5.5 pensa antes de responder: com pouco teto, para sem escrever
TENTATIVAS = 3
REPETE_SE_STATUS = {408, 409, 429, 500, 502, 503, 504, 529}  # 529 é o "sobrecarregada" da Anthropic


class ErroDeIA(RuntimeError):
    """A chamada à IA falhou. O texto diz o motivo e nunca traz a chave."""


_TRAVA_USO = threading.Lock()
USO = {"chamadas": 0, "entrada": 0, "saida": 0, "buscas": 0}  # soma do uso lido da resposta; serve para medir custo (B1.2)


def _somar_uso(dados) -> None:
    try:
        uso = dados.get("usage") or {}
        buscas = (uso.get("server_tool_use") or {}).get("web_search_requests") or 0
        with _TRAVA_USO:
            USO["chamadas"] += 1
            USO["entrada"] += int(uso.get("input_tokens") or 0)
            USO["saida"] += int(uso.get("output_tokens") or 0)
            USO["buscas"] += int(buscas)
    except Exception:  # medir nunca derruba a chamada
        pass


def uso_atual() -> dict:
    with _TRAVA_USO:
        return dict(USO)


def _dormir(segundos: float) -> None:
    time.sleep(segundos)


def _motivo(resposta: httpx.Response, chave: str) -> str:
    try:
        erro = resposta.json()["error"]
        detalhe = f"{erro['type']}: {erro['message']}"
    except Exception:  # o corpo não é o JSON de erro da Anthropic
        detalhe = ""
    texto = f"a Anthropic respondeu {resposta.status_code}" + (f" ({detalhe[:300]})" if detalhe else "")
    return texto.replace(chave, "***") if chave else texto


def _espera(resposta: httpx.Response, padrao: float) -> float:
    """Obedece o retry-after da Anthropic, mas nunca espera mais de 10 s: o raio-x ao vivo tem pressa."""
    try:
        return min(max(float(resposta.headers.get("retry-after", "")), padrao), 10.0)
    except ValueError:
        return padrao


def pedir(url: str, chave: str, corpo: dict | None = None, *, tempo: float | None = None, params: dict | None = None) -> dict:
    """POST na API da Anthropic (GET se não houver corpo). Devolve o JSON da resposta ou levanta ErroDeIA."""
    cabecalhos = {"x-api-key": chave, "anthropic-version": VERSAO_DA_API, "content-type": "application/json"}
    erro = None
    for tentativa in range(TENTATIVAS):
        espera = 2.0 ** tentativa
        try:
            with httpx.Client(timeout=tempo or config.TIMEOUT_LLM) as cliente:
                resposta = cliente.request("GET" if corpo is None else "POST", url, headers=cabecalhos, json=corpo, params=params)
        except (httpx.ConnectError, httpx.ConnectTimeout) as falha:  # nada foi enviado: pode tentar de novo
            erro = ErroDeIA(f"não consegui conectar na Anthropic ({type(falha).__name__})")
        except httpx.HTTPError as falha:  # inclusive tempo esgotado depois de enviar: não repete, pode já ter sido cobrado
            raise ErroDeIA(f"a chamada à Anthropic falhou ({type(falha).__name__})") from falha
        else:
            if resposta.is_success:
                try:
                    dados = resposta.json()
                except ValueError as falha:
                    raise ErroDeIA("a Anthropic respondeu algo que não é JSON") from falha
                _somar_uso(dados)
                return dados
            erro = ErroDeIA(_motivo(resposta, chave))
            if resposta.status_code not in REPETE_SE_STATUS:
                raise erro
            espera = _espera(resposta, espera)
        if tentativa < TENTATIVAS - 1:
            _dormir(espera)
    raise erro


def conversar(p: config.Provedor, mensagens: list):
    """Uma chamada de chat. Devolve um objeto com .content (o texto da resposta) e .parou_em (o stop_reason)."""
    sistema = "\n\n".join(m["content"] for m in mensagens if m["role"] == "system")
    corpo = {"model": p.modelo, "max_tokens": MAX_TOKENS, "messages": [m for m in mensagens if m["role"] != "system"]}
    if sistema:
        corpo["system"] = sistema
    resposta = pedir(p.base_url, p.api_key, corpo)
    texto = "".join(b.get("text", "") for b in resposta.get("content", []) if b.get("type") == "text")
    return SimpleNamespace(content=texto, parou_em=resposta.get("stop_reason"))


def modelos(p: config.Provedor) -> list[str]:
    """Os modelos que a chave enxerga: para escolher ANTHROPIC_MODEL quando o padrão não existe."""
    resposta = pedir(p.base_url.rsplit("/", 1)[0] + "/models", p.api_key, params={"limit": 100})
    return sorted(m["id"] for m in resposta.get("data", []) if m.get("id"))


def extrair_json(texto: str) -> dict:
    achado = re.search(r"\{.*\}", texto or "", re.S)
    if not achado:
        raise ValueError("a resposta não trouxe JSON")
    return json.loads(achado.group(0))


def estruturado(p: config.Provedor, sistema: str, usuario: str, modelo: type[BaseModel]):
    """Pede um JSON que obedeça ao modelo Pydantic. Se vier errado, pede correção uma vez."""
    esquema = json.dumps(modelo.model_json_schema(), ensure_ascii=False)
    mensagens = [
        {"role": "system", "content": f"{sistema}\n\nResponda somente com um objeto JSON que obedeça a este JSON Schema:\n{esquema}"},
        {"role": "user", "content": usuario},
    ]
    resposta = conversar(p, mensagens)
    texto = resposta.content or ""
    try:
        return modelo.model_validate(extrair_json(texto))
    except ValueError as erro:
        if getattr(resposta, "parou_em", None) == "max_tokens":  # pedir correção bateria no mesmo teto
            raise ErroDeIA(f"a IA parou no limite de {MAX_TOKENS} tokens antes de terminar o JSON (suba LLM_MAX_TOKENS)") from erro
        mensagens += [
            {"role": "assistant", "content": texto or "(vazio)"},
            {"role": "user", "content": f"O JSON não passou na validação: {erro}. Envie apenas o JSON corrigido."},
        ]
        return modelo.model_validate(extrair_json(conversar(p, mensagens).content or ""))


def com_reserva(sistema: str, usuario: str, modelo: type[BaseModel]):
    """Tenta o provedor principal e depois o reserva. Devolve (objeto ou None, nome ou erro)."""
    erros = []
    for p in config.provedores_ativos():
        try:
            return estruturado(p, sistema, usuario, modelo), p.nome
        except Exception as erro:
            erros.append(f"{p.nome}: {type(erro).__name__}: {str(erro)[:200]}")
    return None, "; ".join(erros) or "nenhum provedor configurado"
