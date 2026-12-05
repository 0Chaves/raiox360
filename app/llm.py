"""Um só código para OpenAI, Gemini, Groq, Anthropic ou outro endpoint compatível. (Dono: Claude B)"""
import json
import re

from openai import OpenAI
from pydantic import BaseModel

from . import config


def cliente(p: config.Provedor) -> OpenAI:
    return OpenAI(api_key=p.api_key, base_url=p.base_url, timeout=config.TIMEOUT_LLM, max_retries=2)


def conversar(p: config.Provedor, mensagens: list):
    return cliente(p).chat.completions.create(model=p.modelo, messages=mensagens).choices[0].message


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
    texto = conversar(p, mensagens).content or ""
    try:
        return modelo.model_validate(extrair_json(texto))
    except ValueError as erro:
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
