# Pitch: RaioX360 (10 minutos, com demo)

Todo número aqui foi conferido no lote final (`saida/raiox.json`, 05/12 13:54, tag `entrega`), no gabarito
(`python -m scripts.avaliar dados/gabarito.csv --lote saida/raiox.json`, sem rede) ou em `docs/descobertas.md`.
Confirmar com o mentor se as perguntas contam nos 10 minutos; se contarem, cortar o bloco 5 para 30 s.

| Tempo | Bloco | Quem fala | Na tela |
|---|---|---|---|
| 0:00 a 0:30 | 1. Colar as 3 URLs da banca e deixar rodando | Alexandre | aba **Ao vivo** |
| 0:30 a 1:15 | 2. O problema | Alexandre | — |
| 1:15 a 3:30 | 3. O caminho: hipóteses, fontes, critérios, limites (35 pontos) | Marks (coleta e fontes) e Daniel (notas) | `docs/METODOLOGIA.md` |
| 3:30 a 5:00 | 4. As 3 URLs da banca, com a conta da nota | Alexandre | Ao vivo → "Raio-x completo" |
| 5:00 a 6:15 | 5. Os dois desafios (25 pontos) | Daniel | abas Fit e Percepção do raio-x; planilha |
| 6:15 a 7:00 | 6. As 100 e dois roteamentos justificados | Daniel | aba **Lote** (matriz) e planilha |
| 7:00 a 10:00 | 7. Perguntas | todos | — |

## 1. Abertura (0:00 a 0:30) · Alexandre

> "Vocês nos deram 3 URLs. Elas já estão rodando, sem mexer no código, enquanto a gente conta como chegou aqui."

Colar as 3 na aba Ao vivo e apertar **Tirar os raios-x**. Cada uma leva uns 30 s (média de 34 s por linha no lote).

## 2. O problema (0:30 a 1:15) · Alexandre

> "A lista de leads chega suja e o time comercial perde tempo descobrindo o básico. Nas 100 do kit:"

- **18 entradas vieram corrigidas ou desembrulhadas**: maiúsculas, rastreio (utm, fbclid), embrulho do Google, encurtador.
- **5 parceiros aparecem duas vezes** (Sallve, Insider, KaBuM!, Netshoes, Petz). Analisamos uma vez só e marcamos a outra linha.
- **32 lojas não puderam ser lidas, e cada uma sai com o motivo**: 18 bloqueiam robôs, 11 estão quebradas (8 com domínio
  que não existe e 2 que hoje levam a site de outro dono), 2 perfis de Instagram sem bio legível e 1
  com certificado inválido.

> "E potencial alto não basta: uma loja grande e arriscada pode ser pior negócio que uma pequena e confiável. Por isso o
> RaioX360 dá duas notas, e não uma."

## 3. O caminho (1:15 a 3:30) · 35 pontos

### Marks · de onde vem cada dado (1:15 a 2:15)

- **Hipóteses** (H1 a H6 na metodologia). Exemplo: quem já vende em plataforma, anuncia e tem catálogo grande tende a
  ter mais volume. Outro: o que a loja deixa de mostrar (CNPJ, troca, contato) aumenta o risco, mas **não achar não
  prova que não existe**, então esses itens somam no máximo 25.
- **Fontes, com a confiança de cada uma:**
  - site da loja (até 5 páginas);
  - BrasilAPI (CNPJ, oficial);
  - RDAP (idade do domínio);
  - **Procon-SP**: a lista "Evite esses sites" achou **6 das 100** (ids 91 a 96), cada uma com a data de entrada na lista;
  - Wayback Machine;
  - busca na web para a reputação.
- **Limites que respeitamos:**
  - não contornamos CAPTCHA, login ou proteção contra robôs. Quando o Cloudflare passou a recusar o nosso IP, **não
    trocamos de rede**: aceitamos o 403;
  - Reclame Aqui e consumidor.gov.br não são acessados direto (proteção anti-robô e login gov.br): entram só pela busca;
  - Google Safe Browsing: a API gratuita é só para uso não comercial, então sai "não verificado", nunca "não consta".

### Daniel · como um sinal vira nota (2:15 a 3:30)

- **Duas notas de 0 a 100, calculadas por código, sem IA:**
  - **potencial**: começa em 20 e soma plataforma, catálogo, ticket, anúncios, porte e capital do CNPJ;
  - **risco**: começa em 15 e soma CNPJ parado, empresa ou domínio novos, falta de política ou contato, reputação ruim
    e política de produtos da Appmax. Empresa antiga e boa reputação descontam.
- **Prioridade**, na ordem da regra:
  1. sinal crítico → **D**;
  2. site não lido → **R** (revisar à mão);
  3. risco 50 ou mais → **C** se o potencial for alto, senão **D**;
  4. potencial 55 ou mais com 50% verificado → **A**; o resto → **B**.
  - Por isso **potencial baixo com risco baixo (B) vem antes de potencial alto com risco alto (C)**, como pede o desafio.
- **A IA escreve, não decide.** Ela redige as respostas e a abordagem; a letra da prioridade é do código.
- **Calibração:** um gabarito de **14 lojas**, julgadas pelo time só com os fatos lidos. No lote final:
  - prioridade **11 de 14** (79%);
  - squad 7 de 13;
  - produto 5 de 11.
  - Com isso mudamos um peso: domínio com mais de 5 anos desconta 10 no risco.

## 4. As 3 URLs da banca (3:30 a 5:00) · Alexandre

Para cada uma, abrir o "Raio-x completo" e mostrar, nesta ordem:

