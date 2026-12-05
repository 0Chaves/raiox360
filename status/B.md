# Status B · Daniel

## 05/12 14h04: aba FAQ na tela (pedido do Daniel, depois do congelamento)

- Nova aba **FAQ** em `python -m streamlit run ui/painel.py`, com as respostas dos dois desafios calculadas do lote final
  (`saida/raiox.json`). Arquivos: `ui/faq.py` (novo), 4 linhas em `ui/painel.py`, 1 em `tests/test_fluxo.py` e
  `tests/test_faq.py`. Nada mudou em `app/` nem em `conhecimento/`: o cache e o lote final continuam valendo.
- **Alexandre:** são arquivos seus; dê `git pull` antes de apresentar. A tag `entrega` não inclui a aba.
- Resposta ao "Daniel, para olhar": Cacau Show (46) e Rommanel (49) mostram como fonte do número uma reclamação só.
  Arezzo (17) aponta uma lista de reclamações; o resumo da busca atribui os 0% ao perfil da empresa. Não abri as páginas
  e não mudei a regra depois do congelamento: conferir à mão antes de abordar essas lojas.
- 14h07: as duas respostas estão em `docs/metodologia/B-criterios-e-desafios.md`. A aba FAQ usa os mesmos números
  da seção 5 do `docs/PITCH.md` (78 das 100 linhas, 73 lojas, 6 alertas, El Gato piorando) e serve para apresentá-la.
- B4.2: nenhuma chave nos arquivos nem no histórico (só o valor falso de teste em `tests/test_llm.py`).

Atualizado: 05/12 12h10, regra de golpe/não entrega ajustada e lote salvo reavaliado pela sessão na nuvem
Feito:
- B0.1: git configurado, `.venv` criado com o Python do Anaconda (3.14.6), testes passando.
- B0.2: a chave do time é da Anthropic, não da OpenAI (erro nosso). A OpenAI saiu do produto (config, código, `.env.example`,
  `requirements.txt`, docs). IA e busca chamam a API Messages direto por HTTP (`app/llm.py`), sem SDK; só `LLM_PROVIDER=anthropic`
  e `RAIOX_BUSCA=anthropic` existem. Testado com a chave real: a IA respondeu com `claude-haiku-5-5` e a busca voltou com fontes
  reais do Reclame Aqui (Hering e Insider Store).
  - **Alexandre: não precisa mais de `env -u ANTHROPIC_BASE_URL`.** A config não lê mais `{NOME}_BASE_URL`; o endereço só muda
    por `ANTHROPIC_MESSAGES_URL`.
  - **A busca que parava em `max_tokens` está corrigida:** o teto subiu para 8000 (o haiku 5.5 gasta uns 2.900 tokens de saída
    pensando e buscando) e, se parar mesmo assim, o erro diz o motivo e como subir (`RAIOX_BUSCA_MAX_TOKENS`, `LLM_MAX_TOKENS`).
  - Erros da IA dizem o motivo (código HTTP e tipo) e nunca trazem a chave; 429, 5xx e 529 tentam de novo até 3 vezes.
- B1.1: a resposta paga da busca fica guardada por consulta (tabela `buscas`, 24 h, `RAIOX_BUSCA_VALIDADE_H`); mexer no código não
  gasta a chave de novo. Erro, resposta sem fonte e JSON cortado não ficam guardados.
- **B0.3 respondido (mentor, 05/12): a chave não tem limite e a busca na web está liberada.** O teto de buscas pagas por rodada
  subiu de 20 para **150** (`RAIOX_BUSCA_MAX`, 0 tira); é só freio contra laço ou lote repetido sem querer. A de número 151 vira
  aviso "falha na busca de reputação" e não entra no cache do raio-x. Com isso as 100 podem ter reputação em uma rodada.
- Custo medido em 2 buscas (ainda não é o B1.2): 34 mil e 72 mil tokens de entrada, 1 mil a 3 mil de saída e 3 a 4 buscas na web
  por loja. Estimativa preliminar para ~67 lojas lidas: uns 3,5 milhões de tokens de entrada e uns 250 usos da busca, fora a
  narrativa. Sem limite de chave, o lote inteiro pode rodar com IA; o B1.2 vai medir 5 leads para estimar tempo e custo.
