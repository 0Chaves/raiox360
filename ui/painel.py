"""Tela: python -m streamlit run ui/painel.py  (Dono: Claude C)"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

from app import config
from app.entrada import ler_linhas
from app.modelos import NOMES_SEGMENTO, RaioX
from app.pipeline import analisar
from app.relatorio import PRIORIDADES, evidencias, lente_comercial, linha, nome_da_loja, ordenar
from scripts.lote import rodar

st.set_page_config(page_title="RaioX360", layout="wide")
st.title("RaioX360: raio-x de leads")

with st.sidebar:
    ativos = config.provedores_ativos()
    st.write("**IA:**", ", ".join(f"{p.nome} ({p.modelo})" for p in ativos) or "desligada (só regras)")
    st.write("**Busca de reputação:**", config.BUSCA)
    usar_cache = st.toggle("Usar cache", True)


def seguro(texto: str) -> str:
    """Texto vindo de sites e da IA entra como texto, nunca como Markdown ou fórmula."""
    return re.sub(r"([\\`*_\[\]<>#|~$!])", r"\\\1", texto or "")


def link(texto: str, url: str) -> str:
    """Link só para endereço http(s) limpo; o resto vira texto. O texto do link também é escapado."""
    if re.fullmatch(r"https?://[^\s()<>\[\]\\]+", url or ""):
        return f"[{seguro(texto) or 'fonte'}]({url})"
    return seguro(texto)


def com_fonte(texto: str, evidencia: str, fonte: str) -> str:
    prova = seguro(f"{texto}: {evidencia}" if evidencia else texto)
    if re.fullmatch(r"https?://\S+", fonte or ""):
        return f"{prova} ({link('fonte', fonte)})"
    return f"{prova} _(fonte: {seguro(fonte) or 'sem endereço registrado'})_"


def campo(rotulo: str, valor: str) -> None:
    st.markdown(f"**{rotulo}:** {seguro(valor) or '_não verificado_'}")


def lista(itens: list[str], vazio: str) -> None:
    st.markdown("\n".join(f"- {i}" for i in itens) if itens else f"_{vazio}_")


def mostrar(r: RaioX) -> None:
    a, c, e = r.avaliacao, r.coleta, r.enriquecimento
    st.subheader("Raio-x")
    st.text(nome_da_loja(r))
    fila = f" · posição {r.posicao_na_fila} na fila" if r.posicao_na_fila else ""
    parceiro = f" · mesmo parceiro da linha {r.mesmo_parceiro_que}" if r.mesmo_parceiro_que else ""
    st.caption(f"{c.status} · {r.segundos:.0f}s · análise por {a.origem}{fila}{parceiro}")
    st.text(c.url_final or c.alvo.url or r.entrada)
    if c.status != "ok":
        st.warning(c.motivo)
    for erro in r.erros:
        st.error(erro)
    colunas = st.columns(5)
    medido = c.status == "ok" and bool(a.potencial or a.risco)
    colunas[0].metric("Prioridade", a.prioridade, PRIORIDADES[a.prioridade], delta_color="off")
    colunas[1].metric("Squad", NOMES_SEGMENTO[a.segmento] if medido else "-")
    colunas[2].metric("Potencial", a.potencial if medido else "-")
    colunas[3].metric("Risco", a.risco if medido else "-")
    colunas[4].metric("Verificado", f"{a.confianca}%")
    for d in a.divergencias:
        st.warning(f"Fontes discordam: {seguro(d)}")
    perguntas = [("Vale a pena ir atrás?", a.vale_a_pena), ("Quem vai cuidar?", a.quem_cuida),
                 ("O que vai dar mais trabalho?", a.trabalho), ("Dá para confiar?", a.confiavel)]
    quadros = st.columns(2)
    for i, (pergunta, resposta) in enumerate(perguntas):
        with quadros[i % 2].container(border=True):
            st.markdown(f"**{pergunta}**")
            st.markdown(seguro(resposta))

    comercial, cs, suporte, risco, fit, percepcao, provas = st.tabs(
        ["Comercial", "CS", "Suporte", "Risco", "Fit (desafio 01)", "Percepção (desafio 02)", "Evidências"])
    with comercial:
        st.markdown(seguro(a.resumo))
        for rotulo, valor in lente_comercial(r).items():
            campo(rotulo.removeprefix("comercial: ").capitalize(), valor)
        for rede, endereco in c.redes.items():
            st.markdown(f"- {link(rede, endereco)}")
    with cs:
        campo("Squad", f"{a.segmento} - {NOMES_SEGMENTO[a.segmento]}" if medido else "")
        campo("Por quê", a.segmento_motivo)
        if a.squad_alternativo:
            campo("Fica entre dois; também", f"{a.squad_alternativo} - {NOMES_SEGMENTO[a.squad_alternativo]}")
        campo("Quem vai cuidar", a.quem_cuida)
        st.markdown("**Oferecer depois**")
        lista([seguro(o) for o in a.oferecer_depois], "nada registrado")
    with suporte:
        campo("O que vai dar trabalho", a.trabalho)
        st.markdown("**Pontos de atenção**")
        lista([seguro(p) for p in a.pontos_de_atencao], "nada registrado")
        campo("Plataforma", c.plataforma)
    with risco:
        campo("Dá para confiar", a.confiavel)
        st.markdown("**Alertas, com a fonte**")
        alertas = [com_fonte(s.descricao, s.evidencia, s.fonte) for s in a.sinais if s.eixo == "risco" and s.peso > 0]
        alertas += [com_fonte(f"{p.situacao.upper()}: {p.categoria}", p.evidencia, p.fonte) for p in a.alertas_politica]
        lista(alertas, "nenhum alerta")
        st.markdown("**Fontes que discordam**")
        lista([seguro(d) for d in a.divergencias], "nenhuma divergência registrada")
        if e.checagens:
            st.markdown("**Consultas a fontes externas**")
            st.dataframe(pd.DataFrame([x.model_dump() for x in e.checagens]), hide_index=True,
                         column_config={"url": st.column_config.LinkColumn("endereço")})
        if e.empresa:
            campo("CNPJ", f"{e.empresa.cnpj} · {e.empresa.razao_social} · {e.empresa.situacao} · aberta em {e.empresa.abertura} ({e.empresa.fonte})")
        if e.dominio:
            campo("Domínio", f"registrado em {e.dominio.registrado_em} ({e.dominio.fonte})")
    with fit:
        if a.fit:
            st.dataframe(pd.DataFrame([{"produto": f.produto, "nota": f.nota, "por quê": f.porque, "sinais": "; ".join(f.sinais)}
                                       for f in a.fit]), hide_index=True,
                         column_config={"nota": st.column_config.ProgressColumn("nota", min_value=0, max_value=100, format="%d")})
        else:
            st.caption("Nota de fit dos 10 produtos ainda não calculada; abaixo, os produtos recomendados.")
        for p in a.produtos:
            st.markdown(f"- **{seguro(p.produto)}**: {seguro(p.porque)} _Abordagem:_ {seguro(p.abordagem)}")
    with percepcao:
        rep = e.reputacao
        if not rep.verificada:
            st.info("Reputação não verificada: não sabemos, o que é diferente de \"está bom\".")
        st.markdown(seguro(a.voz_do_cliente))
        numeros = {"nota (0 a 10)": rep.nota, "avaliações": rep.avaliacoes, "respondidas %": rep.respondidas_pct,
                   "resolvidas %": rep.resolvidas_pct, "positivas %": rep.positivas_pct}
        st.markdown(" · ".join(f"{k}: **{v}**" for k, v in numeros.items() if v is not None) or "")
        campo("Tendência", f"{rep.tendencia}" + (f" ({rep.tendencia_base})" if rep.tendencia_base else ""))
        st.markdown("**Onde falam**")
        lista([link(x.nome, x.url) + (f" · nota {x.nota}" if x.nota is not None else "") for x in rep.canais], "nenhum canal encontrado")
        st.markdown("**Do que reclamam / o que elogiam**")
        lista([seguro(f"− {x}") for x in rep.temas_negativos] + [seguro(f"+ {x}") for x in rep.temas_positivos], "sem temas")
        st.markdown("**Exemplos**")
        lista([f"{seguro(x.texto)} _({x.sentimento}{', ' + seguro(x.data) if x.data else ''})_ {link('fonte', x.url)}"
               for x in rep.exemplos], "nenhum exemplo")
        if rep.alertas_autenticidade:
            st.markdown("**Opinião real ou falsa?**")
            lista([seguro(x) for x in rep.alertas_autenticidade], "")
        if c.avaliacao_no_site and c.avaliacao_no_site.nota is not None:
            s = c.avaliacao_no_site
            st.caption(f"Nota exibida no próprio site (declarada pela loja): {s.nota} de 5 em {s.quantidade or '?'} avaliações")
        lista([link(f, f) for f in rep.fontes], "nenhuma fonte")
    with provas:
        if a.sinais:
            st.dataframe(pd.DataFrame([s.model_dump() for s in a.sinais]), hide_index=True,
                         column_config={"fonte": st.column_config.LinkColumn("fonte")})
        with st.expander("Tudo o que foi coletado"):
            st.json(r.model_dump())
    st.download_button("Baixar JSON", r.model_dump_json(indent=2), "raiox.json", key=f"json-{r.id}-{r.entrada}")


uma, varias = st.tabs(["Uma loja", "Lote"])
with uma:
    with st.form("uma"):
        entrada = st.text_input("Cole a URL, o @ ou o texto sujo da planilha")
        enviar = st.form_submit_button("Analisar", type="primary")
    if enviar and entrada.strip():
        with st.spinner("Tirando o raio-x..."):
            st.session_state["raio"] = analisar(entrada, usar_cache)
    if raio := st.session_state.get("raio"):
        mostrar(raio)

with varias:
    arquivo = st.file_uploader("CSV, TXT ou XLSX com as URLs", type=["csv", "txt", "xlsx"])
    colado = st.text_area("ou cole uma por linha")
    if st.button("Analisar o lote", type="primary"):
        linhas = ler_linhas(arquivo.name, arquivo.getvalue()) if arquivo else [
            (str(n), x.strip()) for n, x in enumerate((x for x in colado.splitlines() if x.strip()), 1)]
        ids, entradas = [i for i, _ in linhas], [e for _, e in linhas]
        if any(entradas):
            barra = st.progress(0.0)
            feitas = []

            def avancar(texto):
                feitas.append(texto)
                barra.progress(len(feitas) / len(entradas), text=texto)

            st.session_state["lote"] = rodar(entradas, 6, usar_cache, avancar, ids)
        else:
            st.warning("Envie um arquivo ou cole as URLs.")
    if resultados := st.session_state.get("lote"):
        tabela = pd.DataFrame([linha(r) for r in ordenar(resultados)])
        medidas = tabela.dropna(subset=["potencial", "risco"])
        if len(medidas):
            st.markdown("**Matriz: potencial (para a direita) × risco (para cima)**")
            st.scatter_chart(medidas, x="potencial", y="risco", color="prioridade")
        st.dataframe(tabela, hide_index=True)
        st.download_button("Baixar CSV", tabela.to_csv(index=False, sep=";").encode("utf-8-sig"), "raiox.csv")
        st.download_button("Baixar evidências", evidencias(resultados), "evidencias.md")
        escolha = st.selectbox("Abrir uma loja", range(len(resultados)), format_func=lambda i: nome_da_loja(resultados[i])[:80])
        if st.toggle("Mostrar o raio-x completo"):
            mostrar(resultados[escolha])
