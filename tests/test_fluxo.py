"""De ponta a ponta: pipeline, lote, planilha e API."""
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from app.api import app
from app.entrada import ler_linhas, ler_urls
from app.modelos import AlertaPolitica, Alvo, Avaliacao, AvaliacaoNoSite, Canal, Coleta, Exemplo, Fit, RaioX, Recomendacao, Reputacao, Sinal
from app.pipeline import analisar
from app.relatorio import fit_por_produto, linha, lugar_na_fila, numerar, ordenar, percepcao
from scripts.lote import marcar_parceiros, ordem_da_fila_anterior, rodar, salvar


def test_leitura_das_urls():
    assert ler_urls("a.csv", "nome;url\nA;htps://a.com.br\nB;@b\n".encode()) == ["htps://a.com.br", "@b"]
    assert ler_urls("a.txt", "url\nLoja, a melhor - a.com.br\n".encode()) == ["Loja, a melhor - a.com.br"]
    assert ler_urls("a.csv", "a.com.br\nb.com.br\n".encode("latin-1")) == ["a.com.br", "b.com.br"]


def test_linha_vazia_sai_com_o_id():
    planilha = "id,url_bruta\n1,a.com.br\n2,\n\n4,@b\n\n\n".encode()
    assert ler_linhas("urls.csv", planilha) == [("1", "a.com.br"), ("2", ""), ("3", ""), ("4", "@b")]
    assert ler_urls("urls.csv", planilha) == ["a.com.br", "@b"]
    sem_id = "url\na.com.br\n\nb.com.br\n".encode()
    assert ler_linhas("urls.csv", sem_id) == [("1", "a.com.br"), ("2", "b.com.br")]


def test_lote_mantem_uma_linha_por_linha_da_planilha(loja, tmp_path):
    planilha = f"id;url_bruta\n10;{loja}\n11;\n12;sem url\n".encode()
    linhas = ler_linhas("urls.csv", planilha)
    resultados = rodar([e for _, e in linhas], 2, False, lambda t: None, [i for i, _ in linhas])
    assert [(r.id, r.coleta.status) for r in resultados] == [("10", "ok"), ("11", "invalida"), ("12", "invalida")]
    salvar(resultados, tmp_path)
    tabela = pd.read_csv(tmp_path / "raiox.csv", sep=";", dtype=str)
    assert len(tabela) == len(linhas) and sorted(tabela["id"]) == ["10", "11", "12"]


def _raio(ident, prioridade, potencial=50, risco=10, status="ok", parceiro=""):
    return RaioX(entrada=ident, id=ident, mesmo_parceiro_que=parceiro,
                 coleta=Coleta(alvo=Alvo(entrada=ident), status=status, motivo="" if status == "ok" else "HTTP 403"),
                 avaliacao=Avaliacao(prioridade=prioridade, potencial=potencial, risco=risco))


def test_posicao_na_fila():
    lista = [_raio("1", "R"), _raio("2", "B"), _raio("3", "A", 60), _raio("4", "R", 0, 0, "bloqueada"),
             _raio("5", "A", 90), _raio("6", "A", 90, parceiro="5"), _raio("7", "D"), _raio("8", "C")]
    numerar(lista)
    assert {r.id: r.posicao_na_fila for r in lista} == {"5": 1, "6": 1, "3": 2, "2": 3, "8": 4, "7": 5, "1": 6, "4": 7}
    assert [r.id for r in ordenar(lista)] == ["5", "6", "3", "2", "8", "7", "1", "4"]


