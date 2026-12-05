"""De ponta a ponta: pipeline, lote, planilha e API."""
import pandas as pd
from fastapi.testclient import TestClient

from app.api import app
from app.entrada import ler_linhas, ler_urls
from app.modelos import AlertaPolitica, Alvo, Avaliacao, Coleta, RaioX, Sinal
from app.pipeline import analisar
from app.relatorio import linha, numerar, ordenar
from scripts.lote import rodar, salvar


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
    d = linha(r)
    for coluna in ("id", "status", "motivo", "potencial", "risco", "squad", "squad: justificativa", "posição na fila",
                   "alertas (com fonte)", "comercial: o que vende", "CS: quem vai cuidar", "suporte: pontos de atenção",
                   "risco: dá para confiar?"):
        assert coluna in d
    assert "Domínio novo: registrado há 40 dias [fonte: https://registro.br/x]" in d["alertas (com fonte)"]
    assert "[fonte: sem endereço registrado]" in d["alertas (com fonte)"] and "RESTRITO: suplemento" in d["alertas (com fonte)"]
    assert d["comercial: tamanho"] == "cerca de 300 produtos" and d["comercial: para quem"] == "não verificado"
    fora = linha(_raio("8", "R", 0, 0, "bloqueada"))
    assert fora["motivo"] == "HTTP 403" and fora["squad"] == "" and fora["comercial: o que vende"] == ""


def test_pipeline_e_cache(loja):
    primeiro = analisar(loja)
    assert primeiro.coleta.status == "ok" and not primeiro.erros
    assert analisar(loja).gerado_em == primeiro.gerado_em


def test_lote_gera_evidencias(loja, tmp_path):
    entradas = [loja, "https://nao-existe.invalid", "sem url", "https://wa.me/5551999999999", f"{loja}/bloqueada"]
    resultados = rodar(entradas, 4, False, lambda t: None)
    assert [r.coleta.status for r in resultados] == ["ok", "quebrada", "invalida", "sem_site", "bloqueada"]
    salvar(resultados, tmp_path)
    tabela = pd.read_excel(tmp_path / "raiox.xlsx")
    assert len(tabela) == 5 and tabela.iloc[0]["prioridade"] == "A"
    assert list(tabela["posição na fila"]) == [1, 2, 3, 4, 5] and sorted(tabela["id"]) == [1, 2, 3, 4, 5]
    assert "Entradas analisadas: **5**" in (tmp_path / "evidencias.md").read_text(encoding="utf-8")


def test_api(loja):
    cliente = TestClient(app)
    assert cliente.get("/saude").json()["ok"]
    assert cliente.post("/analisar", json={"url": loja}).json()["avaliacao"]["segmento"] == "G"
    assert cliente.post("/analisar", json={"url": ""}).status_code == 422
