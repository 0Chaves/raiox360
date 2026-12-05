# Plano orquestrado: 3 pessoas, 3 Claudes, 1 repositório

A base já roda de ponta a ponta (testada com uma loja falsa local). O dia é: validar nas 100 URLs reais,
ligar a IA e a reputação, calibrar com os exemplos da Appmax e montar o pitch.

## Setup (agora, 10 minutos)

1. O dono do repositório convida os outros dois como colaboradores no GitHub.
2. Cada um clona e testa:

       git clone https://github.com/0Chaves/raiox360.git
       cd raiox360
       .\iniciar.bat testes        (Windows)
       bash iniciar.sh testes      (Mac ou Linux)

3. Cada um configura o próprio `git config user.name` e `user.email`: o histórico mostra quem fez o quê.
4. Preencher o `.env` (criado no passo 2) com a chave de IA. Ele nunca vai para o Git.
5. Abrir o Claude dentro da pasta e colar o texto de partida do seu arquivo em `tarefas/`.

## Papéis

| Pessoa | Claude | Missão | Pronto quando |
|---|---|---|---|
| 1 | A · Coleta | As 100 entradas viram lojas lidas, ou um motivo correto | Zero erro interno; todo "não ok" conferido |
| 2 | B · Inteligência | Respostas certas: IA, reputação, produto e abordagem | Exemplos aplicados e acerto medido num gabarito |
| 3 | C · Entrega | Evidência das 100, tela, demo e pitch | Planilha no repositório e pitch ensaiado |

Cada Claude só edita os próprios arquivos (tabela no `CLAUDE.md`), por isso os três trabalham na `main` sem conflito.

## Como eles conversam

- O contrato `app/modelos.py` permite trabalhar em paralelo: ninguém espera ninguém.
- Recados ficam em `status/A.md`, `B.md` e `C.md`. Cada um escreve só no seu e lê os outros depois do pull.
- Arquivo compartilhado: avisar em voz alta, mudar, fazer commit e push na hora.
- Quem decide em caso de dúvida é a pessoa, não o Claude.

## Linha do tempo

Os horários seguem uma programação que ainda não confirmamos. Ajustem pelo cronograma oficial.

| Hora | A | B | C |
|---|---|---|---|
| até 10:15 | setup; rodar `coletar` nas 100 | setup; ligar IA e testar busca | setup; perguntas ao mentor; primeiro lote |
| 10:15–11:00 | corrigir ruído e quebradas | validar reputação | evidências v1 no repositório |
| **11:00** | **Juntos, 10 min:** olhar os 10 piores raios-x e dividir as correções |||
| 11:10–12:00 | redes sociais e bloqueadas | exemplos, produtos e segmentos | testar a tela; rascunho do pitch |
| 12:00 | almoço com o lote completo rodando |||
| **13:00** | **Checkpoint:** lote e uma URL ao vivo |||
| 13:00–13:45 | URLs surpresa | gabarito e calibração dos pesos | números no pitch; ensaio |
| 13:45 | nada de funcionalidade nova |||
| **14:00** | **Congelar o código.** Lote final, `git add -f saida`, commit, `git tag entrega`, `git push --tags` |||
| 14:30 | entrega; ensaio da demo ||||

## Prioridade, se faltar tempo (corta de baixo para cima)

1. Digitar uma URL e receber o raio-x (validar em lojas reais).
2. Raio-x das 100 com evidência.
3. Limpeza de links, redes sociais e detecção de quebradas.
4. Voz do cliente com fontes.
5. Produto Appmax e abordagem calibrados com os exemplos.
6. Pitch ensaiado (reservar tempo: não deixar para o fim).
7. Interface bonita (opcional pelo desafio).

## Perguntas para o mentor (fazer cedo)

1. "Por trás de VPN": o link vem embrulhado por VPN ou proxy, ou o site só abre com VPN ou de outro país?
2. Existe a lista oficial de produtos? Quando chegam os exemplos de abordagem?
3. Que formato esperam no raio-x das 100: planilha, tela, relatório?
4. Há um gabarito de potencial e risco, ou um critério que pese mais?
5. Podemos usar o esqueleto preparado antes e assistentes de IA?
6. Há chave de API ou créditos para os times? Podem avaliar usando busca na web?

## Riscos e plano B

| Risco | Plano B |
|---|---|
| Sem chave de IA | Roda só com regras. O B pode ligar a análise pelo próprio Claude Code (`tarefas/B-inteligencia.md`) |
| Sem busca de reputação | Fica "não verificada"; o B monta um arquivo manual com fontes para as lojas prioritárias |
| Wi-Fi ruim | Rotear pelo celular; o cache retoma o lote de onde parou |
| Limite de requisições da IA | `--paralelo 2` e rodar o lote antes do almoço |
| Site bloqueia robô | Mostrar "bloqueada" com o motivo. Não contornar |
| Lote falha perto do fim | Entregar a última evidência commitada (por isso a v1 sobe cedo) |

## Teste surpresa: conferir antes

- URL nova na tela com "Usar cache" desligado.
- Link sujo (`hxxps`, rastreio, redirecionamento), perfil de Instagram, `linktr.ee`, site que não existe.
- Saber mostrar a tabela de evidências e explicar um "revisar à mão".
