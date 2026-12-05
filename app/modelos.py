"""CONTRATO entre os três módulos.

Regra do trio: avise antes de mudar, e só ACRESCENTE campos (sempre com valor padrão).
Fluxo: texto da planilha -> Alvo -> Coleta (A) -> Enriquecimento + Avaliacao (B) -> RaioX -> telas e lote (C).
"""
from typing import Literal

from pydantic import BaseModel, Field

Segmento = Literal["E", "G", "D", "L"]
NOMES_SEGMENTO = {"E": "Enterprise", "G": "Growth", "D": "Digital", "L": "Long tail"}
TipoEntrada = Literal["site", "rede_social", "agregador", "marketplace", "whatsapp", "invalida"]
StatusColeta = Literal["ok", "bloqueada", "quebrada", "sem_site", "invalida", "erro"]
# A = ir atrás | B = vale em escala | C = só com análise de risco | D = não prospectar | R = revisar à mão
Prioridade = Literal["A", "B", "C", "D", "R"]


class Alvo(BaseModel):
    """Resultado da limpeza do texto recebido."""

    entrada: str
    url: str = ""
    dominio: str = ""
    tipo: TipoEntrada = "invalida"
    rede: str = ""
    usuario: str = ""
    alternativas: list[str] = Field(default_factory=list)
    limpezas: list[str] = Field(default_factory=list)


class Coleta(BaseModel):
    """Tudo o que se extraiu da loja."""

    alvo: Alvo
    status: StatusColeta
    motivo: str = ""
    url_final: str = ""
    origem_do_site: str = ""
    titulo: str = ""
    descricao: str = ""
    texto: str = ""
    paginas: list[str] = Field(default_factory=list)
    plataforma: str = ""
    pagamentos: list[str] = Field(default_factory=list)
    marketing: list[str] = Field(default_factory=list)
    cnpjs: list[str] = Field(default_factory=list)
    emails: list[str] = Field(default_factory=list)
    telefones: list[str] = Field(default_factory=list)
    whatsapp: bool = False
    redes: dict[str, str] = Field(default_factory=dict)
    politicas: list[str] = Field(default_factory=list)
    produtos_estimados: int | None = None
    preco_mediano: float | None = None
    maior_desconto: int | None = None
    sinais_digitais: list[str] = Field(default_factory=list)
    avisos: list[str] = Field(default_factory=list)


class Empresa(BaseModel):
    cnpj: str
    razao_social: str = ""
    nome_fantasia: str = ""
    situacao: str = ""
    abertura: str = ""  # AAAA-MM-DD
    porte: str = ""
    mei: bool = False
    capital_social: float | None = None
    atividade: str = ""
    cidade: str = ""
    uf: str = ""
    fonte: str = ""


class Dominio(BaseModel):
    dominio: str
    registrado_em: str = ""
    idade_dias: int | None = None
    fonte: str = ""


class Reputacao(BaseModel):
    """Voz do cliente. verificada=False significa "não sabemos", nunca "está bom"."""

    verificada: bool = False
    nota: float | None = Field(default=None, ge=0, le=10)
    avaliacoes: int | None = None
    respondidas_pct: float | None = None
    resolvidas_pct: float | None = None
    positivas_pct: float | None = None
    temas_negativos: list[str] = Field(default_factory=list)
    temas_positivos: list[str] = Field(default_factory=list)
    resumo: str = ""
    fontes: list[str] = Field(default_factory=list)


class Enriquecimento(BaseModel):
    empresa: Empresa | None = None
    dominio: Dominio | None = None
    reputacao: Reputacao = Field(default_factory=Reputacao)
    avisos: list[str] = Field(default_factory=list)


class Sinal(BaseModel):
    eixo: Literal["potencial", "risco"]
    descricao: str
    peso: int
    evidencia: str = ""
    critico: bool = False


class Recomendacao(BaseModel):
    produto: str
    porque: str
    abordagem: str = ""


class Avaliacao(BaseModel):
    potencial: int = 0
    risco: int = 0
    confianca: int = 0  # % do raio-x que foi verificado
    prioridade: Prioridade = "R"
    segmento: Segmento = "L"
    segmento_motivo: str = ""
    resumo: str = ""
    voz_do_cliente: str = ""
    # as 4 perguntas do desafio
    vale_a_pena: str = ""
    quem_cuida: str = ""
    trabalho: str = ""
    confiavel: str = ""
    produtos: list[Recomendacao] = Field(default_factory=list)
    sinais: list[Sinal] = Field(default_factory=list)
    origem: str = "regras"  # "regras", "contingência" ou o provedor de IA


class RaioX(BaseModel):
    entrada: str
    coleta: Coleta
    enriquecimento: Enriquecimento = Field(default_factory=Enriquecimento)
    avaliacao: Avaliacao = Field(default_factory=Avaliacao)
    erros: list[str] = Field(default_factory=list)
    segundos: float = 0
    gerado_em: str = ""
