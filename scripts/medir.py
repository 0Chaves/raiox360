"""B1.2: mede tempo e uso da chave em poucas lojas e estima o lote. (Dono: Claude B)

Gasta a chave de verdade (busca paga e narrativa). Roda um raio-x por vez, sem o cache do raio-x. A resposta da busca
guardada (24 h) não gasta: se uma loja já tinha busca guardada, a linha sai com 0 buscas e vale como "cache".

    python -m scripts.medir livup.com.br olicafes.com.br --total 100
"""
import argparse
import sys
import time

from app import llm
from app.pipeline import analisar


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--total", type=int, default=100, help="quantas lojas estimar (padrão 100)")
    a = ap.parse_args()
    linhas = []
    for u in a.urls:
        antes = llm.uso_atual()
        t0 = time.perf_counter()
        raio = analisar(u, usar_cache=False)
        seg = time.perf_counter() - t0
        d = {k: llm.uso_atual()[k] - antes[k] for k in antes}
        d.update(url=u, seg=seg, status=raio.coleta.status, origem=raio.avaliacao.origem,
                 avisos=len(raio.enriquecimento.avisos), erros=len(raio.erros))
        linhas.append(d)
        print(f"{u:28} {seg:6.1f}s  status={d['status']:5} chamadas={d['chamadas']} entrada={d['entrada']:>6} "
              f"saida={d['saida']:>5} buscas={d['buscas']}  erros={d['erros']}  origem={d['origem'][:40]}", flush=True)
    lidas = [x for x in linhas if x["status"] == "ok"]
    base = lidas or linhas
    n = len(base)
    med = {k: sum(x[k] for x in base) / n for k in ("seg", "entrada", "saida", "buscas", "chamadas")}
    print(f"\nmédia por loja ({n}): {med['seg']:.1f}s, {med['entrada']:.0f} tokens de entrada, {med['saida']:.0f} de saída, "
          f"{med['buscas']:.1f} buscas na web, {med['chamadas']:.1f} chamadas")
    print(f"estimativa para {a.total} lojas lidas: {med['entrada'] * a.total / 1e6:.1f} mi de entrada, "
          f"{med['saida'] * a.total / 1e3:.0f} mil de saída, {med['buscas'] * a.total:.0f} buscas; "
          f"sequencial {med['seg'] * a.total / 60:.0f} min, com 4 em paralelo {med['seg'] * a.total / 240:.0f} min")
    return 0


if __name__ == "__main__":
    sys.exit(main())