1. **Prioridade, squad, potencial, risco e % verificado** no topo.
2. **"Como a nota foi calculada"**: o ponto de partida e cada critério com os pontos. Exemplo real, Americanas:
   - potencial: 20 + 25 (VTEX) + 25 (5.000 produtos) + 18 (porte) + 12 (muitas avaliações) + 10 (capital) = 110,
     limitado a **100**;
   - risco: **75**, com reputação ruim (+25, nota 5,4 no Reclame Aqui) e relatos de não entrega (+20), cada um com o endereço;
   - resultado: **C, só com análise de risco**, mesmo com potencial máximo.
3. **As 4 perguntas** (vale a pena, quem cuida, o que dá trabalho, dá para confiar) e um alerta clicado até a fonte.

> "Nada aparece sem fonte: o que não deu para conferir sai 'não verificado'. Nas 100, nenhum alerta saiu sem endereço."

Se alguma das 3 vier bloqueada: "Bloqueada é resultado. Mostramos o motivo e, se houver, a última cópia no Wayback,
com a data, sem tocar no site."

## 5. Os dois desafios (5:00 a 6:15) · Daniel · 25 pontos

**Desafio 01, qual produto combina com cada lead.**
- Cada um dos 10 produtos do kit tem sinais observáveis com pontos; a nota de fit é a soma, então qualquer um refaz a conta.
- A planilha tem as duas visões: os 10 produtos de cada lead e, na aba "fit por produto", os 10 leads de cada produto.
- Exemplo, **Antifraude com IA**: Electrolux (fit 100), Terabyte (100) e Ri Happy (90). Os sinais são ticket alto
  (R$ 322, R$ 1.553, R$ 700) e ramo visado para fraude e revenda, cada um com a página em que foi lido.

**Desafio 02, o que os clientes sentem pela loja.**
- Reputação com fonte em **78 das 100 linhas**, com canais e exemplos datados com o endereço.
- Exemplo, **El Gato Store**:
  - nota 5,7 no Reclame Aqui, **piorando**: 6,7 → 5,8 → 5,7 em três períodos datados;
  - reclamam de atraso, qualidade e estorno não feito.
- A **tendência** só vale com dois pontos datados; senão, "sem dados" (49 das 73 lojas com reputação).
- **Opinião real ou falsa?** É verificado por código: nota quase perfeita, rajada de elogios, textos repetidos,
  reclamações sem resposta. É pista para olhar, não prova, e não muda a nota (6 lojas com alerta).

## 6. As 100 e dois roteamentos (6:15 a 7:00) · Daniel

Na aba Lote, a matriz potencial × risco. Nas 95 lojas sem repetição, entre as **63 lidas**:
- **45 A**, 3 B, 12 C, 2 D e 1 R;
- as outras 32 vão para "revisar à mão", com o motivo;
- squads: 42 Enterprise, 17 Growth, 6 Long tail e 1 Digital (contados nas 66 linhas lidas, com repetidos).

- **Roteamento claro: Alura → Digital.** O site vende curso, e-book, mentoria e acesso imediato, e a regra manda produto
  digital para o time Digital (lançamentos, recorrência, reembolso). Prioridade A: potencial 87, risco 15.
- **Roteamento entre dois: Zissou → Enterprise, quase Growth.**
  - Roda em Shopify, plataforma que sozinha diria Growth;
  - mas o CNPJ é de grande porte, com capital de R$ 38,7 milhões, e isso leva a Enterprise.
  - O time, no gabarito, tinha dito Growth: é um dos 6 squads em que a regra e as pessoas discordam, e mostramos isso.

## 7. Perguntas prováveis (7:00 a 10:00)

- **Por que esses pesos?**
  - Vieram das hipóteses (H1 a H6) e foram calibrados com 14 lojas julgadas pelo time: prioridade 11 de 14.
  - O gabarito só calibra, não entra na entrega: o raio-x sai da solução.
- **A IA inventa?** As notas são de regras com prova. Sem fonte, fica "não verificado". A IA não muda a prioridade, e
  canal ou exemplo só ficam se a busca leu aquela página.
- **Um site pode manipular a IA?** O texto do site entra como dado, nunca como instrução; prioridade e produtos são
  calculados por código.
- **E quando as fontes discordam?** Mostramos as duas versões, cada uma com o endereço: 13 lojas têm divergência, como
  nome do site × razão social ou CNPJ de filial × matriz.
- **E se o site bloquear?**
  - Sai "bloqueada", com o motivo. Na conferência do Marks (rodada anterior), 22 das 26 bloqueadas abriam num navegador
    comum e só recusavam robôs; vão para revisão humana.
  - Não contornamos. Em 6 delas mostramos a última cópia no Wayback, marcada como dado antigo.
- **Onde o método erra?**
  - Loja sem CNPJ legível na página cai em R mesmo sendo grande: KaBuM! ficou em R no gabarito por isso.
  - Muitas lojas lidas viram Enterprise (42 de 66).
  - Algumas notas de reputação se apoiam numa única página de reclamação (Cacau Show, Rommanel).
  - Está tudo na seção 4 da metodologia.
- **Quanto custa e quanto demora?** 34 s por linha em média; a busca paga fica guardada por 24 h e não é repetida.
- **Próximos passos:**
  - pedir ao parceiro que libere o robô da Appmax no onboarding;
  - CNPJ achado na busca e completado pela BrasilAPI;
  - sinais públicos de DNS e certificado;
  - squad com pesos e "oferecer depois" para a lente CS.

## Reserva (se a demo falhar)

- Raio-x das 100 já pronto na aba Lote e em `saida/raiox.xlsx`, com as abas "raio-x", "fit por produto" e "percepção".
- Lojas que valem como exemplo: Americanas (C com potencial 100), Alura (Digital), Zissou (entre dois squads),
  El Gato (percepção piorando), 123importados (na lista do Procon-SP).
- Capturas de tela e internet pelo celular: C3.4.
