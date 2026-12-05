"""De ponta a ponta: pipeline, lote, planilha e API."""
import pandas as pd
from fastapi.testclient import TestClient

from app.api import app
from app.entrada import ler_urls
from app.pipeline import analisar
from scripts.lote import rodar, salvar


def test_leitura_das_urls():
    assert ler_urls("a.csv", "nome;url\nA;htps://a.com.br\nB;@b\n".encode()) == ["htps://a.com.br", "@b"]
    assert ler_urls("a.txt", "url\nLoja, a melhor - a.com.br\n".encode()) == ["Loja, a melhor - a.com.br"]
    assert ler_urls("a.csv", "a.com.br\nb.com.br\n".encode("latin-1")) == ["a.com.br", "b.com.br"]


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
    assert "Entradas analisadas: **5**" in (tmp_path / "evidencias.md").read_text(encoding="utf-8")


def test_api(loja):
    cliente = TestClient(app)
    assert cliente.get("/saude").json()["ok"]
    assert cliente.post("/analisar", json={"url": loja}).json()["avaliacao"]["segmento"] == "G"
    assert cliente.post("/analisar", json={"url": ""}).status_code == 422
