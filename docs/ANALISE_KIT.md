# Análise: o kit oficial contra o que temos (05/12/2026)

Fonte: [Kit dos participantes](Kit_dos_participantes_Raio-X_360.pdf). Situação: **pronto** (testado só com loja falsa),
**parcial** ou **falta**. Os códigos apontam para os checklists em `tarefas/`.

## O que muda no plano

1. **A banca pontua o caminho.** Lógica e metodologia valem 35 pontos e não havia entrega escrita para isso.
2. **Os dois desafios valem 25 pontos** e estavam só parcialmente cobertos.
3. **O portfólio oficial tem 10 produtos.** Nosso catálogo saiu do site público e precisa ser trocado.
4. **"Análise feita à mão não vale."** Saiu o plano B de reputação preenchida à mão.
5. **Há uma chave de IA por time, com limite no dia.** O kit fala em OpenAI, mas a que recebemos é da Anthropic, e o produto
   usa só ela. Reprocessar as 100 sem cuidado pode esgotá-la.
6. **Código até 14:30; pitch de 10 minutos com 3 URLs novas** processadas sem mexer no código.

## Entregas obrigatórias (pág. 10)

| Exigência | Situação | O que falta | Itens |
|---|---|---|---|
| Receber uma URL e devolver o raio-x sem mexer no código | pronto | validar em lojas reais | A0.2, B0.2 |
| Dizer o que aconteceu quando não dá para analisar | pronto | conferir os motivos nas 100 | A1.2 |
| Uma linha por URL da planilha | **falta** | linha vazia é descartada e o `id` se perde | C1.1, C4.2 |
| Status e notas | pronto | | C2.1 |
| Alertas com a fonte | parcial | há evidência em texto, nem sempre o endereço | A2.3, B2.4, C2.1 |
| Squad justificado | parcial | regra com pesos, caso "entre dois" | B2.2 |
| Posição na fila | parcial | ordena, mas não numera | C1.4 |
| Pitch com demo e respostas, 10 min | parcial | só rascunho | C3.2, C3.3 |

## As quatro lentes (págs. 4 e 5)

| Lente | Hoje | Falta | Itens |
|---|---|---|---|
| Comercial: o que vende, para quem, preço, tamanho, presença digital | parcial: resumo, preço mediano, catálogo, redes | categorias, faixa de preço, público, tamanho estimado | A2.1, A2.2, B2.3 |
| CS: squad justificado e o que oferecer depois | parcial: E, G, D, L | sinais pesados, segundo squad, ofertas pós-entrada | B2.2 |
| Suporte: pontos de atenção | parcial: uma frase sobre trabalho | integração, volume de pedidos, cliente final, tipos de dúvida | B2.3 |
| Risco: alertas com a prova | parcial: sinais de CNPJ, domínio, políticas, reputação | categoria do produto, fraude, endereço de cada prova | A2.1, A2.5 a A2.7, B1.4, B2.4 |

## Os dois desafios (págs. 8 e 9)

| Exigência | Hoje | Falta | Itens |
|---|---|---|---|
| 01: produtos em ordem de fit para cada lead | parcial: até 3 produtos | os 10 oficiais, com nota | B1.3, B2.1 |
| 01: para cada produto, quem mais ganha | falta | visão invertida | C2.2 |
| 01: lógica que liga sinal a produto | parcial: gatilhos no catálogo | explicar e documentar | B2.1, B2.8 |
| 02: onde falam, do que reclamam e elogiam | parcial: busca via IA, nunca testada com chave real | canais e exemplos com endereço | B0.2, B2.5 |
| 02: melhorando ou piorando | falta | tendência com a base | B2.5 |
| 02: opinião real x falsa | parcial: só "quase tudo positivo" | outros sinais e nota exibida no site | A2.4, B2.6 |
| 02: a abordagem e o porquê, mais o retrato | falta | texto e aba na planilha | B2.8, C2.3 |

## Squads, política de risco, planilha e fontes (págs. 20 a 25)

| Exigência | Hoje | Falta | Itens |
|---|---|---|---|
| Sinais de squad: categoria, porte, volume, plataforma, complexidade, físico ou digital | parcial | categoria e volume; assinatura sozinha não leva a Digital | B2.2 |
| Justificar 2 roteamentos à banca | falta | preparar um claro e um limítrofe | B5.1 |
| 13 grupos de produtos proibidos, 3 restritos, zona cinzenta | parcial: 3 grupos barrados e 4 sensíveis | a política inteira, com evidência | B1.4 |
| Ruído, página interna, rede social, fora do ar | parcial: limpeza e fora do ar testados; página interna e rede social sem teste de ponta a ponta | validar nas 100 | A1.2 a A1.4 |
| Mesmo parceiro em mais de uma linha | falta | chave do parceiro e marcação | A1.5, C1.3 |
| BrasilAPI e Registro.br | parcial: implementados | testar com os serviços reais | A0.2 |
| Reclame Aqui e Consumidor.gov.br | parcial: pedidos à busca da IA | confirmar o que a busca alcança | A2.8, B0.2 |
| Procon-SP, Wayback Machine, Google Safe Browsing | falta | consultar dentro dos termos | A2.5 a A2.7 |
| Limites e termos de cada fonte, confiança em cada uma | falta | tabela na metodologia | A2.9 |
| Fontes que discordam: mostrar a divergência | falta | campo e exibição | B2.7, C2.4 |

## Pontos da banca (págs. 12 e 13)

| Pontos | Critério | Onde atacamos |
|---|---|---|
| 35 | Hipóteses, fontes, critérios repetíveis, limites | `docs/METODOLOGIA.md`: A2.9, B2.8, A3.4, B3.4, C2.6 |
| 25 | Os dois desafios | B2.1, B2.5, B2.6, C2.2, C2.3 |
| 15 | Funciona ao vivo, 3 URLs | A3.3, B3.3, C2.5 |
| 15 | Evidência, squad justificado, nada inventado | A2.3, B2.4, B3.2 |
| 10 | Pitch | C3.2, C3.3, B5.1, B5.2, A5.1 |

## Regras (pág. 16)

Times de 3, qualquer linguagem e ferramenta de IA, chaves só no dia e nunca em repositório público, protótipo vale
e interface bonita não é necessária. O `.env` fica fora do Git e o repositório precisa seguir privado.
