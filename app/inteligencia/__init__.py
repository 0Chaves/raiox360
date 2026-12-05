"""Contrato do módulo B: enriquecer(coleta) -> Enriquecimento e avaliar(coleta, enriquecimento) -> Avaliacao."""
from ..modelos import Avaliacao, Coleta, Enriquecimento
from .fontes import enriquecer
from .narrativa import refinar
from .pontuacao import avaliar_por_regras

__all__ = ["avaliar", "enriquecer"]


def avaliar(coleta: Coleta, extra: Enriquecimento) -> Avaliacao:
    base = avaliar_por_regras(coleta, extra)
    if coleta.status in ("invalida", "quebrada", "erro"):
        return base  # não há loja para a IA ler
    return refinar(coleta, extra, base)
