"""Andamento do time pelos checklists:  git pull  e depois  python -m scripts.progresso"""
import re
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "tarefas"
ITEM = re.compile(r"^\s*- \[( |x|X)\] \*\*(\w+\.\d+)\*\*\s*(.*)$")


def ler(texto: str) -> list[tuple[str, str, str, str]]:
    """Devolve (etapa, código, estado, descrição). Estado: feito, fazendo, bloqueado ou aberto."""
    etapa, itens = "", []
    for linha in texto.splitlines():
        if linha.startswith("## "):
            etapa = linha[3:].strip()
        elif achado := ITEM.match(linha):
            marca, codigo, resto = achado.groups()
            if marca.lower() == "x":
                estado = "feito"
            elif resto.lower().startswith("(fazendo"):
                estado = "fazendo"
            elif resto.lower().startswith("(bloqueado"):
                estado = "bloqueado"
            else:
                estado = "aberto"
            itens.append((etapa, codigo, estado, resto))
    return itens


def barra(feitos: int, total: int, largura: int = 20) -> str:
    cheio = round(largura * feitos / total) if total else 0
    return "#" * cheio + "-" * (largura - cheio)


def relatorio(pasta: Path = PASTA) -> str:
    linhas, feitos_time, total_time = [], 0, 0
    for arquivo in sorted(pasta.glob("*.md")):
        texto = arquivo.read_text(encoding="utf-8")
        if not (itens := ler(texto)):
            continue
        feitos = sum(i[2] == "feito" for i in itens)
        feitos_time += feitos
        total_time += len(itens)
        linhas.append(texto.splitlines()[0].lstrip("# ").strip())
        linhas.append(f"  [{barra(feitos, len(itens))}] {feitos}/{len(itens)}")
        for etapa in dict.fromkeys(i[0] for i in itens):
            da_etapa = [i for i in itens if i[0] == etapa]
            linhas.append(f"    {sum(i[2] == 'feito' for i in da_etapa)}/{len(da_etapa)}  {etapa}")
        linhas += [f"  >> {codigo} {resto[:100]}" for _, codigo, estado, resto in itens if estado in ("fazendo", "bloqueado")]
        linhas.append("")
    linhas.append(f"TIME  [{barra(feitos_time, total_time)}] {feitos_time}/{total_time}")
    return "\n".join(linhas)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    print(relatorio())
