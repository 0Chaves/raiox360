"""As 100 lojas:  python -m scripts.lote dados/urls.csv [--paralelo 6] [--saida saida] [--sem-cache]

Grava raiox.xlsx, raiox.csv, raiox.json e evidencias.md, com uma linha por linha da planilha (vazia sai como
"inválida"). Se cair no meio, rode de novo: o cache retoma.
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

from app.entrada import ler_linhas
from app.pipeline import analisar
from app.relatorio import evidencias, fit_por_produto, linha, numerar, ordenar


def rodar(entradas: list[str], paralelo: int = 6, usar_cache: bool = True, avisar=print, ids: list[str] | None = None) -> list:
    """Analisa na mesma ordem e quantidade recebidas. ids: o id de cada linha da planilha (padrão: 1, 2, 3...)."""
    ids = ids or [str(n) for n in range(1, len(entradas) + 1)]
    resultados = [None] * len(entradas)
    with ThreadPoolExecutor(max_workers=max(1, paralelo)) as grupo:
        tarefas = {grupo.submit(analisar, entrada, usar_cache): i for i, entrada in enumerate(entradas)}
        for feitas, tarefa in enumerate(as_completed(tarefas), 1):
            i = tarefas[tarefa]
            r = resultados[i] = tarefa.result()
            r.id = ids[i]
            a = r.avaliacao
            avisar(f"[{feitas}/{len(entradas)}] {a.prioridade} {r.coleta.status:9} {a.segmento} P{a.potencial:3} R{a.risco:3} {r.entrada[:70]}")
    return numerar(resultados)


def salvar(resultados: list, pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    tabela = pd.DataFrame([linha(r) for r in ordenar(resultados)])
    tabela.to_csv(pasta / "raiox.csv", index=False, sep=";", encoding="utf-8-sig")
    with pd.ExcelWriter(pasta / "raiox.xlsx") as planilha:
        tabela.to_excel(planilha, sheet_name="raio-x", index=False)
        pd.DataFrame(fit_por_produto(resultados)).to_excel(planilha, sheet_name="fit por produto", index=False)
    completos = [r.model_dump() for r in resultados]
    (pasta / "raiox.json").write_text(json.dumps(completos, ensure_ascii=False, indent=1), encoding="utf-8")
    (pasta / "evidencias.md").write_text(evidencias(resultados), encoding="utf-8")


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    opcoes = argparse.ArgumentParser()
    opcoes.add_argument("arquivo", type=Path)
    opcoes.add_argument("--paralelo", type=int, default=6)
    opcoes.add_argument("--saida", type=Path, default=Path("saida"))
    opcoes.add_argument("--sem-cache", action="store_true")
    a = opcoes.parse_args()
    linhas = ler_linhas(a.arquivo.name, a.arquivo.read_bytes())
    if not any(entrada for _, entrada in linhas):
        print("Nenhuma entrada no arquivo.")
        return 1
    ids, entradas = [i for i, _ in linhas], [e for _, e in linhas]
    resultados = rodar(entradas, a.paralelo, not a.sem_cache, lambda t: print(t, flush=True), ids)
    salvar(resultados, a.saida)
    print(f"\nPronto: {len(resultados)} linhas em {a.saida}/raiox.xlsx e {a.saida}/evidencias.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
