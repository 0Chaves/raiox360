"""Sinais -> potencial, risco, segmento, prioridade e as 4 respostas, sem IA. (Dono: Claude B)

A prioridade é calculada aqui, por código. A IA explica, mas não a muda.
"""
import re
from datetime import date

from ..modelos import NOMES_SEGMENTO, Avaliacao, Coleta, Enriquecimento, Reputacao, Sinal
from . import politica
from .divergencias import divergencias
from .lentes import DIGITAIS, ENTERPRISE, PRONTAS, comercial, pontos_de_atencao
from .produtos import ANUNCIOS, calcular_fit, recomendar
from .provas import (endereco_cnpj, endereco_dominio, endereco_reputacao, empresa_vigente, filial_parada,
                     matriz_pendente, prova)

# O que a leitura não achou pode existir e ter escapado (rodapé ou menu em JavaScript): junto, não vira risco alto.
TETO_NAO_ACHADO = 25
DOMINIO_ANTIGO_ANOS, PESO_DOMINIO_ANTIGO = 5, -10  # espelha "empresa ativa há mais de 5 anos"; PESO 0 desliga (calibração B3.1)
CORTE = f"Itens não encontrados pesam no máximo {TETO_NAO_ACHADO} juntos"
REGRA = "regra do time: docs/metodologia/B-criterios-e-desafios.md"
# Política de produtos: o que pede uma pessoa, e quanto os indícios soltos (fora do título e do CNPJ) pesam juntos.
ANALISE = "Política da Appmax pede análise"
TETO_INDICIOS = 15
VEREDITOS = {"A": "Sim, priorizar.", "B": "Sim, em escala e com pouco esforço.", "C": "Só depois de uma análise de risco.",
             "D": "Não agora.", "R": "Ainda não dá para decidir: revisar à mão."}
QUEM = {"E": "Time Enterprise: executivo dedicado e especialista em integração.",
        "G": "Time Growth: prospecção ativa e acompanhamento para reter.",
        "D": "Time Digital: acompanhamento de lançamentos, recorrência e reembolso.",
        "L": "Onboarding automatizado (self-service), com atendimento em escala."}


def _anos(data: str) -> float | None:
    try:
        return (date.today() - date.fromisoformat(data[:10])).days / 365.25
    except ValueError:
        return None


def eh_digital(c: Coleta) -> bool:
    return c.plataforma in DIGITAIS or len(c.sinais_digitais) >= 2


