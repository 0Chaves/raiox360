"""Quando duas fontes discordam, mostra as duas versões, cada uma com o endereço. (Dono: Claude B)

Divergência não acusa: diz o que não bate e onde olhar. Quatro conferências: CNPJ de filial x matriz, nota no site x fora,
idade declarada x CNPJ e domínio, nome do site x razão social.
"""
import re
from datetime import date

from ..modelos import Coleta, Enriquecimento
from .provas import empresa_vigente, endereco_cnpj, endereco_dominio, endereco_reputacao, filial_parada, prova

DIFERENCA_NOTA = 2.0  # pontos, na escala de 0 a 10
FOLGA_CNPJ_ANOS = 3  # o site diz "desde" um ano pelo menos 3 antes da abertura do CNPJ
FOLGA_DOMINIO_ANOS = 5
DESDE = re.compile(r"\bdesde\s+(?:o\s+ano\s+de\s+|de\s+)?((?:19|20)\d{2})\b")
ANOS_DE = re.compile(r"\b(?:h[áa]|mais de|com)\s+(\d{1,2})\s+anos\s+(?:de\s+|no\s+|na\s+|em\s+)?(?:mercado|hist[óo]ria|experi[êe]ncia|tradi[çc][ãa]o|exist[êe]ncia)")


def _norma(s: str) -> str:
    return "".join(ch for ch in s.casefold() if ch.isalnum())


def ano_declarado(texto: str, hoje: int | None = None) -> int | None:
    """O ano de início que o site diz ter ("desde 2005", "há 15 anos no mercado"); o mais antigo, ou None."""
    hoje = hoje or date.today().year
    t = texto.casefold()
    anos = [int(m) for m in DESDE.findall(t) if int(m) <= hoje]
    anos += [hoje - int(m) for m in ANOS_DE.findall(t) if 0 < int(m) <= 100]
    return min(anos) if anos else None


def _ano(data: str) -> int | None:
    try:
        return int(data[:4])
    except ValueError:
        return None


def _nome_do_site(c: Coleta) -> list[str]:
    marca = re.split(r"\s[|\-–—:]\s|[|:]", c.titulo)[0] if c.titulo else ""
    dominio = (c.alvo.dominio or "").removeprefix("www.").split(".")[0]
    return [n for n in (_norma(marca), _norma(dominio)) if len(n) >= 4]


def _casa(candidatos: list[str], *nomes: str) -> bool:
    alvos = [_norma(n) for n in nomes if n]
    palavras = [_norma(p) for n in nomes for p in n.split() if len(_norma(p)) >= 4]
    return any(c in a or a and a in c for c in candidatos for a in alvos) or any(p in c for c in candidatos for p in palavras)


def divergencias(c: Coleta, e: Enriquecimento) -> list[str]:
    saida: list[str] = []
    if filial_parada(e) and e.matriz and e.matriz.situacao == "ATIVA":
        saida.append(f"CNPJ: o do site ({e.empresa.cnpj}) é de uma filial com situação {e.empresa.situacao}, em {endereco_cnpj(e.empresa.cnpj)}; "
                     f"a matriz ({e.matriz.cnpj}) está ATIVA, em {endereco_cnpj(e.matriz.cnpj)}.")

    no_site, fora = c.avaliacao_no_site, e.reputacao
    if no_site and no_site.nota is not None and fora.verificada and fora.nota is not None:
        declarada = no_site.nota * 2
        if abs(declarada - fora.nota) >= DIFERENCA_NOTA:
            saida.append(f"Nota: o site mostra {no_site.nota:g}/5 ({declarada:g}/10), em {no_site.url or prova(c)[0]}; "
                         f"fora dele a nota é {fora.nota:g}/10, em {endereco_reputacao(fora)}.")

    ano = ano_declarado(c.texto) if c.status == "ok" else None
    empresa = empresa_vigente(e)
    if ano:
        aberto = _ano(empresa.abertura) if empresa else None
        if aberto and ano + FOLGA_CNPJ_ANOS <= aberto:
            saida.append(f"Idade: o site diz existir desde {ano}, em {prova(c)[0]}; o CNPJ foi aberto em {empresa.abertura}, em {endereco_cnpj(empresa.cnpj)}. "
                         "Pode ser marca antiga que mudou de CNPJ: conferir.")
        registrado = _ano(e.dominio.registrado_em) if e.dominio else None
        if registrado and ano + FOLGA_DOMINIO_ANOS <= registrado:
            saida.append(f"Idade: o site diz existir desde {ano}, em {prova(c)[0]}; o domínio foi registrado em {e.dominio.registrado_em[:10]}, "
                         f"em {endereco_dominio(e.dominio.dominio)}. Pode ser que o site novo seja de uma marca antiga: conferir.")

    if empresa and c.status == "ok" and (empresa.razao_social or empresa.nome_fantasia):
        candidatos = _nome_do_site(c)
        if candidatos and not _casa(candidatos, empresa.razao_social, empresa.nome_fantasia):
            saida.append(f"Nome: o site se apresenta como \"{c.titulo[:60] or c.alvo.dominio}\", em {prova(c)[0]}; o CNPJ é de "
                         f"\"{empresa.nome_fantasia or empresa.razao_social}\" ({empresa.razao_social}), em {endereco_cnpj(empresa.cnpj)}. "
                         "Pode ser só nome de marca diferente da razão social: conferir.")
    return saida
