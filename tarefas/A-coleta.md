# Claude A · Marks · Coleta e fontes externas

## Texto de partida (colar no seu Claude)

> Você é o Claude A e trabalha com o Marks (Coleta e fontes externas) no time RaioX360. Leia CLAUDE.md,
> docs/ANALISE_KIT.md, docs/PLANO.md e tarefas/A-coleta.md. Trabalhe pelo checklist, na ordem das etapas, seguindo as
> regras de marcação do CLAUDE.md. Edite só os arquivos do seu papel. Comece pelo primeiro item aberto.

**Entrega que depende de você:** toda linha da planilha com status e motivo certos, e prova (endereço) do que foi lido.

## Etapa 0 · Preparar (até 10:15)

- [x] **A0.1** Clonar, rodar os testes e configurar `git config user.name` e `user.email` do Marks. Pronto quando: testes passam na máquina.
- [x] **A0.2** Rodar `python -m scripts.analisar "URL"` em 3 lojas reais conhecidas. Pronto quando: sai o raio-x ou um motivo que faz sentido.

## Etapa 1 · As 100 rodando (10:15 a 11:15)

- [x] **A1.1** `python -m scripts.coletar dados/urls.csv` (depois do C0.2). Pronto quando: contagem por status anotada em `status/A.md`.
- [x] **A1.2** Abrir no navegador cada linha "quebrada", "erro", "bloqueada" e "inválida". Bug vira teste em `test_coleta.py` e correção. Pronto quando: todo motivo foi conferido.
- [x] **A1.3** Formatos do kit (pág. 20) e ruídos novos: maiúsculas, rastreio, página interna, rede social, fora do ar. Pronto quando: um teste por ruído encontrado.
- [x] **A1.4** Redes sociais sem site: melhorar `social.py` (metadados públicos, link da bio), sem login e sem contornar bloqueio. Pronto quando: cada perfil tem site ligado a ele ou motivo claro.
- [x] **A1.5** Preencher `chave_parceiro` (domínio canônico ou perfil), para o C juntar linhas do mesmo parceiro. Pronto quando: variações da mesma loja dão a mesma chave, com teste.
- [x] **A1.6** Marketplace só quando o endereço aponta para um vendedor (`/loja/...`, `shopee.com.br/x`, `?me=`); a página inicial do marketplace (magazineluiza.com.br, amazon.com.br) é a própria empresa. Pronto quando: teste com os dois casos.

## Etapa 2 · O que o kit exige (11:15 a 13:00)

- [x] **A2.1** O que a loja vende: preencher `categorias` e `produtos_amostra` (menu, coleções, sitemap, dados estruturados). O B depende disso para risco e fit.
- [x] **A2.2** Faixa de preço: preencher `preco_minimo` e `preco_maximo`, além do mediano.
- [x] **A2.3** Prova: preencher `evidencias` (campo, valor, URL, trecho) para plataforma, pagamentos, CNPJ, políticas, preços e contatos.
- [x] **A2.4** Nota exibida pela própria loja em `avaliacao_no_site` (dados estruturados da página), para o B comparar com fontes de fora.
- [x] **A2.5** Wayback Machine em `checagens` (`app/inteligencia/fontes.py`, agora seu): primeira captura; em loja fora do ar, a última. Conferir limites e termos.
- [x] **A2.6** Procon-SP, lista "Evite esses Sites e Perfis Digitais", em `checagens`. Se não der para automatizar dentro dos termos: "não verificado" com o endereço.
- [x] **A2.7** Google Safe Browsing em `checagens`: ver qual acesso é permitido. Sem acesso permitido: "não verificado" com o endereço.
- [x] **A2.8** Conferir se `consumidor.gov.br` e Reclame Aqui podem ser consultados direto; combinar com o B quem consulta o quê.
- [x] **A2.9** Escrever `docs/metodologia/A-fontes-e-coleta.md`: cada fonte, por que foi escolhida, quanto confiam, limites e termos.

## Etapa 3 · Qualidade e ao vivo (13:00 a 13:45)

- [x] **A3.1** Conferir 15 lojas "ok" contra o site e corrigir padrões. É conferência: a análise continua saindo só da solução.
- [x] **A3.2** Medir o tempo de coleta das lojas mais lentas. Meta: menos de 30 s; ajustar limites.
- [x] **A3.3** Simular o pitch: 3 URLs novas ao mesmo tempo, com link sujo, rede social e site fora do ar. Pronto quando: as três respondem sem erro.
- [x] **A3.4** Anotar na metodologia o que testou e descartou e onde a coleta erra.

## Etapa 4 · Entregar (13:45 a 14:30)

- [ ] **A4.1** Nada de funcionalidade nova: só corrigir erro que apareça no lote final.
- [ ] **A4.2** (fazendo) Conferir 10 linhas da planilha final contra os sites e avisar o C.

## Etapa 5 · Pitch (depois das 14:30, sem mexer no código)

- [ ] **A5.1** (rascunho em `status/A.md`) Preparar respostas: link sujo, rede social, fora do ar, o que não é contornado e quanto confiam em cada fonte.
