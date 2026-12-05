# Critérios e desafios (Daniel, itens B2.8 e B3.4)

## Hipóteses de partida (são proposta: justificar, testar e ajustar)

1. Quem já vende em plataforma, anuncia e tem catálogo grande tende a ter mais volume.
2. O que a loja deixa de mostrar (CNPJ, política, contato) aumenta o risco.
3. Empresa e domínio novos aumentam o risco.
4. Potencial baixo com risco baixo vale mais que potencial alto com risco alto (enunciado do desafio).
5. Só elogio, ou reclamação sem resposta, pede atenção.

De onde vieram: as hipóteses 1 a 3 são do time, escritas antes do evento a partir do que se sabe de e-commerce (volume
aparece em plataforma, anúncio e catálogo; o que se esconde pesa contra; negócio novo é mais arriscado). A 4 é do
enunciado do desafio. A 5 vem do desafio 02 do kit (opinião real x falsa, págs. 8 e 9). Nenhuma foi provada: os pesos são
chute informado e a calibração com o gabarito ainda não foi feita (B3.1). Cada hipótese vira sinais com pontos nas
tabelas abaixo, e cada sinal leva a fonte que o prova.

## Sinais e pesos (conferido com `pontuacao.py` em 05/12 à tarde)

Potencial começa em 20: plataforma de grande operação +25, outra plataforma +10; catálogo de 30 / 200 / 1000
produtos +8 / +15 / +25; ticket a partir de R$ 150 / 500 +7 / +12; anúncios +8 por rede (até 16); redes sociais
+4 ou +8; pagamento on-line além de Pix e boleto +5; porte pequeno +8, demais +18; capital a partir de 100 mil /
1 milhão +5 / +10; 100 / 1000 avaliações +6 / +12.

Risco começa em 15: CNPJ não ativo +60 (barra); empresa com menos de 1 / 2 anos +20 / +8; ativa há mais de 5 anos
-10; sem CNPJ no site +20; MEI com catálogo enorme +8; domínio com menos de 6 meses / 1 ano +25 / +10, com mais de 5 anos -10; sem
privacidade +8; sem troca +10; sem contato +10; sem HTTPS +15; desconto a partir de 70% +15; política de produtos
(seção própria, abaixo); nota abaixo de 6 / 7,5 +25 / +10; boa e respondida -10; menos de 70%
respondidas +15; quase só elogio +10; relato de golpe, fraude ou não entrega +20.

Esse último não pesa quando a nota é 7,5 ou mais e não há menos de 70% das reclamações respondidas: o relato aparece no
raio-x, com o tema e a fonte, com zero ponto. Sem nota nenhuma, pesa.

Potencial e risco ficam entre 0 e 100 e são a base mais a soma dos pesos, então qualquer nota se refaz somando os
sinais do raio-x. Sem CNPJ conferido e com o site fora do ar (ou sem nenhum sinal) não há nota, e os dois ficam em 0: a base não pode parecer medição.
A confiança é o quanto foi verificado: site lido 40 (20 se a página veio quase vazia), CNPJ conferido 25, reputação
verificada 25, domínio consultado 10.

O que a leitura não achou (CNPJ, privacidade, troca, contato) soma no máximo 25; o excesso sai num sinal à parte,
então a conta continua fechando. Não achar não prova que não existe.

CNPJ de filial (ordem diferente de 0001) que não está ativa não barra sozinho: a solução consulta o estabelecimento
0001 na BrasilAPI. Matriz ativa: porte, capital e idade vêm dela, o risco ganha +10 e as duas situações aparecem em
divergências. Matriz também parada: +60 e barra. Sem resposta: +25 e revisão à mão.

Todo sinal que forma nota ou alerta leva a fonte: a evidência guardada pela coleta (endereço e trecho), ou a página
lida; BrasilAPI para dados do CNPJ; RDAP para o domínio; o endereço consultado para reputação; esta regra para o teto.
Vale também para cada sinal do fit.

## Prioridade e fila

