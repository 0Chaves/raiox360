# Claude C · Alexandre · Entrega, demo e pitch

## Texto de partida (colar no seu Claude)

> Você é o Claude C e trabalha com o Alexandre (Entrega, demo e pitch) no time RaioX360. Leia CLAUDE.md,
> docs/ANALISE_KIT.md, docs/PLANO.md e tarefas/C-entrega.md. Trabalhe pelo checklist, na ordem das etapas, seguindo
> as regras de marcação do CLAUDE.md. Edite só os arquivos do seu papel. Comece pelo primeiro item aberto.

**Entrega que depende de você:** o raio-x das 100 no formato do kit, a demo ao vivo, a metodologia e o pitch.

## Etapa 0 · Preparar (até 10:15)

- [x] **C0.1** Clonar, rodar os testes e configurar `git config user.name` e `user.email` do Alexandre.
- [x] **C0.2** Baixar a planilha pelo link da página 18 do kit, salvar como `dados/urls.csv`, commit e push. Os outros dois dependem disso.
- [ ] **C0.3** Fazer ao mentor as perguntas de `docs/PLANO.md` e anotar as respostas em `status/C.md`.

## Etapa 1 · As 100 rodando (10:15 a 11:15)

- [x] **C1.1** Leitor da planilha: manter `id` e `url_bruta`; linha vazia também sai, como "inválida". Hoje ela é descartada e o `id` se perde. Pronto quando: teste com linha vazia e saída com o mesmo número de linhas.
- [x] **C1.2** Primeiro lote completo, mesmo sem IA. Pronto quando: v1 no repositório até 11:15 (`git add -f saida`).
- [ ] **C1.3** (bloqueado: espera a chave_parceiro do A1.5) Mesmo parceiro em mais de uma linha: analisar uma vez e preencher `mesmo_parceiro_que` (usa `chave_parceiro` do A).
- [x] **C1.4** `posicao_na_fila`: ordem A, B, C, D, R; repetido não ocupa posição nova; não analisável vai ao fim com o motivo.

## Etapa 2 · O que o kit exige (11:15 a 13:00)

- [ ] **C2.1** Planilha final, uma linha por linha original: id, status, motivo, notas, alertas com a fonte, squad e justificativa, posição na fila e as quatro lentes.
- [ ] **C2.2** Desafio 01 na saída: aba "fit por produto", com os leads que mais ganham com cada um e o porquê.
- [ ] **C2.3** Desafio 02 na saída: aba "percepção" com canais, temas, tendência, exemplos e endereços.
- [ ] **C2.4** Tela: quatro lentes, alertas com link da fonte, divergências e fit completo.
- [ ] **C2.5** Modo ao vivo: colar 3 URLs de uma vez, ver o progresso e onde cada uma entraria na fila das 100.
- [ ] **C2.6** Rascunho de `docs/METODOLOGIA.md` com as partes do A e do B, para mostrar no checkpoint.

## Etapa 3 · Checkpoint e ensaio (13:00 a 13:45)

- [ ] **C3.1** Checkpoint das 13:00: mostrar lote, uma URL ao vivo e metodologia; anotar o que os mentores pedirem.
- [ ] **C3.2** Pitch de 10 minutos em `docs/PITCH.md`, só com números conferidos.
- [ ] **C3.3** Ensaio cronometrado, com as 3 URLs rodando desde o começo da fala.
- [ ] **C3.4** Reserva da demo: 3 lojas já analisadas, capturas de tela e internet pelo celular.

## Etapa 4 · Entregar (13:45 a 14:30)

- [ ] **C4.1** 13:45, código congelado: iniciar o lote final. Se não terminar até 14:15, entregar a última versão commitada.
- [ ] **C4.2** Conferir a planilha: número de linhas igual ao original, sem coluna vazia por engano.
- [ ] **C4.3** Até 14:20: `git add -f saida`, commit, `git tag entrega`, `git push` e `git push --tags`.

## Etapa 5 · Pitch (depois das 14:30, sem mexer no código)

- [ ] **C5.1** Ensaio final: quem fala o quê, máquina carregada, internet e arquivos abertos.

## Atenção

`saida/` contém contatos coletados das lojas. O repositório precisa continuar privado.