def sinais(c: Coleta, e: Enriquecimento, achados: list[politica.Achado] | None = None) -> list[Sinal]:
    lista: list[Sinal] = []

    def anotar(eixo, descricao, peso, evidencia, critico=False, campo="", fonte=""):
        if not fonte:  # o endereço que a coleta guardou para esse dado; sem ele, a página lida
            fonte, trecho = prova(c, campo)
            if trecho:
                evidencia = f'{evidencia} · trecho: "{trecho[:120]}"'
        lista.append(Sinal(eixo=eixo, descricao=descricao, peso=peso, evidencia=evidencia, critico=critico, fonte=fonte))

    def pot(descricao, peso, evidencia="", **origem):
        anotar("potencial", descricao, peso, evidencia, **origem)

    def risco(descricao, peso, evidencia="", critico=False, **origem):
        anotar("risco", descricao, peso, evidencia, critico, **origem)

    nao_achados: list[int] = []

    def falta(descricao, peso, evidencia):  # item que a leitura não achou
        risco(descricao, peso, evidencia)
        nao_achados.append(peso)

    n = c.produtos_estimados or 0
    preco = c.preco_mediano or 0
    if c.plataforma in ENTERPRISE:
        pot(f"Plataforma de grande operação ({c.plataforma})", 25, "código da página", campo="plataforma")
    elif c.plataforma in PRONTAS:
        pot(f"Já vende em plataforma de e-commerce ({c.plataforma})", 10, "código da página", campo="plataforma")
    elif c.plataforma in DIGITAIS:
        pot(f"Já vende produto digital ({c.plataforma})", 10, "código da página", campo="plataforma")
    if n >= 30:
        pot("Catálogo grande" if n >= 1000 else "Catálogo médio" if n >= 200 else "Catálogo em formação",
            25 if n >= 1000 else 15 if n >= 200 else 8, f"cerca de {n} produtos no sitemap", campo="catalogo")
    if preco >= 150:
        pot("Ticket alto" if preco >= 500 else "Bom ticket", 12 if preco >= 500 else 7, f"preço típico R$ {preco:.0f}", campo="preco")
    if anuncios := sorted(ANUNCIOS & set(c.marketing)):
        pot("Investe em anúncios", min(8 * len(anuncios), 16), ", ".join(anuncios), campo="marketing")
    if c.redes:
        pot("Presença em várias redes" if len(c.redes) >= 3 else "Tem rede social", 8 if len(c.redes) >= 3 else 4, ", ".join(c.redes), campo="rede")
    if [p for p in c.pagamentos if p not in ("Pix", "Boleto")]:
        pot("Já usa meio de pagamento on-line", 5, ", ".join(c.pagamentos), campo="pagamento")

    # Página quase vazia (montada em JavaScript) não prova ausência de nada.
    legivel = c.status == "ok" and len(c.texto) >= 200 and c.alvo.tipo != "marketplace"
    if e.empresa:
        do_site, empresa = e.empresa, empresa_vigente(e)  # filial parada com matriz ativa: vale a matriz
        base, onde = endereco_cnpj(empresa.cnpj), endereco_cnpj(do_site.cnpj)
        lido = next((f" · CNPJ lido em {ev.url}" for ev in c.evidencias if ev.campo.lower().startswith("cnpj") and ev.url), "")
        if empresa.porte == "DEMAIS":
            pot("Empresa de médio ou grande porte", 18, empresa.fonte, fonte=base)
        elif "PEQUENO" in empresa.porte:
            pot("Empresa de pequeno porte", 8, empresa.fonte, fonte=base)
        if (empresa.capital_social or 0) >= 100_000:
            pot("Capital social relevante", 10 if empresa.capital_social >= 1_000_000 else 5,
                f"R$ {empresa.capital_social:,.0f}".replace(",", "."), fonte=base)
        if filial_parada(e):
            parada = f"CNPJ do site é de filial com situação {do_site.situacao}"
            if matriz_pendente(e):
                risco(f"{parada}; a matriz não foi conferida", 25, f"filial {do_site.cnpj}{lido}", fonte=onde)
            elif e.matriz.situacao == "ATIVA":
                risco(f"{parada}; a matriz está ATIVA", 10, f"filial {do_site.cnpj}: {onde} · matriz {e.matriz.cnpj}{lido}",
                      fonte=endereco_cnpj(e.matriz.cnpj))
            else:
                risco(f"{parada}, e a matriz está {e.matriz.situacao}", 60,
                      f"filial {do_site.cnpj} · matriz {e.matriz.cnpj}: {endereco_cnpj(e.matriz.cnpj)}{lido}", True, fonte=onde)
        elif do_site.situacao and do_site.situacao != "ATIVA":
            risco(f"CNPJ com situação {do_site.situacao}", 60, f"{do_site.fonte}{lido}", True, fonte=onde)
        anos = _anos(empresa.abertura)
        if anos is not None and anos < 2:
            risco("Empresa aberta há menos de 1 ano" if anos < 1 else "Empresa com menos de 2 anos", 20 if anos < 1 else 8,
                  f"abertura em {empresa.abertura}", fonte=base)
        elif anos is not None and anos >= 5 and empresa.situacao == "ATIVA":
            risco("Empresa ativa há mais de 5 anos", -10, f"abertura em {empresa.abertura}", fonte=base)
        if empresa.mei and n >= 1000:
            risco("MEI com catálogo muito grande: porte não combina", 8, empresa.fonte, fonte=base)
    elif legivel and not c.cnpjs:
        falta("Nenhum CNPJ nas páginas visitadas", 20, ", ".join(c.paginas[:3]))

    if e.dominio and e.dominio.idade_dias is not None and e.dominio.idade_dias < 365:
        novo = e.dominio.idade_dias < 180
        risco("Domínio com menos de 6 meses" if novo else "Domínio com menos de 1 ano", 25 if novo else 10, f"registrado em {e.dominio.registrado_em}",
              fonte=endereco_dominio(e.dominio.dominio))
    elif e.dominio and e.dominio.idade_dias is not None and e.dominio.idade_dias >= DOMINIO_ANTIGO_ANOS * 365 and PESO_DOMINIO_ANTIGO:
        risco(f"Domínio registrado há mais de {DOMINIO_ANTIGO_ANOS} anos", PESO_DOMINIO_ANTIGO, f"registrado em {e.dominio.registrado_em}",
              fonte=endereco_dominio(e.dominio.dominio))

    if legivel:
        if "privacidade" not in c.politicas:
            falta("Sem política de privacidade visível", 8, "links da página")
        if "troca e devolução" not in c.politicas:
            falta("Sem política de troca ou devolução visível", 10, "links da página")
        if not c.emails and not c.telefones:
            falta("Sem e-mail nem telefone: contato difícil", 10, "páginas visitadas")
    if (soma := sum(nao_achados)) > TETO_NAO_ACHADO:
        risco(f"{CORTE}: não achar na leitura não prova que não existe", TETO_NAO_ACHADO - soma,
              f"os itens não encontrados somariam {soma}", fonte=REGRA)
    if c.status == "ok" and c.url_final.startswith("http://"):
        risco("Site sem HTTPS", 15, c.url_final)
    if (c.maior_desconto or 0) >= 70:
        risco("Desconto agressivo", 15, f"{c.maior_desconto}% de desconto", campo="desconto")

    soltos = 0
    for achado in politica.examinar(c, e) if achados is None else achados:
        if not achado.peso:  # só citado no texto: fica nos alertas de política, para conferir, sem mexer na nota
            continue
        alerta = achado.alerta
        rotulo = ANALISE if achado.pede_analise else "Política da Appmax"
        risco(f"{rotulo}, {alerta.situacao}: {alerta.categoria}", achado.peso, alerta.evidencia, achado.barra, fonte=alerta.fonte)
        soltos += 0 if achado.barra or achado.pede_analise else achado.peso
    if soltos > TETO_INDICIOS:
        risco(f"Indícios soltos de política pesam no máximo {TETO_INDICIOS} juntos", TETO_INDICIOS - soltos,
              f"somariam {soltos}", fonte=REGRA)

    r = e.reputacao
    if r.verificada:
        fonte = endereco_reputacao(r)
        if r.nota is not None and r.nota < 7.5:
            risco("Reputação ruim" if r.nota < 6 else "Reputação regular", 25 if r.nota < 6 else 10, f"nota {r.nota:g}/10 · {fonte}", fonte=fonte)
        elif r.nota is not None and r.nota >= 8 and (r.respondidas_pct or 0) >= 80:
            risco("Boa reputação e reclamações respondidas", -10, f"nota {r.nota:g}/10 · {fonte}", fonte=fonte)
        if r.respondidas_pct is not None and r.respondidas_pct < 70:
            risco("Reclamações sem resposta", 15, f"só {r.respondidas_pct:.0f}% respondidas · {fonte}", fonte=fonte)
        if (r.positivas_pct or 0) >= 98 and (r.avaliacoes or 0) >= 20:
            risco("Quase só avaliação positiva: conferir se é espontânea", 10, f"{r.positivas_pct:.0f}% positivas · {fonte}", fonte=fonte)
        if tema := next((t for t in r.temas_negativos if re.search(r"golpe|fraude|n[ãa]o (entreg|receb)", t, re.I)), ""):
            # Quase toda loja grande tem queixa de entrega: com nota boa e reclamações respondidas, o relato aparece sem pesar.
            segura = r.nota is not None and r.nota >= 7.5 and (r.respondidas_pct is None or r.respondidas_pct >= 70)
            risco("Relatos de golpe ou de não entrega" + (" (não pesam: nota boa e reclamações respondidas)" if segura else ""),
                  0 if segura else 20, f'"{tema}" · {fonte}', fonte=fonte)
        if (r.avaliacoes or 0) >= 100:
            pot("Muitos clientes avaliando", 12 if r.avaliacoes >= 1000 else 6, f"{r.avaliacoes} avaliações", fonte=fonte)
    return lista


