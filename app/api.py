"""API: python -m uvicorn app.api:app --reload  (Dono: Claude C)"""
import json

from fastapi import FastAPI
from pydantic import BaseModel, Field

from . import config, db
from .modelos import RaioX
from .pipeline import analisar

app = FastAPI(title="RaioX360")


class Pedido(BaseModel):
    url: str = Field(min_length=3, max_length=2000)
    usar_cache: bool = True


@app.get("/saude")
def saude():
    return {"ok": True, "ia": [p.nome for p in config.provedores_ativos()], "busca": config.BUSCA}


@app.post("/analisar")
def raio_x(pedido: Pedido) -> RaioX:
    return analisar(pedido.url, pedido.usar_cache)


@app.get("/analises")
def historico(limite: int = 50):
    return [json.loads(item) for item in db.recentes(limite)]
