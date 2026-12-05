"""Formatos de saída do raio-x. (Dono: Claude C)"""
import re
from collections import Counter
from datetime import datetime

from .inteligencia.fontes import WAYBACK, WAYBACK_COPIA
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


def lugar_na_fila(r: RaioX, base: list[RaioX]) -> dict:
    """Modo ao vivo: onde uma loja nova entraria na fila das 100, sem mexer na fila.

    Devolve {"posicao": n ou None, "de": total, "mesmo_parceiro_que": id da linha da base, "motivo": texto}.
    """
    primeiras = [b for b in base if not b.mesmo_parceiro_que and analisavel(b)]
    total = len(primeiras)
    parceiro = next((b.id for b in base if r.coleta.chave_parceiro and b.coleta.chave_parceiro == r.coleta.chave_parceiro), "")
    if not analisavel(r):
        return {"posicao": None, "de": total, "mesmo_parceiro_que": parceiro,
                "motivo": f"não analisável ({r.coleta.status}): vai ao fim da fila. {r.coleta.motivo}".strip()}
    minha = _chave_fila(r)[:3]
    posicao = 1 + sum(_chave_fila(b)[:3] < minha for b in primeiras)
    return {"posicao": posicao, "de": total + 1, "mesmo_parceiro_que": parceiro, "motivo": ""}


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


NAO_VERIFICADO = "não verificado"


def _reais(valor) -> str:
    return f"R$ {valor:,.0f}".replace(",", ".") if valor else ""


def _juntar(itens) -> str:
    return " | ".join(i for i in itens if i)


def _com_fonte(texto: str, evidencia: str, fonte: str) -> str:
    """Todo alerta carrega a prova; sem endereço, diz isso em vez de inventar um."""
    prova = f"{texto}: {evidencia}" if evidencia else texto
    return f"{prova} [fonte: {fonte or 'sem endereço registrado'}]"


POLITICA = "Política da Appmax"  # sinal que repete um alerta_politica: o alerta já sai com a categoria e a fonte


def alerta_de_risco(s) -> bool:
    return s.eixo == "risco" and s.peso > 0 and not s.descricao.startswith(POLITICA)


def alertas(r: RaioX) -> list[str]:
    """O que pesa contra o lead, cada um com a fonte: sinais de risco, política da Appmax, checagens e divergências."""
    a, e = r.avaliacao, r.enriquecimento
    saida = [_com_fonte(s.descricao, s.evidencia, s.fonte) for s in a.sinais if alerta_de_risco(s)]
    saida += [_com_fonte(f"{p.situacao.upper()}: {p.categoria}", p.evidencia, p.fonte) for p in a.alertas_politica]
    # Wayback "consta" é só a data da primeira captura: não pesa contra o lead, então não é alerta.
    saida += [_com_fonte(f"{c.fonte}: consta", c.detalhe, c.url) for c in e.checagens
              if c.resultado == "consta" and not c.fonte.startswith(WAYBACK)]
    saida += [f"fontes discordam: {d}" for d in a.divergencias]
    return saida


def _porte(porte: str) -> str:
    """A base pública do CNPJ chama de "DEMAIS" quem não é micro nem pequena empresa."""
    porte = (porte or "").strip().lower()
    return "porte médio ou grande (CNPJ)" if porte == "demais" else f"porte {porte} (CNPJ)" if porte else ""


def copia_wayback(r: RaioX) -> str:
    """Loja que recusa robôs: o que a última cópia no Wayback mostrava (de uma data passada, com o endereço da cópia)."""
    return next((f"{x.detalhe} [fonte: {x.url}]" for x in r.enriquecimento.checagens if x.fonte == WAYBACK_COPIA), "")


def lente_comercial(r: RaioX) -> dict:
    """Usa o que o B escreveu; se ainda estiver vazio, o que a coleta leu do site. O resto fica "não verificado"."""
    c, e, com = r.coleta, r.enriquecimento, r.avaliacao.comercial
    preco = ""
    if c.preco_minimo or c.preco_maximo:
        preco = f"{_reais(c.preco_minimo)} a {_reais(c.preco_maximo)}"
    if c.preco_mediano:
        preco = _juntar([preco, f"típico {_reais(c.preco_mediano)}"])
    tamanho = _juntar([f"cerca de {c.produtos_estimados} produtos" if c.produtos_estimados else "",
                       _porte(e.empresa.porte) if e.empresa else ""])
    presenca = _juntar([", ".join(c.redes), ", ".join(c.marketing)])
    copia = copia_wayback(r)
    return {
        "comercial: o que vende": com.o_que_vende or ", ".join(c.categorias[:6]) or c.descricao[:200] or copia or NAO_VERIFICADO,
        "comercial: para quem": com.para_quem or NAO_VERIFICADO,
        "comercial: faixa de preço": com.faixa_de_preco or preco or NAO_VERIFICADO,
        "comercial: tamanho": com.tamanho_estimado or tamanho or NAO_VERIFICADO,
        "comercial: presença digital": com.presenca_digital or presenca or NAO_VERIFICADO,
    }