def confianca(c: Coleta, e: Enriquecimento) -> int:
    """Quanto do raio-x foi verificado."""
    site = (40 if len(c.texto) >= 200 else 20) if c.status == "ok" else 0
    return site + 25 * bool(e.empresa) + 25 * e.reputacao.verificada + 10 * bool(e.dominio)


def prioridade(potencial: int, risco: int, verificado: int, status: str, critico: bool, incompleto: bool = False,
               analise: bool = False) -> str:
    """Regra do desafio: potencial baixo com risco baixo (B) vale mais que potencial alto com risco alto (C)."""
    if critico:
        return "D"
    if status != "ok":
        return "R"
    if risco >= 50:
        return "C" if potencial >= 55 else "D"
    if analise:  # restrito ou zona cinzenta no que a loja diz vender: o kit exige análise antes
        return "C"
    if incompleto:  # só não é risco alto porque o que falta pode ter escapado: nem acusar, nem recomendar
        return "R"
    if potencial >= 55:
        return "A" if verificado >= 50 else "R"  # não existe "A" sem nenhuma verificação externa
    return "B" if verificado >= 35 else "R"  # página que não deu para ler não vira recomendação


def segmento(c: Coleta, e: Enriquecimento, potencial: int) -> tuple[str, str]:
    if eh_digital(c):
        return "D", "Vende produto digital: " + (c.plataforma if c.plataforma in DIGITAIS else ", ".join(c.sinais_digitais)) + "."
    motivos = []
    if c.plataforma in ENTERPRISE:
        motivos.append(f"usa {c.plataforma}")
    empresa = empresa_vigente(e)
    if empresa and empresa.porte == "DEMAIS" and (empresa.capital_social or 0) >= 1_000_000:
        motivos.append("empresa de grande porte")
    if (c.produtos_estimados or 0) >= 3000:
        motivos.append(f"cerca de {c.produtos_estimados} produtos")
    if motivos:
        return "E", "Operação grande: " + ", ".join(motivos) + "."
    if potencial >= 45 or (ANUNCIOS & set(c.marketing) and (c.produtos_estimados or 0) >= 30):
        return "G", "Já investe na venda on-line e ainda tem espaço para crescer."
    return "L", "Operação pequena e simples: ganha em volume, com entrada rápida."


