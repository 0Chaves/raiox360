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
from app.relatorio import PRIORIDADES, alerta_de_risco, evidencias, lente_comercial, linha, lugar_na_fila, nome_da_loja, ordenar
from scripts.lote import rodar
from ui import criterios, glossario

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
    with st.expander("Como a nota foi calculada", expanded=medido):
        st.markdown(f"**Prioridade** · {seguro(criterios.motivo_da_prioridade(r))}")
        if medido:
            eixos = st.columns(2)
            for coluna, eixo, cor_soma in ((eixos[0], "potencial", "green"), (eixos[1], "risco", "red")):
                conta = criterios.conta(r, eixo)
                with coluna:
                    st.markdown(f"**{eixo.capitalize()}: {conta['nota']}/100**")
                    st.markdown(f"- `{conta['base']:+d}` ponto de partida")
                    for s in conta["sinais"]:
                        cor = "gray" if not s.peso else cor_soma if s.peso > 0 else ("red" if cor_soma == "green" else "green")
                        marca = " ⛔" if s.critico else ""
                        st.markdown(f"- :{cor}[**{s.peso:+d}**] {seguro(s.descricao)}{marca}  \n"
                                    f"  <small>{seguro(s.evidencia[:160])}</small>", unsafe_allow_html=True)
                    limite = f" → limitado a {conta['nota']}" if conta["soma"] != conta["nota"] else ""
                    st.markdown(f"**= {conta['soma']}{limite}**")
            st.caption("Verde ajuda a loja, vermelho pesa contra. Os pontos de cada critério estão na aba Critérios.")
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
        alertas = [com_fonte(s.descricao, s.evidencia, s.fonte) for s in a.sinais if alerta_de_risco(s)]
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


def tabela_da_tela(resultados: list[RaioX]) -> pd.DataFrame:
    """A tabela do lote na tela: o nome da empresa no lugar do id (o id continua na planilha baixada)."""
    nomes = {r.id: nome_da_loja(r) for r in resultados}
    linhas = []
    for r in ordenar(resultados):
        d = linha(r)
        parceiro = d.pop("mesmo parceiro que")
        d.pop("id")
        d = {"posição na fila": d.pop("posição na fila"), "empresa": d.pop("loja"),
             "mesmo parceiro que": nomes.get(parceiro, parceiro) if parceiro else "", **d}
        linhas.append(d)
    return pd.DataFrame(linhas)


