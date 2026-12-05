"""Configuração lida do arquivo .env (copie de .env.example)."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

# A IA do produto é a Anthropic (API Messages, por HTTP, sem SDK). Troque o modelo no .env sem mexer no código.
ANTHROPIC_URL = (os.getenv("ANTHROPIC_MESSAGES_URL") or "https://api.anthropic.com/v1/messages").strip()
PROVEDORES = {
    "anthropic": (ANTHROPIC_URL, "claude-haiku-5-5"),
}

TIMEOUT_LLM = float(os.getenv("LLM_TIMEOUT") or 60)
TIMEOUT_SITE = float(os.getenv("RAIOX_TIMEOUT_SITE") or 12)
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{(RAIZ / 'raiox.db').as_posix()}"
PERMITIR_LOCAL = os.getenv("RAIOX_PERMITIR_LOCAL") == "1"  # só para testes
BUSCA = (os.getenv("RAIOX_BUSCA") or "nenhuma").strip().lower()  # nenhuma | anthropic
BRASILAPI_URL = os.getenv("BRASILAPI_URL") or "https://brasilapi.com.br/api/cnpj/v1"
RDAP_BR_URL = os.getenv("RDAP_BR_URL") or "https://rdap.registro.br/domain"
RDAP_URL = os.getenv("RDAP_URL") or "https://rdap.org/domain"


@dataclass(frozen=True)
class Provedor:
    nome: str
    base_url: str  # endereço da API Messages
    api_key: str
    modelo: str


def modelo_de(nome: str) -> str:
    return (os.getenv(f"{nome.upper()}_MODEL") or PROVEDORES[nome][1]).strip()


def _montar(nome: str) -> Provedor | None:
    nome = nome.strip().lower()
    if nome not in PROVEDORES:
        return None
    chave = (os.getenv(f"{nome.upper()}_API_KEY") or "").strip()
    url = PROVEDORES[nome][0]
    if not (chave and modelo_de(nome) and url):
        return None
    return Provedor(nome, url, chave, modelo_de(nome))


def provedores_ativos() -> list[Provedor]:
    """Principal e reserva, nessa ordem. Lista vazia = modo só regras."""
    nomes = [os.getenv("LLM_PROVIDER") or "", os.getenv("LLM_PROVIDER_RESERVA") or ""]
    return [p for nome in nomes if (p := _montar(nome))]