def pendencia(e: Enriquecimento, lista: list[Sinal], risco: int) -> str:
    """O que impede um sim ou um não e pede uma pessoa. Vazio quando a regra consegue decidir."""
    if matriz_pendente(e):
        return "o CNPJ do site é de uma filial não ativa e a matriz não foi conferida"
    if any(s.descricao.startswith(ANALISE) for s in lista):
        return "o que a loja vende pede análise pela política da Appmax"
    corte = -sum(s.peso for s in lista if s.descricao.startswith(CORTE))
    return "faltam itens básicos nas páginas lidas" if risco < 50 <= risco + corte else ""


def veredito_confianca(risco: int, critico: bool, status: str, verificado: int = 100, pendente: str = "") -> str:
    if critico:
        return "Não."
    if status != "ok":
        return "Não dá para afirmar: a loja não pôde ser analisada."
    if pendente and risco < 50:
        return f"Não dá para afirmar: {pendente}; confirmar à mão."
    if verificado < 35 and risco < 50:
        return "Não dá para afirmar: quase nada pôde ser verificado."
    return "Não sem revisão." if risco >= 50 else "Com ressalvas." if risco >= 35 else "Sim, pelo que foi verificado."


def voz_do_cliente(r: Reputacao) -> str:
    if not r.verificada:
        return f"Não verificada. {r.resumo}".strip()
    partes = []
    if r.nota is not None:
        partes.append(f"nota {r.nota:g}/10" + (f" em {r.avaliacoes} avaliações" if r.avaliacoes else ""))
    if r.respondidas_pct is not None:
        partes.append(f"{r.respondidas_pct:.0f}% das reclamações respondidas")
    if r.resolvidas_pct is not None:
        partes.append(f"{r.resolvidas_pct:.0f}% resolvidas")
    if r.temas_negativos:
        partes.append("reclamam de " + ", ".join(t[:1].lower() + t[1:] for t in r.temas_negativos[:3]))
    return "; ".join(partes + ([r.resumo] if r.resumo else [])) or "Há fontes, mas sem números."