def matriz(medidas: pd.DataFrame):
    """Potencial × risco, com o nome da empresa ao passar o mouse."""
    import altair as alt

    cores = alt.Scale(domain=["A", "B", "C", "D", "R"], range=["#2e7d32", "#1565c0", "#ef6c00", "#c62828", "#757575"])
    return alt.Chart(medidas).mark_circle(size=90, opacity=0.8).encode(
        x=alt.X("potencial:Q", scale=alt.Scale(domain=[0, 100])),
        y=alt.Y("risco:Q", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("prioridade:N", scale=cores),
        tooltip=["empresa:N", "prioridade:N", "squad:N", "potencial:Q", "risco:Q", "posição na fila:Q"],
    )


@st.cache_data(show_spinner=False)
def _fila_das_100(caminho: str, alterado: float) -> list[dict]:
    import json

    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def fila_das_100() -> list[RaioX]:
    """O último lote das 100 (saida/raiox.json), para dizer onde uma loja nova entraria."""
    caminho = Path(__file__).resolve().parent.parent / "saida" / "raiox.json"
    if not caminho.is_file():
        return []
    return [RaioX.model_validate(x) for x in _fila_das_100(str(caminho), caminho.stat().st_mtime)]


def lugar_texto(lugar: dict) -> str:
    if lugar["posicao"] is None:
        texto = lugar["motivo"]
    else:
        texto = f"Entraria na posição {lugar['posicao']} de {lugar['de']} da fila das 100"
    if lugar["mesmo_parceiro_que"]:
        texto += f" · já está na lista: mesmo parceiro da linha {lugar['mesmo_parceiro_que']}"
    return texto


ao_vivo, uma, varias, regras, termos = st.tabs(["Ao vivo", "Uma loja", "Lote", "Critérios", "Glossário"])
with ao_vivo:
    base = fila_das_100()
    st.caption(f"Cole até 10 entradas, uma por linha. Cada uma é comparada com a fila do último lote ({len(base)} linhas)."
               if base else "Sem lote das 100 em saida/: rode o lote para ver a posição na fila.")
    with st.form("ao_vivo"):
        coladas = st.text_area("URLs, @perfis ou texto sujo", height=110)
        rodar_ao_vivo = st.form_submit_button("Tirar os raios-x", type="primary")
    if rodar_ao_vivo:
        entradas_vivo = [x.strip() for x in coladas.splitlines() if x.strip()][:10]
        if entradas_vivo:
            barra = st.progress(0.0, text=f"0 de {len(entradas_vivo)}")
            prontas = []

            def avancar_vivo(texto):
                prontas.append(texto)
                barra.progress(len(prontas) / len(entradas_vivo), text=f"{len(prontas)} de {len(entradas_vivo)}: {texto}")

            resultados_vivo = rodar(entradas_vivo, 6, usar_cache, avancar_vivo, [f"V{n}" for n in range(1, len(entradas_vivo) + 1)])
            for r in resultados_vivo:
                lugar = lugar_na_fila(r, base)
                r.posicao_na_fila = lugar["posicao"]
                st.session_state.setdefault("lugares", {})[r.id] = lugar
            st.session_state["vivo"] = resultados_vivo
        else:
            st.warning("Cole pelo menos uma entrada.")
    for r in st.session_state.get("vivo", []):
        a = r.avaliacao
        lugar = st.session_state.get("lugares", {}).get(r.id, lugar_na_fila(r, base))
        with st.container(border=True):
            st.markdown(f"**{r.id} · {seguro(nome_da_loja(r))}**")
            st.text(r.entrada)
            colunas = st.columns(4)
            medido = r.coleta.status == "ok" and bool(a.potencial or a.risco)
            colunas[0].metric("Prioridade", a.prioridade, PRIORIDADES[a.prioridade], delta_color="off")
            colunas[1].metric("Squad", NOMES_SEGMENTO[a.segmento] if medido else "-")
            colunas[2].metric("Potencial", a.potencial if medido else "-")
            colunas[3].metric("Risco", a.risco if medido else "-")
            st.info(lugar_texto(lugar))
            with st.expander("Raio-x completo"):
                mostrar(r)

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
        planilha = pd.DataFrame([linha(r) for r in ordenar(resultados)])
        tabela = tabela_da_tela(resultados)
        medidas = tabela.dropna(subset=["potencial", "risco"])
        if len(medidas):
            st.markdown("**Matriz: potencial (para a direita) × risco (para cima).** Passe o mouse num ponto para ver a empresa.")
            st.altair_chart(matriz(medidas), use_container_width=True)
        st.dataframe(tabela, hide_index=True)
        st.download_button("Baixar CSV", planilha.to_csv(index=False, sep=";").encode("utf-8-sig"), "raiox.csv")
        st.download_button("Baixar evidências", evidencias(resultados), "evidencias.md")
        escolha = st.selectbox("Abrir uma loja", range(len(resultados)), format_func=lambda i: nome_da_loja(resultados[i])[:80])
        if st.toggle("Mostrar o raio-x completo"):
            mostrar(resultados[escolha])

with regras:
    st.markdown(f"**Como a nota é calculada.** O código soma os pontos (sem IA): o potencial começa em "
                f"{criterios.BASE['potencial']} e o risco em {criterios.BASE['risco']}, e cada nota fica entre 0 e 100.")
    st.subheader("Potencial")
    st.dataframe(pd.DataFrame(criterios.tabela("potencial")), hide_index=True)
    st.subheader("Risco")
    st.dataframe(pd.DataFrame(criterios.tabela("risco")), hide_index=True)
    st.caption(criterios.NAO_ACHADO)
    st.subheader("Prioridade (nesta ordem)")
    st.dataframe(pd.DataFrame(criterios.PRIORIDADE, columns=["prioridade", "quando"]), hide_index=True)
    st.subheader("Verificado %")
    st.dataframe(pd.DataFrame(criterios.VERIFICADO, columns=["o que foi conferido", "pontos"]), hide_index=True)
    st.subheader("No último lote das 100")
    if base_regras := fila_das_100():
        st.caption("Quantas lojas tiveram cada sinal, com os pontos que ele somou. Sai dos sinais gravados em cada raio-x.")
        st.dataframe(pd.DataFrame(criterios.no_lote(base_regras)), hide_index=True)
    else:
        st.caption("Sem lote das 100 em saida/: rode o lote para ver quantas lojas tiveram cada sinal.")

with termos:
    st.markdown("**Glossário.** O que é cada métrica e cada dado da tela e da planilha, e de onde ele vem.")
    procura = st.text_input("Procurar um termo", placeholder="por exemplo: verificado, CNPJ, fit")
    for grupo in glossario.GRUPOS:
        if verbetes := glossario.tabela(grupo, procura):
            with st.expander(f"{grupo} ({len(verbetes)})", expanded=bool(procura.strip())):
                for v in verbetes:
                    st.markdown(f"**{seguro(v['termo'])}**: {seguro(v['o que é'])}  \n"
                                f"<small>De onde vem: {seguro(v['de onde vem'])}</small>", unsafe_allow_html=True)
    if not glossario.tabela(busca=procura):
        st.caption("Nenhum termo encontrado.")
