"""Contrato do módulo A: coletar(texto_sujo) -> Coleta.

chave_da_entrada(texto_sujo) dá a chave do parceiro sem acessar a rede, para agrupar linhas antes de analisar.
Depois da coleta, a chave melhor (com o site confirmado) está em Coleta.chave_parceiro.
"""
from .coletor import coletar
from .limpeza import chave_parceiro, limpar


def chave_da_entrada(entrada: str) -> str:
    return chave_parceiro(limpar(entrada))


__all__ = ["coletar", "chave_da_entrada"]
