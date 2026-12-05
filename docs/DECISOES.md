# Decisões do time (05/12)

Números do lote salvo, reavaliado às 12:06: **A 46 · B 3 · C 4 · D 0 · R 47** (100 linhas, 67 lojas lidas).
Os efeitos abaixo são simulações sobre esse arquivo; nada foi aplicado. Escreva em "Decidido" o que o time escolher.

## 0. Primeiro: gabarito (10 min, os três)

Preencher `segmento`, `prioridade` e `produto` das 14 lojas de `dados/gabarito.csv` **sem olhar a saída e antes de ler o
resto desta página**. É o que mostra se as decisões 2 e 3 estão certas. Depois: `python -m scripts.avaliar dados/gabarito.csv`.

Decidido:

## 1. As 47 em "revisar à mão" (R)

| Por que está em R | Linhas |
|---|---|
| Bloqueada: o site recusa acesso automatizado | 19 |
| Endereço que não funciona (domínio não resolve, leva a site de outro dono ou aponta para endereço não público) | 11 |
| Só perfil no Instagram | 2 |
| Certificado inválido | 1 |
| Lida, mas faltam itens básicos (CNPJ e outros) | 11 |
| Lida, mas com pouca verificação externa | 3 |

| Opção | O que muda | Custo | Sugestão |
|---|---|---|---|
| 1a. Mostrar "não foi possível ler" separado de "revisar à mão" | nenhuma regra; "revisar à mão" fica com 14 | C: tela e planilha | fazer |
| 1b. Endereço que não funciona vira D, com o motivo | R 47 → 36, D 11 | B: 10 min | fazer |
| 1c. Buscar a reputação de 7 lojas lidas (a busca não rodou por causa do teto de 20) | até 7 saem de R; com nota 8 ou mais e 80% respondidas vão para A (R 40); nota ruim leva a C | 7 buscas pagas, cerca de 210 a 490 mil tokens | fazer, se o limite da chave deixar |
| 1d. Aceitar CNPJ conferido à mão, com o endereço onde foi visto | as 14 lidas saem; se os CNPJs estiverem ativos há anos, 11 A e 3 B | A e B: código (uns 30 min) e conferir 14 CNPJs | só se sobrar tempo |
| 1e. Dar A a loja lida sem CNPJ | R 33, A 57 | B: 10 min | não: recomenda sem saber quem é a empresa |

Somando: 1b + 1c (com boa reputação) dá A 53, B 3, C 4, D 11, R 29. Com 1b + 1d dá A 57, B 6, C 4, D 11, R 22.
As bloqueadas continuam em R: não contornamos proteção contra robôs. Uma pessoa pode abrir no navegador e revisar.

Comandos da 1c, **na mesma máquina que vai rodar o lote final** (a resposta da busca fica guardada nela por 24 h; no lote
seguinte não gasta de novo). Linhas 7, 49, 56, 74, 76, 80 e 81:

    python -m scripts.analisar "https://www.electrolux.com.br/feminino/novidades" --sem-cache
    python -m scripts.analisar "https://www.rommanel.com.br/" --sem-cache
    python -m scripts.analisar "zissou.com.br" --sem-cache
    python -m scripts.analisar "https://www.philipmead.com.br/" --sem-cache
    python -m scripts.analisar "www.muskinha.com.br" --sem-cache
    python -m scripts.analisar "https://www.vegpet.com.br/" --sem-cache
    python -m scripts.analisar "www.happypi.com.br" --sem-cache

Decidido:

## 2. Quantas são A (46 das 67 lidas)

Hoje A pede potencial 55 ou mais, risco abaixo de 50 e 50% verificado.

| Corte de potencial | A | B |
|---|---|---|
| 55 (hoje) | 46 | 3 |
| 70 | 34 | 15 |
| 80 | 27 | 22 |

Sugestão: decidir depois do gabarito.

Decidido:

## 3. Squad: quase tudo cai em Enterprise (43 das 67 lidas)

Hoje basta um destes: plataforma de grande operação; empresa de porte "demais" com capital de R$ 1 milhão ou mais;
3.000 produtos ou mais. Exigindo **dois dos três**: Enterprise 18, Growth 43, Long tail 5, Digital 1 (entre os A:
Enterprise 15, Growth 30, Digital 1). Quem tem só um critério ficaria Growth com Enterprise como squad alternativo.

Sugestão: dois dos três.

Decidido:

## 4. Política de produtos

Hoje: proibido no título ou na atividade do CNPJ vira D; restrito ou zona cinzenta ali, ou na descrição, soma 15 de
risco e vai para C; em categorias e produtos soma 10; palavra só no texto da página vira aviso, sem peso (termos sem
duplo sentido, como "cassino on-line", contam em qualquer lugar). Ticket mediano de R$ 5.000 ou mais conta como restrito
(hipótese nossa). São 7 alertas: 2 em C (48, 83), 2 em R (49, 70) e 3 em A só como aviso (40, 41, 100).

Sugestão: manter e uma pessoa ler os 7 alertas antes do pitch.

Decidido:

## 5. Réguas da nota

| Régua | Hoje |
|---|---|
| Vira C ou D | risco 50 ou mais |
| Verificação mínima | 50% para A, 35% para B |
| Itens não encontrados na leitura | pesam no máximo 25 juntos |
| Queixa de golpe ou não entrega | pesa (+20) com nota abaixo de 7,5, menos de 70% respondidas ou sem nota |

Sugestão: manter até o gabarito. Confirmar o "sem nota": foi escolha nossa por cautela.

Decidido:

## 6. Chave e entrega

- Perguntar ao mentor o limite da chave (B0.3). Cada busca de reputação gasta de 30 a 70 mil tokens de entrada.
- Quem roda o lote final, em qual máquina, e a que horas (o código congela às 13:45).
- Quais 3 URLs vão na demonstração ao vivo. Sugestão do A: uma de cada tipo, incluindo um link de VPN de loja que abre.
- Quem fala cada parte do pitch (10 min, com as 3 URLs).

Decidido:
