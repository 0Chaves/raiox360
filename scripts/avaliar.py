"""Compara com um gabarito:  python -m scripts.avaliar dados/gabarito.csv

Colunas (separadas por ;): url;segmento;prioridade;produto  (deixe vazio o que não souber)
"""
import csv
import sys
from pathlib import Path

from app.pipeline import analisar


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    linhas = list(csv.DictReader(Path(sys.argv[1]).read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))
    acertos = {"segmento": [0, 0], "prioridade": [0, 0], "produto": [0, 0]}
    for item in linhas:
        a = analisar(item["url"]).avaliacao
        obtido = {"segmento": a.segmento, "prioridade": a.prioridade, "produto": " | ".join(p.produto for p in a.produtos)}
        for campo, placar in acertos.items():
            esperado = (item.get(campo) or "").strip()
            if not esperado:
                continue
            certo = esperado.casefold() in obtido[campo].casefold()
            placar[0] += certo
            placar[1] += 1
            if not certo:
                print(f"{item['url']}: {campo} esperado {esperado}, veio {obtido[campo]}")
    for campo, (certos, total) in acertos.items():
        if total:
            print(f"{campo}: {certos}/{total} ({certos / total:.0%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
