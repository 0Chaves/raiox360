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
from app.relatorio import PRIORIDADES, evidencias, linha, nome_da_loja, ordenar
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


def mostrar(r: RaioX) -> None:
    a, c = r.avaliacao, r.coleta
    st.subheader("Raio-x")
    st.text(nome_da_loja(r))
    st.caption(f"{c.status} · {r.segundos:.0f}s · análise por {a.origem}")
    st.text(c.url_final or c.alvo.url or r.entrada)
    if c.status != "ok":
        st.warning(c.motivo)
    for erro in r.erros:
        st.error(erro)
    colunas = st.columns(5)
    medido = a.potencial or a.risco
    colunas[0].metric("Prioridade", a.prioridade, PRIORIDADES[a.prioridade], delta_color="off")
    colunas[1].metric("Segmento", NOMES_SEGMENTO[a.segmento] if medido else "-")
    colunas[2].metric("Potencial", a.potencial if medido else "-")
    colunas[3].metric("Risco", a.risco if medido else "-")
    colunas[4].metric("Verificado", f"{a.confianca}%")
    perguntas = [("Vale a pena ir atrás?", a.vale_a_pena), ("Quem vai cuidar?", a.quem_cuida),
                 ("O que vai dar mais trabalho?", a.trabalho), ("Dá para confiar?", a.confiavel)]
    quadros = st.columns(2)
    for i, (pergunta, resposta) in enumerate(perguntas):
        with quadros[i % 2].container(border=True):
            st.markdown(f"**{pergunta}**")
            st.markdown(seguro(resposta))
    st.markdown("**O negócio**")
    st.markdown(seguro(a.resumo))
    st.markdown("**Voz do cliente**")
    st.markdown(seguro(a.voz_do_cliente))
    for fonte in r.enriquecimento.reputacao.fontes:
        st.text(fonte)
    if a.produtos:
        st.markdown("**Produtos Appmax**")
        for p in a.produtos:
            st.markdown(f"- **{seguro(p.produto)}**: {seguro(p.porque)} _Abordagem:_ {seguro(p.abordagem)}")
    if a.sinais:
        st.markdown("**Evidências que formam as notas**")
        st.dataframe(pd.DataFrame([s.model_dump() for s in a.sinais]), hide_index=True)
    with st.expander("Tudo o que foi coletado"):
        st.json(r.model_dump())
    st.download_button("Baixar JSON", r.model_dump_json(indent=2), "raiox.json")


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
