# Claude B: Inteligência

## Texto de partida (colar no seu Claude)

> Você é o Claude B (Inteligência) do time RaioX360. Leia CLAUDE.md, docs/DESAFIO.md, docs/PLANO.md e tarefas/B-inteligencia.md.
> Edite só os arquivos do seu papel. Siga as tarefas na ordem, com os testes passando, e faça commit e push a cada avanço.
> Registre o andamento em status/B.md. Nunca mostre nem grave a chave de API. Comece pela tarefa 1.

## Tarefas, em ordem

1. Ligar a IA: no `.env`, `LLM_PROVIDER` e a chave. Rodar `python -m scripts.testar_llm`. Se o modelo padrão não
   existir, o script lista os que a chave enxerga: ajustar `*_MODEL`. Configurar também a reserva, se houver.
2. Voz do cliente: `RAIOX_BUSCA=anthropic|openai|gemini` e `python -m scripts.testar_llm "Nome de loja conhecida"`.
   Abrir as fontes e conferir que são reais e daquela loja. Essas integrações só viram respostas simuladas até agora.
3. Exemplos da Appmax: colar em `conhecimento/exemplos.md` (fora do comentário) e ajustar
   `conhecimento/produtos_appmax.json` (nomes oficiais, segmentos, gatilhos). O catálogo atual veio do site público.
4. Gabarito: o time julga de 10 a 15 lojas em `dados/gabarito.csv` (`url;segmento;prioridade;produto`).
   Rodar `python -m scripts.avaliar dados/gabarito.csv` e ajustar limites e pesos em `pontuacao.py`.
5. Ler 10 raios-x inteiros: as quatro perguntas respondem de verdade? Alguma frase sem fato por trás?
6. Plano B sem chave de API (confirmar antes se a regra do evento permite): um provedor `claude_code` em `llm.py`
   que chama o Claude Code em modo não interativo (`claude -p`). Conferir as opções com `claude --help` e rodar sem
   ferramentas liberadas, porque o texto dos sites entra no pedido.
7. Plano B sem busca: `conhecimento/reputacao_manual.json`, por domínio, com nota, resumo e links consultados,
   lido em `reputacao.py`. Sem link, não conta como verificada.

## Pronto quando

- IA e busca funcionando (ou o plano B escolhido e escrito em `status/B.md`).
- Exemplos oficiais aplicados.
- Acerto medido no gabarito, para citar no pitch.