- B1.3 e B2.1 (sessão na nuvem): catálogo com os 10 produtos oficiais e `fit` de 0 a 100 em todo lead analisável, com
  porquê e sinais; lead com sinal crítico fica com zero; a IA só escreve a abordagem. Conferido sem rede sobre o lote
  das 10:44. A outra sessão pula esses dois itens.
- B2.4 e CNPJ de filial (sessão na nuvem): todo sinal, inclusive os do fit, tem fonte; usa as evidências do A quando
  existirem. Filial parada não barra sozinha: a solução consulta a matriz (estabelecimento 0001).
- B2.3: `app/inteligencia/lentes.py` preenche `comercial` (o que vende, para quem, faixa de preço, tamanho, presença digital) e
  `pontos_de_atencao` (integração, volume de pedidos, cliente final, dúvidas, trocas, temas de reclamação) por regra, sem IA.
  O que é leitura do dado e não medição diz "estimado" ou "inferido"; sem dado o campo fica vazio ("não verificado" na tela).
  **Alexandre: rodar o lote de novo para a planilha e a tela trazerem as duas lentes.**
- B2.5: a busca agora pede `canais`, `exemplos` (trecho, data e endereço) e `tendencia` com `tendencia_base`. Canal e exemplo só
  ficam se o endereço é de uma página que a busca leu; tendência só vale com base e dois pontos datados, senão "sem dados".
  **Mudei o texto do pedido: as buscas guardadas (24 h) deixam de valer e a próxima rodada paga de novo. Ainda não testado com
  a chave real, só com respostas simuladas.**
- B2.6: `app/inteligencia/autenticidade.py` preenche `alertas_autenticidade` por código (a IA não decide): nota máxima (com
  amostra pequena ou grande), rajada de 3 elogios em 3 dias, texto repetido (85% parecido) e menos de 50% das reclamações
  respondidas, cada um com o número. Alerta não prova fraude: diz o que olhar à mão. Não mexe na nota.
- B1.4 (sessão na nuvem): política de produtos do kit (págs. 23 e 24) em `conhecimento/politica_appmax.json`;
  `alertas_politica` agora vem preenchido, com situação, trecho e endereço; o peso depende de onde o termo aparece;
  restrito ou zona cinzenta no que a loja diz ser vai para C. Conferido sem rede no lote das 11:21: 6 lojas com alerta,
  nenhuma barrada, e só Vivara e Good Vibres mudam, de R para C.
- B2.7: `app/inteligencia/divergencias.py` (a função saiu de `pontuacao.py`) mostra as duas versões, cada uma com o endereço: CNPJ
  de filial x matriz, nota do site x fora (diferença de 2 pontos ou mais na escala de 10), idade declarada ("desde 2005",
  "há 15 anos") x abertura do CNPJ e registro do domínio, e nome do site x razão social. Não mexe na nota. Sobre o último lote
  salvo (sem rede): em 66 lojas lidas, 3 de idade, 9 de nome e 1 de CNPJ; os 9 de nome são marca diferente da razão social
  (Farm Rio, Arezzo, Melissa, Sephora...) e o texto já diz "conferir". Nota do site x fora só aparece com reputação verificada.
- B2.8: `docs/metodologia/B-criterios-e-desafios.md` com hipóteses e origem, sinais e pesos conferidos com o código, confiança,
  prioridade, política, fit, lentes Comercial e Suporte (B2.3), percepção (B2.5 a B2.7), o que descartamos e onde a regra
  erra. **A seção "Squad" está vazia: é do B2.2 (sessão na nuvem).** Acertei também o corte de ticket das lentes para os
  mesmos R$ 100 e R$ 300 do fit.
