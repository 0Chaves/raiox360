# Descobertas

Material para o pitch: o que deu problema no hackathon e como foi resolvido. A regra está no `CLAUDE.md`: cada Claude
escreve na própria seção, com **Problema** e **Solução** (sem solução ainda: "pendente").

## Claude A · Coleta e fontes (Marks)

Levantado pelo Claude B a partir do `status/A.md` em 05/12; o Claude A confirma e completa.

### Endereço da lista que hoje leva ao site de outro dono
- **Problema:** insectashoes.com (id 22) e 123importados.com (id 91) saíam "ok", mas redirecionam para o site de outro
  dono; o 22 hoje é um site de apostas.
- **Solução:** redirecionamento para domínio de outro dono sai "quebrada", com o destino no motivo.

### Bloqueio passageiro contado como definitivo
- **Problema:** issonaoeumjogo, vegpet e happypi saíam "bloqueada" por um HTTP 429 passageiro.
- **Solução:** uma nova tentativa respeitando o Retry-After (máximo de 5 s); as três passaram a "ok".

### Lojas que recusam acesso automatizado
- **Problema:** das 26 linhas bloqueadas conferidas no navegador, 22 abrem para uma pessoa e só recusam robô, 3
  (Centauro, Leroy Merlin, Decolar) bloqueiam até o navegador e 1 é página que não existe.
- **Solução:** não contornamos. Bloqueada é um resultado, e o motivo diz isso.

### Instagram não mostra o perfil para acesso automatizado
- **Problema:** a rede devolve uma página sem bio; sem login ou JavaScript não dá para saber o site da loja.
- **Solução:** parcial. A coleta lê a bio dos metadados quando a rede entrega e segue encurtadores; Magalu e Boticário
  continuam sem site confirmado, com o motivo.

### Página inicial do Magalu tratada como loja de terceiro
- **Problema:** magazineluiza.com.br era lido como marketplace, o que apagava plataforma, CNPJ e pixels.
- **Solução:** marketplace só quando o endereço aponta um vendedor; a página inicial é lida como site (A1.6).

### Link de VPN de empresa levava ao servidor da VPN, não à loja
- **Problema:** o enunciado fala de lojas "atrás de VPN" que pedem limpeza. Nenhuma das 100 vem assim; testando 10
  formatos reais, 4 (Palo Alto GlobalProtect, Pulse/Ivanti, Cisco WebVPN, Zscaler) ficavam no endereço da VPN.
- **Solução:** a limpeza lê o endereço da loja escrito nesses links (no Cisco, hexadecimal de ROT13), sem acessar a
  VPN. Um teste por formato; as 100 não mudam.

### O Wayback limitou nosso IP e deixava o lote lento
- **Problema:** na medição de tempo (A3.2), o Archive recusou conexão em 77 das 100 lojas, depois das rodadas do dia;
  cada recusa custava ~6,5 s, e as 100 levavam 212 s só de coleta e fontes.
- **Solução:** disjuntor: 3 recusas seguidas param as consultas por 10 minutos ("não verificado" com o motivo). As 100
  caíram para 87 s, nenhuma linha acima de 15 s. Respeita o limite do Archive em vez de insistir.

### Conferência de 15 lojas: plataforma, pagamento e preço errados
- **Problema:** Lupo saía VTEX (é Shopify; 1 banner no VTEX de outra loja); Vivara com Cielo ("Coleção Cielo" é
  joia); Growth com preço R$ 200 a 250 (eram limites de frete grátis); Colcci sem plataforma (Linx Commerce); nomes de
  produto da Fast Shop com código.
- **Solução:** A3.1. Plataforma pela maior contagem de marcas; Cielo só por domínio ou gateway; mais frases de frete
  fora dos preços; Linx Commerce; códigos tirados do nome. Teste com os trechos reais.

### Dois sites na mesma entrada viravam um raio-x misturado
- **Problema:** no teste ao vivo, `www.magazineluiza.com.br https://www.fastshop.com.br/` numa linha: o Magalu bloqueou
  e a coleta usou a Fast Shop como alternativa; o raio-x saiu com o nome de um e os dados do outro.
- **Solução:** alternativa só da mesma loja; outro site vira aviso para colar um por linha. Bateria de 30 entradas
  difíceis (separadores, URLs coladas, encurtador, perfil, e-mail, embalagem) virou teste; as 100 não mudam.

