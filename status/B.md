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
- B2.4 e CNPJ de filial (sessão na nuvem): todo sinal, inclusive os do fit, tem fonte; usa as evidências do A quando
  existirem. Filial parada não barra sozinha: a solução consulta a matriz (estabelecimento 0001).
Fazendo: nada em andamento. Próximo é B1.1 (guardar a busca de reputação por consulta), que mexe em `app/db.py`.
Recebi do C: 44 de 70 lojas viraram Enterprise e muitas saem com potencial 100 e risco 5. Vou olhar na regra de
squad e nos pesos (B2.2 e B3.1).
Sessão na nuvem, fora do checklist: item não encontrado, sozinho, não leva mais uma loja a C nem D; vai para "revisar à
mão" (4ed431c). Criada a regra de descobertas (`docs/descobertas.md`).
Sessão na nuvem: próximos B1.4 e B2.2. A outra sessão pula esses dois.
Preciso de (de quem):
- Alexandre (C): rodar o lote de novo, já com fonte em todo sinal, consulta de matriz, `fit` (10 produtos oficiais) e a
  regra nova de risco. 12 linhas saem de C ou D para R, e hoje a fila põe R depois de D: avaliar se continua assim.
- Marks (A): no A2.3, o B lê as evidências cujo `campo` começa com: plataforma, catalogo, preco, pagamento, marketing,
  rede, contato, desconto, cnpj. Sem evidência, o sinal aponta a página lida.
- Marks (A) e Alexandre (C): dar `git pull`, reler o `CLAUDE.md` (regra nova de descobertas) e conferir a própria seção
  de `docs/descobertas.md`.
- Marks (A): em `extracao.PAGAMENTOS`, o padrão " pix" também casa com "pixel" (Meta Pixel). Usar a palavra inteira.
- Daniel: a chave da OpenAI do time no `.env` (B0.2). Se o time só tiver a da Anthropic, decidir se o produto usa
  ela (`LLM_PROVIDER=anthropic` e `RAIOX_BUSCA=anthropic`).
- Daniel: perguntar ao mentor o limite de uso da chave e se a busca na web está liberada (B0.3).
Mudei em arquivo compartilhado: `CLAUDE.md`, seção Git (puxar antes de commitar e conferir conflitos) e seção nova
Descobertas; arquivo novo `docs/descobertas.md`; `app/modelos.py` ganhou `Enriquecimento.matriz` (padrão vazio).
