# Metodologia do RaioX360 (vale 35 pontos)

**Rascunho para o checkpoint das 13:00 (C2.6).** Junta as partes do Marks
([A-fontes-e-coleta.md](metodologia/A-fontes-e-coleta.md)) e do Daniel
([B-criterios-e-desafios.md](metodologia/B-criterios-e-desafios.md)) com o que o código faz hoje. Os números são do
lote das 100 rodado às 11:21, **sem IA e sem busca de reputação**. O que ainda não existe aparece como `[pendente]`.

**Em uma frase:** a solução recebe a linha suja da planilha, descobre onde está a loja, lê o que ela mostra, confere
em bases públicas e transforma cada observação em um sinal com peso e fonte. As notas, o squad e a prioridade saem
de regras escritas em código. A IA só escreve a explicação e busca reputação; ela não muda nenhuma nota.

## 1. Hipóteses: o que separa um lead bom de um ruim

| # | Hipótese | De onde veio | Como aparece na solução |
|---|---|---|---|
| H1 | Quem já vende em plataforma, anuncia e tem catálogo grande tende a ter mais volume | conversa com o desafio: "temos clientes com muito volume" | sinais de potencial: plataforma, pixels de anúncio, tamanho do catálogo, ticket, porte e capital |
| H2 | O que a loja deixa de mostrar (CNPJ, política de troca, contato) aumenta o risco | regra do comércio eletrônico no Brasil: CNPJ e política de troca são obrigatórios | sinais de risco, com teto (ver H2a) |
| H2a | Não achar não prova que não existe | testamos e corrigimos (seção 4) | o que a leitura não achou soma no máximo 25 de risco e, sozinho, manda para "revisar à mão" |
| H3 | Empresa e domínio novos aumentam o risco | base pública do CNPJ e registro do domínio | idade da empresa (BrasilAPI) e do domínio (RDAP) |
| H4 | Potencial baixo com risco baixo vale mais que potencial alto com risco alto | enunciado do desafio | a prioridade B (vale em escala) vem antes da C (só com análise de risco) |
| H5 | Só elogio, ou reclamação sem resposta, pede atenção | enunciado do desafio | sinais de reputação e de autenticidade `[pendente: B2.5 e B2.6, depende da busca]` |
| H6 | Uma loja com vários endereços na lista é um parceiro só | as 100 do kit têm repetidos | chave do parceiro: analisa uma vez e marca as outras linhas |

## 2. Fontes: onde buscamos cada informação e quanto confiamos

| Fonte | O que dá | Confiança | Limites que respeitamos |
|---|---|---|---|
| Site da loja | oferta, preços, plataforma, meios de pagamento, pixels, políticas, contatos, CNPJ, categorias | média: é a loja falando de si | até 5 páginas por loja, tempo limite por acesso, sem login, sem contornar proteção contra robôs |
| BrasilAPI (base pública do CNPJ) | situação, abertura, porte, capital, atividade; matriz quando o CNPJ é de filial | alta | consulta só o CNPJ achado no site `[pendente: limites e termos, A2.9]` |
| RDAP (Registro.br e rdap.org) | data de registro do domínio | alta | `[pendente: limites e termos, A2.9]` |
| Perfil de rede social | link da bio, quando a rede mostra sem login | baixa: muitas redes escondem o perfil | não fazemos login; sem bio legível, a linha sai "sem site" com o motivo |
| Busca na web pela IA | reputação: canais, nota, temas, exemplos com endereço | depende das fontes citadas; sem fonte, "não verificado" | consome a chave do time `[pendente: B2.5; hoje a busca não responde, ver seção 4]` |
| Nota exibida no próprio site | o que a loja declara | baixa: não é fonte independente | aparece separada, como "declarada pela própria loja" `[pendente: A2.4]` |
| Wayback Machine, Procon-SP, Google Safe Browsing | histórico, reclamações, site malicioso | — | `[pendente: A2.5 a A2.7]` |

**Quando duas fontes discordam,** o raio-x mostra as duas (campo `divergencias`), sem escolher uma em silêncio. Exemplo
já tratado: CNPJ de filial parado com matriz ativa aparece como divergência e manda para revisão.