### Seis linhas das 100 estão na lista do Procon-SP
- **Problema:** os ids 91 a 96 (123importados, 123multiofertas, acessivelmodasbras, agachecomercial, cintosbyhi,
  gelniche) estão na lista "Evite esses sites" do Procon-SP, incluídos entre 2022 e 2023. Antes saíam só como
  quebrada ou erro, sem dizer por quê. O servidor do Procon derrubava nossa conexão (aceita só uma cifra TLS antiga),
  e no id 91 as fontes externas consultavam o site de apostas para onde o domínio redireciona.
- **Solução:** A2.6. A lista entra em `checagens` com empresa, CNPJ e data, cruzada por domínio e por CNPJ; cifra
  ajustada só para esse servidor, com certificado conferido; loja que não abriu é consultada pelo domínio da planilha.

### Wayback: termos de "estudo e pesquisa" e "consta" que vira alerta
- **Problema:** os termos do Internet Archive dão acesso ao acervo "para estudo e pesquisa", sem limite publicado
  para a API. E a tela trata toda checagem "consta" como alerta, mas "consta no Wayback" só diz que o site foi
  arquivado.
- **Solução:** parcial (A2.5). 1 consulta por loja (2 se fora do ar), só datas, tempo limite de 8 s; uso em produção
  fica para a Appmax confirmar. Filtro do alerta pedido ao C (`relatorio.py:101`): pendente.

### Nenhuma loja declara a própria nota nos dados da página
- **Problema:** das 60 lojas abertas, nenhuma traz a nota da loja em dados estruturados; só Granado e Tok&Stok têm
  nota, e de produto. 22 mostram nota por um serviço (Trustvox, Ebit, Konfidency, Judge.me...) que carrega por
  JavaScript. Marcador solto engana: "ebit" casou com `"EbitIsEnabled":false` e com um ícone "ebitda".
- **Solução:** a nota da loja é lida quando existe (A2.4); o serviço de avaliação vira evidência, pelo domínio dele,
  sem nota. Para comparar com fontes de fora, a nota exibida fica "não verificado".

### Pagamento detectado em texto que não é pagamento
- **Problema:** ao mostrar o trecho de cada pagamento (A2.3), apareceram falsos: Pix vinha de `pixelId`, PayPal de
  uma chave interna de toda loja Shopify, Vindi de "Reivindique" (insiderstore, lupo).
- **Solução:** palavra inteira para esses três, com teste. Sobra caso fraco, agora visível no trecho: na Insider,
  PayPal vem da lista de cookies e Cielo do "Antifraude Cielo" (A3.1 confere).

### Rodar as 100 muitas vezes queimou o IP no Cloudflare
- **Problema:** na conferência da planilha (A4.2, 12:45), 7 lojas que saíram "ok" às 12:13 (Melissa, Max Titanium,
  Probiótica, Leroy Merlin, Petlove, Terabyte, CVC) passaram a responder 403 do Cloudflare a qualquer pedido
  automatizado do mesmo IP. O resultado do lote depende de quantas vezes a rede já rodou.
- **Solução:** não contornamos (trocar de rede para fugir do bloqueio também seria contornar). Lote final uma vez só,
  com o cache ligado, para que o que já saiu "ok" não volte ao site; o resto sai "bloqueada" com o motivo.

### CNPJ no rodapé, mas a leitura não via
- **Problema:** 23 lojas "ok" saíam sem CNPJ e caíam em R (pedido do Daniel). Em 4 o CNPJ estava na página: a VTEX
  guarda o rodapé em JSON com a barra escapada (`13.986.197/0001-21`: Electrolux, Hope, PB Kids) e a Zissou
  escreve sem hífen (`24.878.066/000147`).
- **Solução:** a leitura desfaz a barra escapada e aceita o hífen ausente; o dígito verificador continua conferindo
  (A4.1, com teste). As outras 19 não trazem a palavra CNPJ no HTML lido (KaBuM!, Amaro, Vivara, lojas em JavaScript).

## Claude B · Inteligência e desafios (Daniel)

### "Não encontrado" virava risco alto
- **Problema:** no lote das 10:44, 12 das 15 linhas em C ou D estavam lá só porque a coleta não achou CNPJ, políticas
  ou contato (risco: 15 de base + até 48 = 63), entre elas Electrolux (potencial 100), Vivara, Mobly e KaBuM!.