def test_linha_tem_o_formato_do_kit():
    r = _raio("7", "C", 80, 60)
    r.coleta.produtos_estimados, r.coleta.redes = 300, {"instagram": "https://instagram.com/x"}
    r.avaliacao.sinais = [Sinal(eixo="risco", descricao="Domínio novo", peso=20, evidencia="registrado há 40 dias", fonte="https://registro.br/x"),
                          Sinal(eixo="risco", descricao="Sem CNPJ no site", peso=15)]
    r.avaliacao.alertas_politica = [AlertaPolitica(categoria="suplemento", situacao="restrito", fonte="https://loja/p")]
    r.avaliacao.sinais.append(Sinal(eixo="risco", descricao="Política da Appmax pede análise, restrito: suplemento", peso=15))
    d = linha(r)
    assert d["alertas (com fonte)"].count("suplemento") == 1  # o sinal da política não repete o alerta
    for coluna in ("id", "status", "motivo", "potencial", "risco", "squad", "squad: justificativa", "posição na fila",
                   "alertas (com fonte)", "comercial: o que vende", "CS: quem vai cuidar", "suporte: pontos de atenção",
                   "risco: dá para confiar?"):
        assert coluna in d
    assert "Domínio novo: registrado há 40 dias [fonte: https://registro.br/x]" in d["alertas (com fonte)"]
    assert "[fonte: sem endereço registrado]" in d["alertas (com fonte)"] and "RESTRITO: suplemento" in d["alertas (com fonte)"]
    assert d["comercial: tamanho"] == "cerca de 300 produtos" and d["comercial: para quem"] == "não verificado"
    fora = linha(_raio("8", "R", 0, 0, "bloqueada"))
    assert fora["motivo"] == "HTTP 403" and fora["squad"] == "" and fora["comercial: o que vende"] == ""


def test_fit_por_produto():
    a, b, c, d = _raio("1", "A", 90), _raio("2", "B", 40), _raio("3", "A", 70), _raio("4", "D")
    a.avaliacao.fit = [Fit(produto="Antifraude Appmax", nota=60, porque="ticket alto", sinais=["preço R$ 400"])]
    b.avaliacao.fit = [Fit(produto="Antifraude Appmax", nota=85, porque="sinais de risco")]
    c.avaliacao.produtos = [Recomendacao(produto="Link de pagamentos", porque="vende no WhatsApp")]
    d.avaliacao.fit = [Fit(produto="Antifraude Appmax", nota=99)]
    numerar([a, b, c, d])
    linhas = fit_por_produto([a, b, c, d])
    antifraude = [l for l in linhas if l["produto"] == "Antifraude Appmax"]
    assert [(l["id"], l["nota de fit"]) for l in antifraude] == [("2", 85), ("1", 60)]  # D fica de fora
    assert antifraude[1]["sinais"] == "preço R$ 400"
    link = [l for l in linhas if l["produto"] == "Link de pagamentos"]
    assert link[0]["id"] == "3" and link[0]["como foi medido"] == "recomendado em 1º"
    vazios = [l for l in linhas if l["id"] == ""]
    assert vazios and all(l["por quê"].startswith("nenhum lead") for l in vazios)


def test_mesmo_parceiro_analisado_uma_vez(loja, monkeypatch):
    import scripts.lote as lote

    chamadas = []
    original = lote.analisar
    monkeypatch.setattr(lote, "analisar", lambda e, c=True: chamadas.append(e) or original(e, c))
    entradas = [f"{loja}/?utm_source=ig", "sem url", loja.upper()]
    resultados = rodar(entradas, 2, False, lambda t: None, ["7", "8", "9"])
    assert len(chamadas) == 2 and loja.upper() not in chamadas
    assert [(r.id, r.mesmo_parceiro_que) for r in resultados] == [("7", ""), ("8", ""), ("9", "7")]
    assert resultados[2].entrada == loja.upper() and resultados[2].posicao_na_fila == resultados[0].posicao_na_fila


def test_parceiro_achado_depois_da_coleta():
    site, perfil, outro = _raio("28", "A"), _raio("86", "A"), _raio("5", "B")
    site.coleta.chave_parceiro = perfil.coleta.chave_parceiro = "sallve.com.br"
    outro.coleta.chave_parceiro = "outra.com.br"
    marcar_parceiros([perfil, outro, site])
    assert (perfil.mesmo_parceiro_que, site.mesmo_parceiro_que, outro.mesmo_parceiro_que) == ("", "86", "")