**Nada inventado:** todo sinal guarda a fonte. No lote das 11:21, os **457 sinais** das 66 lojas analisadas têm fonte.
O que não foi verificado aparece como "não verificado", que é diferente de "está bom".

## 3. Critérios: como cada sinal vira nota, de um jeito que outra pessoa repete

O caminho de cada linha da planilha é sempre o mesmo:

1. **Limpeza:** corrige digitação e maiúsculas, tira rastreio (`utm_`), desembrulha redirecionamento, transforma
   `@perfil` e e-mail em endereço. Nas 100: 18 entradas corrigidas ou desembrulhadas.
2. **Acesso:** cada linha termina em um status com motivo: `ok`, `bloqueada`, `quebrada`, `sem_site`, `invalida` ou `erro`.
3. **Leitura e fontes externas:** o que a loja mostra, mais BrasilAPI e RDAP.
4. **Sinais:** cada observação vira um sinal com eixo (potencial ou risco), peso, evidência e fonte.
5. **Notas, squad e prioridade:** calculados por regra (`app/inteligencia/pontuacao.py`).
6. **Fit e abordagem:** nota de 0 a 100 para cada um dos 10 produtos; a IA só escreve a abordagem.

### Notas de potencial e risco

Os pesos completos estão na [parte do Daniel](metodologia/B-criterios-e-desafios.md#sinais-e-pesos-estado-do-código-em-0512-de-manhã-atualizar-no-fim).
Resumo:

- **Potencial começa em 20:** plataforma de grande operação +25; catálogo de 1.000+ produtos +25; empresa de porte
  "demais" +18; ticket a partir de R$ 500 +12; anúncios até +16; redes sociais até +8; e outros.
- **Risco começa em 15:** CNPJ não ativo +60 (barra); categoria proibida +50 (barra); domínio com menos de 6 meses +25;
  empresa com menos de 1 ano +20; sem HTTPS +15; desconto de 70% ou mais +15; empresa ativa há mais de 5 anos -10.
- **Verificado (%):** site lido até 40, CNPJ confirmado 25, reputação verificada 25, domínio confirmado 10.

### Prioridade (regra do desafio, nesta ordem)

| Condição | Prioridade |
|---|---|
| sinal que barra (CNPJ parado, produto proibido) | **D** não prospectar |
| site não lido | **R** revisar à mão |
| risco 50 ou mais | **C** se potencial 55 ou mais (só com análise de risco), senão **D** |
| risco abaixo de 50 só por causa do teto dos itens não encontrados | **R** (não acusa e não recomenda) |
| potencial 55 ou mais | **A** se 50% ou mais verificado, senão **R** |
| o resto | **B** se 35% ou mais verificado, senão **R** |

### Squad

| Squad | Regra hoje | Exemplo |
|---|---|---|
| D · Digital | vende produto digital: plataforma como Hotmart ou Kiwify, ou 2 ou mais sinais de produto digital no site | 1 nas 100 |
| E · Enterprise | usa VTEX ou Salesforce Commerce Cloud, ou empresa de porte "demais" com capital de R$ 1 milhão ou mais, ou 3.000+ produtos | 41 |
| G · Growth | potencial 45 ou mais, ou anuncia e tem 30+ produtos | 18 |
| L · Long tail | o resto: operação pequena e simples | 6 |

`[pendente: B2.2]` sinais de categoria e volume, o caso "entre dois squads" e a revisão de pesos: hoje 41 das 66
lojas analisadas viram Enterprise, o que parece demais.

### Fila

Analisáveis primeiro, na ordem A, B, C, D, R; dentro de cada letra, pelo índice potencial × (100 − risco) / 100. Não
analisáveis vão ao fim, com o motivo. Linha do mesmo parceiro não ocupa posição nova: fica com a da primeira.

### Desafio 01: qual produto combina com cada lead

Cada produto tem uma lista de sinais observáveis com pontos e a lógica que liga o sinal ao produto
(`conhecimento/produtos_appmax.json`). A nota é a soma dos pontos dos sinais que o lead tem, de 0 a 100, e o raio-x
mostra os sinais e os pontos, então outra pessoa refaz a conta. Lead com sinal crítico fica com zero em todos. A
tabela de sinais e pontos está na [parte do Daniel](metodologia/B-criterios-e-desafios.md#desafio-01-fit-com-o-portfólio-b21).

Na entrega há duas visões: para cada lead, os 10 produtos em ordem (planilha e tela); e, ao contrário, para cada
produto, os 10 leads que mais ganham com ele, e por quê (aba "fit por produto"). Nas 100, o fit foi calculado nas 66
lojas analisadas e todos os 10 produtos têm leads.

### Desafio 02: o que os clientes sentem pela loja

`[pendente: B2.5 a B2.7]` A aba "percepção" já existe, com uma linha por loja analisada: canais com endereço, nota,
% de respondidas e resolvidas, do que reclamam e o que elogiam, tendência com a base, exemplos datados com endereço,
sinais de opinião falsa e, separada, a nota que a própria loja exibe. Hoje as 63 linhas saem "não verificado": a
busca de reputação ainda não responde.

### O que a entrega mostra

- **Planilha** (`saida/raiox.xlsx`): uma linha por linha da planilha original, com posição na fila, id, status,
  motivo, notas, squad e justificativa, alertas com fonte e as quatro lentes (comercial, CS, suporte e risco).
- **Tela:** uma loja, várias de uma vez, e o modo ao vivo, que mostra onde cada URL nova entraria na fila das 100.
- **Evidências** (`saida/evidencias.md`): o resumo do lote, com os motivos das não analisadas.

## 4. Limites: o que testamos, o que descartamos e onde a abordagem erra

### Resultado nas 100 (lote das 11:21, sem IA)

| Acesso | Linhas | Motivo principal |
|---|---|---|
| ok | 66 | |
| bloqueada | 20 | o site recusa acesso automatizado (HTTP 403); não contornamos |
| quebrada | 11 | domínio não existe (8), redireciona para outro dono (2), aponta para endereço interno (1) |
| sem site | 2 | Instagram não mostra a bio sem login |
| erro | 1 | certificado de segurança inválido |

Prioridade: 44 A, 3 B, 2 C, 0 D e 51 R. Parceiros repetidos: 5 (fila com 95 posições). Tempo médio: 2,1 s por linha.

### O que testamos e mudamos

- **"Não encontrado" virava risco alto:** 12 das 15 linhas em C ou D estavam lá só porque a leitura não achou CNPJ,
  política ou contato (Electrolux, Vivara, Mobly, KaBuM!). Trocado por um teto de 25 e envio para revisão à mão.
- **Domínio que hoje é de outro dono saía "ok":** insectashoes.com leva a um site de apostas. Redirecionamento para
  domínio de outro dono passou a "quebrada", com o destino no motivo.
- **Bloqueio passageiro contado como definitivo:** HTTP 429 ganhou uma nova tentativa, respeitando o tempo pedido pelo site.
- **Linha vazia sumia da saída:** o leitor passou a manter toda linha com o id; vazia sai "inválida".
- **Parceiro repetido:** analisado uma vez; mas se a primeira linha não abriu (página interna quebrada), as outras
  são analisadas, para a falha de uma página não contaminar o parceiro.
- A lista completa, com problema e solução de cada um, está em [descobertas.md](descobertas.md).

### Onde a abordagem erra

- **Sites que bloqueiam robôs** (20 das 100): não lemos, então ficam em "revisar à mão". Das conferidas no navegador,
  a maioria abre para uma pessoa; não contornamos a proteção.
- **Instagram** esconde a bio sem login: perfis sem site confirmado não são juntados ao site provável, por falta de prova.
- **Os pesos são hipótese do time:** ainda sem calibração com gabarito `[pendente: B3.1, com o tamanho da amostra]`.
- **Página montada em JavaScript** dá poucos sinais e notas baixas.
- **Sinal de texto** (parcelamento, assinatura) pode vir de rodapé ou menu, e não da oferta da loja.
- **Reputação:** sem a busca, nenhuma loja tem reputação verificada, e a confiança máxima fica em 75%.
- **Sites oscilam:** de uma rodada para outra, algumas lojas alternam entre abrir e recusar (entre 66 e 70 ok).
- `[pendente: A3.4 e B3.4]` os erros que cada parte encontrar na revisão final.
