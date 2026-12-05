"""Só a coleta, sem IA nem fontes externas (para o Claude A):  python -m scripts.coletar dados/urls.csv"""
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.coleta import coletar
from app.entrada import ler_urls


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    caminho = Path(sys.argv[1])
    try:
        eh_arquivo = caminho.is_file()
    except OSError:  # URL comprida demais para ser nome de arquivo
        eh_arquivo = False
    entradas = ler_urls(caminho.name, caminho.read_bytes()) if eh_arquivo else [sys.argv[1]]
    with ThreadPoolExecutor(8) as grupo:
        resultados = list(grupo.map(coletar, entradas))
    for c in resultados:
        extra = f"{c.plataforma or '-'} cnpj={len(c.cnpjs)} produtos={c.produtos_estimados}" if c.status == "ok" else c.motivo
        print(f"{c.status:9} {c.alvo.tipo:12} {c.alvo.entrada[:60]:60} -> {c.url_final or c.alvo.url}  | {extra}")
    print(Counter(c.status for c in resultados))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
