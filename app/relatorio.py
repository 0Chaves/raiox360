"""Formatos de saída do raio-x. (Dono: Claude C)"""
import re
from collections import Counter
from datetime import datetime

from .modelos import NOMES_SEGMENTO, RaioX

ORDEM = {"A": 0, "B": 1, "C": 2, "D": 3, "R": 4}
PRIORIDADES = {"A": "ir atrás", "B": "vale em escala", "C": "só com análise de risco", "D": "não prospectar", "R": "revisar à mão"}


def indice(r: RaioX) -> int:
    return round(r.avaliacao.potencial * (100 - r.avaliacao.risco) / 100)


def analisavel(r: RaioX) -> bool:
    return r.coleta.status == "ok"


def _id(r: RaioX):
    return (0, int(r.id), "") if r.id.isdigit() else (1, 0, r.id)


def _chave_fila(r: RaioX):
    """Analisáveis primeiro, na ordem A, B, C, D, R e, dentro dela, pelo índice; não analisáveis vão ao fim."""
    return (not analisavel(r), ORDEM[r.avaliacao.prioridade], -indice(r), _id(r))


def numerar(lista: list[RaioX]) -> list[RaioX]:
    """Preenche posicao_na_fila. Linha repetida (mesmo_parceiro_que) não ocupa posição: herda a do parceiro."""
    primeiras = [r for r in lista if not r.mesmo_parceiro_que]
    for posicao, r in enumerate(sorted(primeiras, key=_chave_fila), 1):
        r.posicao_na_fila = posicao
    por_id = {r.id: r.posicao_na_fila for r in primeiras}
    for r in lista:
        if r.mesmo_parceiro_que:
            r.posicao_na_fila = por_id.get(r.mesmo_parceiro_que)
    return lista


def ordenar(lista: list[RaioX]) -> list[RaioX]:
    """Na ordem da fila; a linha repetida vem logo depois da primeira do mesmo parceiro."""
    if any(r.posicao_na_fila is None and not r.mesmo_parceiro_que for r in lista):
        numerar(lista)
    sem_posicao = len(lista) + 1
    return sorted(lista, key=lambda r: (r.posicao_na_fila or sem_posicao, bool(r.mesmo_parceiro_que), _chave_fila(r)))


def nome_da_loja(r: RaioX) -> str:
    empresa = r.enriquecimento.empresa
    return ((empresa and (empresa.nome_fantasia or empresa.razao_social)) or r.coleta.titulo[:80]
            or r.coleta.alvo.usuario or r.coleta.alvo.dominio or r.entrada[:80] or "(vazio)")


def _celula(valor):
    """Texto vindo de sites não pode virar fórmula nem quebrar a planilha."""
    if not isinstance(valor, str):
        return valor
    valor = re.sub(r"[\x00-\x08\x0b-\x1f]", " ", valor)
    return "'" + valor if valor[:1] in ("=", "+", "-", "@") else valor


def linha(r: RaioX) -> dict:
    a, c, e = r.avaliacao, r.coleta, r.enriquecimento
    medido = a.potencial or a.risco
    dados = {
        "posição na fila": r.posicao_na_fila, "id": r.id, "mesmo parceiro que": r.mesmo_parceiro_que,
        "prioridade": a.prioridade, "o que fazer": PRIORIDADES[a.prioridade], "loja": nome_da_loja(r),
        "url_bruta": r.entrada,
        "status": c.status, "motivo": c.motivo, "site analisado": c.url_final, "como chegou ao site": c.origem_do_site,
        "segmento": f"{a.segmento} - {NOMES_SEGMENTO[a.segmento]}" if medido else "",
        "potencial": a.potencial if medido else None, "risco": a.risco if medido else None, "verificado %": a.confianca,
        "vale a pena?": a.vale_a_pena, "quem vai cuidar?": a.quem_cuida, "o que vai dar trabalho?": a.trabalho,
        "dá para confiar?": a.confiavel, "voz do cliente": a.voz_do_cliente,
        "produtos Appmax": " | ".join(p.produto for p in a.produtos),
        "por quê": " | ".join(p.porque for p in a.produtos), "abordagem": " | ".join(p.abordagem for p in a.produtos),
        "plataforma": c.plataforma, "CNPJ": e.empresa.cnpj if e.empresa else (c.cnpjs[0] if c.cnpjs else ""),
        "razão social": e.empresa.razao_social if e.empresa else "", "resumo": a.resumo,
        "fontes de reputação": " ".join(e.reputacao.fontes), "análise por": a.origem, "erros": " | ".join(r.erros),
        "segundos": r.segundos,
    }
    return {k: _celula(v) for k, v in dados.items()}


def evidencias(lista: list[RaioX]) -> str:
    """Resumo em Markdown do teste em lote: é a evidência para a banca."""
    total = len(lista) or 1
    status = Counter(r.coleta.status for r in lista)
    perfis = [r for r in lista if r.coleta.alvo.tipo in ("rede_social", "agregador")]
    tabela = lambda contagem, nomes: "\n".join(f"| {nomes.get(k, k)} | {v} |" for k, v in contagem.most_common())
    linhas = [
        "# Evidências do teste em lote", "", f"Gerado em {datetime.now():%d/%m/%Y %H:%M}.", "",
        f"- Entradas analisadas: **{len(lista)}**",
        "- Acesso: " + ", ".join(f"{v} {k}" for k, v in status.most_common()),
        f"- Entradas corrigidas ou desembrulhadas: {sum(bool(r.coleta.alvo.limpezas) for r in lista)}",
        f"- Perfis e agregadores: {len(perfis)}, com site encontrado em {sum(r.coleta.status == 'ok' for r in perfis)}",
        f"- CNPJ achado no site: {sum(bool(r.coleta.cnpjs) for r in lista)}, confirmado na base pública: {sum(bool(r.enriquecimento.empresa) for r in lista)}",
        f"- Reputação verificada com fontes: {sum(r.enriquecimento.reputacao.verificada for r in lista)}",
        f"- Análise escrita por IA: {sum(r.avaliacao.origem not in ('regras',) and not r.avaliacao.origem.startswith('contingência') for r in lista)}",
        f"- Entradas com algum erro interno: {sum(bool(r.erros) for r in lista)}",
        f"- Tempo médio por entrada: {sum(r.segundos for r in lista) / total:.1f}s",
        "", "## Segmentos (lojas analisadas)", "", "| segmento | lojas |", "|---|---|",
        tabela(Counter(r.avaliacao.segmento for r in lista if r.coleta.status == "ok"), NOMES_SEGMENTO),
        "", "## Prioridade", "", "| prioridade | entradas |", "|---|---|",
        tabela(Counter(r.avaliacao.prioridade for r in lista), {k: f"{k} - {v}" for k, v in PRIORIDADES.items()}),
        "", "## Ir atrás primeiro", "",
    ]
    melhores = [r for r in ordenar(lista) if r.avaliacao.prioridade == "A"][:15]
    linhas += [f"- {nome_da_loja(r)}: potencial {r.avaliacao.potencial}, risco {r.avaliacao.risco} ({r.coleta.url_final})" for r in melhores] or ["- nenhuma ainda"]
    falhas = [r for r in lista if r.coleta.status != "ok"]
    linhas += ["", "## Não analisadas, com o motivo", "", "| entrada | status | motivo |", "|---|---|---|"]
    linhas += [f"| {r.entrada[:90].replace('|', '/')} | {r.coleta.status} | {r.coleta.motivo} |" for r in falhas]
    return "\n".join(linhas) + "\n"
