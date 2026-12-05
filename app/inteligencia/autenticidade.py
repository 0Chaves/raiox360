"""Opinião real x falsa: alertas por regra sobre a reputação lida. (Dono: Claude B)

São quatro sinais, cada um com o número que o mostra. Alerta não prova fraude: diz o que merece olhar à mão.
"""
from datetime import date
from difflib import SequenceMatcher

from ..modelos import Reputacao

NOTA_MAXIMA = 9.8  # de 0 a 10
AMOSTRA_MINIMA = 10  # com menos avaliações que isso, nota máxima quase nada diz
JANELA_DIAS = 3
RAJADA_MIN = 3  # elogios datados dentro da janela
SEMELHANCA = 0.85
RESPONDIDAS_MIN = 50.0  # % de reclamações respondidas abaixo disso vira alerta


def _texto(s: str) -> str:
    return " ".join("".join(ch.lower() if ch.isalnum() else " " for ch in s).split())


def _dia(s: str) -> date | None:
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        return None


def alertas(r: Reputacao) -> list[str]:
    if not r.verificada:
        return []
    saida: list[str] = []
    n = r.avaliacoes
    if r.nota is not None and r.nota >= NOTA_MAXIMA:
        if n is None or n < AMOSTRA_MINIMA:
            saida.append(f"Só nota máxima ({r.nota:g}/10) com {'número de avaliações desconhecido' if n is None else f'{n} avaliações'}: amostra pequena demais para confiar.")
        else:
            saida.append(f"Nota máxima ({r.nota:g}/10) em {n} avaliações: raro em loja de verdade, conferir se há reclamações.")
    elif r.positivas_pct is not None and r.positivas_pct >= 99 and (n or 0) >= AMOSTRA_MINIMA:
        saida.append(f"{r.positivas_pct:g}% das {n} avaliações são positivas: sem nenhuma crítica, conferir a origem.")

    elogios = sorted(d for e in r.exemplos if e.sentimento == "positivo" and (d := _dia(e.data)))
    for i, inicio in enumerate(elogios):
        dentro = [d for d in elogios[i:] if (d - inicio).days <= JANELA_DIAS]
        if len(dentro) >= RAJADA_MIN:
            saida.append(f"Rajada de elogios: {len(dentro)} exemplos positivos entre {inicio.isoformat()} e {dentro[-1].isoformat()}.")
            break

    textos = [_texto(e.texto) for e in r.exemplos]
    pares = sum(1 for i in range(len(textos)) for j in range(i + 1, len(textos))
                if textos[i] and SequenceMatcher(None, textos[i], textos[j]).ratio() >= SEMELHANCA)
    if pares:
        saida.append(f"Texto repetido: {pares} par(es) de exemplos quase idênticos (parecidos em {SEMELHANCA:.0%} ou mais).")

    if r.respondidas_pct is not None and r.respondidas_pct < RESPONDIDAS_MIN:
        saida.append(f"Reclamação sem resposta: só {r.respondidas_pct:.0f}% foram respondidas.")
    return saida