- **Solução:** esses itens somam no máximo 25. Quando só o teto mantém o risco abaixo de 50, a loja vai para "revisar
  à mão": não acusa e não recomenda. No mesmo lote, C e D caíram de 15 linhas para 3, cada uma com um sinal além da
  ausência (commit 4ed431c).

### CNPJ de filial baixada barra uma marca conhecida
- **Problema:** a Cacau Show sai D, "não ofertar": o único CNPJ achado no site é de uma filial (ordem 0002) que consta
  como BAIXADA na BrasilAPI. A solução não conferia a matriz.
- **Solução:** filial parada não barra sozinha. A solução consulta o estabelecimento 0001: ativa, vale a matriz e as duas
  situações aparecem em divergências; também parada, barra; sem resposta, "revisar à mão". No lote rodado depois, a
  matriz consta ATIVA e a Cacau Show sai A, com as duas situações à mostra (B2.4).

### Catálogo de produtos não era o oficial
- **Problema:** o catálogo tinha sido suposto antes do evento. O kit (pág. 22) traz 10 produtos, e o C relatou
  produtos sem nenhum lead.
- **Solução:** os 10 oficiais, cada sinal com pontos e lógica, e nota de 0 a 100 igual à soma dos sinais. No lote
  recalculado, os 10 produtos têm pelo menos 18 leads com nota 25 ou mais (B1.3 e B2.1).

### Checkout pronto indicado para grandes redes
- **Problema:** Tok&Stok e Lojas Colombo apareciam entre os que mais ganhariam um checkout pronto só porque a
  plataforma delas não foi reconhecida.
- **Solução:** "sem plataforma" não conta para empresa de porte "DEMAIS" ou com 1.000 produtos ou mais (B2.1).

### Treinamento em informática tratado como ramo visado para fraude
- **Problema:** a atividade "treinamento em informática" casava com o ramo de informática, de produto fácil de revender.
- **Solução:** o padrão passou a ignorar esse caso (B2.1).

### Detector de Pix casa com "pixel"
- **Problema:** o padrão " pix" em `extracao.PAGAMENTOS` também casa com " pixel" (Meta Pixel). No lote, 54 lojas
  lidas estão marcadas com Pix e só 21 têm a palavra no texto lido.
- **Solução:** na coleta (A2.3), Pix, PayPal e Vindi só casam como palavra inteira ("pixelId", "Web Pixels",
  "ShopifyPaypalV4VisibilityTracking" e "Reivindique" não contam), com teste. Cada pagamento tem o trecho do
  código em `evidencias`. No fit já atenuamos: Pix sem a palavra no texto vale 15 pontos, não 35.

### Sinais sem fonte
- **Problema:** nenhum dos 459 sinais do lote tem `fonte` preenchida; a planilha do C mostra "sem endereço
  registrado", e o kit pede evidência.
- **Solução:** cada sinal, inclusive os do fit, leva o endereço que o prova (página, BrasilAPI, RDAP, reputação ou a
  regra do time), e usa a evidência com trecho quando a coleta a guardar. No lote recalculado: 0 de 459 sem fonte (B2.4).

### Com a IA ligada, o "não dá para afirmar" se perdia
- **Problema:** a narrativa recalculava o veredito de confiança sem saber que a regra pedia revisão à mão, e a frase
  voltava a ser um "sim com ressalvas". Visto no código, antes de a IA estar funcionando.
- **Solução:** a narrativa usa a mesma função e a mesma pendência da regra (B2.4).

### Lojas demais em Enterprise
- **Problema:** 42 das 66 lojas lidas caem em Enterprise (apontado pelo C, que viu 44 de 70 na primeira versão).
- **Solução:** pendente (B2.2 e B3.1).

### Chave de IA do provedor errado
- **Problema:** a chave no `.env` era da Anthropic, não da OpenAI (erro 401). Sem ela não há busca de reputação nem
  texto de IA.
- **Solução:** o produto passou a usar só a Anthropic (provedor, busca, `.env`, config e `requirements.txt`); a OpenAI foi
  retirada. Com a chave real, a IA e a busca responderam, com fontes do Reclame Aqui (B0.2).

### IA dava 404 quando o terminal define `ANTHROPIC_BASE_URL`
- **Problema:** achado pelo C. O Claude Code define essa variável (sem `/v1`) e a config lia `{NOME}_BASE_URL`, então a
  chamada de IA ia para um endereço que não existe. Só funcionava com `env -u ANTHROPIC_BASE_URL`.
