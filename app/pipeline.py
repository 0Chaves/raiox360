"""Entrada -> coleta (A) -> enriquecimento e avaliação (B) -> RaioX. (Compartilhado)

Nenhuma loja derruba o lote: o que falhar vira erro dentro do próprio raio-x.
"""
import hashlib
import time
from datetime import datetime

from . import config, db
from .coleta import coletar
from .inteligencia import avaliar, enriquecer
from .modelos import Alvo, Avaliacao, Coleta, Enriquecimento, RaioX


def _versao_do_codigo() -> str:
    """O cache vale só enquanto o código e o conhecimento forem os mesmos."""
    resumo = hashlib.sha256()
    for arquivo in sorted([*config.RAIZ.glob("app/**/*.py"), *config.RAIZ.glob("conhecimento/*")]):
        resumo.update(arquivo.read_bytes())
    return resumo.hexdigest()[:12]


VERSAO = _versao_do_codigo()


def _chave(entrada: str) -> str:
    ia = ",".join(f"{p.nome}:{p.modelo}" for p in config.provedores_ativos())
    return hashlib.sha256(f"{VERSAO}|{ia}|{config.BUSCA}|{entrada}".encode()).hexdigest()


def analisar(entrada: str, usar_cache: bool = True) -> RaioX:
    entrada = (entrada or "").strip()
    chave = _chave(entrada)
    if usar_cache:
        try:
            if guardado := db.buscar(chave):
                return RaioX.model_validate_json(guardado)
        except Exception:
            pass  # cache ilegível: analisa de novo
    inicio = time.perf_counter()
    erros: list[str] = []
    try:
        coleta = coletar(entrada)
    except Exception as erro:
        erros.append(f"coleta: {type(erro).__name__}: {erro}")
        coleta = Coleta(alvo=Alvo(entrada=entrada), status="erro", motivo="falha interna na coleta")
    try:
        extra = enriquecer(coleta)
    except Exception as erro:
        erros.append(f"enriquecimento: {type(erro).__name__}: {erro}")
        extra = Enriquecimento()
    try:
        avaliacao = avaliar(coleta, extra)
    except Exception as erro:
        erros.append(f"avaliação: {type(erro).__name__}: {erro}")
        avaliacao = Avaliacao(vale_a_pena="Falha interna: revisar à mão.")
    if avaliacao.origem.startswith("contingência"):
        erros.append(avaliacao.origem)
    raio = RaioX(entrada=entrada, coleta=coleta, enriquecimento=extra, avaliacao=avaliacao, erros=erros,
                 segundos=round(time.perf_counter() - inicio, 1), gerado_em=datetime.now().isoformat(timespec="seconds"))
    passageiro = erros or coleta.status == "erro" or any(a.startswith("falha") for a in extra.avisos)
    if not passageiro:  # falha passageira não fica no cache: a próxima rodada tenta de novo
        try:
            db.guardar(chave, entrada, raio.model_dump_json())
        except Exception as erro:
            raio.erros.append(f"cache: {type(erro).__name__}")
    return raio
