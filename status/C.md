# Status C · Alexandre

Atualizado: 05/12, etapas 1 e 2 completas; C0.3 pendente
Feito:
- C0.2: planilha do kit (pág. 18) em `dados/urls.csv`: 100 linhas, colunas `id,url_bruta`, ids 1 a 100.
  O link de exportação pede login do Google; li pela conta do Alexandre.
- C0.1: testes passando (40) no Mac, Python 3.14; git configurado.
- C1.1: `app.entrada.ler_linhas` devolve (id, url_bruta) de toda linha, vazia inclusive (sai "inválida").
  O lote e a tela usam o id; a planilha de saída tem as colunas `id` e `url_bruta` (antes "entrada").
  `ler_urls` continua igual para quem já usa (scripts.coletar do A).
- C1.2: v1 do lote em `saida/` (sem IA, sem busca), 100 linhas, ids 1 a 100, 2 min, zero erro interno.
  - acesso: 70 ok, 19 bloqueada, 8 quebrada, 2 sem_site, 1 erro
  - prioridade: 46 A, 3 B, 11 C, 6 D, 34 R; segmentos das ok: 44 E, 18 G, 7 L, 1 D
  - CNPJ achado e confirmado: 45. Reputação verificada: 0 (busca desligada).
  - Para o B olhar: 44 de 70 lojas viraram Enterprise e muitas saem com potencial 100 e risco 5.
- C1.4: `posicao_na_fila` em `relatorio.numerar`: analisáveis (status ok) em A, B, C, D, R pelo índice; não
  analisáveis no fim, com o motivo; linha com `mesmo_parceiro_que` herda a posição do parceiro. Saída refeita:
  colunas "posição na fila", "id" e "mesmo parceiro que". Na segunda rodada: 68 ok, 21 bloqueada (sites oscilam).
- C2.1: planilha final (aba "raio-x"), uma linha por linha original: fila, id, url_bruta, status, motivo,
  notas, squad e justificativa, "alertas (com fonte)" e as quatro lentes (colunas "comercial:", "CS:",
  "suporte:", "risco:"). Lente comercial usa o campo do B; vazio, cai no que a coleta leu; sem dado, "não verificado".
  Lote refeito com o A1.2: 66 ok, 20 bloqueada, 11 quebrada, 2 sem_site, 1 erro.
- C2.2: aba "fit por produto" (`relatorio.fit_por_produto`): para cada produto do catálogo, até 10 leads que mais
  ganham, com o porquê. Usa a nota do `fit` (B2.1) quando existir; até lá, a ordem da recomendação (top 3). Fora:
  não analisáveis, prioridade D e repetidos (o mesmo site conta uma vez). Produto sem lead aparece com o aviso.
  Hoje 6 produtos ficam sem lead (Split, Cashback, Conta Max, Checkout, Internacional): só o fit do B vai mostrá-los.
  Lote refeito com o A1.2 completo: 67 ok, 19 bloqueada, 11 quebrada, 2 sem_site, 1 erro.
- C1.3: no lote, `chave_da_entrada` agrupa antes de analisar (analisa a primeira, as outras copiam); se a primeira
  não abriu, as outras são analisadas. Depois, `coleta.chave_parceiro` junta o perfil ao site. Nas 100: 5 grupos
  (sallve 28/86, insider 15/87, kabum 3/88, netshoes 11/90, petz 39/89); fila com 95 posições.
  Lote refeito: 68 ok, 18 bloqueada, 12 quebrada, 2 sem_site.
- C2.3: aba "percepção" (`relatorio.percepcao`), uma linha por loja analisada: reputação, nota, % respondidas e
  resolvidas, canais com endereço, do que reclamam e o que elogiam, tendência e base, exemplos com data e endereço,
  real ou falsa, e a nota exibida no próprio site à parte ("declarada pela própria loja").
  Hoje as 63 saem "não verificado": sem chave não há busca. Enche sozinha com o B2.5 e a chave.
- C2.4: tela de uma loja com abas Comercial, CS, Suporte, Risco, Fit (desafio 01), Percepção (desafio 02) e
  Evidências; alertas e canais com link para a fonte (só http/https; o resto vira texto); divergências em destaque;
  posição na fila e "mesmo parceiro" no topo. Testada com AppTest e com raios-x reais do lote.
- C2.5: aba "Ao vivo" (primeira da tela): cola até 10 entradas, barra de progresso, e para cada uma prioridade,
  squad, notas e "entraria na posição N de M da fila das 100" (`relatorio.lugar_na_fila`, contra saida/raiox.json),
  ou "não analisável: vai ao fim" com o motivo; avisa quando já é parceiro de uma linha da lista. Ensaio real sem IA:
  havaianas, @reserva, osklen e kabum em 4 s; @reserva = linha 16, kabum = linha 3.
- C2.6: rascunho de `docs/METODOLOGIA.md` para o checkpoint: hipóteses (H1 a H6), fontes e confiança, critérios
  (passos, notas, prioridade, squad, fila, desafios 01 e 02) e limites, com os números do lote das 11:21 (sem IA).
  O que falta de vocês está marcado `[pendente: item]`: A2.9 (limites e termos), A2.4 a A2.7, B2.2, B2.5 a B2.7,
  B3.1, A3.4 e B3.4. Quando fecharem esses itens, atualizem a sua parte em `docs/metodologia/` que eu junto.
  Lote refeito com o fit do B: 457 de 457 sinais com fonte; fit nas 66 analisadas; 44 A, 3 B, 2 C, 0 D, 51 R.
Fazendo: C3.1 (checkpoint das 13:00: lote, uma URL ao vivo e metodologia).
Preciso de (de quem):
- **Daniel: o time decidiu usar a chave da Anthropic** (`LLM_PROVIDER=anthropic`, `RAIOX_BUSCA=anthropic`).
  Testei no Mac do Alexandre com `scripts.testar_llm "Insider Store"`: a chave vale e o modelo `claude-haiku-5-5`
  existe. Dois problemas, nos seus arquivos:
  1. **IA dá 404 se o terminal tiver `ANTHROPIC_BASE_URL`** (o Claude Code define essa variável, sem `/v1`).
     `config._montar` lê `{NOME}_BASE_URL` e o `load_dotenv` não sobrescreve o que já existe. Sem a variável
     (`env -u ANTHROPIC_BASE_URL ...`) a IA responde OK. Sugestão: ler um nome próprio do projeto, como
     `RAIOX_ANTHROPIC_BASE_URL` (config.py é compartilhado).
  2. **Busca de reputação volta sem JSON** ("a resposta não trouxe JSON"): o haiku 5.5 pensa antes de responder,
     fez 4 buscas e parou em `stop_reason: max_tokens` (2000) sem escrever o texto. Conteúdo:
     thinking, server_tool_use x4, web_search_tool_result x4, thinking. Sugestão: subir `max_tokens`
     (8000?) em `reputacao._anthropic` ou limitar o thinking.
- Daniel (B2.5) e Marks (A2.4): `reputacao` (canais, exemplos, tendência) e `avaliacao_no_site` estão vazios
  nas 100; a aba "percepção" do desafio 02 depende deles.
- Daniel: estes campos chegam vazios à planilha: `comercial`, `oferecer_depois`, `pontos_de_atencao`,
  `alertas_politica`, `divergencias` e `fit`. As colunas já existem; é só preencher.
Mudei em arquivo compartilhado: nada.
