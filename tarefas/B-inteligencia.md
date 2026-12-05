# Claude B · Daniel · Inteligência e os dois desafios

## Texto de partida (colar no seu Claude)

> Você é o Claude B e trabalha com o Daniel (Inteligência e os dois desafios) no time RaioX360. Leia CLAUDE.md,
> docs/ANALISE_KIT.md, docs/PLANO.md, o kit em docs/ e tarefas/B-inteligencia.md. Trabalhe pelo checklist, na ordem
> das etapas, seguindo as regras de marcação do CLAUDE.md. Edite só os arquivos do seu papel. Nunca mostre nem grave
> a chave de API. Comece pelo primeiro item aberto.

**Entrega que depende de você:** as quatro lentes, o squad justificado, os alertas com prova e os dois desafios.

## Etapa 0 · Preparar (até 10:15)

- [x] **B0.1** Clonar, rodar os testes e configurar `git config user.name` e `user.email` do Daniel.
- [x] **B0.2** Chave Anthropic do time só no `.env`: `LLM_PROVIDER=anthropic`, `RAIOX_BUSCA=anthropic` (a OpenAI saiu do produto). Rodar `python -m scripts.testar_llm "Nome de loja"`. Ajustar `ANTHROPIC_MODEL` se o padrão não existir. Pronto quando: IA e busca respondem com fontes reais.
- [x] **B0.3** (resposta do mentor, 05/12: a chave não tem limite e a busca na web está liberada) Perguntar o limite de uso da chave e se a busca na web está liberada.

## Etapa 1 · As 100 rodando (10:15 a 11:15)

- [x] **B1.1** Proteger o limite: guardar a resposta da busca de reputação por consulta. Hoje todo o cache zera a cada mudança no código. (`app/db.py` é compartilhado: avisar.)
- [x] **B1.2** Medir 5 leads (tempo e uso da chave) e estimar as 100. Pronto quando: estimativa em `status/B.md` antes do lote com IA.
- [x] **B1.3** Trocar `conhecimento/produtos_appmax.json` pelos 10 produtos oficiais (kit, pág. 22), cada um com os sinais que o ligam à loja.
- [x] **B1.4** Política de risco (kit, págs. 23 e 24): proibidos, restritos e zona cinzenta em `conhecimento/`, preenchendo `alertas_politica` com trecho e endereço. Veículos: zona cinzenta. Pronto quando: há teste de acerto e de falso positivo.

## Etapa 2 · O que o kit exige (11:15 a 13:00)

- [x] **B2.1** Desafio 01: `fit` com os 10 produtos em ordem, nota de 0 a 100, porquê e sinais, para cada lead. Pronto quando: toda nota se explica pelos sinais.
- [ ] **B2.2** Regra de squad com pesos: categoria, porte e volume, plataforma, complexidade, físico ou digital; assinatura e recorrência vão para Digital; `squad_alternativo` quando ficar entre dois; justificativa em `segmento_motivo`; `oferecer_depois`.
- [x] **B2.3** Lentes Comercial (`comercial`: o que vende, para quem, faixa de preço, tamanho estimado, presença digital) e Suporte (`pontos_de_atencao`: integração, volume de pedidos, perfil do cliente final, dúvidas que vão chegar).
- [x] **B2.4** Prova: todo sinal que forma nota ou alerta com `fonte` preenchida (usa `evidencias` do A).
- [x] **B2.5** Desafio 02: `canais`, temas, `tendencia` com a base, `exemplos` curtos com data e endereço. Sem dado datado: "sem dados".
- [x] **B2.6** Opinião real x falsa em `alertas_autenticidade`: só nota máxima, rajada de elogios, texto repetido, reclamação sem resposta.
- [x] **B2.7** `divergencias`: nota no site x fora, nome ou idade declarados x CNPJ e domínio. Mostrar as duas versões.
- [x] **B2.8** (falta só a seção Squad, que é do B2.2) Escrever `docs/metodologia/B-criterios-e-desafios.md`: hipóteses e de onde vieram, tabela de sinais e pesos, prioridade, squad, fit e percepção.

## Etapa 3 · Qualidade e ao vivo (13:00 a 13:45)

- [x] **B3.1** (gabarito de 14 lojas aprovado pelo Daniel; reavaliar depois do B2.2) Gabarito de 10 a 15 lojas julgadas pelo time (`dados/gabarito.csv`); rodar `scripts.avaliar` e ajustar pesos. Serve para calibrar, não entra na entrega.
- [ ] **B3.2** (bloqueado: chave da Anthropic no limite até 2027-01-01; falta reler a narrativa com o prompt novo) Ler 10 raios-x inteiros. Pronto quando: nenhuma frase sem fato ou fonte por trás.
- [ ] **B3.3** Tempo ao vivo: 3 URLs em paralelo em menos de 90 s, com IA e busca (ajustar limite de tempo e tentativas).
- [ ] **B3.4** Anotar na metodologia o que testou e descartou e onde a regra erra.

## Etapa 4 · Entregar (13:45 a 14:30)

- [ ] **B4.1** Revisar os 10 primeiros da fila e todos os alertas de política.
- [x] **B4.2** Conferir que a chave não está em nenhum arquivo do repositório.
- [x] **B4.3** Aba FAQ na tela com as respostas dos dois desafios sobre o lote final (pedido do Daniel).

## Etapa 5 · Pitch (depois das 14:30, sem mexer no código)

- [ ] **B5.1** Justificar 2 roteamentos para a banca (um claro e um entre dois squads), com os sinais.
- [ ] **B5.2** Preparar respostas: por que esses pesos, como separam avaliação falsa, onde o método erra.