Sinal que barra: D. Site não lido: R. Risco a partir de 50: C se potencial a partir de 55, senão D. Política de
produtos pedindo análise, com risco abaixo de 50: C. Risco abaixo
de 50 só por causa do teto dos itens não encontrados, ou com matriz de CNPJ por conferir: R, sem acusar e sem recomendar. Potencial a partir de 55: A se pelo menos 50% verificado, senão R. Demais: B se pelo menos 35% verificado, senão R.

## Política de produtos (B1.4)

Categorias e termos em `conhecimento/politica_appmax.json`, tirados do kit (págs. 23 e 24; a lista oficial é
exemplificativa). Cada alerta leva a categoria, a situação, o trecho e o endereço. O peso depende de onde o termo
aparece:

| Onde aparece | Categoria proibida | Categoria restrita ou zona cinzenta |
|---|---|---|
| Título do site ou atividade do CNPJ | proibido: barra (D) e fit zero | alerta, +15 e análise (C) |
| Descrição do site | zona cinzenta, +15 e análise (C) | alerta, +15 e análise (C) |
| Categorias ou produtos listados | zona cinzenta, +10 | alerta, +10 |
| Só no texto da página | zona cinzenta, a nota não muda | zona cinzenta, a nota não muda |

Os indícios de categorias e produtos somam no máximo 15.

- Termo inequívoco ("cassino on-line", "jogo do tigrinho", "cigarro eletrônico", "software pirata") vale a situação da
  categoria em qualquer lugar.
- Termo negado não conta: "sem anabolizantes", "livre de transgênicos", "não vendemos".
- "Farmácia" e "drogaria" só valem no título e no CNPJ: uma marca citar onde é vendida não faz dela uma farmácia.
- Joia banhada, folheada ou semijoia não é metal precioso: vira só aviso.
- Veículos: zona cinzenta, porque o kit os lista nos proibidos e nos restritos.
- Ticket elevado: preço típico a partir de R$ 5.000 é restrito. O corte é hipótese do time; o kit não dá número.
- A lista para operações internacionais não se aplica: as lojas da planilha são brasileiras.

## Squad (B2.2)

## Desafio 01: fit com o portfólio (B2.1)

### Resposta: quais leads têm mais fit com cada produto da Appmax, e por quê?

Lote final (`saida/raiox.json`, 05/12, 13:39 a 13:54); a aba FAQ da tela mostra o mesmo. Entre parênteses, o id da
planilha; * = loja em "revisar à mão". Ficam fora lojas não lidas, repetidas e prioridade D; empate segue a fila.

| Produto | Leads com mais fit (0 a 100) | O que o produto procura | Lojas com 25+ |
|---|---|---|---|
| Pagamentos (cartão, Pix e boleto) | Electrolux (7) 95 · HOPE (20) 95 · Cobasi (40) 85 | venda on-line, plataforma, porte e volume | 60 |
| Antifraude com IA | Electrolux (7) 100 · Terabyte (44) 100 · Ri Happy (51) 90 | compra de valor alto, produto visado, volume | 56 |
| Recuperação de carrinho abandonado | Electrolux (7) 100 · Not-Me (66) 100 · Muskinha (76) 100 | pixel de anúncio, loja on-line e WhatsApp | 58 |
| Recuperação de negados no cartão | Alura (58) 85 · Not-Me (66) 80 · Colombo (100) 80 | valor alto, cartão e parcelamento | 57 |
| Recuperação de Pix | Amaro (13) 95 · Probiótica (35) 95 · Maperia (78) 95 (5 empatados) | Pix, pixel de anúncio e venda on-line | 58 |
| Store Credits (cashback) | Ri Happy (51) 95 · Farm Rio (14) 95 · Sallve (28) 95 (14 empatados) | compra que se repete e desconto | 59 |
| Assinaturas | TAG Livros (62) 65 · Ri Happy (51) 35 · Cobasi (40) 35 | venda recorrente ou produto que se recompra | 25 |
| Recuperação de chargeback | Alura (58) 100 · Terabyte (44) 95 · Ri Happy (51) 90 | digital ou visado, valor alto, queixa de estorno | 53 |
| Checkout e link de pagamento | Liv Up (55) 55 · KaBuM! (3) 40* · Nerd Universe (68) 35 | rede social ou marketplace, sem plataforma, WhatsApp | 36 |
| Antecipação, split e Compra Protegida | Ri Happy (51) 90 · Colombo (100) 90 · Dafiti (12) 70 | vários recebedores, parcelamento, valor alto | 37 |