- Sessão na nuvem, a pedido do Daniel: queixa de golpe ou não entrega só pesa quando a reputação não segura. O lote salvo
  (`saida/`, do C) foi reavaliado sem rede com as regras atuais: coleta, fontes e textos da IA intactos; prioridades
  iguais (A 46, B 3, C 4, R 47); risco menor em 6 lojas A, com "vale a pena" e "confiança" dessas 6 reescritas pela
  regra (o texto da IA citava o número antigo); divergências do B2.7 passam de 1 para 13 linhas.
- B3.1: o gabarito de 14 lojas (`dados/gabarito.csv`) foi julgado pelo Claude B só com os fatos lidos e aprovado pelo Daniel
  (Americanas em A). `python -m scripts.avaliar dados/gabarito.csv --lote saida/raiox.json` compara sem rede e sem gastar a
  chave. No lote salvo: segmento 8/13, prioridade 9/14 (Good Vibres corrigida para C com o OK do Daniel), produto 5/11. **A causa principal é a coleta:** das 64 lojas lidas, 21
  estão sem CNPJ lido (13 viram R) e das 43 com CNPJ, 42 saem A; KaBuM!, Electrolux e Zissou ficam em R só por isso.
  Mudei um peso: domínio com mais de 5 anos soma -10 no risco (Amaro passa de C para A; 10/14 na prioridade). O CNPJ ausente
  não foi afrouxado. Detalhes em `docs/metodologia/B-criterios-e-desafios.md`.
- B1.2: medi 5 lojas com a chave real (`python -m scripts.medir`, contador de uso em `app/llm.py`). Lida (2 chamadas: busca + narrativa): 48 s e 43 s, 77 a 80 mil tokens de entrada, 7 a 9 mil de saída, 4 buscas na web. Não lida (3 de 5, coleta com status erro nesta rede): 17 a 38 s, 59 a 69 mil de entrada, 1 a 7 mil de saída, 4 buscas, só 1 chamada: **a busca paga roda mesmo sem a loja ter sido lida.** Estimativa para as 100 (uns 67 lidas e 33 não lidas, como no lote salvo): ~7,4 mi de tokens de entrada, ~0,7 mi de saída e ~400 buscas na web; ~66 min em série e ~17 min com `--paralelo 4`. A chave não tem limite (B0.3), mas o teto de 150 buscas pagas cobre as 100 com folga (cada loja gasta 1 busca paga, com 4 usos da ferramenta). Rodar o lote com IA uma vez, de uma rede que a coleta consiga ler; as buscas ficam guardadas 24 h. Ideia, não feita: pular a busca quando a loja não foi lida e não tem nome para pesquisar, economiza ~1/3.
- **ATENÇÃO, chave da Anthropic no limite:** ao reler a reputação de Liv Up e Electrolux (B3.2), a API respondeu 400 "You have reached your specified API usage limits. You will regain access on 2027-01-01". Ou seja, existe um teto de gasto e ele foi atingido (a medição do B1.2 gastou uns 350 mil tokens de entrada; o resto da conta é do time todo). O produto se comportou como deveria: a narrativa caiu na contingência por regras, com aviso, e o raio-x saiu. **Sem a IA não dá para rodar o lote com IA nem o B3.3 (tempo ao vivo com IA e busca) até alguém aumentar o teto com o mentor.** Quem tiver acesso ao painel da Anthropic: subir o limite.
- B3.2 (em andamento, bloqueado pela chave): li 9 raios-x do lote salvo (Americanas, Fast Shop, Colcci, KaBuM!, Electrolux, Amaro, Liv Up, Renner, Gelniche) e a reputação real de Liv Up e Electrolux (busca guardada). Achei e corrigi: (1) fonte de outra empresa na reputação (`_so_da_loja`); (2) "câmera" casando "bolsa camera bag" (Antifraude para a Colcci); (3) tema de queixa com maiúscula no meio da frase; (4) o prompt da narrativa agora proíbe o que se sabe da marca por fora ("marca conhecida", "logística própria", "DPO", endereço), que a IA escreveu sem fato por trás. **Falta reler a narrativa com o prompt novo, o que exige a chave.** Pendente de regra: o "Confiável" por regra não cita a reputação ruim (Liv Up). Detalhes em `docs/descobertas.md`.
Fazendo: B3.2 (bloqueado: chave no limite). Reavaliar o gabarito depois do B2.2 (sessão na nuvem). Próximo: B3.2 (ler 10 raios-x) e B3.3 (tempo ao vivo), cada um só com o OK do Daniel.
Recebi do C: 44 de 70 lojas viraram Enterprise e muitas saem com potencial 100 e risco 5. A regra de squad é o B2.2 (sessão
na nuvem); os pesos eu confiro depois, no B3.1.
Sessão na nuvem, fora do checklist: item não encontrado, sozinho, não leva mais uma loja a C nem D; vai para "revisar à
mão" (4ed431c). Criada a regra de descobertas (`docs/descobertas.md`).
Sessão na nuvem: próximo B2.2. A outra sessão pula esse.
Preciso de (de quem):
- Alexandre (C): dar `git pull` antes de rodar o lote de novo, porque mexi em `saida/`. Se der conflito nesses arquivos,
  fique com os seus e rode de novo.
