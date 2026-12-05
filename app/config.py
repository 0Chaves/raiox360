"""Configuração lida do arquivo .env (copie de .env.example)."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

# Todos falam o protocolo da OpenAI. Troque o modelo no .env sem mexer no código.
PROVEDORES = {
    "openai": ("https://api.openai.com/v1", "gpt-6-luna"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-3.8-flash"),
    "groq": ("https://api.groq.com/openai/v1", "openai/gpt-oss-120b"),
    "anthropic": ("https://api.anthropic.com/v1/", "claude-haiku-5-5"),
    "outro": ("", ""),  # gateway ou endpoint fornecido pela organização
}

TIMEOUT_LLM = float(os.getenv("LLM_TIMEOUT") or 60)
TIMEOUT_SITE = float(os.getenv("RAIOX_TIMEOUT_SITE") or 12)
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{(RAIZ / 'raiox.db').as_posix()}"
PERMITIR_LOCAL = os.getenv("RAIOX_PERMITIR_LOCAL") == "1"  # só para testes
BUSCA = (os.getenv("RAIOX_BUSCA") or "nenhuma").strip().lower()  # nenhuma | anthropic | openai | gemini
BRASILAPI_URL = os.getenv("BRASILAPI_URL") or "https://brasilapi.com.br/api/cnpj/v1"
RDAP_BR_URL = os.getenv("RDAP_BR_URL") or "https://rdap.registro.br/domain"
RDAP_URL = os.getenv("RDAP_URL") or "https://rdap.org/domain"
BUSCA_URLS = {
    "anthropic": os.getenv("ANTHROPIC_MESSAGES_URL") or "https://api.anthropic.com/v1/messages",
    "openai": os.getenv("OPENAI_RESPONSES_URL") or "https://api.openai.com/v1/responses",
    "gemini": os.getenv("GEMINI_NATIVE_URL") or "https://generativelanguage.googleapis.com/v1beta/models",
}


@dataclass(frozen=True)
class Provedor:
    nome: str
    base_url: str
    api_key: str
    modelo: str


def modelo_de(nome: str) -> str:
    return (os.getenv(f"{nome.upper()}_MODEL") or PROVEDORES[nome][1]).strip()


def _montar(nome: str) -> Provedor | None:
    nome = nome.strip().lower()
    if nome not in PROVEDORES:
        return None
    chave = (os.getenv(f"{nome.upper()}_API_KEY") or "").strip()
    base_url = (os.getenv(f"{nome.upper()}_BASE_URL") or PROVEDORES[nome][0]).strip()
    if not (chave and modelo_de(nome) and base_url):
        return None
    return Provedor(nome, base_url, chave, modelo_de(nome))


def provedores_ativos() -> list[Provedor]:
    """Principal e reserva, nessa ordem. Lista vazia = modo só regras."""
    nomes = [os.getenv("LLM_PROVIDER") or "", os.getenv("LLM_PROVIDER_RESERVA") or ""]
    return [p for nome in nomes if (p := _montar(nome))]
