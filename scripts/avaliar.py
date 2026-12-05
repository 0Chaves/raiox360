"""Compara a solução com um gabarito julgado pelo time. Serve para calibrar, não entra na entrega.

    python -m scripts.avaliar dados/gabarito.csv                          (analisa cada URL de novo)
    python -m scripts.avaliar dados/gabarito.csv --lote saida/raiox.json  (usa o lote salvo: sem rede e sem gastar a chave)

Colunas (separadas por ;): url;segmento;prioridade;produto  (deixe vazio o que não souber; as outras colunas são ignoradas).
Só linhas com algum julgamento entram na conta. A prioridade esperada é A, B, C, D ou R; o produto, parte do nome.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

from app.modelos import RaioX


def _chave(texto: str) -> str:
    """Endereço sem protocolo, sem www e sem barra no fim, para casar a linha do gabarito com a do lote."""
    t = (texto or "").strip().lower().split("#")[0]
    for prefixo in ("https://", "http://"):
        t = t.removeprefix(prefixo)
    return t.removeprefix("www.").rstrip("/")


def _do_lote(caminho: str) -> dict[str, RaioX]:
    itens = json.loads(Path(caminho).read_text(encoding="utf-8"))
    indice: dict[str, RaioX] = {}
    for item in itens:
        r = RaioX.model_validate(item)
        for chave in (r.entrada, r.coleta.alvo.url, r.coleta.url_final, r.coleta.alvo.dominio):
            if chave:
                indice.setdefault(_chave(chave), r)
    return indice


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    argumentos = sys.argv[1:]
    lote = None
    if "--lote" in argumentos:
        i = argumentos.index("--lote")
        lote = argumentos[i + 1] if i + 1 < len(argumentos) else None
        argumentos = argumentos[:i] + argumentos[i + 2:]
        if not lote:
            print(__doc__)
            return 1
    if len(argumentos) != 1:
        print(__doc__)
        return 1
    linhas = list(csv.DictReader(Path(argumentos[0]).read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))
    indice = _do_lote(lote) if lote else {}
    if not lote:
        from app.pipeline import analisar  # só o modo ao vivo usa a rede e a chave
    acertos = {"segmento": [0, 0], "prioridade": [0, 0], "produto": [0, 0]}
    confusao: dict[str, Counter] = {"segmento": Counter(), "prioridade": Counter()}
    sem_julgamento = sem_lote = 0
    for item in linhas:
        if not any((item.get(c) or "").strip() for c in acertos):
            sem_julgamento += 1
            continue
        if lote:
            raio = indice.get(_chave(item["url"]))
            if raio is None:
                sem_lote += 1
                print(f"{item['url']}: não está no lote {lote}")
                continue
        else:
            raio = analisar(item["url"])
        a = raio.avaliacao
        obtido = {"segmento": a.segmento, "prioridade": a.prioridade, "produto": " | ".join(p.produto for p in a.produtos)}
        for campo, placar in acertos.items():
            esperado = (item.get(campo) or "").strip()
            if not esperado:
                continue
            certo = esperado.casefold() in obtido[campo].casefold()
            placar[0] += certo
            placar[1] += 1
            if campo in confusao:
                confusao[campo][(esperado.upper(), obtido[campo])] += 1
            if not certo:
                print(f"{item['url']}: {campo} esperado {esperado}, veio {obtido[campo]}")
    for campo, (certos, total) in acertos.items():
        if total:
            print(f"{campo}: {certos}/{total} ({certos / total:.0%})")
    for campo, contagem in confusao.items():
        if contagem:
            print(f"{campo} (esperado -> obtido): " + ", ".join(f"{e}->{o} x{n}" for (e, o), n in sorted(contagem.items())))
    if sem_julgamento:
        print(f"{sem_julgamento} linha(s) ainda sem julgamento do time, ignoradas.")
    if not any(total for _, total in acertos.values()):
        print("Nada a comparar: preencha segmento, prioridade ou produto de algumas linhas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
