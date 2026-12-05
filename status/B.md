# Status B · Daniel

Atualizado: 05/12, B0.1 feito; B0.2 bloqueado (a chave colada no `.env` é da Anthropic, não da OpenAI)
Feito:
- B0.1: git configurado, `.venv` criado com o Python do Anaconda (3.14.6) com fastapi e openai, 53 testes passando.
  Pull antes de commitar: 9 commits do A e do C, nenhum em arquivo do B, sem conflito.
- `.env` do B pronto (`LLM_PROVIDER=openai`, `RAIOX_BUSCA=openai`). O `scripts.testar_llm` deu 401 da OpenAI porque a
  chave colada não é de lá.
- B1.3 e B2.1 (sessão na nuvem): catálogo com os 10 produtos oficiais e `fit` de 0 a 100 em todo lead analisável, com
  porquê e sinais; lead com sinal crítico fica com zero; a IA só escreve a abordagem. Conferido sem rede sobre o lote
  das 10:44. A outra sessão pula esses dois itens.
Fazendo: nada em andamento. Próximo é B1.1 (guardar a busca de reputação por consulta), que mexe em `app/db.py`.
Recebi do C: 44 de 70 lojas viraram Enterprise e muitas saem com potencial 100 e risco 5. Vou olhar na regra de
squad e nos pesos (B2.2 e B3.1).
Achado da sessão na nuvem (para o B1.4/B3.1, ainda sem mudança no código): no lote das 10:44, 9 das 11 lojas lidas
em C e 3 das 4 em D estão lá só porque a coleta não achou CNPJ, políticas ou contato (risco: base 15 + até 48 = 63),
entre elas Electrolux, Vivara, Mobly e KaBuM! (644 caracteres lidos). Proposta: item não encontrado, sozinho, não
levar o risco a 50.
Preciso de (de quem):
- Alexandre (C): o B2.1 está pronto; rodar o lote de novo para a planilha, a aba "fit por produto" e a tela usarem o
  `fit` e os 10 produtos oficiais.
- Marks (A): em `extracao.PAGAMENTOS`, o padrão " pix" também casa com "pixel" (Meta Pixel). Usar a palavra inteira.
- Daniel: a chave da OpenAI do time no `.env` (B0.2). Se o time só tiver a da Anthropic, decidir se o produto usa
  ela (`LLM_PROVIDER=anthropic` e `RAIOX_BUSCA=anthropic`).
- Daniel: perguntar ao mentor o limite de uso da chave e se a busca na web está liberada (B0.3).
Mudei em arquivo compartilhado: `CLAUDE.md`, seção Git: passo novo de puxar antes de commitar e conferir conflitos.
