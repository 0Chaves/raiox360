# Metodologia do RaioX360 (vale 35 pontos)

**Rascunho para o checkpoint das 13:00 (C2.6, atualizado com o B2.8 e o A2.9).** Junta as partes do Marks
([A-fontes-e-coleta.md](metodologia/A-fontes-e-coleta.md)) e do Daniel
([B-criterios-e-desafios.md](metodologia/B-criterios-e-desafios.md)) com o que o código faz hoje. Os números são do
lote das 100 rodado às 11:43, **com a IA e a busca de reputação da Anthropic**. O que ainda não existe aparece como
`[pendente]`.

**Em uma frase:** a solução recebe a linha suja da planilha, descobre onde está a loja, lê o que ela mostra, confere
em bases públicas e transforma cada observação em um sinal com peso e fonte. As notas, o squad, a prioridade, o fit e
os alertas saem de regras escritas em código. A IA escreve a explicação e busca a reputação na web; ela não muda nota,
prioridade nem ordem de produtos.

## 1. Hipóteses: o que separa um lead bom de um ruim

| # | Hipótese | De onde veio | Como aparece na solução |
|---|---|---|---|
| H1 | Quem já vende em plataforma, anuncia e tem catálogo grande tende a ter mais volume | do time, antes do evento, pelo que se sabe de e-commerce | sinais de potencial: plataforma, pixels de anúncio, catálogo, ticket, porte e capital |
| H2 | O que a loja deixa de mostrar (CNPJ, política de troca, contato) aumenta o risco | do time: CNPJ e política de troca são obrigação de quem vende on-line | sinais de risco, com teto (H2a) |
| H2a | Não achar não prova que não existe | testamos e corrigimos (seção 4) | o que a leitura não achou soma no máximo 25 de risco e, sozinho, manda para "revisar à mão" |
| H3 | Empresa e domínio novos aumentam o risco | do time | idade da empresa (BrasilAPI) e do domínio (RDAP) |
| H4 | Potencial baixo com risco baixo vale mais que potencial alto com risco alto | enunciado do desafio | a prioridade B (vale em escala) vem antes da C (só com análise de risco) |
| H5 | Só elogio, ou reclamação sem resposta, pede atenção | desafio 02 do kit (págs. 8 e 9) | alertas de autenticidade por código e sinais de reputação |
| H6 | Uma loja com vários endereços na lista é um parceiro só | as 100 do kit têm repetidos | chave do parceiro: analisa uma vez e marca as outras linhas |

Nenhuma hipótese foi provada: os pesos são um chute informado do time, e a calibração com gabarito ainda não foi feita
`[pendente: B3.1]`. Cada hipótese vira sinais com pontos, e cada sinal leva a fonte que o prova.

## 2. Fontes: onde buscamos cada informação e quanto confiamos

| Fonte | O que dá | Confiança | Limites que respeitamos |
|---|---|---|---|
| Site da loja | oferta, categorias, preços, plataforma, meios de pagamento, pixels, políticas, contatos, CNPJ | média: é a loja falando de si | até 5 páginas por loja, tempo limite por acesso, sem login, sem contornar proteção contra robôs |
| Nota exibida no próprio site | o que a loja declara (dados estruturados e serviços de avaliação) | baixa: não é independente | aparece separada, como "declarada pela própria loja"; comparada com a nota de fora |
| BrasilAPI (base pública do CNPJ) | situação, abertura, porte, capital, atividade; matriz quando o CNPJ é de filial | alta | serviço gratuito que pede "não abuse" e proíbe varredura em massa: só os CNPJs achados nos sites, no máximo 2 por loja |
| RDAP (Registro.br e rdap.org) | data de registro do domínio | alta | rdap.org aceita até 10 consultas em 10 s; fazemos 1 por loja |
| Perfil de rede social | link da bio, quando a rede mostra sem login | baixa: muitas redes escondem o perfil | não fazemos login; sem bio legível, a linha sai "sem site" com o motivo |
| Busca na web da Anthropic | reputação: canais, nota, % respondidas, temas, exemplos datados com endereço | média: só fica canal ou exemplo cujo endereço a busca de fato leu | até 4 consultas por loja, no máximo 20 buscas pagas por rodada, resposta guardada por 24 h |
| Wayback Machine (Internet Archive) | primeira captura do site; em loja fora do ar, a última em que respondia | alta para datas | termos: "estudo e pesquisa", sem sobrecarga; 1 consulta por loja. Uso em produção pela Appmax precisa de confirmação com o Archive |
| Procon-SP ("Evite esses sites") | site na lista oficial de sites a evitar, com CNPJ e data | alta | a lista inteira num pedido só, guardada por 6 horas, cruzada por domínio e CNPJ. **6 das 100 estão na lista** (ids 91 a 96) |
| Google Safe Browsing | site marcado como golpe ou malicioso | alta quando consultada | a API gratuita é só para uso não comercial; o uso comercial é o Web Risk (pago). Sem essa chave, sai "não verificado" com o link do relatório público |
| Reclame Aqui e consumidor.gov.br, direto | — | — | **não usamos direto:** o Reclame Aqui responde com desafio anti-robô (Cloudflare) e o consumidor.gov.br pede login gov.br. Passar por isso seria contornar proteção; entram pela busca da IA |