def test_percepcao():
    com, sem, fora = _raio("1", "A"), _raio("2", "B"), _raio("3", "R", 0, 0, "bloqueada")
    com.enriquecimento.reputacao = Reputacao(
        verificada=True, nota=7.5, avaliacoes=320, respondidas_pct=92, temas_negativos=["atraso na entrega"],
        canais=[Canal(nome="Reclame Aqui", url="https://reclameaqui.com.br/x", nota=7.5, avaliacoes=320)],
        tendencia="melhorando", tendencia_base="nota de 6,8 (2025) para 7,5 (2026)",
        exemplos=[Exemplo(texto="Chegou rápido", sentimento="positivo", data="2026-11-02", url="https://reclameaqui.com.br/x/1")])
    com.coleta.avaliacao_no_site = AvaliacaoNoSite(nota=4.9, quantidade=1200, url="https://loja/avaliacoes")
    numerar([com, sem, fora])
    linhas = percepcao([com, sem, fora])
    assert [l["id"] for l in linhas] == ["1", "2"]  # não analisável fica de fora
    l = linhas[0]
    assert l["reputação"] == "verificada" and l["respondidas"] == "92%" and l["tendência"] == "melhorando"
    assert "https://reclameaqui.com.br/x" in l["onde falam (canais)"] and "[positivo, 2026-11-02] Chegou rápido" in l["exemplos"]
    assert "declarada pela própria loja" in l["nota exibida no site"]
    assert linhas[1]["reputação"] == "não verificado" and linhas[1]["tendência"] == "sem dados"


def test_tela_mostra_lentes_alertas_e_fit():
    from streamlit.testing.v1 import AppTest

    r = _raio("4", "C", 80, 60)
    r.avaliacao.sinais = [Sinal(eixo="risco", descricao="Domínio novo", peso=20, evidencia="40 dias", fonte="https://registro.br/x"),
                          Sinal(eixo="risco", descricao="Truque", peso=5, fonte="javascript:alert(1)")]
    r.avaliacao.divergencias = ["site diz CNPJ ativo; base pública diz baixado"]
    r.avaliacao.fit = [Fit(produto="Antifraude Appmax", nota=80, porque="risco", sinais=["domínio novo"])]
    r.enriquecimento.reputacao = Reputacao(verificada=True, nota=6.0, canais=[Canal(nome="Reclame Aqui", url="https://reclameaqui.com.br/x")])
    tela = AppTest.from_file("../ui/painel.py", default_timeout=30)
    tela.session_state["vivo"] = [r]
    tela.run()
    assert not tela.exception
    textos = " ".join(m.value for m in tela.markdown)
    assert "[fonte](https://registro.br/x)" in textos and "(javascript:" not in textos
    assert "[Reclame Aqui](https://reclameaqui.com.br/x)" in textos
    assert any("Fontes discordam" in w.value for w in tela.warning)
    assert {"Comercial", "CS", "Suporte", "Risco", "Fit (desafio 01)", "Percepção (desafio 02)"} <= {t.label for t in tela.tabs}


def test_lugar_na_fila_das_100():
    base = [_raio("1", "A", 90), _raio("2", "A", 50), _raio("3", "B"), _raio("4", "R", 0, 0, "bloqueada"), _raio("5", "A", 90, parceiro="1")]
    base[0].coleta.chave_parceiro = "loja.com.br"
    nova = _raio("V1", "A", 70)
    assert lugar_na_fila(nova, base) == {"posicao": 2, "de": 4, "mesmo_parceiro_que": "", "motivo": ""}
    assert lugar_na_fila(_raio("V2", "D"), base)["posicao"] == 4
    fora = lugar_na_fila(_raio("V3", "R", 0, 0, "quebrada"), base)
    assert fora["posicao"] is None and fora["motivo"].startswith("não analisável (quebrada)")
    repetida = _raio("V4", "A", 95)
    repetida.coleta.chave_parceiro = "loja.com.br"
    assert lugar_na_fila(repetida, base)["mesmo_parceiro_que"] == "1"


def test_modo_ao_vivo_na_tela(loja):
    from streamlit.testing.v1 import AppTest

    tela = AppTest.from_file("../ui/painel.py", default_timeout=60)
    tela.run()
    tela.text_area[0].input(f"{loja}\nsem url\nhttps://nao-existe.invalid")
    next(b for b in tela.button if b.label == "Tirar os raios-x").click()
    tela.run()
    assert not tela.exception
    vivo = tela.session_state["vivo"]
    assert [r.id for r in vivo] == ["V1", "V2", "V3"] and vivo[0].coleta.status == "ok"
    avisos = [i.value for i in tela.info]
    assert any("da fila das 100" in a or "não analisável" in a for a in avisos) and len(avisos) >= 3