**Por quê:** cada produto tem sinais observáveis com pontos, somados por código; a IA só escreve a abordagem. Exemplo,
Terabyte em Antifraude = 100: preço típico de R$ 1.553 (+30), informática no CNPJ (+30), vende on-line (+15), cerca de
12,7 mil produtos (+15) e Mercado Pago no código (+10). Em Assinaturas só a TAG mostra assinatura; Checkout e link de
pagamento tem o topo mais fraco (55), com lojas sem plataforma identificada, que podem ter sistema próprio.

### Como a nota é feita

Cada produto tem uma lista de sinais observáveis, cada um com pontos e com a lógica que liga o sinal ao produto
(`conhecimento/produtos_appmax.json`). A nota é a soma dos pontos dos sinais que o lead tem, limitada a 0 e 100;
o raio-x mostra os sinais, os pontos e o porquê, então outra pessoa refaz a conta. A IA não muda nota nem ordem,
só escreve a abordagem. A recomendação são os até 3 primeiros com nota 25 ou mais. Lead com sinal crítico fica com
zero em todos ("não ofertar"). Linha sem loja analisável fica sem fit.

| Produto (kit, pág. 22) | Sinais e pontos |
|---|---|
| Pagamentos (cartão, Pix e boleto) | vende on-line +30 · usa plataforma de loja +20 · operação grande +15 · produto digital +15 · cita meio de pagamento +10 · 200+ produtos +10 · pixel de anúncio +10 · já cita a Appmax -30 |
| Antifraude com IA | ticket alto +30 · ramo visado +30 · vende on-line +15 · ticket médio +15 · operação grande +15 · produto digital +15 · cita meio de pagamento +10 |
| Recuperação de carrinho abandonado | pixel de anúncio +35 · vende on-line +20 · WhatsApp +15 · usa plataforma de loja +10 · 200+ produtos +10 · ticket alto +10 · produto digital +10 · ticket médio +5 |
| Recuperação de negados no cartão | ticket alto +30 · vende on-line +15 · ticket médio +15 · anuncia parcelamento +15 · sinal de assinatura +15 · cita meio de pagamento +10 · operação grande +10 · pixel de anúncio +10 · produto digital +10 |
| Recuperação de Pix | cita Pix +35 · pixel de anúncio +20 · vende on-line +15 · Pix a confirmar +15 · ticket baixo +15 · WhatsApp +15 · ticket médio +10 · produto digital +10 |
| Store Credits (cashback) | ramo de recompra +40 · desconto de 20%+ +20 · vende on-line +15 · 200+ produtos +10 · usa plataforma de loja +10 |
| Assinaturas | sinal de assinatura +60 · ramo de consumo +30 · produto digital +25 · vende on-line +5 |
| Recuperação de chargeback | produto digital +30 · ticket alto +25 · queixa de cobrança +25 · ramo visado +20 · sinal de assinatura +15 · vende on-line +10 · ticket médio +10 · operação grande +10 · cita meio de pagamento +5 |
| Checkout e link de pagamento | só rede social +55 · só marketplace +40 · sem plataforma +30 · WhatsApp +15 · empresa pequena +10 · produto digital +10 · vende on-line +10 |
| Antecipação, split e Compra Protegida | vários recebedores +35 · anuncia parcelamento +25 · ticket alto +20 · loja nova +20 · vende on-line +10 · empresa pequena +10 · produto digital +10 |

Como os sinais são observados:

- Ticket: preço típico das páginas lidas (alto a partir de R$ 300, médio de R$ 100 a 299, baixo abaixo disso).
- Ramo (recompra, consumo, visado para fraude): atividade do CNPJ (BrasilAPI), categorias lidas, título e descrição.
- Operação grande: VTEX ou Salesforce, porte "DEMAIS" com capital de R$ 10 milhões ou mais, ou 3.000+ produtos.
- Loja nova: empresa com menos de 2 anos (BrasilAPI) ou domínio com menos de 1 ano (RDAP).
- Pix só vale 35 pontos quando a palavra aparece no texto lido; marcado só no código, vale 15.
- Sem plataforma: só vale para site lido que não é produto digital nem operação com porte ("DEMAIS" ou 1.000+ produtos).

Limites: os pontos são hipótese do time, ainda sem calibração com o gabarito; o texto lido é cortado em 7.000
caracteres; sinal de texto (parcelamento, marketplace, assinatura) pode vir de rodapé ou menu; página montada em
JavaScript dá poucos sinais e notas baixas; reclamações só entram quando a busca de reputação funcionar.

## Lentes Comercial e Suporte (B2.3)

Escritas por regra, em `lentes.py`, sem IA. Cada frase vem de um dado lido (preço, catálogo, CNPJ, redes, reputação); o
que é leitura do dado e não medição diz "estimado" ou "inferido", e sem dado o campo fica vazio e a tela mostra "não
verificado".

- **Comercial:** o que vende (categorias e exemplos de produto, senão a atividade do CNPJ); para quem (do ticket, com o
  aviso "inferido", ou revenda quando o CNAE é de atacado); faixa de preço (mínimo, máximo e típico); tamanho (catálogo,
  porte, capital e ano do CNPJ); presença digital (redes, WhatsApp, pixels, nota exibida no site, plataforma).
- **Suporte (`pontos_de_atencao`):** integração (VTEX ou Salesforce pedem time especializado; plataformas prontas, só
  configuração; digital, migração e reembolso; sem plataforma, API); volume de pedidos estimado pelo catálogo (1.000+
  produtos) e pelo porte, sem dado real de pedidos; cliente final conforme ticket e produto digital; trocas e devoluções
  quando a política não foi achada; temas de reclamação da reputação; chargeback quando o risco é de 50 ou mais.
- Ticket: os mesmos cortes do fit (baixo abaixo de R$ 100, alto a partir de R$ 300, sobre o preço típico).

## Desafio 02: percepção dos usuários (B2.5 a B2.7)

### Resposta: que abordagem você usaria para medir a percepção dos usuários sobre um lead?

1. **Ouvir fora do site:** busca na web por Reclame Aqui, Google, redes sociais e consumidor.gov.br, sem contornar
   bloqueio nem login.
2. **Medir:** nota, volume, reclamações respondidas e resolvidas, temas de queixa e de elogio, trechos com data e
   endereço. Tendência só com dois períodos datados.
3. **Desconfiar:** sem fonte é "não verificado", nunca "boa". O código procura excesso de nota máxima, rajada de
   elogios, texto repetido e menos de 50% de reclamações respondidas.
4. **Decidir, por código:** a reputação soma ou tira risco (nota, % respondida, queixa de golpe ou de não entrega).

