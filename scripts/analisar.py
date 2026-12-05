"""Uma loja:  python -m scripts.analisar "https://loja.com.br" [--sem-cache] [--json]"""
import argparse
import sys

from app.pipeline import analisar
from app.relatorio import linha


def main() -> None:
    sys.stdout.reconfigure(errors="replace")
    opcoes = argparse.ArgumentParser()
    opcoes.add_argument("entrada")
    opcoes.add_argument("--sem-cache", action="store_true")
    opcoes.add_argument("--json", action="store_true")
    a = opcoes.parse_args()
    raio = analisar(a.entrada, not a.sem_cache)
    if a.json:
        print(raio.model_dump_json(indent=2))
        return
    for campo, valor in linha(raio).items():
        if valor not in ("", None):
            print(f"{campo}: {valor}")
    for s in raio.avaliacao.sinais:
        print(f"  [{s.eixo} {s.peso:+d}] {s.descricao} ({s.evidencia})")


if __name__ == "__main__":
    main()
