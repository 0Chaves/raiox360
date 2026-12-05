"""Lê a lista de URLs em CSV, TXT ou XLSX. Cada item vai sujo mesmo: limpar é papel da coleta. (Dono: Claude C)"""
import csv
import io
import re


def _coluna(cabecalho: list) -> int | None:
    nomes = [str(c).strip().strip('"').lower() for c in cabecalho]
    for padrao in (r"urls?", r"links?", r"sites?", r"(url|link|site)[ _].*", r"(lojas?|endere[cç]os?)"):
        for i, nome in enumerate(nomes):
            if re.fullmatch(padrao, nome):
                return i
    return None


def ler_urls(nome: str, dados: bytes) -> list[str]:
    if nome.lower().endswith((".xlsx", ".xlsm")):
        import pandas as pd

        linhas = pd.read_excel(io.BytesIO(dados), header=None, dtype=str).fillna("").values.tolist()
    else:
        try:
            texto = dados.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = dados.decode("latin-1")
        brutas = [linha for linha in texto.splitlines() if linha.strip()]
        if not brutas:
            return []
        separador = next((s for s in (";", "\t", ",") if s in brutas[0]), None)
        if separador and _coluna(brutas[0].split(separador)) is not None:
            linhas = list(csv.reader(brutas, delimiter=separador))
        else:  # uma entrada por linha
            inicio = 1 if _coluna([brutas[0]]) is not None else 0
            return [linha.strip() for linha in brutas[inicio:]]
    if not linhas:
        return []
    indice = _coluna(linhas[0])
    if indice is None:  # sem cabeçalho: a coluna com mais cara de endereço
        indice = max(range(len(linhas[0])), key=lambda i: sum("." in str(linha[i]) for linha in linhas if i < len(linha)))
    else:
        linhas = linhas[1:]
    return [str(linha[indice]).strip() for linha in linhas if indice < len(linha) and str(linha[indice]).strip()]
