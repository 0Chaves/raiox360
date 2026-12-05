"""Guarda cada raio-x: serve de cache (retomar o lote) e de trilha de auditoria.

A resposta paga da busca de reputação fica numa tabela à parte (`buscas`), que não depende da versão do código.
"""
from datetime import datetime, timedelta

from sqlalchemy import String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from .config import DATABASE_URL


class Base(DeclarativeBase):
    pass


class Analise(Base):
    __tablename__ = "analises"
    chave: Mapped[str] = mapped_column(String(64), primary_key=True)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)
    entrada: Mapped[str] = mapped_column(Text)
    dados: Mapped[str] = mapped_column(Text)


class BuscaGuardada(Base):
    """Resposta paga de uma busca na web, guardada por consulta.

    A chave identifica a pergunta e não a versão do código: mexer no código não gasta a chave da IA de novo.
    """

    __tablename__ = "buscas"
    chave: Mapped[str] = mapped_column(String(64), primary_key=True)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)
    consulta: Mapped[str] = mapped_column(Text)
    dados: Mapped[str] = mapped_column(Text)


engine = create_engine(DATABASE_URL, connect_args={"timeout": 30} if DATABASE_URL.startswith("sqlite") else {})
Base.metadata.create_all(engine)


def guardar(chave: str, entrada: str, dados: str) -> None:
    with Session(engine) as sessao:
        sessao.merge(Analise(chave=chave, entrada=entrada, dados=dados, criado_em=datetime.now()))
        sessao.commit()


def buscar(chave: str) -> str | None:
    with Session(engine) as sessao:
        registro = sessao.get(Analise, chave)
        return registro.dados if registro else None


def recentes(limite: int = 200) -> list[str]:
    with Session(engine) as sessao:
        consulta = select(Analise).order_by(Analise.criado_em.desc()).limit(limite)
        return [r.dados for r in sessao.scalars(consulta)]


def guardar_busca(chave: str, consulta: str, dados: str) -> None:
    """Guarda (ou renova) a resposta de uma busca paga."""
    with Session(engine) as sessao:
        sessao.merge(BuscaGuardada(chave=chave, consulta=consulta, dados=dados, criado_em=datetime.now()))
        sessao.commit()


def buscar_busca(chave: str, validade_horas: float | None = None) -> str | None:
    """A resposta guardada de uma busca, ou None se não há ou se já passou da validade (None = sem prazo)."""
    with Session(engine) as sessao:
        registro = sessao.get(BuscaGuardada, chave)
        if registro is None:
            return None
        if validade_horas is not None and datetime.now() - registro.criado_em > timedelta(hours=validade_horas):
            return None
        return registro.dados