def linha(r: RaioX) -> dict:
    a, c, e = r.avaliacao, r.coleta, r.enriquecimento
    medido = analisavel(r) and bool(a.potencial or a.risco)
    squad = f"{a.segmento} - {NOMES_SEGMENTO[a.segmento]}" if medido else ""
    justificativa = a.segmento_motivo
    if medido and a.squad_alternativo:
        justificativa = _juntar([justificativa, f"fica entre dois: também {a.squad_alternativo} - {NOMES_SEGMENTO[a.squad_alternativo]}"])
    fit = [f"{f.produto} ({f.nota}): {f.porque}" for f in a.fit[:5]] or [f"{p.produto}: {p.porque}" for p in a.produtos]
    dados = {
        # o que o kit pede, nesta ordem
        "posição na fila": r.posicao_na_fila, "id": r.id, "loja": nome_da_loja(r), "url_bruta": r.entrada,
        "status": c.status, "motivo": c.motivo, "mesmo parceiro que": r.mesmo_parceiro_que, "site analisado": c.url_final,
        "como chegou ao site": c.origem_do_site,
        "prioridade": a.prioridade, "o que fazer": PRIORIDADES[a.prioridade],
        "potencial": a.potencial if medido else None, "risco": a.risco if medido else None, "verificado %": a.confianca,
        "squad": squad, "squad: justificativa": justificativa if medido else "",
        "alertas (com fonte)": "\n".join(alertas(r)),
        "vale a pena?": a.vale_a_pena,
        **(lente_comercial(r) if analisavel(r) else {k: "" for k in lente_comercial(r)} | {"comercial: o que vende": copia_wayback(r)}),
        "CS: quem vai cuidar": a.quem_cuida, "CS: oferecer depois": _juntar(a.oferecer_depois),
        "suporte: o que vai dar trabalho": a.trabalho, "suporte: pontos de atenção": _juntar(a.pontos_de_atencao),
        "risco: dá para confiar?": a.confiavel,
        "risco: política Appmax": _juntar(f"{p.situacao}: {p.categoria}" for p in a.alertas_politica),
        "risco: fontes que discordam": _juntar(a.divergencias),
        # o resto do raio-x
        "produtos Appmax (fit)": "\n".join(fit), "abordagem": _juntar(p.abordagem for p in a.produtos),
        "voz do cliente": a.voz_do_cliente, "fontes de reputação": " ".join(e.reputacao.fontes),
        "evidências das notas": "\n".join(_com_fonte(f"{s.eixo} {s.peso:+d} {s.descricao}", s.evidencia, s.fonte) for s in a.sinais),
        "plataforma": c.plataforma, "CNPJ": e.empresa.cnpj if e.empresa else (c.cnpjs[0] if c.cnpjs else ""),
        "razão social": e.empresa.razao_social if e.empresa else "", "resumo": a.resumo,
        "análise por": a.origem, "erros": _juntar(r.erros), "segundos": r.segundos,
    }
    return {k: _celula(v) for k, v in dados.items()}


def _catalogo() -> list[dict]:
    try:
        from .inteligencia.produtos import catalogo
        return catalogo()
    except Exception:
        return []