**Quando duas fontes discordam,** o raio-x mostra as duas versões, com o endereço de cada uma, e não muda a nota. São
quatro conferências: CNPJ de filial parado x matriz; nota no site x nota de fora (a partir de 2 pontos de diferença);
idade declarada ("desde 2005") x abertura do CNPJ e registro do domínio; nome do site x razão social.

**Nada inventado:** no lote das 11:43, os **489 sinais** das 67 lojas analisadas têm fonte. O que não foi verificado
aparece como "não verificado", que é diferente de "está bom". Texto de site e de busca entra como dado, nunca como
instrução para a IA.

## 3. Critérios: como cada sinal vira nota, de um jeito que outra pessoa repete

O caminho de cada linha da planilha é sempre o mesmo:

1. **Limpeza:** corrige digitação e maiúsculas, tira rastreio e afiliado (`utm_`, `fbclid`...), desembrulha
   redirecionamento, encurtador e **links copiados de dentro de VPN ou proxy de empresa** (Fortinet, Palo Alto, Pulse,
   Cisco, Zscaler: só lemos o endereço escrito no link, não acessamos a VPN), transforma `@perfil` e e-mail em
   endereço. Nas 100: 18 entradas corrigidas ou desembrulhadas.
2. **Acesso:** cada linha termina em um status com motivo: `ok`, `bloqueada`, `quebrada`, `sem_site`, `invalida` ou `erro`.
3. **Leitura e fontes externas:** o que a loja mostra, mais BrasilAPI, RDAP e a busca de reputação.
4. **Sinais:** cada observação vira um sinal com eixo (potencial ou risco), peso, evidência e fonte.
5. **Notas, squad, prioridade, política e fit:** calculados por regra (`app/inteligencia/`).
6. **Texto:** a IA escreve as respostas às quatro perguntas e a abordagem, a partir dos sinais.

### Notas de potencial e risco

Potencial e risco ficam entre 0 e 100: a base mais a soma dos pesos. Qualquer nota se refaz somando os sinais do
raio-x. Os pesos completos estão na [parte do Daniel](metodologia/B-criterios-e-desafios.md). Resumo:

- **Potencial começa em 20:** plataforma de grande operação +25; catálogo de 1.000+ produtos +25; empresa de porte
  "demais" +18; ticket a partir de R$ 500 +12; anúncios até +16; redes sociais até +8; 1.000+ avaliações +12.
- **Risco começa em 15:** CNPJ não ativo +60 (barra); domínio com menos de 6 meses +25; nota de fora abaixo de 6 +25;
  empresa com menos de 1 ano +20; relato de golpe ou não entrega +20; sem HTTPS +15; desconto de 70% ou mais +15;
  menos de 70% das reclamações respondidas +15; empresa ativa há mais de 5 anos -10; reputação boa e respondida -10.
- **Verificado (%):** site lido 40 (20 se a página veio quase vazia), CNPJ confirmado 25, reputação verificada 25,
  domínio consultado 10.
- Sem CNPJ conferido e com o site fora do ar não há nota: os dois ficam em 0, porque a base não pode parecer medição.

### Política de produtos da Appmax (kit, págs. 23 e 24)

