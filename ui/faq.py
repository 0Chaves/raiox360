"""Aba FAQ: as respostas dos dois desafios, com os leads do lote salvo. (feita pelo Claude B a pedido do Daniel)"""
import json
import re
from pathlib import Path

import streamlit as st

from app.modelos import RaioX
from app.relatorio import analisavel, fit_por_produto

RAIZ = Path(__file__).resolve().parent.parent
# O lote entregue; saida_ia (a cópia de 12:06) só entra se ele faltar.
BASES = (RAIZ / "saida" / "raiox.json", RAIZ / "saida_ia" / "raiox.json")
# O que cada produto procura na loja: resumo dos sinais de conhecimento/produtos_appmax.json.
PROCURA = {
    "Pagamentos (cartão, Pix e boleto)": "venda on-line, plataforma que facilita integrar, porte e volume",
    "Antifraude com IA": "compra de valor alto, produto visado por fraude, volume",
    "Recuperação de carrinho abandonado": "anúncio pago (pixel), loja on-line e WhatsApp",
    "Recuperação de negados no cartão": "compra de valor alto, venda no cartão e parcelada",
    "Recuperação de Pix": "Pix na loja, anúncio pago e venda on-line",
    "Store Credits (cashback)": "compra que se repete e desconto já anunciado",
    "Assinaturas": "venda recorrente ou produto que acaba e se recompra",
    "Recuperação de chargeback": "produto digital ou visado, valor alto, queixa de cobrança ou estorno",
    "Checkout e link de pagamento": "venda por rede social ou marketplace, sem plataforma de loja, WhatsApp",
    "Antecipação, split e Compra Protegida": "mais de um recebedor, parcelamento, valor alto ou loja nova",
}
EXEMPLOS = ("sallve.com.br", "terabyteshop.com.br", "elgatostore.com.br")


def seguro(texto) -> str:
    """Texto vindo de sites e da IA entra como texto, nunca como Markdown ou fórmula."""
    return re.sub(r"([\\`*_\[\]<>#|~$!])", r"\\\1", " ".join(str(texto or "").split()))


def link(texto: str, url: str) -> str:
    if re.fullmatch(r"https?://[^\s()<>\[\]\\|]+", url or ""):
        return f"[{seguro(texto)}]({url})"
    return seguro(texto)


def dominio(r: RaioX) -> str:
    host = (r.coleta.url_final or r.coleta.alvo.url or r.entrada).split("://")[-1].split("/")[0].split(":")[0].lower()
    return host.removeprefix("www.").removeprefix("loja.")


def sinal(texto: str) -> tuple[str, list[str]]:
    """'+30 vende on-line [fonte: https://x · https://y]' -> ('+30 vende on-line', ['https://x', 'https://y'])."""
    achado = re.fullmatch(r"(.*?)\s*\[fonte: ([^\]]+)\]\s*", texto, re.S)
    if not achado:
        return texto, []
    return achado.group(1), [parte.strip() for parte in achado.group(2).split(" · ") if parte.strip()]


def com_fontes(texto: str, origens: list[str]) -> str:
    partes = []
    for n, origem in enumerate(origens, 1):
        endereco = link("fonte" if len(origens) == 1 else f"fonte {n}", origem)
        partes.append(endereco if endereco.startswith("[") else seguro(origem))
    return seguro(texto) + (f" ({', '.join(partes)})" if partes else "")


def ranking(lista: list[RaioX], quantos: int = 3) -> list[dict]:
    """Para cada produto: os leads com mais fit, quantos empatam no topo e quantos têm 25 ou mais."""
    por_id = {r.id: r for r in lista}
    por_produto: dict[str, list[tuple]] = {}
    for linha in fit_por_produto(lista, len(lista) or 1):
        r = por_id.get(str(linha["id"]))
        nota = linha["nota de fit"]
        if r is None or nota in (None, "") or not int(nota):
            por_produto.setdefault(linha["produto"], [])
            continue
        fit = next(f for f in r.avaliacao.fit if f.produto == linha["produto"])
        por_produto.setdefault(linha["produto"], []).append((r, fit))
    saida = []
    for produto, leads in por_produto.items():
        topo = leads[0][1].nota if leads else 0
        saida.append({"produto": produto, "leads": leads[:quantos], "empatados": sum(f.nota == topo for _, f in leads),
                      "com_fit": sum(f.nota >= 25 for _, f in leads)})
    return saida


def tabela_de_fit(linhas: list[dict]) -> str:
    md = ["| Produto | Leads com mais fit (0 a 100) | O que o produto procura | Por que o primeiro lidera |", "|---|---|---|---|"]
    for x in linhas:
        leads = " · ".join(f"{seguro(dominio(r))} **{f.nota}**" + (" \\*" if r.avaliacao.prioridade == "R" else "")
                           for r, f in x["leads"]) or "nenhum lead com sinal"
        if x["empatados"] > len(x["leads"]):
            leads += f" ({x['empatados']} empatados no topo)"
        porque = ""
        if x["leads"]:
            porque = "; ".join(seguro(re.sub(r"^\+\d+\s*", "", sinal(s)[0])) for s in x["leads"][0][1].sinais[:2])
        md.append(f"| **{seguro(x['produto'])}** ({x['com_fit']} com 25+) | {leads} | {seguro(PROCURA.get(x['produto'], ''))} | {porque} |")
    return "\n".join(md)


