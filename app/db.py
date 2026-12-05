"""Guarda cada raio-x: serve de cache (retomar o lote) e de trilha de auditoria."""
from datetime import datetime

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