def test_lote_analisa_o_topo_da_fila_primeiro(loja, monkeypatch, tmp_path):
    import json

    import scripts.lote as lote

    anterior = [{"entrada": "c.invalid", "coleta": {"status": "quebrada"}, "posicao_na_fila": 3},
                {"entrada": "b", "coleta": {"status": "ok"}, "posicao_na_fila": 2},
                {"entrada": "a", "coleta": {"status": "ok"}, "posicao_na_fila": 1}]
    (tmp_path / "raiox.json").write_text(json.dumps(anterior), encoding="utf-8")
    entradas = ["c.invalid", "nova", "b", "a"]
    ordem = ordem_da_fila_anterior(entradas, tmp_path / "raiox.json")
    assert [entradas[i] for i in ordem] == ["a", "b", "c.invalid", "nova"]
    assert ordem_da_fila_anterior(entradas, tmp_path / "nao-existe.json") is None
    chamadas = []
    monkeypatch.setattr(lote, "analisar", lambda e, c=True: chamadas.append(e) or analisar(e, c))
    resultados = rodar(entradas, 1, False, lambda t: None, None, ordem)
    assert chamadas == ["a", "b", "c.invalid", "nova"] and [r.entrada for r in resultados] == entradas


def test_tela_do_lote_mostra_a_empresa(loja):
    from streamlit.testing.v1 import AppTest

    a, b = _raio("1", "A", 90), _raio("2", "A", 90, parceiro="1")
    a.coleta.titulo = b.coleta.titulo = "Loja Boa"
    numerar([a, b])
    tela = AppTest.from_file("../ui/painel.py", default_timeout=30)
    tela.session_state["lote"] = [a, b]
    tela.run()
    assert not tela.exception
    tabela = tela.dataframe[0].value
    assert "id" not in tabela.columns and list(tabela.columns[:3]) == ["posição na fila", "empresa", "mesmo parceiro que"]
    assert list(tabela["empresa"]) == ["Loja Boa", "Loja Boa"] and list(tabela["mesmo parceiro que"]) == ["", "Loja Boa"]
    assert tela.get("arrow_vega_lite_chart") or tela.get("vega_lite_chart")
    assert list(linha(a))[:3] == ["posição na fila", "id", "loja"]


def test_aba_de_criterios_espelha_a_pontuacao():
    from pathlib import Path

    from streamlit.testing.v1 import AppTest
    from ui import criterios

    codigo = (Path(__file__).resolve().parent.parent / "app" / "inteligencia" / "pontuacao.py").read_text(encoding="utf-8")
    sumidos = [c for _, c, _, _ in criterios.CRITERIOS if c not in codigo]
    assert not sumidos, f"critérios que não existem mais em pontuacao.py: {sumidos}"
    a, b = _raio("1", "A", 90), _raio("2", "A", 90, parceiro="1")
    for r in (a, b):
        r.avaliacao.sinais = [Sinal(eixo="potencial", descricao="Plataforma de grande operação (VTEX)", peso=25, evidencia="código")]
    assert criterios.no_lote([a, b]) == [{"eixo": "potencial", "sinal": "Plataforma de grande operação", "pontos": "+25", "lojas": 1}]
    tela = AppTest.from_file("../ui/painel.py", default_timeout=30).run()
    assert not tela.exception and [t.label for t in tela.tabs] == ["Ao vivo", "Lote", "FAQ"]


def test_glossario_explica_toda_coluna(loja):
    from ui import glossario

    a = _raio("1", "A", 90)
    a.avaliacao.fit = [Fit(produto="Pagamentos", nota=80, porque="vende on-line")]
    colunas = set(linha(a)) | {k for x in fit_por_produto([a]) for k in x} | {k for x in percepcao([a]) for k in x}
    assert not colunas - glossario.TERMOS, f"colunas sem verbete no glossário: {colunas - glossario.TERMOS}"
    assert glossario.tabela(busca="BrasilAPI") and not glossario.tabela(busca="xyz-nada")