def _trabalho(c: Coleta, seg: str, risco: int, politica_a_conferir: bool = False) -> str:
    itens, nivel = [], 0
    if c.plataforma in ENTERPRISE:
        itens.append(f"integração com {c.plataforma} pede time especializado")
        nivel += 2
    elif c.plataforma in PRONTAS:
        itens.append(f"integração simples, a loja já usa {c.plataforma}")
    elif c.plataforma in DIGITAIS:
        itens.append(f"migrar ou conviver com {c.plataforma}")
        nivel += 1
    elif c.status == "ok":
        itens.append("plataforma não identificada, pode exigir integração por API")
        nivel += 1
    if seg == "E":
        itens.append("porte grande: personalização e retenção")
        nivel += 2
    if seg == "D":
        itens.append("acompanhamento próprio de produto digital")
        nivel += 1
    if (c.produtos_estimados or 0) >= 1000:
        itens.append("catálogo grande")
        nivel += 1
    if risco >= 50:
        itens.append("análise de risco antes de ativar")
        nivel += 1
    if politica_a_conferir:
        itens.append("conferir a política de produtos antes de ativar")
        nivel += 1
    if c.status != "ok":
        itens.append("sem acesso ao site, confirmar o endereço")
        nivel += 1
    return ("Alto: " if nivel >= 3 else "Médio: " if nivel else "Baixo: ") + "; ".join(itens) + "."


def avaliar_por_regras(c: Coleta, e: Enriquecimento) -> Avaliacao:
    achados = politica.examinar(c, e)
    lista = sinais(c, e, achados)
    # Sem site lido e sem nenhum sinal, não há nota: base 20/15 pareceria medição.
    sem_dados = not e.empresa and (c.status in ("invalida", "quebrada", "erro") or (c.status != "ok" and not lista))
    nota = lambda base, eixo: 0 if sem_dados else max(0, min(100, base + sum(s.peso for s in lista if s.eixo == eixo)))
    potencial, risco = nota(20, "potencial"), nota(15, "risco")
    critico = any(s.critico for s in lista)
    verificado = confianca(c, e)
    pendente = pendencia(e, lista, risco)
    analise = any(s.descricao.startswith(ANALISE) for s in lista)
    prio = prioridade(potencial, risco, verificado, c.status, critico, bool(pendente), analise)
    seg, motivo = segmento(c, e, potencial)
    principais = lambda eixo: [s.descricao.lower() for s in sorted(lista, key=lambda s: -s.peso) if s.eixo == eixo and s.peso > 0][:3]
    if c.status == "ok":
        vale = f"{VEREDITOS[prio]} Potencial {potencial}/100 e risco {risco}/100."
        if principais("potencial"):
            vale += " A favor: " + ", ".join(principais("potencial")) + "."
        confiavel = veredito_confianca(risco, critico, c.status, verificado, pendente)
        if principais("risco"):
            confiavel += " Pesa: " + ", ".join(principais("risco")) + "."
        if verificado < 65:
            confiavel += f" Pouca evidência externa: {verificado}% verificado."
    else:
        vale = f"{VEREDITOS[prio]} {c.motivo[:1].upper()}{c.motivo[1:]}."
        confiavel = veredito_confianca(risco, critico, c.status)
    empresa = empresa_vigente(e)
    atividade = (empresa.atividade if empresa else "") or c.descricao or c.titulo or "ramo não identificado"
    resumo = atividade.strip().rstrip(".") + "."
    if c.produtos_estimados:
        resumo += f" Cerca de {c.produtos_estimados} produtos."
    tem_oferta = c.status in ("ok", "sem_site") or (c.status == "bloqueada" and not sem_dados)
    fit = calcular_fit(c, e, lista, eh_digital(c)) if tem_oferta else []
    return Avaliacao(
        potencial=potencial, risco=risco, confianca=verificado, prioridade=prio, segmento=seg,
        segmento_motivo=motivo if not sem_dados else f"Sem dados: {NOMES_SEGMENTO[seg]} é só o padrão.",
        resumo=resumo, voz_do_cliente=voz_do_cliente(e.reputacao), vale_a_pena=vale,
        quem_cuida=QUEM[seg] if c.status == "ok" else "Ninguém ainda: primeiro confirmar o endereço e o acesso.",
        trabalho=_trabalho(c, seg, risco, any(x.peso for x in achados) and not critico), confiavel=confiavel,
        alertas_politica=[x.alerta for x in achados],
        produtos=recomendar(fit), fit=fit, sinais=lista, divergencias=divergencias(c, e),
        comercial=comercial(c, e), pontos_de_atencao=pontos_de_atencao(c, e, eh_digital(c), risco),
    )