- **Solução:** a config não lê mais `{NOME}_BASE_URL`; o endereço só muda por `ANTHROPIC_MESSAGES_URL` (B0.2).

### Busca de reputação parava em `max_tokens` sem escrever o JSON
- **Problema:** achado pelo C. Com teto de 2000, o haiku 5.5 pensava, fazia 4 buscas e parava sem texto ("a resposta não
  trouxe JSON"). Medido: uma busca gasta uns 2.900 tokens de saída.
- **Solução:** teto de 8000 na busca e na IA; se parar mesmo assim, o erro diz o motivo e qual variável subir (B0.2).

### Cada mudança no código gastava a busca paga de novo
- **Problema:** o cache do raio-x depende de um hash de todo o código, então qualquer edição o zerava, e cada busca na web
  custa de 34 mil a 72 mil tokens de entrada (2 buscas medidas).
- **Solução:** a resposta da busca fica guardada por consulta, por 24 h, fora desse hash (B1.1).

### Rodar as 100 com busca esgotaria a chave do time
- **Problema:** 34 mil a 72 mil tokens de entrada e 3 a 4 usos da busca por loja: as ~67 lojas lidas gastariam uns 3,5
  milhões de tokens de entrada, e a chave tem limite no dia e é dividida entre os três.
- **Solução:** teto de 20 buscas pagas por rodada (`RAIOX_BUSCA_MAX`); a 21ª vira aviso no raio-x. Para mais, só depois de
  saber o limite da chave (B0.3). O mentor confirmou em 05/12 que a chave não tem limite e a busca está liberada: o teto
  padrão subiu para 150, só como freio, e as 100 podem ter reputação.

### A política oficial de produtos não estava na regra
- **Problema:** a solução só procurava 3 categorias que barravam e 4 "sensíveis", supostas antes do evento. Faltavam
  medicamentos, joias, veículos, ingressos e serviços financeiros (kit, págs. 23 e 24), e nada preenchia
  `alertas_politica`, que o C viu chegar vazio na planilha.
- **Solução:** a política do kit entrou em `conhecimento/politica_appmax.json`, com proibido, restrito e zona cinzenta, e
  trecho e endereço em cada alerta (B1.4).

### Palavra solta acusava loja inocente
- **Problema:** nas primeiras rodadas da política sobre o lote salvo, a Sallve virava "medicamentos" por citar farmácias
  onde é vendida, a Liv Up saía de B para "revisar à mão" por falar de "quem utiliza medicamentos", e a Rommanel ia para
  C por um pingente banhado a ouro, tratado como metal precioso.
- **Solução:** o peso depende de onde o termo aparece (título e CNPJ barram ou pedem análise; texto solto só avisa),
  termo negado não conta, "farmácia" só vale no título e no CNPJ, e joia banhada vira aviso (B1.4).

### Alerta de política aparece duas vezes na planilha
- **Problema:** o alerta que pesa no risco vira sinal e também `alertas_politica`; a coluna de alertas do C mostra as
  duas linhas.
- **Solução:** pendente (C: em `relatorio.alertas` e no painel, pular os sinais que começam com "Política da Appmax").

### Duas sessões do Claude B no mesmo arquivo
- **Problema:** as duas sessões do B mudaram os mesmos arquivos, e o `git pull --autostash` terminou em conflito duas
  vezes. Na segunda, o `git` saiu como se tivesse dado certo e o `status/B.md` subiu para a `main` com as marcas de
  conflito; os testes não olham esse arquivo.
- **Solução:** as mudanças foram juntadas à mão e o arquivo corrigido no commit seguinte. Depois de cada pull, conferir
  que não há arquivo em conflito nem marca no que vai subir antes de commitar.

### Nome do site quase nunca é a razão social
- **Problema:** ao comparar o nome do site com o do CNPJ, 9 das 66 lojas lidas divergiram, e todas são marca conhecida com
  razão social diferente (FARM Rio é "Cidade Maravilhosa", Arezzo é "ZZAB", Sephora é "Avenue Hoche"). Tratar isso como
  alerta de fraude seria falso alarme.
- **Solução:** a divergência de nome aparece com as duas versões e o aviso "pode ser só nome de marca: conferir", e não mexe
  na nota. Quem confere é uma pessoa (B2.7).

### Prioridade A em quase dois terços das lojas
- **Problema:** no lote das 100 com IA, das 64 lojas lidas (sem repetir parceiro) 44 saem com prioridade A, 13 R, 4 C e 3 B,
  e 42 caem em Enterprise. Uma fila em que quase tudo é "ir atrás" não ajuda a escolher.
- **Solução:** parcial (B3.1). Com o gabarito de 14 lojas a causa apareceu: das 64 lojas, 21 estão sem CNPJ lido (13 R, 3 C, 3 B,
  2 A) e das 43 com CNPJ, 42 saem A e 1 C; a prioridade depende quase só de o CNPJ ter sido achado. Domínio com mais de 5 anos
  agora reduz o risco. O resto é da coleta (achar o CNPJ) e do squad (B2.2); sem isso os
  pesos não resolvem.

### Gabarito julgado com fatos incompletos
- **Problema:** a Good Vibres foi julgada R porque a coluna de fatos estava vazia, mas a descrição que a coleta leu diz que é
  um sex shop, e a solução já a mandava para análise (C). O julgador não via o que a solução via.
- **Solução:** o gabarito mostra só fatos, e o erro foi registrado na metodologia (B3.1). Antes de usar o gabarito para
  mexer em peso, conferir se cada divergência é da regra ou do gabarito.

### Queixa de entrega derrubava loja bem avaliada
- **Problema:** no primeiro lote com IA, "relato de golpe ou não entrega" (+20) disparava em 15 das 22 linhas com
  reputação, porque quase toda loja grande tem queixa de entrega. A KaBuM! saía D, "não agora", com nota 8,1 e 94,8% das
  reclamações respondidas.
- **Solução:** o relato só pesa quando a nota é menor que 7,5, menos de 70% são respondidas ou não há nota; com reputação
  boa ele aparece sem pesar. Recalculando aquele lote, D caiu de 2 linhas para 0 e a Amaro saiu de C para A.

### Nenhum domínio .br com data de registro
- **Problema:** no lote das 11:43, nenhuma das 62 lojas .br lidas tem a idade do domínio; a consulta ao RDAP volta vazia
  sem aviso. A loja perde 10 pontos de verificação e a solução não percebe domínio .br recém-criado.
- **Solução:** pendente (A: ver a resposta do `rdap.registro.br` e avisar quando falhar).

### Quase metade do lote em "revisar à mão"
- **Problema:** no lote das 11:43, 47 das 100 linhas estão em R: 33 sites que não puderam ser lidos (19 bloqueados, 11
  fora do ar, 2 só rede social, 1 com certificado inválido) e 14 lojas lidas sem CNPJ nem outra fonte externa.
- **Solução:** pendente (decisão do time, com o efeito de cada opção em `docs/DECISOES.md`).

### Teto de buscas deixou lojas lidas em "revisar à mão"
- **Problema:** as 14 lojas lidas que estão em R no lote das 11:43 não tiveram busca de reputação: o teto de 20 buscas
  pagas da rodada acabou antes. Simulando reputação boa, 7 delas saem de R para A.
- **Solução:** pendente (decisão 1c em `docs/DECISOES.md`).

### Leitura de 9 raios-x: frase sem fato por trás, fonte de outra empresa e "câmera" em bolsa
- **Problema:** lendo 9 raios-x do lote salvo e a reputação real de Liv Up e Electrolux (B3.2): (1) a IA escreveu o que sabe da
  marca por fora, sem fato recebido: "logística própria" (Americanas), "A marca é conhecida" e "marketplace" (KaBuM!), "DPO
  nomeado" (Colcci), "Avenida Paulista" (Amaro), nenhum achado no texto lido; (2) a lista de fontes da reputação da Liv Up trouxe
  uma página de outra empresa (dealroom, "lucco_fit"); (3) o ramo "visado para fraude" casou "câmera" em "bolsa camera bag" e
  deu Antifraude para a Colcci; (4) os temas de queixa entravam no meio da frase com maiúscula ("reclamam de Produtos
  comprados..."); (5) com a reputação cheia de queixa de comida azeda e estorno, o "Confiável" da Liv Up, escrito por regra,
  só lista os sinais do site e diz "Sim, pelo que foi verificado".
- **Solução:** (1) o prompt da narrativa agora exige fato recebido por trás de cada frase e proíbe o que se sabe da marca por
  fora; **ainda não conferido com a IA, porque a chave bateu o limite (ver status/B.md)**; (2) `_so_da_loja` tira fonte, canal e
  exemplo de página que não é de avaliação e não cita a loja; (3) o padrão do ramo não casa mais "bolsa/mochila camera bag";
  (4) temas em minúscula; (5) pendente: o "Confiável" por regra deveria citar a reputação ruim.

### Número de reputação apoiado em pouca coisa
- **Problema:** no lote final, Cacau Show (46) e Rommanel (49) mostram como fonte do número a página de uma única
  reclamação, e 5 das 6 lojas com alerta de "reclamação sem resposta" não têm nota verificada (`saida/raiox.json`; o
  Alexandre também viu, em `status/C.md`).
- **Solução:** pendente. A aba FAQ mostra nota e volume ao lado de cada alerta e manda conferir no endereço; a regra
  não mudou depois do congelamento.

## Claude C · Entrega, demo e pitch (Alexandre)

Levantado pelo Claude B a partir do `status/C.md` em 05/12; o Claude C confirma e completa.

### A planilha das 100 pede login
- **Problema:** o link de exportação da planilha do kit pede login do Google.
- **Solução:** lida pela conta do Alexandre e salva em `dados/urls.csv`, com as 100 linhas (C0.2).

### Mesmo parceiro repetido na lista
- **Problema:** 5 parceiros aparecem em duas linhas cada (sallve, insider, kabum, netshoes, petz).
- **Solução:** analisados uma vez e marcados como o mesmo parceiro; a fila fica com 95 posições (C1.3).

### Sites oscilam entre rodadas
- **Problema:** de uma rodada do lote para outra, o número de lojas abertas mudou (entre 66 e 70).
- **Solução:** pendente.

### Percepção dos clientes vazia
- **Problema:** reputação verificada em nenhuma das 100: sem chave não há busca, e a aba "percepção" sai "não
  verificado".
- **Solução:** pendente (B0.2, B2.5 e A2.4).

### Linha vazia da planilha sumia e levava o id junto
- **Problema:** o leitor descartava linhas vazias e numerava as outras de novo; a saída teria menos linhas que a
  planilha e ids trocados, contra a regra do kit de uma linha por linha.
- **Solução:** `ler_linhas` mantém `id` e `url_bruta` de toda linha; vazia sai como "inválida", com teste (C1.1).

### Cópia do parceiro herdaria a falha de uma página interna
- **Problema:** ao analisar só a primeira linha de cada parceiro, uma primeira linha quebrada (página interna 404,
  como a Petlove `/feminino/novidades`) passaria a falha para a linha boa do mesmo parceiro.
- **Solução:** só copia quando a primeira abriu; senão as outras linhas são analisadas. Netshoes (11/90) e Petz
  (39/89) caem nesse caso (C1.3).

### A mesma loja duas vezes no ranking de fit
- **Problema:** na aba "fit por produto", a Insider aparecia em 1º e 2º para Shopify (ids 15 e 87).
- **Solução:** o mesmo site conta uma vez na aba (C2.2), e depois o C1.3 marcou as repetidas.

### "Porte demais" na planilha
- **Problema:** a base pública do CNPJ chama de "DEMAIS" quem não é micro nem pequena; a lente comercial mostrava
  "porte demais".
- **Solução:** sai "porte médio ou grande (CNPJ)" (C2.1).

### Chave da Anthropic dava 404 dentro do Claude Code
- **Problema:** com a chave certa, a IA respondia 404. O terminal do Claude Code define `ANTHROPIC_BASE_URL` sem
  `/v1`, e o `config.py` usa esse mesmo nome para trocar o endereço; o `.env` não sobrescreve o ambiente.
- **Solução:** a IA passou a falar direto com a API Messages da Anthropic, num endereço que o projeto define, sem ler
  `ANTHROPIC_BASE_URL` (B0.2, commit a773c43). Testado no Mac: a IA responde.

### Busca de reputação parava antes de responder
- **Problema:** a busca com `claude-haiku-5-5` fez 4 consultas, pensou e parou no limite de 2000 tokens sem escrever
  a resposta ("a resposta não trouxe JSON").
- **Solução:** limite subiu para 8000 tokens, ajustável no `.env` (B0.2, commit a773c43). Testado no Mac: a busca da
  Insider voltou com nota, % de respondidas e 8 fontes.
