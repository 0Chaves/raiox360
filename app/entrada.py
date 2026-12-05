"""Lê a lista de URLs em CSV, TXT ou XLSX. Cada item vai sujo mesmo: limpar é papel da coleta. (Dono: Claude C)

O kit exige uma linha de saída por linha da planilha: `ler_linhas` devolve todas, com o `id`, inclusive as vazias
(que viram "inválida" na análise). `ler_urls` é o atalho que só devolve as entradas preenchidas.
"""
import csv
import io
import re


def _nomes(cabecalho: list) -> list[str]:
    return [str(c).strip().strip('"').strip().lower() for c in cabecalho]


def _coluna(cabecalho: list) -> int | None:
    nomes = _nomes(cabecalho)
    for padrao in (r"urls?", r"links?", r"sites?", r"(url|link|site)[ _].*", r"(lojas?|endere[cç]os?)"):
        for i, nome in enumerate(nomes):
            if re.fullmatch(padrao, nome):
                return i
    return None


def _coluna_id(cabecalho: list) -> int | None:
    return next((i for i, nome in enumerate(_nomes(cabecalho)) if nome in ("id", "#", "código", "codigo", "linha")), None)


def _sem_vazias_no_fim(linhas: list[list]) -> list[list]:
    """Linha vazia no meio da planilha conta; as que sobram depois da última preenchida, não."""
    while linhas and not any(str(c).strip() for c in linhas[-1]):
        linhas = linhas[:-1]
    return linhas


def ler_linhas(nome: str, dados: bytes) -> list[tuple[str, str]]:
    """Uma tupla (id, entrada) por linha de dados, na ordem do arquivo. Sem coluna de id, o id é o número da linha."""
    if nome.lower().endswith((".xlsx", ".xlsm")):
        import pandas as pd

        linhas = pd.read_excel(io.BytesIO(dados), header=None, dtype=str).fillna("").values.tolist()
    else:
        try:
            texto = dados.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = dados.decode("latin-1")
        brutas = texto.splitlines()
        while brutas and not brutas[0].strip():
            brutas = brutas[1:]
        if not brutas:
            return []
        separador = next((s for s in (";", "\t", ",") if s in brutas[0]), None)
        if separador and _coluna(brutas[0].split(separador)) is not None:
            linhas = list(csv.reader(brutas, delimiter=separador))
        else:  # uma entrada por linha; aqui linha em branco é só espaçamento
            inicio = 1 if _coluna([brutas[0]]) is not None else 0
            entradas = [linha.strip() for linha in brutas[inicio:] if linha.strip()]
            return [(str(n), e) for n, e in enumerate(entradas, 1)]
    linhas = _sem_vazias_no_fim([list(linha) for linha in linhas])
    if not linhas:
        return []
    indice, indice_id = _coluna(linhas[0]), _coluna_id(linhas[0])
    if indice is None:  # sem cabeçalho: a coluna com mais cara de endereço
        indice = max(range(len(linhas[0])), key=lambda i: sum("." in str(linha[i]) for linha in linhas if i < len(linha)))
        indice_id = None
    else:
        linhas = linhas[1:]
    resultado = []
    for n, linha in enumerate(linhas, 1):
        entrada = str(linha[indice]).strip() if indice < len(linha) else ""
        ident = str(linha[indice_id]).strip() if indice_id is not None and indice_id < len(linha) else ""
        resultado.append((ident or str(n), entrada))
    return resultado


def ler_urls(nome: str, dados: bytes) -> list[str]:
    return [entrada for _, entrada in ler_linhas(nome, dados) if entrada]