def verificadas(lista: list[RaioX]) -> list[RaioX]:
    """Uma vez por loja. Entra também a bloqueada: a reputação vem de fora do site (mesma base do pitch)."""
    return [r for r in lista if not r.mesmo_parceiro_que and r.enriquecimento.reputacao.verificada]


def exemplos(lista: list[RaioX], quantos: int = 3) -> list[RaioX]:
    """Os três exemplos da apresentação; se algum não estiver verificado neste lote, entra o de maior amostra."""
    ver = sorted(verificadas(lista), key=lambda r: -(r.enriquecimento.reputacao.avaliacoes or 0))
    escolhidos = [r for d in EXEMPLOS for r in ver if dominio(r) == d][:quantos]
    return escolhidos + [r for r in ver if r not in escolhidos][: quantos - len(escolhidos)]


def tabela_de_percepcao(lojas: list[RaioX]) -> str:
    numero = lambda v, formato="g", fim="": "não verificado" if v is None else format(v, formato).replace(".", ",") + fim
    md = ["| Lead | Nota (avaliações) | Respondidas / resolvidas | Queixas principais | Tendência |", "|---|---|---|---|---|"]
    for r in lojas:
        p = r.enriquecimento.reputacao
        url = next((c.url for c in p.canais if c.url), p.fontes[0] if p.fontes else "")
        quantas = "" if p.avaliacoes is None else f" ({p.avaliacoes:,})".replace(",", ".")
        md.append(f"| {link(dominio(r), url)} | {numero(p.nota, '.1f')}{quantas} | {numero(p.respondidas_pct, fim='%')} / "
                  f"{numero(p.resolvidas_pct, fim='%')} | {seguro('; '.join(p.temas_negativos[:2])) or 'não verificado'} | {seguro(p.tendencia)} |")
    return "\n".join(md)


@st.cache_data(show_spinner=False)
def _ler(caminho: str, alterado: float) -> list[dict]:
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def carregar() -> list[RaioX]:
    caminho = next((c for c in BASES if c.is_file()), None)
    return [RaioX.model_validate(x) for x in _ler(str(caminho), caminho.stat().st_mtime)] if caminho else []


def frases_inteiras(texto: str) -> str:
    """O texto guardado pode vir cortado no meio: mostra até a última frase completa."""
    texto = " ".join(texto.split())
    if texto.endswith((".", "!", "?")):
        return texto
    fim = texto.rfind(". ")
    return texto[: fim + 1] if fim > 0 else texto + "…"


def tendencias(lojas: list[RaioX]) -> str:
    grupos = []
    for valor in ("piorando", "melhorando", "estável", "sem dados"):
        nomes = [dominio(r) for r in lojas if r.enriquecimento.reputacao.tendencia == valor]
        quais = f" ({', '.join(nomes)})" if nomes and valor in ("piorando", "melhorando") else ""
        grupos.append(f"{len(nomes)} {valor}{quais}")
    return "; ".join(grupos)


def sobre_os_alertas(lojas: list[RaioX]) -> str:
    """Separa o que põe a opinião em dúvida do que é só reclamação sem resposta."""
    duvida = [r for r in lojas if any(not a.startswith("Reclamação sem resposta") for a in r.enriquecimento.reputacao.alertas_autenticidade)]
    if not duvida:
        return ("Neste lote **nenhuma** loja disparou alerta de nota máxima, só elogio, rajada de elogios ou texto repetido; "
                "os alertas abaixo são de reclamação sem resposta.")
    return "Opinião a conferir (nota máxima, só elogio, rajada ou texto repetido): " + seguro(", ".join(dominio(r) for r in duvida)) + "."


def tabela_de_alertas(lojas: list[RaioX]) -> str:
    md = ["| Lead | Nota (de 10) | Avaliações | O que conferir |", "|---|---|---|---|"]
    for r in lojas:
        p = r.enriquecimento.reputacao
        url = next((c.url for c in p.canais if c.url), p.fontes[0] if p.fontes else "")
        nota = "não verificado" if p.nota is None else f"{p.nota:.1f}".replace(".", ",")
        quantas = "não verificado" if p.avaliacoes is None else f"{p.avaliacoes:,}".replace(",", ".")
        md.append(f"| {link(dominio(r), url)} | {nota} | {quantas} | {seguro(' '.join(p.alertas_autenticidade))} |")
    return "\n".join(md)


