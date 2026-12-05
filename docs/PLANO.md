# Plano orquestrado: Marks, Daniel e Alexandre, cada um com um Claude

A base roda de ponta a ponta com uma loja falsa local. O que o kit oficial exige a mais está em
[ANALISE_KIT.md](ANALISE_KIT.md). O trabalho do dia está nos checklists.

## Papéis

| Pessoa | Claude | Missão | Checklist |
|---|---|---|---|
| Marks | A · Coleta e fontes externas | Toda linha com status certo e prova do que foi lido | [A-coleta.md](../tarefas/A-coleta.md) |
| Daniel | B · Inteligência e desafios | Quatro lentes, squad, política de risco, fit e percepção | [B-inteligencia.md](../tarefas/B-inteligencia.md) |
| Alexandre | C · Entrega | Raio-x das 100, tela ao vivo, metodologia e pitch | [C-entrega.md](../tarefas/C-entrega.md) |

## Ver o andamento

Cada Claude marca o próprio checklist e sobe no mesmo commit do trabalho. Qualquer um acompanha com:

    git pull
    .\iniciar.bat progresso        (Mac ou Linux: bash iniciar.sh progresso)

No GitHub, as caixinhas também aparecem em cada arquivo de `tarefas/`.

## Linha do tempo (agenda do kit)

| Hora | Etapa | Marco do time |
|---|---|---|
| até 10:15 | 0 · Preparar | planilha no repositório, chave testada |
| 10:15 a 11:15 | 1 · As 100 rodando | **11:15: juntos, 10 min**, olhar os 10 piores raios-x |
| 11:25 a 13:00 | 2 · O que o kit exige | almoço (12:00) com lote rodando |
| 13:00 | 3 · Checkpoint com mentores | lote, uma URL ao vivo e rascunho da metodologia |
| 13:00 a 13:45 | 3 · Calibrar e ensaiar | |
| **13:45** | **Congelar o código** | |
| 13:45 a 14:30 | 4 · Entregar | tudo no repositório até **14:20**; fim do código 14:30 |
| 14:45 em diante | 5 · Pitch | 10 minutos por time, com demo |

## Dependências

- C0.2 (planilha) libera A1.1 e C1.2.
- O contrato `app/modelos.py` já tem os campos novos: ninguém precisa esperar para programar o seu lado.
- A2.1 (categorias) melhora B1.4 e B2.1; enquanto não chega, o B usa o texto da página.
- A1.5 (chave do parceiro) libera C1.3.
- B2.1 e B2.5 liberam C2.2 e C2.3.

## Prioridade, se faltar tempo (corta de baixo para cima)

1. Uma URL entra e sai o raio-x; uma linha por URL das 100 (sem isso não há entrega).
2. Metodologia escrita (35 pontos).
3. Os dois desafios (25 pontos).
4. Prova em cada nota e alerta; 3 URLs ao vivo (15 + 15 pontos).
5. Pitch ensaiado (10 pontos): reservar o tempo, não deixar para o fim.
6. Interface bonita: o kit diz que não é necessária.

## Chave da Anthropic

- Uma por time, com limite. Fica só no `.env` de quem precisa; nunca no Git nem em chat público. O kit fala em OpenAI, mas a
  chave que recebemos é da Anthropic: o produto usa só ela (`LLM_PROVIDER=anthropic` e `RAIOX_BUSCA=anthropic`).
- Medir 5 leads antes de rodar as 100 (B1.2). A e C desenvolvem sem chave (`LLM_PROVIDER=simulado`).
- Mudar o código ainda zera o cache do raio-x, mas a resposta da busca paga fica guardada por consulta, por 24 h (B1.1). Há teto
  de 20 buscas pagas por rodada (`RAIOX_BUSCA_MAX`). Rodar o lote com IA poucas vezes.
- Evitar `--sem-cache` no lote.

## Perguntas para o mentor

1. Os 10 minutos incluem as perguntas da banca? Quando recebemos as 3 URLs ao vivo?
2. Qual o limite da chave e quais modelos e ferramentas (busca na web) estão liberados?
3. O desafio falou em exemplos de abordagem por tipo de cliente: eles serão entregues?
4. O enunciado citou lojas "atrás de VPN", e o kit não. Como isso aparece?
5. O esqueleto de projeto preparado antes pode ser usado?

## Riscos e plano B

| Risco | Plano B |
|---|---|
| Chave esgota ou falha | Roda com regras; o que depender de IA aparece como "não verificado" |
| Busca não traz reputação | Mostrar "não verificada" e as outras fontes. Nunca preencher à mão |
| Wi-Fi ruim | Rotear pelo celular |
| Site bloqueia robô | "Bloqueada" com o motivo. Não contornar |
| Lote final não termina | Entregar a última versão commitada (por isso a v1 sobe cedo) |
