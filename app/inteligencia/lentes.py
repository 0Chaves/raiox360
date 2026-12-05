"""Lentes Comercial e Suporte, por regra e sem IA. (Dono: Claude B)

Cada frase vem de um dado lido (preço, catálogo, CNPJ, redes, reputação). O que é leitura do que o dado sugere, e não
medição, diz "estimado" ou "inferido". Sem dado, o campo fica vazio e a tela mostra "não verificado".
"""
from ..modelos import Coleta, Comercial, Enriquecimento
from .provas import empresa_vigente

ENTERPRISE = {"VTEX", "Salesforce Commerce Cloud"}
PRONTAS = {"Shopify", "Nuvemshop", "Tray", "Loja Integrada", "Wake", "Bagy", "WooCommerce", "Magento", "Yampi", "CartPanda", "Wix"}
DIGITAIS = {"Hotmart", "Kiwify", "Eduzz", "Monetizze", "Braip"}
TICKET_BAIXO, TICKET_ALTO = 100, 300  # em reais, sobre o preço típico (mediano) lido no site; os mesmos cortes do fit
CATALOGO_GRANDE = 1000


def _reais(v: float | None) -> str:
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") if v is not None else ""


def _porte(porte: str) -> str:
    porte = (porte or "").strip().lower()
    if porte == "demais":
        return "porte médio ou grande"
    return porte if porte.startswith(("empresa", "micro")) else f"porte {porte}" if porte else ""


def _juntar(partes: list[str], sep: str = "; ") -> str:
    return sep.join(p for p in partes if p)


def ticket(c: Coleta) -> str:
    """"baixo", "médio", "alto" ou "" quando o site não mostrou preço."""
    if not c.preco_mediano:
        return ""
    return "baixo" if c.preco_mediano < TICKET_BAIXO else "alto" if c.preco_mediano >= TICKET_ALTO else "médio"


def _volume_alto(c: Coleta, e: Enriquecimento) -> bool:
    empresa = e.empresa
    return (c.produtos_estimados or 0) >= CATALOGO_GRANDE or bool(empresa and empresa.porte.strip().lower() == "demais")


def comercial(c: Coleta, e: Enriquecimento) -> Comercial:
    if c.status != "ok":
        return Comercial()
    empresa = empresa_vigente(e)
    vende = ", ".join(c.categorias[:6])
    if vende and c.produtos_amostra:
        vende += " (ex.: " + ", ".join(c.produtos_amostra[:3]) + ")"
    vende = vende or (f"segundo o CNPJ: {empresa.atividade}" if empresa and empresa.atividade else "") or c.descricao[:200]

    faixa = ""
    if c.preco_minimo or c.preco_maximo:
        faixa = f"{_reais(c.preco_minimo)} a {_reais(c.preco_maximo)}"
    if c.preco_mediano:
        faixa = _juntar([faixa, f"típico {_reais(c.preco_mediano)} (ticket {ticket(c)})"])

    para_quem = ""
    atividade = (empresa.atividade if empresa else "").lower()
    if "atacado" in atividade:
        para_quem = "revenda e compra em volume (inferido do CNAE de atacado)"
    elif ticket(c):
        perfil = {"baixo": "compra por impulso e de repetição", "médio": "consumidor final de compra planejada",
                  "alto": "consumidor final que compara e pesquisa antes de comprar"}[ticket(c)]
        para_quem = f"{perfil} (inferido do preço típico, não verificado com a loja)"

    tamanho = _juntar([f"cerca de {c.produtos_estimados} produtos" if c.produtos_estimados else "",
                       _porte(empresa.porte) if empresa else "",
                       f"capital social {_reais(empresa.capital_social)}" if empresa and empresa.capital_social else "",
                       f"CNPJ aberto em {empresa.abertura[:4]}" if empresa and empresa.abertura else ""], ", ")
    if tamanho:
        tamanho += " (estimado por catálogo e CNPJ)"

    presenca = _juntar([
        "redes: " + ", ".join(c.redes) if c.redes else "",
        "WhatsApp no site" if c.whatsapp else "",
        "pixels e ferramentas: " + ", ".join(c.marketing) if c.marketing else "",
        f"nota {c.avaliacao_no_site.nota:g}/5 exibida no site" if c.avaliacao_no_site and c.avaliacao_no_site.nota else "",
        f"loja em {c.plataforma}" if c.plataforma else "",
    ])
    return Comercial(o_que_vende=vende, para_quem=para_quem, faixa_de_preco=faixa, tamanho_estimado=tamanho,
                     presenca_digital=presenca)


def _minuscula(t: str) -> str:
    return t[:1].lower() + t[1:]


def pontos_de_atencao(c: Coleta, e: Enriquecimento, digital: bool, risco: int) -> list[str]:
    """O que o Suporte precisa saber: integração, volume de pedidos, cliente final e dúvidas que vão chegar."""
    if c.status != "ok":
        return []
    p: list[str] = []
    if c.plataforma in ENTERPRISE:
        p.append(f"Integração: {c.plataforma} pede time especializado e prazo maior.")
    elif c.plataforma in PRONTAS:
        p.append(f"Integração: {c.plataforma} tem integração pronta; dúvidas de configuração do checkout.")
    elif c.plataforma in DIGITAIS:
        p.append(f"Integração: hoje vende por {c.plataforma}; migrar ou conviver dá dúvida de repasse e reembolso.")
    else:
        p.append("Integração: plataforma não identificada; pode exigir integração por API e acompanhamento técnico.")
    if _volume_alto(c, e):
        p.append("Volume de pedidos: estimado alto (catálogo grande ou porte grande); esperar fila de conciliação e contestação.")
    elif c.produtos_estimados:
        p.append(f"Volume de pedidos: estimado baixo a médio (cerca de {c.produtos_estimados} produtos); sem dado real de pedidos.")
    else:
        p.append("Volume de pedidos: não verificado (o site não mostrou o tamanho do catálogo).")
    nivel = ticket(c)
    if digital:
        p.append("Cliente final: compra produto digital; dúvidas de acesso após o pagamento, recorrência e reembolso.")
    elif nivel == "alto":
        p.append("Cliente final: ticket alto; dúvidas de segurança do pagamento, parcelamento e prazo de entrega.")
    elif nivel == "baixo":
        p.append("Cliente final: ticket baixo e compra recorrente; dúvidas de Pix, boleto e status do pedido.")
    elif nivel:
        p.append("Cliente final: consumidor final de ticket médio; dúvidas de forma de pagamento, entrega e troca.")
    if not any("troca" in x.lower() or "devolu" in x.lower() for x in c.politicas):
        p.append("Trocas e devoluções: política não encontrada no site; sem regra clara, reembolso e estorno viram chamado.")
    r = e.reputacao
    if r.verificada and r.temas_negativos:
        p.append("Clientes da loja reclamam de " + ", ".join(_minuscula(t) for t in r.temas_negativos[:3]) + ": o mesmo tema chegará ao nosso suporte.")
    if risco >= 50:
        p.append("Risco alto: esperar pedidos em análise e contestação (chargeback) nas primeiras semanas.")
    return p
