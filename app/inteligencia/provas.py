"""De onde saiu cada dado (o endereço que prova um sinal) e a matriz de um CNPJ de filial. (Dono: Claude B)"""
import httpx

from .. import config
from ..modelos import Coleta, Empresa, Enriquecimento, Reputacao
from .fontes import consultar_cnpj

PESOS_CNPJ = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]


def endereco_site(c: Coleta) -> str:
    """A página lida; sem ela, o endereço limpo ou o próprio texto recebido."""
    return c.url_final or c.alvo.url or f"entrada da lista: {c.alvo.entrada}"


def prova(c: Coleta, campo: str = "") -> tuple[str, str]:
    """(endereço, trecho) de um dado do site: a evidência que a coleta guardou; sem ela, a página lida."""
    if campo:
        for evidencia in c.evidencias:
            if evidencia.campo.lower().startswith(campo) and evidencia.url:
                return evidencia.url, evidencia.trecho.strip()
    return endereco_site(c), ""


def endereco_cnpj(cnpj: str) -> str:
    return f"{config.BRASILAPI_URL}/{cnpj}"


def endereco_dominio(dominio: str) -> str:
    base = config.RDAP_BR_URL if dominio.endswith(".br") else config.RDAP_URL  # a mesma escolha de fontes.consultar_dominio
    return f"{base}/{dominio}"


def endereco_reputacao(r: Reputacao) -> str:
    return next((u for u in [*r.fontes, *(canal.url for canal in r.canais)] if u), "busca na web, sem endereço registrado")


def matriz_de(cnpj: str) -> str:
    """O CNPJ do estabelecimento 0001 da mesma empresa, com os dois dígitos verificadores recalculados."""
    numero = cnpj[:8] + "0001"
    for pesos in (PESOS_CNPJ, [6, *PESOS_CNPJ]):
        resto = sum((ord(letra) - 48) * peso for letra, peso in zip(numero, pesos)) % 11
        numero += str(0 if resto < 2 else 11 - resto)
    return numero


def filial_parada(e: Enriquecimento) -> bool:
    """O CNPJ achado no site é de uma filial (ordem diferente de 0001) que não está ativa."""
    empresa = e.empresa
    return bool(empresa and empresa.situacao not in ("", "ATIVA") and len(empresa.cnpj) == 14 and empresa.cnpj[8:12] != "0001")


def matriz_pendente(e: Enriquecimento) -> bool:
    return filial_parada(e) and not (e.matriz and e.matriz.situacao)


def empresa_vigente(e: Enriquecimento) -> Empresa | None:
    """Filial parada com matriz ativa: porte, capital, idade e atividade são os da matriz."""
    return e.matriz if filial_parada(e) and e.matriz and e.matriz.situacao == "ATIVA" else e.empresa


def conferir_matriz(e: Enriquecimento) -> None:
    """Antes de julgar uma loja por uma filial parada, pergunta à base do CNPJ pela matriz."""
    if not filial_parada(e):
        return
    try:
        with httpx.Client(timeout=config.TIMEOUT_SITE, follow_redirects=True, headers={"User-Agent": "RaioX360/0.1"}) as cliente:
            e.matriz = consultar_cnpj(matriz_de(e.empresa.cnpj), cliente)
    except Exception as erro:
        e.avisos.append(f"falha ao consultar a matriz do CNPJ: {type(erro).__name__}")
    if not e.matriz:
        e.avisos.append("a matriz do CNPJ não pôde ser conferida")