def test_raio_x_mostra_a_conta_da_nota():
    from streamlit.testing.v1 import AppTest
    from ui import criterios

    r = _raio("1", "B", 45, 20)
    r.avaliacao.confianca = 65
    r.avaliacao.sinais = [Sinal(eixo="potencial", descricao="Plataforma de grande operação (VTEX)", peso=25, evidencia="código"),
                          Sinal(eixo="risco", descricao="Site sem HTTPS", peso=15, evidencia="http://x"),
                          Sinal(eixo="risco", descricao="Empresa ativa há mais de 5 anos", peso=-10, evidencia="abertura")]
    assert criterios.conta(r, "potencial")["soma"] == 45 and criterios.conta(r, "risco")["soma"] == 20
    tela = AppTest.from_file("../ui/painel.py", default_timeout=30)
    tela.session_state["vivo"] = [r]
    tela.run()
    textos = " ".join(m.value for m in tela.markdown)
    assert not tela.exception
    assert ":green[**+25**] Plataforma de grande operação" in textos and ":green[**-10**] Empresa ativa" in textos
    assert ":red[**+15**] Site sem HTTPS" in textos and "**= 45**" in textos and "**= 20**" in textos
    assert "B: potencial 45 (abaixo de 55) e 65% verificado" in textos


def test_bloqueada_mostra_a_copia_do_wayback():
    from app.modelos import Checagem
    from app.relatorio import alertas, lente_comercial

    r = _raio("44", "R", 0, 0, "bloqueada")
    r.enriquecimento.checagens = [
        Checagem(fonte="Wayback Machine", resultado="consta", detalhe="primeira captura em 2010", url="https://web.archive.org/a"),
        Checagem(fonte="Wayback Machine (cópia arquivada)", detalhe="na cópia de 01/12/2026: vendia: Hardware", url="https://web.archive.org/b"),
        Checagem(fonte="Procon-SP (Evite esses sites)", resultado="consta", detalhe="na lista", url="https://procon.sp.gov.br")]
    assert lente_comercial(r)["comercial: o que vende"] == "na cópia de 01/12/2026: vendia: Hardware [fonte: https://web.archive.org/b]"
    assert alertas(r) == ["Procon-SP (Evite esses sites): consta: na lista [fonte: https://procon.sp.gov.br]"]
    assert linha(r)["comercial: o que vende"].endswith("[fonte: https://web.archive.org/b]") and linha(r)["comercial: para quem"] == ""


def test_aba_lote_abre_com_o_lote_salvo():
    from streamlit.testing.v1 import AppTest

    tela = AppTest.from_file("../ui/painel.py", default_timeout=60).run()
    assert not tela.exception
    if (Path(__file__).resolve().parent.parent / "saida" / "raiox.json").is_file():
        assert any("Mostrando o lote salvo" in i.value for i in tela.info)
        assert len(tela.dataframe[0].value) == 100


def test_pipeline_e_cache(loja):
    primeiro = analisar(loja)
    assert primeiro.coleta.status == "ok" and not primeiro.erros
    assert analisar(loja).gerado_em == primeiro.gerado_em


def test_lote_gera_evidencias(loja, tmp_path):
    entradas = [f"{loja}/bloqueada", loja, "https://nao-existe.invalid", "sem url", "https://wa.me/5551999999999"]
    resultados = rodar(entradas, 4, False, lambda t: None)
    # a primeira linha da loja não abriu, então a segunda foi analisada; as duas são o mesmo parceiro
    assert [r.coleta.status for r in resultados] == ["bloqueada", "ok", "quebrada", "invalida", "sem_site"]
    assert resultados[0].mesmo_parceiro_que == "2"
    salvar(resultados, tmp_path)
    tabela = pd.read_excel(tmp_path / "raiox.xlsx")
    assert len(tabela) == 5 and tabela.iloc[0]["prioridade"] == "A"
    assert list(tabela["posição na fila"]) == [1, 1, 2, 3, 4] and list(tabela["id"])[:2] == [2, 1]
    assert pd.ExcelFile(tmp_path / "raiox.xlsx").sheet_names == ["raio-x", "fit por produto", "percepção"]
    assert "Entradas analisadas: **5**" in (tmp_path / "evidencias.md").read_text(encoding="utf-8")


def test_api(loja):
    cliente = TestClient(app)
    assert cliente.get("/saude").json()["ok"]
    assert cliente.post("/analisar", json={"url": loja}).json()["avaliacao"]["segmento"] == "G"
    assert cliente.post("/analisar", json={"url": ""}).status_code == 422