| Lead (lote final) | Nota (avaliações) | Respondidas / resolvidas | Queixas principais | Tendência |
|---|---|---|---|---|
| [Sallve (28)](https://www.reclameaqui.com.br/empresa/sallve/lista-reclamacoes/) | 8,8 (454) | 99% / 93,2% | reação na pele; atraso ou não entrega | sem dados |
| [Terabyte (44)](https://www.reclameaqui.com.br/empresa/terabyte-shop/) | 7,3 (1.879) | 99,4% / 81,1% | atraso; rastreio "entregue" sem receber | estável |
| [El Gato (64)](https://www.reclameaqui.com.br/empresa/el-gato-store/) | 5,7 (28) | 82,5% / 75% | atraso; qualidade e tamanho diferente | piorando (6,7, 5,8, 5,7) |

**No lote final:** 73 lojas com reputação verificada, sem as repetidas (78 das 100 linhas; 56 das 63 lojas lidas).
Tendência: 9 piorando, 2 melhorando, 13 estável e 49 sem dados. Opinião real x falsa: nenhuma disparou alerta de nota
máxima, só elogio, rajada ou texto repetido; 6 dispararam "reclamação sem resposta" (ids 17, 46, 67, 76, 79 e 80), 5
delas sem nota verificada, então é conferir à mão antes de usar. Cacau Show (46) e Rommanel (49) apoiam o número numa
reclamação só.

### Como é medido

Fonte única: a busca na web da Anthropic (até 4 consultas por loja), pedida por nome, site e CNPJ (`reputacao.py`). O
pedido manda confirmar que cada fonte fala desta loja e trata texto da web como dado. Resposta que não consultou
nenhuma página é descartada, e nota, avaliações, respondidas e temas são o que a busca achou, nunca preenchidos à mão. A
resposta paga fica guardada por 24 h (B1.1) e cada rodada faz no máximo 150 buscas (freio, não limite da chave).

- **Onde falam, do que reclamam e elogiam:** `canais` (nome, nota, avaliações, período, endereço), temas negativos e
  positivos, e até 4 exemplos curtos com data e endereço.
- **Prova:** canal e exemplo só ficam se o endereço é de uma página que a busca de fato leu; a IA não inventa prova.
- **Melhorando ou piorando:** a IA só propõe; o código aceita se há a base escrita (quais períodos ou números) e pelo
  menos dois pontos datados (exemplos com data ou canais com período). Senão a tendência é "sem dados".
- **Opinião real x falsa (B2.6), por código, nunca pela IA:** nota a partir de 9,8 de 10 (com menos de 10 avaliações é
  amostra pequena; com 10 ou mais, "raro"); 99% ou mais de avaliações positivas com 10 ou mais avaliações; 3 elogios
  datados em até 3 dias (rajada); exemplos com 85% ou mais de semelhança (texto repetido); menos de 50% das reclamações
  respondidas. Cada alerta traz o número. É pista para olhar à mão, não prova de fraude, e não muda a nota. Separadamente,
  "quase só elogio" (98%+ com 20+ avaliações) soma 10 no risco.
- **Fontes que discordam (B2.7), `divergencias.py`:** mostra as duas versões com o endereço de cada uma. Quatro
  conferências: CNPJ de filial parada x matriz; nota no site (de 5, dobrada) x fora (de 10), a partir de 2 pontos de
  diferença e só com reputação verificada; idade declarada ("desde 2005", "há 15 anos") x abertura do CNPJ (folga de 3
  anos) e registro do domínio (folga de 5); nome do site x razão social e nome fantasia. Não muda a nota.
- Limites: a nota que o site exibe é o que a loja declara, não fonte independente. No lote final os canais e exemplos
  vieram de respostas reais (das 56 lojas lidas e verificadas, 55 têm exemplo datado), mas são poucos por loja: os
  alertas de rajada e texto repetido têm pouco material. Idade e nome divergem por motivos comuns (marca antiga que
  mudou de CNPJ, razão social diferente da marca): 9 de 63 lojas lidas divergiram no nome, por isso o texto diz
  "conferir".

## Calibração com o gabarito (B3.1)

**No lote final (13:39 a 13:54):** segmento 7 de 13, prioridade 11 de 14, produto 5 de 11. O texto abaixo é da
calibração feita antes, sobre o lote das 11:43.

Gabarito: 14 lojas variadas do lote das 100 (`dados/gabarito.csv`), julgadas pelo Claude B só a partir dos fatos lidos e
do critério do kit, sem olhar o veredito da solução, e aprovadas pelo Daniel com um ajuste (Americanas, de C para A).
Não é verdade absoluta: são o julgamento de uma IA e de uma pessoa sobre 14 lojas, e serve para achar onde a regra erra.
`python -m scripts.avaliar dados/gabarito.csv --lote saida/raiox.json` compara sem rede e sem gastar a chave.

Resultado no lote salvo de 05/12: segmento 8 de 13, prioridade 9 de 14 (10 de 14 com a mudança abaixo, simulada sobre o
mesmo lote), produto 5 de 11.

- **Prioridade:** o erro principal vem da coleta, não do peso. Das 64 lojas lidas, 21 ficaram sem CNPJ lido (13 viram R, 3
  C, 3 B, 2 A) e das 43 com CNPJ, 42 saem A e 1 C. KaBuM!, Electrolux e Zissou, que o gabarito põe em A, ficam em R só
  porque o CNPJ não foi achado nas páginas lidas.
- **Squad:** VTEX leva a Enterprise e potencial a partir de 45 leva a Growth, o que põe lojas pequenas em Growth (Oli Cafés,
  Pipó) e uma de porte médio em Enterprise (Rennova). A regra de squad é o B2.2.
- **Produto:** lojas pequenas recebem carrinho abandonado e Pix, e o gabarito pede checkout e link de pagamento.
- **Mudança feita:** domínio registrado há mais de 5 anos soma -10 no risco, espelho de "empresa ativa há mais de 5 anos"
  e da hipótese 3. No lote muda uma loja (Amaro, de C para A). O efeito é pequeno porque só 5 das 64 lojas têm a idade do
  domínio lida (a consulta ao RDAP quase nunca responde), e a evidência é fraca.
- **Não mudamos:** o peso do CNPJ ausente. Afrouxar faria uma loja que esconde o CNPJ virar A; o certo é a coleta achá-lo.
  Também o desconto agressivo (+15): são 5 de 64 lojas, em época de promoção, sem dado para decidir.
- **Erro do gabarito, corrigido:** a Good Vibres foi julgada R porque os fatos vinham vazios; a descrição lida diz "sex shop", e a
  solução acertou ao mandar para análise (C, zona cinzenta de produto adulto). Com o OK do Daniel, a linha passou de R para C.

## O que testamos e descartamos

- Somar sem limite o que a coleta não achava: 12 das 15 linhas em C ou D do lote das 10:44 estavam lá só por isso,
  entre elas Electrolux, Vivara, Mobly e KaBuM!. Trocado pelo teto de 25 com envio para revisão à mão.
- Pesar toda queixa de não entrega como relato de golpe: no primeiro lote com IA, o sinal disparava em 15 das 22 linhas
  com reputação, e a KaBuM! saía D com nota 8,1 e 94,8% respondidas. Passou a pesar só quando a reputação não segura.
- Pesar igual a palavra achada em qualquer lugar da página: a Sallve virava "medicamentos" por citar farmácias onde é
  vendida, e pingente banhado a ouro virava metal precioso. Trocado pelo peso conforme o lugar, negação e atenuante.
- Tratar a divergência de nome (site x razão social) como alerta de risco: 9 das 66 lojas lidas divergiam e todas eram
  marca conhecida (FARM Rio, Arezzo, Sephora). Ficou como aviso com as duas versões, fora da nota.
- Deixar a IA dizer se a reputação melhora ou piora e se a opinião é falsa: sem base datada ela afirma sem prova. Ficou
  com regras de código e a IA só propõe a tendência, que o código confere.
- Rodar a busca de reputação nas 100 sem limite: cada busca gasta de 34 mil a 72 mil tokens de entrada e a chave é do
  time. Ficou o teto de 20 por rodada e o cache de 24 h.

## Onde a regra erra

- Sem evidência guardada pela coleta, a fonte de um sinal do site é a página lida, não o trecho exato.
- A conferência de matriz supõe que o estabelecimento 0001 é a matriz, o que é a regra, mas tem exceção.
- A política é busca de termos no que foi lido: não vê o que está em imagem, não abre toda página de produto e não
  confere a documentação de origem de joia ou arte.
- Loja que vende joia banhada e também ouro maciço pode ficar só com o aviso.
- O ticket vem do preço mediano das páginas lidas: loja com vitrine de itens baratos e produto principal caro erra a
  faixa, e o "para quem" é leitura do ticket, não pesquisa de público.
- O volume de pedidos é estimado pelo catálogo e pelo porte; não temos dado real de pedidos.
- Nota e comentários de fora dependem de a busca achar páginas do Reclame Aqui e afins; loja pouco citada sai "não
  verificada", que não quer dizer boa nem ruim.
- Item de menu citado no texto ("Medicamentos" numa pet shop) aparece como aviso e não muda a nota: quem decide é a
  pessoa.
