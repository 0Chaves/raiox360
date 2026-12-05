# Status B · Daniel

Atualizado: 05/12, B0.1 feito; B0.2 bloqueado (a chave colada no `.env` é da Anthropic, não da OpenAI)
Feito:
- B0.1: git configurado, `.venv` criado com o Python do Anaconda (3.14.6) com fastapi e openai, 53 testes passando.
  Pull antes de commitar: 9 commits do A e do C, nenhum em arquivo do B, sem conflito.
- `.env` do B pronto (`LLM_PROVIDER=openai`, `RAIOX_BUSCA=openai`). O `scripts.testar_llm` deu 401 da OpenAI porque a
  chave colada não é de lá.
Fazendo: nada em andamento. Próximo é B1.1 (guardar a busca de reputação por consulta), que mexe em `app/db.py`.
Recebi do C: 44 de 70 lojas viraram Enterprise e muitas saem com potencial 100 e risco 5. Vou olhar na regra de
squad e nos pesos (B2.2 e B3.1).
Sessão na nuvem: fazendo B2.1 e o catálogo do B1.3 (`conhecimento/`, `produtos.py`, o `fit` em `pontuacao.py` e
testes). A outra sessão segue em ordem crescente e pula esses dois.
Preciso de (de quem):
- Daniel: a chave da OpenAI do time no `.env` (B0.2). Se o time só tiver a da Anthropic, decidir se o produto usa
  ela (`LLM_PROVIDER=anthropic` e `RAIOX_BUSCA=anthropic`).
- Daniel: perguntar ao mentor o limite de uso da chave e se a busca na web está liberada (B0.3).
Mudei em arquivo compartilhado: `CLAUDE.md`, seção Git: passo novo de puxar antes de commitar e conferir conflitos.