def mostrar() -> None:
    try:
        lista = carregar()
    except Exception as erro:  # um arquivo ruim não derruba o resto da tela
        st.error(f"Não consegui ler o lote salvo ({type(erro).__name__}).")
        return
    if not lista:
        st.info("Sem lote salvo em saida/: rode o lote para ver as respostas.")
        return
    datas = sorted(r.gerado_em for r in lista if r.gerado_em)
    quando = f", coletadas entre {datas[0][11:16]} e {datas[-1][11:16]} de {datas[0][8:10]}/{datas[0][5:7]}" if datas else ""
    st.caption(f"Respostas sobre os leads da planilha: {len(lista)} linhas{quando}.")

    st.header("1. Quais leads têm mais fit com cada produto da Appmax, e por quê?")
    st.markdown("Cada produto procura **sinais observáveis** na loja. Cada sinal vale pontos e tem fonte; a nota de fit é a "
                "**soma feita por código**, de 0 a 100. A IA só escreve a abordagem. Ficam fora as lojas que não foram "
                "lidas e as repetidas; empates seguem a ordem da fila.")
    linhas = ranking(lista)
    st.markdown(tabela_de_fit(linhas))
    st.caption("\\* Loja em \"revisar à mão\": confirmar antes de abordar.")
    com_leads = [x for x in linhas if x["leads"]]
    if com_leads:
        nomes = [x["produto"] for x in com_leads]
        inicial = nomes.index("Antifraude com IA") if "Antifraude com IA" in nomes else 0
        escolhido = st.selectbox("Mostrar como a nota foi montada", nomes, index=inicial)
        for posicao, (r, f) in enumerate(next(x for x in com_leads if x["produto"] == escolhido)["leads"]):
            with st.expander(f"{dominio(r)}: fit {f.nota}", expanded=posicao == 0):
                st.markdown("\n".join(f"- {com_fontes(*sinal(s))}" for s in f.sinais))
                if sum(int(m.group()) for s in f.sinais if (m := re.match(r"[+-]\d+", s))) > 100:
                    st.caption("A soma passa de 100 e a nota para em 100.")

    st.header("2. Que abordagem você usaria para medir a percepção dos usuários sobre um lead?")
    st.markdown(
        "1. **Ouvir fora do site:** busca na web por Reclame Aqui, Google, redes sociais e consumidor.gov.br, sem contornar "
        "bloqueio nem login.\n"
        "2. **Medir:** nota, volume, reclamações respondidas e resolvidas, temas de queixa e de elogio, trechos com data e "
        "endereço. Tendência só com dois períodos datados.\n"
        "3. **Desconfiar:** sem fonte é \"não verificado\", nunca \"boa\". O código procura excesso de nota máxima, rajada de "
        "elogios, texto repetido e menos de 50% das reclamações respondidas.\n"
        "4. **Decidir, por código, no risco:** nota abaixo de 6 soma 25; de 6 até menos de 7,5 soma 10; 8 ou mais com 80% "
        "respondidas tira 10; menos de 70% respondidas soma 15; 98% ou mais de avaliações positivas (em 20 ou mais) soma 10; "
        "queixa de golpe ou de não entrega soma 20, mas não pesa com nota 7,5 ou mais e pelo menos 70% respondidas.")
    ver, unicas = verificadas(lista), [r for r in lista if not r.mesmo_parceiro_que]
    if ver:
        st.subheader("Aplicado aos leads")
        mostrados = exemplos(lista)
        st.markdown(tabela_de_percepcao(mostrados))
        for r in mostrados:
            p = r.enriquecimento.reputacao
            if p.tendencia != "sem dados" and p.tendencia_base:
                st.caption(seguro(f"{dominio(r)}, base da tendência: {frases_inteiras(p.tendencia_base)}"))
        st.markdown(f"**Tendência nas {len(ver)} lojas verificadas:** {seguro(tendencias(ver))}.")
        with st.expander(f"Todas as {len(ver)} lojas com reputação verificada"):
            st.markdown(tabela_de_percepcao(sorted(ver, key=lambda r: -(r.enriquecimento.reputacao.nota or 0))))
        st.subheader("Opinião real ou falsa?")
        com_alerta = [r for r in ver if r.enriquecimento.reputacao.alertas_autenticidade]
        if com_alerta:
            st.markdown(sobre_os_alertas(com_alerta))
            st.markdown(f"Lojas com alerta: **{len(com_alerta)} de {len(ver)}**. Alerta não prova fraude: é o que uma pessoa "
                        "confere no endereço antes de abordar, principalmente quando a amostra é pequena ou não aparece.")
            st.markdown(tabela_de_alertas(com_alerta))
        else:
            st.markdown("Nenhuma loja verificada disparou alerta neste lote.")
    st.subheader("Limites")
    lidas = [r for r in unicas if analisavel(r)]
    linhas_ver = sum(r.enriquecimento.reputacao.verificada for r in lista)
    st.markdown(f"- **{len(ver)} lojas** têm reputação verificada, sem contar as repetidas ({linhas_ver} das {len(lista)} linhas); "
                f"entre as {len(lidas)} lidas, são {sum(r in ver for r in lidas)}. Nas outras {len(unicas) - len(ver)}, a busca falhou, "
                "não rodou ou não achou página que desse para ligar à loja: saem como \"não verificado\".\n"
                "- A fonte é uma busca na web: há número que vem de amostra pequena ou de uma página só. Por isso cada um tem "
                "endereço.\n"
                "- Tendência só aparece com dois períodos datados.\n"
                "- Próximo passo: acesso oficial às fontes e medição todo mês.")