def fit_por_produto(lista: list[RaioX], por_produto: int = 10) -> list[dict]:
    """Desafio 01 visto ao contrário: para cada produto, os leads que mais ganham com ele, e por quê.

    Usa a nota de fit do B (0 a 100). Enquanto ela não existe, usa a recomendação (os 3 primeiros produtos do lead):
    quem tem o produto mais no alto da lista vem antes. Fora: não analisáveis, linhas repetidas e prioridade D.
    """
    candidatos, vistos = [], set()
    for r in ordenar(lista):
        site = r.coleta.url_final.split("://")[-1].removeprefix("www.").split("/")[0].split(":")[0].lower()
        if analisavel(r) and not r.mesmo_parceiro_que and r.avaliacao.prioridade != "D" and (not site or site not in vistos):
            candidatos.append(r)  # o mesmo site em duas linhas conta uma vez, mesmo antes do C1.3
            vistos.add(site)
    por_nome: dict[str, list[tuple]] = {}
    for r in candidatos:
        a = r.avaliacao
        if a.fit:
            for f in a.fit:
                por_nome.setdefault(f.produto, []).append((-f.nota, r.posicao_na_fila or 0, r, f.nota, f.porque, _juntar(f.sinais), "nota de fit"))
        else:
            for lugar, p in enumerate(a.produtos, 1):
                por_nome.setdefault(p.produto, []).append((lugar - 100, r.posicao_na_fila or 0, r, None, p.porque, "", f"recomendado em {lugar}º"))
    nomes = [p["nome"] for p in _catalogo()]
    nomes += sorted(n for n in por_nome if n not in nomes)
    saida = []
    for nome in nomes:
        leads = sorted(por_nome.get(nome, []), key=lambda x: (x[0], x[1]))[:por_produto]
        if not leads:
            saida.append({"produto": nome, "posição": None, "id": "", "loja": "", "nota de fit": None,
                          "como foi medido": "", "por quê": "nenhum lead analisado com sinal para este produto",
                          "sinais": "", "prioridade": "", "squad": "", "posição na fila": None, "site": ""})
        for posicao, (_, _, r, nota, porque, sinais, medida) in enumerate(leads, 1):
            a = r.avaliacao
            saida.append({"produto": nome, "posição": posicao, "id": r.id, "loja": nome_da_loja(r), "nota de fit": nota,
                          "como foi medido": medida, "por quê": porque, "sinais": sinais, "prioridade": a.prioridade,
                          "squad": f"{a.segmento} - {NOMES_SEGMENTO[a.segmento]}", "posição na fila": r.posicao_na_fila,
                          "site": r.coleta.url_final})
    return [{k: _celula(v) for k, v in linha.items()} for linha in saida]


def _pct(valor) -> str:
    return f"{valor:.0f}%" if valor is not None else ""


def percepcao(lista: list[RaioX]) -> list[dict]:
    """Desafio 02: o que os clientes sentem por cada loja analisada, sempre com o endereço de onde veio.

    Sem reputação verificada, a linha diz "não verificado": não sabemos, o que é diferente de "está bom".
    A nota que a própria loja exibe vai à parte, porque é o que ela declara, não uma fonte independente.
    """
    saida = []
    for r in ordenar(lista):
        if not analisavel(r) or r.mesmo_parceiro_que:
            continue
        rep, no_site = r.enriquecimento.reputacao, r.coleta.avaliacao_no_site
        canais = [_juntar([c.nome, f"nota {c.nota}" if c.nota is not None else "",
                           f"{c.avaliacoes} avaliações" if c.avaliacoes else "", c.periodo, c.url]).replace(" | ", ", ")
                  for c in rep.canais]
        exemplos = [f"[{x.sentimento}{', ' + x.data if x.data else ''}] {x.texto} ({x.url or 'sem endereço registrado'})"
                    for x in rep.exemplos]
        declarada = ""
        if no_site and no_site.nota is not None:
            declarada = _juntar([f"{no_site.nota} de 5", f"{no_site.quantidade} avaliações" if no_site.quantidade else "",
                                 no_site.url, "declarada pela própria loja"])
        saida.append({
            "posição na fila": r.posicao_na_fila, "id": r.id, "loja": nome_da_loja(r), "site": r.coleta.url_final,
            "reputação": "verificada" if rep.verificada else NAO_VERIFICADO,
            "nota (0 a 10)": rep.nota, "avaliações": rep.avaliacoes, "respondidas": _pct(rep.respondidas_pct),
            "resolvidas": _pct(rep.resolvidas_pct), "positivas": _pct(rep.positivas_pct),
            "onde falam (canais)": "\n".join(canais), "do que reclamam": _juntar(rep.temas_negativos),
            "o que elogiam": _juntar(rep.temas_positivos), "tendência": rep.tendencia, "tendência: base": rep.tendencia_base,
            "exemplos": "\n".join(exemplos), "opinião real ou falsa?": _juntar(rep.alertas_autenticidade),
            "nota exibida no site": declarada, "voz do cliente": r.avaliacao.voz_do_cliente, "resumo": rep.resumo,
            "fontes": " ".join(rep.fontes),
        })
    return [{k: _celula(v) for k, v in linha.items()} for linha in saida]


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
        f"- Linhas do mesmo parceiro de outra linha (analisadas uma vez): {sum(bool(r.mesmo_parceiro_que) for r in lista)}",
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
