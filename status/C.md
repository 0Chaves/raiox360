# Status C · Alexandre

Atualizado: 05/12 13:58, lote final pronto (C4.1 e C4.2); falta a tag `entrega` (C4.3)
## Lote final (C4.1 e C4.2), 13:40 a 13:54

Rodado uma vez, nesta rede, com o cache ligado (sem 4G, como o Marks corrigiu). A cópia do lote anterior com IA
ficou em `saida_ia/` (12:06). A chave da Anthropic respondeu: 88 análises escritas pela IA.

- acesso: 66 ok, 20 bloqueada, 11 quebrada, 2 sem_site, 1 erro; zero erro interno; 34 s por linha em média
- prioridade: 47 A, 3 B, 12 C, 2 D, 36 R; squads das ok: 42 E, 17 G, 6 L, 1 D
- reputação verificada com fonte: **78** (eram 13); CNPJ confirmado na base pública: 52
- Procon-SP: os ids 91 a 96 constam; plataformas corrigidas: Colcci e Mundo Verde Linx, Lupo Shopify, Elgato Nuvemshop
- 19 lojas mudaram de prioridade, quase todas pela reputação nova (ex.: Americanas A → C, nota 5,4 no Reclame Aqui
  e relatos de não entrega; Granado A → D). Leroy Merlin (38) passou a "bloqueada".
- planilha: 100 linhas, 42 colunas. Vazias: "erros" (nenhuma loja teve erro) e "CS: oferecer depois" (campo do B).
- pedido do Marks feito: loja bloqueada mostra a cópia do Wayback em "comercial: o que vende", com o endereço;
  a data da primeira captura do Wayback não aparece mais como alerta (não pesa contra o lead).

**Daniel, para olhar:** algumas notas de reputação usam uma reclamação só como fonte de "% respondidas": Cacau Show
(46, "0% respondidas" de `.../titulo_nNS7...`), Rommanel (49) e Arezzo (17, nota 1,8, 0% respondidas). Isso muda a
prioridade delas (A → C).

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
- Lote com IA (11:24 a 11:31, 15 s por linha, zero erro interno): 65 ok, 21 bloqueada, 12 quebrada, 2 sem_site;
  42 A, 3 B, 6 C, 2 D, 47 R; texto da IA em 88 linhas; reputação verificada em 22 (20 buscas pagas + cache).
  Com reputação, 5 lojas foram para C (ids 2, 7, 13, 17, 20) e a KaBuM para D.
- Lote com IA 2 (11:36 a 11:43, com B2.5, B2.6 e B1.4): o lote agora analisa na ordem da fila do último lote
  (`ordem_da_fila_anterior`), para as 20 buscas pagas irem ao topo. 67 ok, 19 bloqueada, 11 quebrada, 2 sem_site,
  1 erro; 46 A, 3 B, 4 C, 47 R; reputação verificada em 13, todas analisáveis (12 das 44 A, antes 7 de 40); canais
  em 16, exemplos em 15; tendência: 3 estável, 1 piorando; 7 alertas de política (zona cinzenta).
- Metodologia atualizada com o B2.8 (hipóteses e origem, política, lentes, desafio 02, divergências, descartes)
  e com os números do lote com IA das 11:43. Seguem `[pendente]`: A2.9, A2.5 a A2.7, B2.2, B3.1, A3.4, B3.4.
  Marks: a sua parte em `docs/metodologia/A-fontes-e-coleta.md` ainda está no rascunho da manhã.
- Daniel: alerta de política duplicado corrigido (`relatorio.alerta_de_risco` pula o sinal "Política da Appmax",
  na planilha e na tela); planilha regenerada do raiox.json salvo, sem rede. Fila: mantive R depois de D, como no C1.4
  (D é decisão tomada; R ainda pede alguém olhar). `docs/DECISOES.md` ainda não está no repositório.
- Metodologia: entrou o A2.9 (limites e termos de cada fonte, Wayback, Procon-SP com 6 das 100 na lista, Safe
  Browsing, por que não acessamos Reclame Aqui e consumidor.gov.br direto, links de VPN).
- Ensaio do checkpoint (12:20): a tela sobe; uma URL nova ao vivo com IA (havaianas.com.br com utm) levou 55 s:
  Alpargatas, A, Enterprise, P81 R15, entraria na posição 19 de 65, fit Pagamentos 75. Mas a busca de reputação
  falhou de novo no teto: "a busca parou no limite de 8000 tokens antes de escrever o JSON".
- Pedido do Alexandre: na aba Lote da tela, a tabela mostra a empresa no lugar do id (e o parceiro pelo nome) e o
  gráfico potencial x risco mostra a empresa ao passar o mouse. Na planilha, o id fica (o kit pede) e a coluna
  "loja" vem logo depois dele.
Fazendo: C3.1 (checkpoint das 13:00: lote, uma URL ao vivo e metodologia).
Preciso de (de quem):
- **Daniel: a busca de reputação ainda para no teto de 8000 tokens** em loja nova (havaianas, 12:20). Na demo ao vivo
  isso vira "não verificado". Subir o padrão de `RAIOX_BUSCA_MAX_TOKENS` ou limitar o pensamento antes das 13:00?
- Daniel, sobre as 20 buscas pagas do lote: (1) foram para as primeiras linhas a terminar (ids 1 a 20), não para as
  melhores: só 7 das 40 lojas A ficaram com reputação; (2) 7 das 22 foram para linhas bloqueadas, que nem entram na
  fila; (3) as 65 que bateram no teto ganham o aviso "falha na busca...", e por isso o raio-x não vai ao cache: cada
  rodada chama a IA de novo nessas linhas. Sugestão: não buscar reputação de linha não analisável e não tratar o
  teto como falha passageira. Do meu lado, o lote já analisa primeiro o topo da fila anterior (resolve o item 1).
- Daniel: obrigado pelo B0.2/B1.1. Testado no Mac do Alexandre: IA e busca respondem (Insider: nota 8,7 no Reclame
  Aqui, 98,8% respondidas, 8 fontes). Canais, exemplos e tendência ainda vêm vazios (B2.5).
- Daniel (B2.5) e Marks (A2.4): `reputacao` (canais, exemplos, tendência) e `avaliacao_no_site` estão vazios
  nas 100; a aba "percepção" do desafio 02 depende deles.
- Daniel: estes campos chegam vazios à planilha: `comercial`, `oferecer_depois`, `pontos_de_atencao`,
  `alertas_politica`, `divergencias` e `fit`. As colunas já existem; é só preencher.
Mudei em arquivo compartilhado: nada.