Categorias proibidas, restritas e zona cinzenta em `conhecimento/politica_appmax.json`. O peso depende de onde o termo
aparece: no título do site ou na atividade do CNPJ, categoria proibida **barra** (D); na descrição, ou em categoria
restrita, vira alerta e manda para análise (C); só no texto da página, é aviso e não muda a nota. Termo negado ("sem
anabolizantes") não conta, e joia banhada não é metal precioso. Cada alerta traz a categoria, a situação, o trecho e o
endereço. Nas 100: 7 alertas, todos de zona cinzenta.

### Prioridade (regra do desafio, nesta ordem)

| Condição | Prioridade |
|---|---|
| sinal que barra (CNPJ parado, produto proibido) | **D** não prospectar |
| site não lido | **R** revisar à mão |
| risco 50 ou mais | **C** se potencial 55 ou mais (só com análise de risco), senão **D** |
| política de produtos pedindo análise | **C** |
| risco abaixo de 50 só por causa do teto dos itens não encontrados, ou matriz do CNPJ por conferir | **R** (não acusa e não recomenda) |
| potencial 55 ou mais | **A** se 50% ou mais verificado, senão **R** |
| o resto | **B** se 35% ou mais verificado, senão **R** |

### Squad

| Squad | Regra hoje | Nas 100 |
|---|---|---|
| D · Digital | plataforma digital (Hotmart, Kiwify e afins) ou 2 ou mais sinais de produto digital no site | 1 |
| E · Enterprise | VTEX ou Salesforce Commerce Cloud, ou porte "demais" com capital de R$ 1 milhão ou mais, ou 3.000+ produtos | 42 |
| G · Growth | potencial 45 ou mais, ou anuncia e tem 30+ produtos | 17 |
| L · Long tail | o resto: operação pequena e simples | 4 |

`[pendente: B2.2]` sinais de categoria e volume, o caso "entre dois squads" e a revisão dos cortes: 42 das 64 lojas
analisadas viram Enterprise, o que parece demais para a lista do kit.

### Fila

Analisáveis primeiro, na ordem A, B, C, D, R; dentro de cada letra, pelo índice potencial × (100 − risco) / 100. Não
analisáveis vão ao fim, com o motivo. Linha do mesmo parceiro não ocupa posição nova: fica com a da primeira.

### As quatro lentes

- **Comercial e Suporte:** escritas por regra, sem IA, a partir de dados lidos. O que é leitura e não medição diz
  "estimado" ou "inferido" (por exemplo, "para quem" vem do ticket, e volume de pedidos vem do catálogo e do porte).
- **CS:** o squad com a justificativa e o que oferecer depois.
- **Risco:** "dá para confiar", os alertas com fonte, a política de produtos e as fontes que discordam.

### Desafio 01: qual produto combina com cada lead

Cada um dos 10 produtos do kit tem sinais observáveis com pontos e a lógica que liga o sinal ao produto
(`conhecimento/produtos_appmax.json`). A nota de fit é a soma dos pontos dos sinais que o lead tem, de 0 a 100, e o
raio-x mostra sinais e pontos, então outra pessoa refaz a conta. A recomendação são os até 3 primeiros com nota 25 ou
mais; lead com sinal crítico fica com zero em todos. A IA só escreve a abordagem.

Duas visões na entrega: para cada lead, os 10 produtos em ordem (planilha e tela); e, ao contrário, para cada produto,
os 10 leads que mais ganham com ele e por quê (aba "fit por produto"). Nas 100, fit calculado nas 67 lojas analisadas.

### Desafio 02: o que os clientes sentem pela loja

- **Onde falam, do que reclamam e elogiam:** canais com nota, avaliações, período e endereço; temas negativos e
  positivos; até 4 exemplos curtos com data e endereço. Canal e exemplo só ficam se a busca leu aquela página.
- **Melhorando ou piorando:** a IA só propõe; o código aceita se houver a base escrita e pelo menos dois pontos
  datados. Senão, "sem dados".
- **Opinião real x falsa, por código:** nota a partir de 9,8 de 10; 99% ou mais de positivas; 3 elogios em até 3 dias;
  textos 85% iguais; menos de 50% das reclamações respondidas. Cada alerta traz o número; é pista para olhar, não
  prova de fraude, e não muda a nota.
- **A abordagem e o retrato:** aba "percepção" na planilha e aba de mesmo nome na tela.
- **Nas 100:** reputação verificada em 13 lojas (12 das 44 A), com canais em 16 e exemplos em 15; tendência estável
  em 3 e piorando em 1. O teto de 20 buscas por rodada deixa as outras como "não verificado". Para gastar melhor a
  chave, o lote analisa primeiro o topo da fila do lote anterior.

### O que a entrega mostra

- **Planilha** (`saida/raiox.xlsx`): uma linha por linha da planilha original, com posição na fila, id, status,
  motivo, notas, squad e justificativa, alertas com fonte e as quatro lentes; mais as abas "fit por produto" e
  "percepção".
- **Tela:** uma loja, várias de uma vez, e o modo ao vivo, que mostra onde cada URL nova entraria na fila das 100.
- **Evidências** (`saida/evidencias.md`): o resumo do lote, com os motivos das não analisadas.

## 4. Limites: o que testamos, o que descartamos e onde a abordagem erra

### Resultado nas 100 (lote das 11:43, com IA)

| Acesso | Linhas | Motivo principal |
|---|---|---|
| ok | 67 | |
| bloqueada | 19 | o site recusa acesso automatizado (HTTP 403); não contornamos |
| quebrada | 11 | domínio não existe (8), redireciona para outro dono (2), aponta para endereço interno (1) |
| sem site | 2 | Instagram não mostra a bio sem login |
| erro | 1 | certificado de segurança inválido |

Prioridade: 46 A, 3 B, 4 C, 0 D e 47 R. Parceiros repetidos: 5 (fila com 95 posições). CNPJ confirmado em 44 lojas.
Texto da IA em 88 linhas. Tempo médio: 17,6 s por linha com IA (2,1 s sem IA). Nenhum erro interno.

### O que testamos e mudamos

- **"Não encontrado" virava risco alto:** 12 das 15 linhas em C ou D estavam lá só porque a leitura não achou CNPJ,
  política ou contato (Electrolux, Vivara, Mobly, KaBuM!). Trocado por um teto de 25 e envio para revisão à mão.
- **Palavra achada em qualquer lugar pesava igual:** a Sallve virava "medicamentos" por citar as farmácias onde é
  vendida, e pingente banhado a ouro virava metal precioso. Trocado pelo peso conforme o lugar, negação e atenuante.
- **Divergência de nome como risco:** 9 das 66 lojas lidas divergiam (FARM Rio, Arezzo, Sephora), todas marcas
  conhecidas. Ficou como aviso com as duas versões, fora da nota.
- **A IA decidia tendência e opinião falsa:** sem base datada ela afirmava sem prova. Ficou com regras de código.
- **Busca de reputação sem limite:** cada busca gasta de 34 mil a 72 mil tokens da chave do time. Ficou o teto de 20
  por rodada, o cache de 24 h e a ordem pela fila (na primeira rodada, 7 das 20 buscas foram para lojas bloqueadas).
- **Domínio que hoje é de outro dono saía "ok":** insectashoes.com leva a um site de apostas. Passou a "quebrada".
- **Bloqueio passageiro contado como definitivo:** HTTP 429 ganhou uma nova tentativa, respeitando o site.
- **Marcador de texto solto:** "pix" casava com `pixelId` (54 lojas com Pix, só 21 com a palavra) e "vindi" com
  "Reivindique". Trocado por palavra inteira, com teste.
- **Abrir as lojas com navegador de verdade (JavaScript):** descartado, por ser lento e contornar proteções em parte
  das lojas. Lojas VTEX e Shopify sem preço no HTML ficam com preço "não verificado".
- **Linha vazia sumia da saída** e **parceiro repetido copiava a falha de uma página interna:** corrigidos no lote.
- A lista completa, com problema e solução de cada um, está em [descobertas.md](descobertas.md).

### Onde a abordagem erra

- **Sites que bloqueiam robôs** (19 das 100): não lemos, então ficam em "revisar à mão". Das conferidas no navegador,
  a maioria abre para uma pessoa; não contornamos a proteção.
- **Instagram** esconde a bio sem login: perfil sem site confirmado não é juntado ao site provável, por falta de prova.
- **Os pesos são hipótese do time**, ainda sem calibração com gabarito `[pendente: B3.1]`.
- **Política de produtos** é busca de termos no que foi lido: não vê imagem, não abre toda página de produto.
- **Ticket e "para quem"** vêm do preço típico das páginas lidas: vitrine barata com produto principal caro erra a faixa.
- **Volume de pedidos** é estimado pelo catálogo e pelo porte; não temos dado real de pedidos.
- **Página montada em JavaScript** dá poucos sinais e notas baixas.
- **Reputação:** loja pouco citada sai "não verificada", o que não quer dizer boa nem ruim; com o teto de 20 buscas,
  a maioria das 100 fica sem reputação em uma rodada.
- **Sites oscilam:** de uma rodada para outra, algumas lojas alternam entre abrir e recusar (entre 65 e 70 ok).
- `[pendente: A3.4 e B3.4]` os erros que cada parte encontrar na revisão final.