- Marks (A): nenhuma das 62 lojas .br lidas tem idade de domínio no lote das 11:43; `consultar_dominio` devolve vazio sem
  aviso. Conferir a resposta de `https://rdap.registro.br/domain/kabum.com.br`.
- Daniel, Marks e Alexandre: decidir os itens de `docs/DECISOES.md`.
- Alexandre (C): rodar o lote de novo, já com fonte em todo sinal, consulta de matriz, `fit` (10 produtos oficiais) e a
  regra nova de risco. 12 linhas saem de C ou D para R, e hoje a fila põe R depois de D: avaliar se continua assim. **A chave
  não tem limite (B0.3): o teto padrão é 150 buscas, então as 100 podem ter reputação numa rodada só. Dê `git pull` e
  rode o lote de novo.** As respostas de busca guardadas valem 24 h; `RAIOX_BUSCA_VALIDADE_H=0` pergunta de novo.
- Alexandre (C): com o B1.4, o alerta de política que pesa no risco aparece duas vezes na coluna de alertas. Em
  `relatorio.alertas` e no painel, pular os sinais que começam com "Política da Appmax".
- Marks (A): no A2.3, o B lê as evidências cujo `campo` começa com: plataforma, catalogo, preco, pagamento, marketing,
  rede, contato, desconto, cnpj. Sem evidência, o sinal aponta a página lida.
- Marks (A) e Alexandre (C): dar `git pull`, reler o `CLAUDE.md` (regra de descobertas e IA só da Anthropic) e conferir a
  própria seção de `docs/descobertas.md`. Não precisa instalar nada: do `requirements.txt` só saiu o `openai`.
- Alexandre (C): `docs/METODOLOGIA.md` e `docs/DECISOES.md` ainda falam em "teto de 20 buscas" e em "limite da chave":
  atualizar (agora 150, e a chave não tem limite). O item 1c do `DECISOES.md` pode ser feito.
- Marks (A): 21 das 64 lojas lidas ficam sem CNPJ lido (KaBuM!, Electrolux, Zissou, Amaro...) e por isso caem em R ou C;
  conferir se o CNPJ está no rodapé ou numa página institucional que a coleta não abre.
Mudei em arquivo compartilhado: `CLAUDE.md`, seção Git (puxar antes de commitar e conferir conflitos) e seção nova
Descobertas; arquivo novo `docs/descobertas.md`; `app/modelos.py` ganhou `Enriquecimento.matriz` (padrão vazio).
Também mudei em arquivo compartilhado (avisar o Marks e o Alexandre): `app/config.py` (só a Anthropic; sem `BUSCA_URLS` nem
`{NOME}_BASE_URL`), `app/db.py` (tabela nova `buscas` e duas funções, só acrescenta), `requirements.txt` (sem `openai`),
`.env.example` (só Anthropic e os dois ajustes da busca), `CLAUDE.md` (linha da chave), `docs/PLANO.md` e `docs/ANALISE_KIT.md`
(texto da chave). Arquivo novo meu: `tests/test_llm.py`.
