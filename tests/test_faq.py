from app.modelos import Alvo, Avaliacao, Coleta, Enriquecimento, Fit, RaioX, Reputacao
from ui import faq


def _lead(id, site, nota, prioridade="A", verificada=False):
    sinais = [f"+30 preço de R$ 900 <b> | x [fonte: https://{site}/p]", "+15 vende on-line [fonte: javascript:alert(1)]"]
    return RaioX(id=id, entrada=site, coleta=Coleta(alvo=Alvo(entrada=site, url=f"https://{site}", tipo="site"), url_final=f"https://www.{site}", status="ok"),
                 enriquecimento=Enriquecimento(reputacao=Reputacao(verificada=verificada, nota=8.4, avaliacoes=10, respondidas_pct=98,
                                                                   fontes=["https://reclameaqui.com.br/x"], temas_negativos=["atraso"])),
                 avaliacao=Avaliacao(prioridade=prioridade, fit=[Fit(produto="Antifraude com IA", nota=nota, sinais=sinais)]))


def test_faq_ordena_por_fit_marca_revisao_e_nao_deixa_texto_de_site_virar_codigo():
    lista = [_lead("1", "a.com.br", 40, verificada=True), _lead("2", "b.com.br", 90, "R"), _lead("3", "c.com.br", 90)]
    antifraude = next(x for x in faq.ranking(lista) if x["produto"] == "Antifraude com IA")
    assert [f.nota for _, f in antifraude["leads"]] == [90, 90, 40] and antifraude["empatados"] == 2 and antifraude["com_fit"] == 3
    tabela = faq.tabela_de_fit([antifraude])
    assert "b.com.br **90** \\*" in tabela and "<b>" not in tabela and "R\\$ 900" in tabela
    assert faq.link("fonte", "javascript:alert(1)") == "fonte"
    texto, origens = faq.sinal("+15 operação grande [fonte: https://a.com.br · https://b.com.br/x]")
    assert faq.com_fontes(texto, origens) == "+15 operação grande ([fonte 1](https://a.com.br), [fonte 2](https://b.com.br/x))"
    assert "](javascript" not in faq.com_fontes(*faq.sinal("+5 x [fonte: javascript:alert(1)]"))
    assert "| 8,4 (10) | 98% /" in faq.tabela_de_percepcao(faq.exemplos(lista))
    assert [faq.dominio(r) for r in faq.exemplos(lista)] == ["a.com.br"]
    assert "[a.com.br](https://reclameaqui.com.br/x)" in faq.tabela_de_percepcao(faq.exemplos(lista))


def test_faq_nao_mostra_frase_cortada():
    assert faq.frases_inteiras("Nota 6,7 e depois 5,7. Os períodos se sob") == "Nota 6,7 e depois 5,7."
    assert faq.frases_inteiras("Nota estável.") == "Nota estável." and faq.frases_inteiras("sem ponto") == "sem ponto…"


def test_faq_sem_leads_nao_quebra():
    assert faq.verificadas([]) == [] and all(not x["leads"] for x in faq.ranking([]))
    r = _lead("9", "d.com.br", 50, verificada=True)
    r.enriquecimento.reputacao.alertas_autenticidade = ["Reclamação sem resposta: só 0% foram respondidas."]
    r.enriquecimento.reputacao.nota, r.enriquecimento.reputacao.avaliacoes, r.enriquecimento.reputacao.tendencia = None, None, "piorando"
    assert "| não verificado | não verificado | Reclamação sem resposta" in faq.tabela_de_alertas([r])
    assert "nenhuma** loja" in faq.sobre_os_alertas([r])
    r.enriquecimento.reputacao.alertas_autenticidade.append("Texto repetido: 1 par(es) de exemplos quase idênticos.")
    assert faq.sobre_os_alertas([r]).endswith("d.com.br.")
    assert faq.tendencias([r]) == "1 piorando (d.com.br); 0 melhorando; 0 estável; 0 sem dados"
