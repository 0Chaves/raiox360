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

from app.coleta import chave_da_entrada
from app.entrada import ler_linhas
from app.pipeline import analisar
from app.relatorio import evidencias, fit_por_produto, linha, numerar, ordenar, percepcao


def _chave_previa(entrada: str) -> str:
    try:
        return chave_da_entrada(entrada)
    except Exception:  # sem chave, a linha só não é agrupada
        return ""


def marcar_parceiros(resultados: list) -> list:
    """Depois da coleta: linhas com a mesma chave_parceiro apontam para a primeira (de preferência a analisável)."""
    grupos: dict[str, list] = {}
    for r in resultados:
        if r.coleta.chave_parceiro:
            grupos.setdefault(r.coleta.chave_parceiro, []).append(r)
    for linhas in grupos.values():
        if len(linhas) > 1:
            primeira = next((r for r in linhas if r.coleta.status == "ok"), linhas[0])
            for r in linhas:
                if r is not primeira and not r.mesmo_parceiro_que:
                    r.mesmo_parceiro_que = primeira.id
    return resultados


def ordem_da_fila_anterior(entradas: list[str], arquivo: Path) -> list[int] | None:
    """Índices das entradas na ordem da fila do último lote (raiox.json): o topo primeiro, o que não abriu por último.

    Serve para as buscas pagas de reputação, que têm teto por rodada, irem primeiro para os melhores leads.
    """
    try:
        anteriores = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    lugar = {r.get("entrada", ""): (r.get("coleta", {}).get("status") != "ok", r.get("posicao_na_fila") or 10**6) for r in anteriores}
    return sorted(range(len(entradas)), key=lambda i: (lugar.get(entradas[i], (True, 10**6)), i))


def rodar(entradas: list[str], paralelo: int = 6, usar_cache: bool = True, avisar=print, ids: list[str] | None = None,
          ordem: list[int] | None = None) -> list:
    """Uma saída por entrada, na mesma ordem. ids: o id de cada linha da planilha (padrão: 1, 2, 3...).

    O mesmo parceiro em mais de uma linha (chave da entrada, sem rede) é analisado uma vez; as outras linhas copiam o
    raio-x e apontam para a primeira em mesmo_parceiro_que. Se a primeira não abriu, as outras são analisadas também.
    ordem: em que ordem analisar (índices); a saída continua na ordem das entradas. Depois da coleta, a chave com o site confirmado junta o
    que a entrada não mostrava (um perfil que leva ao site de outra linha).
    """
    ids = ids or [str(n) for n in range(1, len(entradas) + 1)]
    resultados = [None] * len(entradas)
    primeira_da_chave: dict[str, int] = {}
    copias: dict[int, int] = {}
    for i, entrada in enumerate(entradas):
        chave = _chave_previa(entrada)
        if chave and chave in primeira_da_chave:
            copias[i] = primeira_da_chave[chave]
        elif chave:
            primeira_da_chave[chave] = i
    feitas = 0

    def contar(r) -> None:
        nonlocal feitas
        feitas += 1
        a = r.avaliacao
        repetida = f" (= linha {r.mesmo_parceiro_que})" if r.mesmo_parceiro_que else ""
        avisar(f"[{feitas}/{len(entradas)}] {a.prioridade} {r.coleta.status:9} {a.segmento} P{a.potencial:3} R{a.risco:3} {r.entrada[:70]}{repetida}")

    def analisar_todas(indices) -> None:
        with ThreadPoolExecutor(max_workers=max(1, paralelo)) as grupo:
            tarefas = {grupo.submit(analisar, entradas[i], usar_cache): i for i in indices}
            for tarefa in as_completed(tarefas):
                i = tarefas[tarefa]
                r = resultados[i] = tarefa.result()
                r.id = ids[i]
                contar(r)

    analisar_todas([i for i in (ordem or range(len(entradas))) if i not in copias])
    # se a primeira linha não abriu (página interna quebrada, bloqueio), as outras do grupo têm a sua chance
    falhas = [i for i, origem in copias.items() if resultados[origem].coleta.status != "ok"]
    analisar_todas(falhas)
    copias = {i: origem for i, origem in copias.items() if i not in falhas}
    for i, origem in copias.items():
        r = resultados[i] = resultados[origem].model_copy(deep=True)
        r.entrada, r.id, r.mesmo_parceiro_que = entradas[i], ids[i], ids[origem]
        contar(r)
    return numerar(marcar_parceiros(resultados))


def salvar(resultados: list, pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    tabela = pd.DataFrame([linha(r) for r in ordenar(resultados)])
    tabela.to_csv(pasta / "raiox.csv", index=False, sep=";", encoding="utf-8-sig")
    with pd.ExcelWriter(pasta / "raiox.xlsx") as planilha:
        tabela.to_excel(planilha, sheet_name="raio-x", index=False)
        pd.DataFrame(fit_por_produto(resultados)).to_excel(planilha, sheet_name="fit por produto", index=False)
        pd.DataFrame(percepcao(resultados)).to_excel(planilha, sheet_name="percepção", index=False)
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
    ordem = ordem_da_fila_anterior(entradas, a.saida / "raiox.json")
    if ordem:
        print("Analisando na ordem da fila do último lote: o topo primeiro.", flush=True)
    resultados = rodar(entradas, a.paralelo, not a.sem_cache, lambda t: print(t, flush=True), ids, ordem)
    salvar(resultados, a.saida)
    print(f"\nPronto: {len(resultados)} linhas em {a.saida}/raiox.xlsx e {a.saida}/evidencias.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
