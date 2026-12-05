"""Política de produtos da Appmax (kit, págs. 23 e 24): o que o lead mostra, com o trecho e o endereço. (Dono: Claude B)

Categorias e termos estão em conhecimento/politica_appmax.json. Na dúvida, zona cinzenta, com a evidência.
"""
import json
import re
from dataclasses import dataclass

from ..config import RAIZ
from ..modelos import AlertaPolitica, Coleta, Enriquecimento
from ..seguranca import mascarar_texto
from .provas import empresa_vigente, endereco_cnpj, prova

ARQUIVO = RAIZ / "conhecimento" / "politica_appmax.json"
# Quanto cada alerta vale conforme onde o termo apareceu: situação da categoria no kit ->
# (situação do alerta, peso no risco, barra, pede análise)
def _nivel(proibido, restrito, cinzenta):
    return {"proibido": proibido, "restrito": restrito, "zona cinzenta": cinzenta}


NUCLEO = _nivel(("proibido", 50, True, False), ("restrito", 15, False, True), ("zona cinzenta", 15, False, True))  # título e CNPJ
DECLARA = _nivel(("zona cinzenta", 15, False, True), ("restrito", 15, False, True), ("zona cinzenta", 15, False, True))  # descrição
OFERTA = _nivel(("zona cinzenta", 10, False, False), ("restrito", 10, False, False), ("zona cinzenta", 10, False, False))  # o que lista
MENCAO = _nivel(("zona cinzenta", 0, False, False), ("zona cinzenta", 0, False, False), ("zona cinzenta", 0, False, False))  # só citado


@dataclass
class Achado:
    alerta: AlertaPolitica
    peso: int
    barra: bool
    pede_analise: bool


def regras() -> dict:
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


def _procurar(padrao: str, texto: str, negacao: str) -> str:
    """O trecho em volta da primeira ocorrência que não está negada ("sem hormônios" não conta)."""
    for achado in re.finditer(padrao, texto, re.I) if padrao else ():
        if re.search(negacao, texto[max(0, achado.start() - 60):achado.start()], re.I):
            continue
        ini, fim = max(0, achado.start() - 40), min(len(texto), achado.end() + 40)
        return mascarar_texto(("…" if ini else "") + " ".join(texto[ini:fim].split()) + ("…" if fim < len(texto) else ""))
    return ""


def _campos(c: Coleta, e: Enriquecimento) -> list[tuple[dict, str, str, str]]:
    """(peso do lugar, onde, texto, endereço), do lugar mais forte para o mais fraco."""
    campos = []
    empresa = empresa_vigente(e)
    # Página de marketplace não fala do lead, e a de um endereço quebrado pode ser de outro dono.
    pagina = c.status in ("ok", "sem_site") and c.alvo.tipo != "marketplace"
    if pagina:
        campos.append((NUCLEO, "no título do site", c.titulo, prova(c)[0]))
    if empresa and empresa.atividade:
        campos.append((NUCLEO, "na atividade do CNPJ", empresa.atividade, endereco_cnpj(empresa.cnpj)))
    if pagina:
        campos += [(DECLARA, "na descrição do site", c.descricao, prova(c)[0]),
                   (OFERTA, "nas categorias", " | ".join(c.categorias), prova(c, "categoria")[0]),
                   (OFERTA, "nos produtos listados", " | ".join(c.produtos_amostra), prova(c, "produto")[0]),
                   (MENCAO, "no texto da página", c.texto, prova(c)[0])]
    return campos


def examinar(c: Coleta, e: Enriquecimento) -> list[Achado]:
    """No máximo um alerta por categoria, o do lugar mais forte."""
    politica, campos, achados = regras(), _campos(c, e), []

    def anotar(categoria, nivel, evidencia, fonte):
        situacao, peso, barra, pede = nivel
        alerta = AlertaPolitica(categoria=categoria, situacao=situacao, evidencia=evidencia, fonte=fonte)
        achados.append(Achado(alerta, peso, barra, pede))

    identidade = " . ".join(texto for lugar, _, texto, _ in campos if lugar in (NUCLEO, DECLARA))
    for regra in politica["categorias"]:
        # termo inequívoco vale em qualquer lugar; os de "nome" só no que a loja é (título e CNPJ)
        for chave in ("certo", "nome", "indicio"):
            onde_vale = [x for x in campos if chave != "nome" or x[0] is NUCLEO]
            visto = next(((NUCLEO if chave == "certo" else lugar, onde, trecho, url, texto) for lugar, onde, texto, url in onde_vale
                          if (trecho := _procurar(regra.get(chave, ""), texto, politica["negacao"]))), None)
            if visto:
                lugar, onde, trecho, url, texto = visto
                if chave == "indicio" and _procurar(regra.get("atenua", ""), f"{identidade} . {texto}", politica["negacao"]):
                    lugar = MENCAO  # a própria loja mostra que é fora da categoria (joia banhada não é metal precioso)
                anotar(regra["categoria"], lugar[regra["situacao"]], f'{onde}: "{trecho}"', url)
                break
    limite, preco = politica["preco_elevado"], c.preco_mediano or 0
    if preco >= limite and not any("ticket elevado" in a.alerta.categoria for a in achados):
        anotar("produtos de ticket elevado, como máquinas de grande porte", NUCLEO["restrito"],
               f"preço típico de R$ {preco:.0f} nas páginas lidas (o time trata R$ {limite} ou mais como elevado)", prova(c, "preco")[0])
    return achados
