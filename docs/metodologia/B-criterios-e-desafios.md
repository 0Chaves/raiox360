# Critérios e desafios (Daniel, itens B2.8 e B3.4)

## Hipóteses de partida (são proposta: justificar, testar e ajustar)

1. Quem já vende em plataforma, anuncia e tem catálogo grande tende a ter mais volume.
2. O que a loja deixa de mostrar (CNPJ, política, contato) aumenta o risco.
3. Empresa e domínio novos aumentam o risco.
4. Potencial baixo com risco baixo vale mais que potencial alto com risco alto (enunciado do desafio).
5. Só elogio, ou reclamação sem resposta, pede atenção.

## Sinais e pesos (estado do código em 05/12 de manhã; atualizar no fim)

Potencial começa em 20: plataforma de grande operação +25, outra plataforma +10; catálogo de 30 / 200 / 1000
produtos +8 / +15 / +25; ticket a partir de R$ 150 / 500 +7 / +12; anúncios +8 por rede (até 16); redes sociais
+4 ou +8; pagamento on-line além de Pix e boleto +5; porte pequeno +8, demais +18; capital a partir de 100 mil /
1 milhão +5 / +10; 100 / 1000 avaliações +6 / +12.

Risco começa em 15: CNPJ não ativo +60 (barra); empresa com menos de 1 / 2 anos +20 / +8; ativa há mais de 5 anos
-10; sem CNPJ no site +20; MEI com catálogo enorme +8; domínio com menos de 6 meses / 1 ano +25 / +10; sem
privacidade +8; sem troca +10; sem contato +10; sem HTTPS +15; desconto a partir de 70% +15; política de produtos
(seção própria, abaixo); nota abaixo de 6 / 7,5 +25 / +10; boa e respondida -10; menos de 70%
respondidas +15; quase só elogio +10; relato de golpe ou não entrega +20.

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

## Desafio 02: percepção dos usuários (B2.5 a B2.7)

## O que testamos e descartamos

- Somar sem limite o que a coleta não achava: 12 das 15 linhas em C ou D do lote das 10:44 estavam lá só por isso,
  entre elas Electrolux, Vivara, Mobly e KaBuM!. Trocado pelo teto de 25 com envio para revisão à mão.
- Pesar igual a palavra achada em qualquer lugar da página: a Sallve virava "medicamentos" por citar farmácias onde é
  vendida, e pingente banhado a ouro virava metal precioso. Trocado pelo peso conforme o lugar, negação e atenuante.

## Onde a regra erra

- Sem evidência guardada pela coleta, a fonte de um sinal do site é a página lida, não o trecho exato.
- A conferência de matriz supõe que o estabelecimento 0001 é a matriz, o que é a regra, mas tem exceção.
- A política é busca de termos no que foi lido: não vê o que está em imagem, não abre toda página de produto e não
  confere a documentação de origem de joia ou arte.
- Loja que vende joia banhada e também ouro maciço pode ficar só com o aviso.
- Item de menu citado no texto ("Medicamentos" numa pet shop) aparece como aviso e não muda a nota: quem decide é a
  pessoa.
