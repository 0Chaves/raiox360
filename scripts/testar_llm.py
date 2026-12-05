"""Depois de preencher o .env:  python -m scripts.testar_llm ["Nome de uma loja"]"""
import sys

from pydantic import BaseModel

from app import config, llm
from app.inteligencia.reputacao import contagem, limite_de_buscas, pesquisar, validade_horas


class Ping(BaseModel):
    ok: bool
    frase: str


def main() -> int:
    sys.stdout.reconfigure(errors="replace")
    falhas = 0
    ativos = config.provedores_ativos()
    if not ativos:
        print("Nenhuma IA no .env (LLM_PROVIDER=anthropic e ANTHROPIC_API_KEY). O sistema roda só com regras.")
        falhas = 1
    for p in ativos:
        print(f"== IA {p.nome} | {p.modelo}")
        try:
            print("  OK:", llm.estruturado(p, "Você é um teste.", "Responda ok=true e uma frase curta.", Ping).frase)
        except Exception as erro:
            falhas += 1
            print(f"  FALHOU: {type(erro).__name__}: {erro}")
            try:
                print("  Modelos que a chave enxerga:", ", ".join(llm.modelos(p)[:60]))
            except Exception as outro:
                print(f"  Também não listei os modelos: {outro}")
    print(f"== Busca de reputação: {config.BUSCA}")
    if config.BUSCA != "nenhuma":
        try:
            print(pesquisar(sys.argv[1] if len(sys.argv) > 1 else "Appmax", "", None).model_dump_json(indent=2))
        except Exception as erro:
            falhas += 1
            print(f"  FALHOU: {type(erro).__name__}: {erro}")
        c = contagem()
        print(f"  Busca paga: {c['chamadas']} (teto {limite_de_buscas() or 'sem limite'} por rodada) · do cache: {c['do_cache']} "
              f"(guardada por {validade_horas():g} h; RAIOX_BUSCA_VALIDADE_H=0 renova)")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
