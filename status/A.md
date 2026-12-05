# Status A · Marks

Atualizado: 05/12 14:03, A4.2 pronto (lote final conferido)

## Alexandre: número do `docs/PITCH.md` que não bate com a planilha entregue

O bloco 2 diz "32 lojas não puderam ser lidas: 18 bloqueiam robôs...". Na `saida/raiox.xlsx` da tag `entrega` são
**34 não lidas: 20 bloqueadas**, 11 quebradas, 2 sem_site e 1 erro (66 ok). Confira qual vale antes de falar.

## A5.1: fala do Marks no pitch (2 min, números do lote final)

No `docs/PITCH.md` o Marks tem 1 minuto (1:15 a 2:15). Versão curta: itens 2, 4 e 5 abaixo.

1. **O problema (15 s):** "A planilha chega como na vida real: maiúsculas, rastreio de anúncio, página interna,
   Instagram, encurtador, site fora do ar. Antes de analisar, é preciso saber qual é a loja."
2. **Limpeza (25 s):** "30 formatos de entrada testados: rastreio, embrulho do Google, encurtador, até link de VPN.
   No Instagram, sem login, lemos o perfil público: o @sallve levou ao sallve.com.br e foi marcado como o mesmo
   parceiro de outra linha. São 5 parceiros repetidos nas 100."
3. **Leitura com prova (25 s):** "Quando a loja abre, lemos até 5 páginas: o que vende, faixa de preço, plataforma,
   pagamentos, CNPJ e políticas. Cada dado vem com o endereço e o trecho de onde saiu. 66 lojas lidas; 52 com CNPJ
   conferido pelo dígito verificador."
4. **Quando não dá (30 s):** "Toda linha diz o porquê: 11 quebradas (o id 22 redireciona para um site de outro dono),
   20 bloqueadas. Proteção contra robôs a gente não força. A bloqueada vai para revisão humana e buscamos o que dá
   sem tocar no site: a cópia arquivada no Wayback recuperou o CNPJ e o que vendem de 6 delas, como Centauro e Petz."
5. **Fontes externas (20 s):** "As 7 fontes do kit, com os termos conferidos antes de automatizar. A lista do
   Procon-SP achou 6 das 100 entre os sites a evitar (ids 91 a 96). Sem acesso permitido, sai 'não verificado' com o
   link, nunca 'não consta'."
6. **Fecho (5 s):** "Cada erro achado virou teste: 232 hoje."

Perguntas prováveis:
- **Por que não contornar o bloqueio?** É o site dizendo não. No produto real, o parceiro quer entrar na Appmax: no
  onboarding ele libera o robô ou dá acesso ao catálogo da plataforma dele.
- **Quanto confiam em cada fonte?** Alta: BrasilAPI, RDAP, Procon. Média: o site, que é a loja falando de si. Baixa:
  a cópia do Wayback, de data passada, marcada assim.
- **Onde a coleta erra?** Site montado em JavaScript (lê pouco); 20 lojas lidas sem CNPJ no HTML; nenhuma das lojas
  lidas declara a própria nota em dados estruturados (22 usam Trustvox, Ebit...); o Cloudflare passou a recusar o
  nosso IP depois de muitas rodadas, e o cache segurou 6 das 7.
- **Com mais tempo?** Busca pelo nome, marketplaces onde a loja vende, DNS e certificado, dados abertos do
  consumidor.gov.br.

## A4.2 pronto: lote final (commit 797898c, 13:57) conferido. Pode entregar.

- **Estrutura ok:** 100 linhas, ids 1 a 100, `url_bruta` igual à entrada (só o 86 sai entre aspas), nenhum alerta
  sem fonte, nenhum alerta do Wayback. Status: ok 66 · bloqueada 20 · quebrada 11 · sem_site 2 · erro 1.
- **Correções da coleta entraram:** Lupo Shopify, Colcci e Mundo Verde Linx, Elgato Nuvemshop; CNPJ de Electrolux,
  Hope, PB Kids e Zissou (as 4 em A); Procon-SP nos ids 91 a 95; cópia do Wayback em 6 das 20 bloqueadas (Zattini,
  Centauro, Boticário, Quem Disse Berenice, Petz, Reserva), todas em R e sem squad, como deve ser sem o site ao vivo.
  O cache funcionou: das 7 que o Cloudflare passou a recusar, 6 saíram "ok" (só a Leroy Merlin, que bloqueia até
  navegador, ficou bloqueada).
- **10 linhas conferidas contra o site agora** (1, 7, 10, 13, 21, 22, 28, 44, 51, 86): status, site, plataforma, CNPJ e
  faixa de preço batem. A Terabyte (44) hoje dá 403, mas saiu "ok" do cache das 12:13, com os dados daquela leitura.
- **Para você decidir, Alexandre:**
  1. Coluna "loja" do id 18 (Melissa) mostra **"FILIAL N. 1"**: é o nome fantasia da BrasilAPI. Se a Melissa
     aparecer na demo, isso chama atenção. Sugestão: quando o nome fantasia for "FILIAL..." ou vazio, usar a razão
     social ou o título do site.
  2. "CS: oferecer depois" continua vazia nas 100 (lente CS do kit, pág. 5).
  3. Posição na fila: 5 posições repetidas (7, 9, 63, 68, 72), que são as linhas do mesmo parceiro (86 com 28 etc.).
     A fila vai até 95. Se for de propósito, diga no pitch: "o mesmo parceiro fica na mesma posição".
- **A4.1:** "Endereços" e "logo da centauro" saíam como categoria na cópia do Wayback. Corrigido no código, com
  teste; não precisa rodar o lote de novo por isso (é só texto da coluna "o que vende" de 2 bloqueadas).

## ⚠ Alexandre, antes do lote final das 13:45 (leia primeiro)

1. **Rode o lote final uma vez só, com o cache ligado.** O Cloudflare já recusa o nosso IP: 7 lojas que saíram "ok"
   às 12:13 hoje dão 403 (ids 18, 32, 35, 38, 41, 44, 60). Com o cache, o que já saiu "ok" não volta ao site.
   **Correção:** tirei a sugestão de trocar de rede (4G). Trocar de IP para fugir de um bloqueio é contornar, e a regra
   do time não deixa. O que ficar bloqueado sai "bloqueada", com o motivo.
1b. **Daniel, CNPJ (seu pedido):** 2 erros de leitura corrigidos, com teste. Rodapé em JSON da VTEX com a barra escapada
   (`13.986.197/0001-21`) e CNPJ sem hífen (`24.878.066/000147`). Electrolux (7), Hope (20), PB Kids (52) e
   Zissou (56) passam a ter CNPJ. KaBuM! (3, 88), Amaro, Vivara e as lojas em JavaScript não trazem a palavra CNPJ
   no HTML da página inicial; ficam sem, com a página lida apontada.
2. **O lote precisa ser rodado de novo de qualquer jeito**: a `saida/` atual é anterior à plataforma corrigida
   (ids 6, 21, 59, 64), ao Procon-SP (91 a 96) e ao Safe Browsing. Detalhes na seção abaixo.
3. "CS: oferecer depois" está vazia nas 100: confira se é esperado.

## Atualização 13:35: loja bloqueada ganha a cópia do Wayback (pedido do Marks)

Em `enriquecimento.checagens`, fonte "Wayback Machine (cópia arquivada)", resultado "não verificado": plataforma,
categorias, pagamentos e CNPJ da última cópia da página inicial, com a data e o endereço da cópia. Se a cópia traz
CNPJ, a BrasilAPI preenche `empresa` (a `fonte` diz que o CNPJ veio da cópia). Ex.: Terabyte (44) sai com
"TERABYTE ATACADO E VAREJO..." e CNPJ 07.993.973/0001-18. Sem tocar no site da loja. Se o Archive recusar (hoje ele
está recusando o nosso IP às vezes), nada é acrescentado e o lote segue. Daniel: `empresa` pode vir preenchida em
loja bloqueada; confira se a pontuação lida bem com isso. Busca pelo nome, marketplaces e DNS ficaram de fora (chave
no limite e sem tempo).

**Alexandre, preciso de 1 linha no `relatorio.py` para isso aparecer na planilha:** hoje `alertas()` (linha 108) só
mostra checagem "consta", então a cópia do Wayback ("não verificado") só aparece na tela e no JSON. Na planilha só
entram o CNPJ e a razão social. Sugestão: na coluna "comercial: o que vende" de loja bloqueada, usar o detalhe da
checagem com `fonte == "Wayback Machine (cópia arquivada)"`, com o endereço dela como fonte.

## Decisão do time sobre as lojas bloqueadas (13:25)

O mentor disse que há outras formas de buscar essas informações, mas, pelo tempo, ficamos só no que já existe: lote
final com o cache ligado (as 7 que saíram "ok" às 12:13 não voltam ao site), fontes que não passam pelo site
(RDAP, Procon-SP, Safe Browsing, busca de reputação) e a linha bloqueada como "revisar à mão". Nada de código novo
para isso. No pitch, como próximo passo: Wayback (última cópia), sinais públicos de DNS e certificado, CNPJ achado
na busca e completado pela BrasilAPI, e, no produto real, o parceiro liberar o robô da Appmax no onboarding.

## Kit (PDF) contra o projeto, 13:15: o que ainda falta (Daniel e Alexandre)

Conferi as 26 páginas do kit contra a planilha das 12:43, a `METODOLOGIA.md` e os checklists. A parte A cobre tudo o
que é dela (ruídos da pág. 20, mesmo parceiro, as 7 fontes da pág. 25 com termos, fontes que discordam). Falta:

1. **Chave da Anthropic no limite de gasto** (`status/B.md`: "regain access on 2027-01-01"). Sem ela, o lote final
   sai sem narrativa e reputação novas e a demo ao vivo fica sem IA. Hoje só 17 das 100 têm fonte de reputação.
   **Alguém pede ao mentor para subir o teto, agora.**
2. **Lente CS (pág. 5), "o que oferecer depois da entrada":** coluna "CS: oferecer depois" vazia nas 100 (B ou C).
3. **Desafio 02 (pág. 9), "separar opinião real de avaliação falsa":** coluna "opinião real ou falsa?" vazia nas 64
   linhas da aba percepção. "nota exibida no site" também vazia: é esperado (nenhuma loja declara a nota), mas dá para
   mostrar o serviço de avaliação que a loja usa; a coleta já guarda isso em evidências `selo_de_avaliacao`
   (Trustvox, Ebit, Konfidency...) em 22 lojas.
4. **`docs/METODOLOGIA.md` ainda tem `[pendente]`** (B2.2, B3.1, A3.4/B3.4). Vale 35 pontos. O A3.4 está pronto em
   `docs/metodologia/A-fontes-e-coleta.md`, seções 6 e 7: Alexandre, pode tirar a marca do A.
5. **Itens abertos que o kit cobra:** B2.2 (squad com pesos), **B5.1 (justificar 2 roteamentos, pedido explícito da
   pág. 21)**, B3.4, C3.2 a C3.4 (pitch e ensaio), C4.1 a C4.3 (lote final e tag `entrega`).
6. **33 linhas sem squad** (as não analisáveis). O kit diz "indica para onde cada lead iria": ter a frase pronta no
   pitch (sem leitura do site, sem squad; vai para revisão) ou mostrar um squad provável marcado como "não verificado".

## Rascunho A5.1: respostas da coleta para o pitch (Alexandre, use à vontade)

- **Link sujo:** limpamos sem rede: maiúsculas, `hxxps`, `[.]`, espaço no domínio, rastreio (utm, fbclid, gclid),
  embrulho do Google, encurtador e link de VPN web (Palo Alto, Pulse, Cisco). 30 casos em teste. Duas URLs na mesma
  linha: analisa a primeira e avisa (bug achado pelo Marks na tela, virou teste).
- **Rede social:** sem login. Lemos os metadados públicos e o link da bio; se o perfil leva ao site, analisamos o site
  (o @sallve virou sallve.com.br e foi agrupado com a linha 28). Sem prova da ligação, fica "sem_site" com o motivo.
- **Fora do ar:** "quebrada" com o motivo exato (DNS, certificado, domínio que redireciona para outro dono, como o
  22, que hoje é site de apostas). A Wayback mostra a última vez em que ele esteve no ar.
- **O que não contornamos:** CAPTCHA, login e proteção contra robôs. Bloqueada é resultado, com o motivo; 22 das
  bloqueadas abrem num navegador comum e vão para revisão humana. Nem trocar de IP: quando o Cloudflare passou a recusar
  a nossa rede, aceitamos o 403.
- **Quanto confiamos em cada fonte:** o que a loja mostra (CNPJ com dígito verificador, plataforma, pagamentos, preços),
  com o endereço e o trecho como prova; BrasilAPI e RDAP (oficiais); Procon-SP (lista oficial, achou 6 das 100: ids 91
  a 96); Wayback (idade do site). Sem acesso permitido: Safe Browsing (uso comercial só pelo Web Risk), Reclame Aqui
  e consumidor.gov.br. Esses saem "não verificado", nunca "não consta".
- **Números:** coleta das 100 em menos de 15 s por linha, zero erro interno, 223 testes.

## A4.2 (prévia, 12:45): conferi a `saida/raiox.xlsx` das 12:13 contra uma coleta nova

Ainda não há lote final (sem tag `entrega`). Refaço a conferência quando ele subir. Na planilha das 12:13:

- **Estrutura ok:** 100 linhas, ids 1 a 100, 42 colunas, `url_bruta` igual à entrada (só o id 86 sai `"@sallve"`
  entre aspas; se for proteção contra fórmula do Excel, ok).
- **Coluna sempre vazia:** "CS: oferecer depois" está vazia nas 100. É sua ou do Daniel: confira se é esperado.
- **Já corrigido na coleta, falta rodar de novo:** Lupo (21) VTEX → Shopify; Colcci (6) e Mundo Verde (59) agora
  Linx Commerce; Elgato (64) Shopify → Nuvemshop (941 marcas "tiendanube" contra 7 "cdn.shopify", então o certo é
  Nuvemshop); Procon-SP nos ids 91 a 96 e o Safe Browsing não aparecem porque a planilha é anterior.
- **Atenção para o lote das 13:45: o Cloudflare passou a recusar o nosso IP.** 7 lojas que saíram "ok" às 12:13
  hoje respondem 403 a qualquer pedido automatizado: Melissa (18), Max Titanium (32), Probiótica (35), Leroy Merlin (38),
  Petlove (41), Terabyte (44) e CVC (60). Não é bug: é o IP repetindo as 100 muitas vezes. Sugestão: não rodar o lote
  várias vezes antes das 13:45. O cache do pipeline ajuda: o que já saiu "ok" e está em cache não volta ao site.
- id 96 (gelniche) às 12:13 era "erro" (certificado); agora "quebrada" (o servidor derruba a conexão). Os dois
  estão certos: o site não abre.

## Recado para o Alexandre (C)

1. **Rodar o lote de novo.** A v1 em `saida/` saiu antes das correções da coleta. Nela estão errados:
   - ids 22 (insectashoes.com) e 91 (123importados.com) aparecem "ok", mas o domínio redireciona para site de outro
     dono. O 22 hoje é um site tailandês de apostas. Agora saem "quebrada", com o destino no motivo.
   - id 77 (lustresgenesis): agora "quebrada" (DNS aponta para IP reservado), não "rede interna".
   - issonaoeumjogo, vegpet e happypi: eram "bloqueada" por 429 passageiro; agora "ok".
2. **As 26 bloqueadas foram conferidas no navegador.** 22 linhas abrem num navegador comum e só recusam acesso
   automatizado; 3 (Centauro, Leroy Merlin, Decolar) bloqueiam até o navegador (Access Denied ou CAPTCHA DataDome);
   1 (Petlove `/feminino/novidades`) é página que não existe (404 no navegador). Não contornamos.
   Sugestão para a tela e a planilha: mostrar como "revisar à mão" com o motivo, que agora diz isso:
   "o site recusou acesso automatizado (HTTP 403): proteção contra robôs, não contornamos".
3. **Os 2 perfis de Instagram (Magalu e Boticário) seguem "sem_site"**, mas o motivo agora diz qual é o site provável e
   que ele bloqueia robôs, então a ligação não pôde ser confirmada. No navegador, a bio do Magalu leva a WhatsApp
   (wa.link) e a do Boticário a um encurtador (curt.link).

4. **A1.5 pronto: `chave_parceiro` liberada para o C1.3.** Dois jeitos de usar:
   - **Antes de analisar (sem rede):** `from app.coleta import chave_da_entrada`; `chave_da_entrada(url_bruta)`.
     Nas 100 dá 4 grupos: kabum (ids 3, 88), netshoes (11, 90), insiderstore (15, 87), petz (39, 89).
   - **Depois da coleta:** `raio.coleta.chave_parceiro`, que usa o site confirmado. Junta também o perfil ao site:
     sallve (28, 86), porque o @sallve levou ao sallve.com.br. Total: 5 grupos, 95 chaves, nenhuma vazia.
   - Formato: site = domínio raiz (`insiderstore.com.br`); perfil sem site = `instagram:usuario`; agregador =
     `linktr.ee:usuario`; marketplace = domínio + loja no caminho; WhatsApp = `whatsapp:numero`.
   - Domínio que redireciona para outro dono fica com a chave da entrada, não a do destino.
   - Perfil sem site confirmado não junta com o site (instagram:magazineluiza ≠ magazineluiza.com.br): sem prova.

## Feito

- A0.1 e A0.2: testes no Windows; 3 lojas reais conferidas.
- A1.1: coleta nas 100 em 48 s, zero erro interno (ok 59 · bloqueada 30 · quebrada 8 · sem_site 2 · erro 1).
- A1.2: corrigido com teste e rodado de novo (51 s, zero erro interno): **ok 60 · bloqueada 26 · quebrada 12 · sem_site 2**.
  - Redirecionamento para domínio de outro dono vira "quebrada" (mesma marca em domínio novo e encurtador seguem ok).
  - Domínio cujo DNS aponta para IP reservado vira "quebrada"; IP interno digitado segue "bloqueada".
  - 429: uma nova tentativa respeitando o Retry-After (máx. 5 s).
  - Link embrulhado (google.com/url): o embrulho não vira alternativa.
  - Perfil sem bio legível: aviso e motivo dizem o candidato bloqueado.
  - Conferência no navegador: as 8 quebradas por DNS não abrem (as 2 de teste nem precisavam); gelniche não abre
    (instável: antes certificado inválido, agora conexão recusada); lustresgenesis no navegador dá certificado
    inválido (outro resolvedor, mesmo resultado prático); petlove `/feminino/novidades` é 404 até no navegador.

- A1.3: os 5 formatos da pág. 20 do kit e 11 ruídos das 100 viraram teste (`test_ruidos_do_kit_e_da_planilha`).
  Todos já eram limpos certo; o que mudou foi o registro e o endereço final:
  - `limpezas` agora diz o que saiu: "removi parâmetros de rastreio (utm_source, ...)", "removi o trecho #home",
    "padronizei maiúsculas e minúsculas" (antes maiúsculas apareciam como "corrigi digitação ou ofuscação").
  - `url_final` sem `:443` (dafiti) e sem parâmetros de afiliado que o redirecionamento acrescenta (kabum, id 88).
  - Página interna que não existe cai na página inicial da loja (teste com a loja falsa).
  - 100 de novo: ok 60 · bloqueada 26 · quebrada 11 · sem_site 2 · erro 1 (gelniche oscila entre erro e quebrada).

- A1.4: redes sociais. O Instagram devolve para acesso automatizado uma página de erro (status 200, sem bio nem
  metadados `og:`); só mostra o perfil com JavaScript ou login, que não contornamos. Mudanças em `social.py`:
  - Lê a bio dos metadados públicos (og:description etc.) quando a rede entrega (TikTok, X, Facebook costumam).
    Site escrito na bio vale como ligação (o próprio perfil declara); encurtador (curt.link, bit.ly) é seguido até o
    site; WhatsApp (wa.link) é ignorado. Testado com páginas falsas.
  - Página do perfil vazia vira motivo claro: "a rede social não mostra este perfil sem login, e não achei site
    ligado a ele (o provável, X, bloqueia robôs...)".
  - Nas 100: Magalu (84) e Boticário (85) seguem sem_site com esse motivo; @sallve (86) chega ao sallve.com.br
    pelo palpite confirmado. instagram.com/insiderstore também chega ao site.

- A1.6 (acrescentado): www.magazineluiza.com.br (id 1) era tratado como marketplace, o que apaga plataforma, CNPJ e
  pixels. Agora marketplace é só loja de vendedor lá dentro (`/loja/...`, `shopee.com.br/x`, `amazon...?me=`);
  a página inicial do marketplace é a própria empresa e é lida como site. Hoje o Magalu segue bloqueado (403), mas
  na demo `amazon.com.br` sairia sem dados.

## Recado para o Daniel (B)

**A2.1 pronto: `coleta.categorias` (até 15) e `coleta.produtos_amostra` (até 10) preenchidos.** Nas 60 lojas ok:
57 com categorias, 46 com amostra de produtos, só 1 sem nenhum (goodvibres, site em JavaScript). Exemplos:
gsuplementos -> Proteínas, Termogênicos, Vitaminas, Aminoácidos; vivara -> Anéis, Alianças, Brincos; cobasi ->
Cachorro, Gato, Pássaro; rennovaoficial -> Bioestimuladores, Deep Line Lido (vale olhar na política de risco).
De onde vem: JSON-LD (`Product.name`, `Product.category`, `BreadcrumbList`), menu (`nav`, `header`, classes
"menu"/"categor"), links de coleção (`/collections/`, `/categoria/`, `/c/`) e, se a página não tiver produtos,
nomes tirados dos endereços do sitemap. Itens de conta, ajuda, institucional e campanha são filtrados.
Limite: é heurística; pode sobrar um item de menu que não é categoria (ex.: "Cartões Renner").

**A2.2 pronto: `coleta.preco_minimo` e `coleta.preco_maximo`** (o `preco_mediano` também melhorou). Nas 59 ok,
43 têm faixa. Antes, parcela entrava como preço ("3 x de R$26,66" virava o mínimo da beide); agora saem parcela,
frete ("frete grátis acima de", "faltam R$ 5,00 para frete"), cashback e economia. Preço no PIX e preço antigo
("De R$ 83,88") ficam: são preços da loja. Com 20 ou mais preços, corta 5% de cada ponta.
Sem preço (16): lojas VTEX, Shopify e outras que montam o preço em JavaScript (americanas, kabum, insider,
vivara, renner, dafiti...). Para essas, o B deve tratar faixa como "não verificado".

## Recado para o Daniel (B) e o Alexandre (C): A2.3 pronto

**`coleta.evidencias` preenchido: cada item tem `campo`, `valor`, `url` e `trecho`.** Serve de `Sinal.fonte` (B2.4)
e de "fonte (endereço) nos sinais" que o C pediu. Lojas reais dão de 18 a 24 evidências.
- Campos: `plataforma`, `pagamento`, `marketing`, `whatsapp`, `cnpj`, `politica`, `email`, `telefone`, `rede`,
  `preco_minimo`, `preco_maximo`, `produtos_estimados`, `categorias`.
- `url` é a página onde o dado foi lido (política: o endereço do link; produtos: o `/sitemap.xml`).
- Trecho começando com `[código da página]` foi achado no HTML, não no texto visível (pixels, plataforma).
- Marketplace não traz evidência de plataforma, pixels, CNPJ, política nem pagamento (são do marketplace).
- Pix, PayPal e Vindi agora só contam como palavra inteira: o falso "Pix" de `pixelId` (o B viu 54 lojas com Pix e
  só 21 com a palavra) deve cair no próximo lote. Atualizei a "Solução" desse item em `docs/descobertas.md`.

## Links "atrás de VPN" (o enunciado pede limpeza; nenhuma das 100 vem assim)

Testei 10 formatos reais de link copiado de dentro da VPN ou do proxy de empresa. Antes, 4 ficavam no endereço da
VPN (abriria o servidor da empresa, não a loja). Agora os 10 viram a loja, com teste:
proxy com URL dentro, Fortinet (`/proxy/http/loja...`), Palo Alto GlobalProtect (`/https-443/loja...`),
Pulse/Ivanti (`,DanaInfo=loja...`), Cisco WebVPN (`/+CSCO+...`, endereço em hexadecimal de ROT13), Zscaler
(`?origurl=`), Safe Links do Outlook, Proofpoint, Google Tradutor. Só lemos o endereço escrito no link: não acessamos
a VPN. As 100 não mudam. Bom exemplo para o pitch (Alexandre): "link sujo de VPN" na demo ao vivo.

**Daniel:** `test_busca_de_reputacao_com_resposta_simulada` e `test_validade_zero_renova_a_busca` falham às vezes
(1 em 2 rodadas aqui, mesmo sem mudança minha). Parece depender de cache ou de ordem.

## Recado para o Daniel (B): A2.4 pronto, mas quase sempre vazio

**`coleta.avaliacao_no_site`** sai preenchido quando a página declara a nota da loja em dados estruturados
(`AggregateRating` de Organization, Store, WebSite, em JSON-LD ou microdados). A escala vai para 0 a 5 pelo
`bestRating` (9,4 de 10 vira 4,7), e há uma evidência `avaliacao_no_site` com o trecho. Nota de produto não conta.
- **Nas 60 abertas: nenhuma declara a nota da loja.** Só Granado e Tok&Stok têm `AggregateRating`, e é de produto.
  Então, para o B, nota no site = "não verificado" em praticamente todas.
- **22 exibem um serviço de avaliação** cuja nota chega por JavaScript (não lemos). Ficam como evidência
  `selo_de_avaliacao`: Reclame Aqui (selo ou link) 6, Trustvox 5, Ebit 5, Konfidency 4, Judge.me 3, Stamped 2,
  Google Avaliações do Consumidor 2. Serve de pista de onde a loja coleta opinião (ex.: Trustvox tem página pública
  da loja), não de nota.

## A2.5 pronto: Wayback Machine em `enriquecimento.checagens`

Uma checagem `fonte="Wayback Machine"` por loja com domínio próprio (também nas quebradas):
- "consta": `detalhe` = "primeira captura em 27/01/2014 (há 12 anos)"; na loja quebrada, também "última com o site
  respondendo em 07/03/2026". `url` aponta a captura no web.archive.org.
- "não consta": nenhuma captura (domínio nunca arquivado; vale como sinal de site novo, junto com o RDAP).
- "não verificado": a consulta falhou (tempo limite de 8 s), com o endereço para conferir à mão.
- Menos de 1 s por loja. Exemplos: maperia desde 2008; beide desde 2022; lustresgenesis (quebrada) respondia até
  13/10/2026; gelniche até 09/11/2025.
- **Termos:** o Internet Archive dá acesso "para estudo e pesquisa" e pede para não sobrecarregar os servidores; a
  documentação da API não traz limite. Usamos 1 consulta por loja (2 se fora do ar), só datas. Para uso em produção a
  Appmax deve confirmar com o Archive. Vai para a metodologia (A2.9).

**Preciso de (Alexandre, `app/relatorio.py:101`):** `alertas()` trata toda checagem "consta" como alerta. Para
Procon e Safe Browsing (A2.6, A2.7) "consta" é ruim, mas "consta no Wayback" só quer dizer que o site foi arquivado.
Sugestão: `... for c in e.checagens if c.resultado == "consta" and c.fonte != "Wayback Machine"`.
Até lá, cada loja aberta ganha um alerta falso "Wayback Machine: consta".

**Daniel:** a primeira captura é uma segunda fonte de idade do site (além do RDAP), boa para divergência.

## Recado para o Alexandre (C): A2.7 e A2.9 prontos (eram `[pendente]` na sua metodologia)

- **A2.7 Google Safe Browsing**: checagem `fonte="Google Safe Browsing"` em toda loja com endereço. A API do Safe
  Browsing é só para uso não comercial; para uso comercial o Google indica o Web Risk (pago). Sem chave, sai
  "não verificado" com o link do relatório público (`transparencyreport.google.com/...`) para conferir à mão. Com
  `WEB_RISK_KEY` no `.env`, consulta de verdade e sai "consta" (golpe, phishing, programa malicioso) ou "não consta".
  "Não verificado" não entra em `alertas()`, então não precisa mudar nada aí.
- **A2.9**: `docs/metodologia/A-fontes-e-coleta.md` completo: tabela de fontes com o que dá, confiança, limites e
  termos (BrasilAPI, RDAP, Wayback, Safe Browsing, site e sitemap), tratamento da entrada (inclusive VPN), status e
  motivo, o que é lido e a prova, números das 100, o que descartamos e onde a coleta erra. Pode juntar na
  `docs/METODOLOGIA.md` (seção 2, linha do `[pendente: A2.5 a A2.7]`). Segue pendente só o Procon-SP (A2.6) e o A3.4.
- Termos que valem para o pitch: BrasilAPI pede volume "de uma pessoa real" e proíbe varredura; rdap.org aceita até
  10 consultas em 10 s (o lote com 6 em paralelo pode bater nisso: o aviso de falha no domínio vem daí).

## A3.3: ensaio de ponta a ponta na tela (aba "Ao vivo"), 4 URLs novas ao mesmo tempo

Todas responderam sem erro interno, em cerca de 15 s, comparadas com a fila do lote das 11:46:

| Entrada | Resultado |
|---|---|
| `Loja Havaianas - HTTPS://WWW.Havaianas.com.br/?utm_source=ig&gclid=abc (frete grátis!)` | ALPARGATAS S.A., A, Enterprise, P 81 R 15, posição 18 de 65 |
| `instagram.com/farmrio` | chegou ao farmrio.com (palpite confirmado: o site aponta para o perfil), A, P 68 R 40, posição 44 |
| `www.lojaquefechou-teste123.com.br` | quebrada: "o domínio não existe ou não resolve (DNS)", vai ao fim |
| `https://gp.empresa.com/https-443/www.tricae.com.br/` (VPN Palo Alto) | limpo para tricae.com.br; erro "certificado de segurança inválido" (conferido: a Tricae está mesmo quebrada) |

Corrigido no ensaio: o Wayback recusou conexão em 2 de 3 tentativas para a Farm; agora tenta de novo uma vez e,
se falhar, deixa aviso "falha" para o raio-x não ir ao cache (antes a falha ficava guardada).
**Alexandre, para a demo:** use 1 entrada de cada tipo como acima; a de VPN mostra a limpeza, mas escolha uma loja
que abra (ex.: `https://gp.empresa.com/https-443/www.havaianas.com.br/`). Rode antes o lote de novo: a fila é das 11:46.

## A2.6 pronto: Procon-SP "Evite esses sites" em `checagens` (bom para o pitch)

**6 das 100 estão na lista do Procon: ids 91 a 96** (123importados, 123multiofertas, acessivelmodasbras,
agachecomercial, cintosbyhi, gelniche). Checagem `fonte="Procon-SP (Evite esses sites)"`, resultado "consta", com
detalhe "X está na lista desde 05/05/2023 (empresa, CNPJ; fora do ar na data da inclusão)" e o endereço da lista.
Também casa pelo CNPJ: se o CNPJ achado num site é o responsável por um site da lista, sai "consta" dizendo isso.
- Como "consta" aqui é ruim, **deve aparecer em `alertas()`**: Alexandre, mantenha o Procon no alerta (só o
  Wayback sai, como pedi acima). Daniel: é um sinal de risco forte com fonte oficial, vale pesar na prioridade.
- 1 pedido a cada 6 horas (a lista inteira, 83 sites, como a própria página carrega); "não verificado" se cair.
- Corrigido junto: em loja que não abriu, as fontes externas (RDAP, Wayback, Procon, Safe Browsing) usavam o destino
  do redirecionamento. No id 91 isso era o site de apostas; agora vale o domínio da planilha.

## A2.8: Reclame Aqui e consumidor.gov.br não dão para consultar direto (Daniel, confirma a divisão?)

- **Reclame Aqui:** página de empresa e busca devolvem o desafio do Cloudflare ("Just a moment...", 403) para acesso
  automatizado. Passar por ele é contornar proteção: não fazemos.
- **consumidor.gov.br:** relatos e indicadores por empresa pedem login gov.br. Público só a lista de empresas
  participantes e os dados abertos mensais (CSV grande): melhoria futura, não para hoje.
- **Proposta de divisão:** as duas ficam com o B, pela busca da IA que já está no prompt de `reputacao.py` (com o
  endereço de cada fonte em `fontes`/`canais`). O A fica com as fontes de lista e registro: CNPJ (BrasilAPI), RDAP,
  Wayback, Procon-SP e Safe Browsing. Ninguém raspa o Reclame Aqui.
- Anotado na metodologia (`docs/metodologia/A-fontes-e-coleta.md`).

## Dois sites na mesma linha se misturavam (achado pelo Marks na tela)

`www.magazineluiza.com.br https://www.fastshop.com.br/` numa linha só: o Magalu bloqueou e a coleta caiu na Fast Shop
como "alternativa"; o raio-x saiu com o nome do Magalu e os dados da Fast Shop. Corrigido: alternativa agora é só
outro endereço da mesma loja; outro site na entrada vira a nota "a entrada tem mais de um site (fastshop.com.br):
analisei só o primeiro; cole um por linha" em `alvo.limpezas`. Também: site antes de encurtador (`bit.ly/x loja.com.br`
analisa a loja) e URLs coladas sem espaço. Bateria de 30 entradas em `test_bateria_de_entradas`; as 100 não mudam.
**Alexandre:** (1) quem já rodou essa entrada com cache ligado vê o resultado misturado antigo: desligue "Usar cache"
ou rode o lote de novo; (2) sugestão para a aba "Ao vivo": mostrar `alvo.limpezas` (onde está o aviso), ou separar
também por espaço e vírgula quando a linha tiver dois sites.

## A3.1: 15 lojas "ok" conferidas contra o site; 5 padrões errados corrigidos

Lojas: fastshop, colcci, lupo, sallve, granado, creamy, gsuplementos, cobasi, vivara, alura, beide, dezoitok,
olicafes, maperia, happypi. Cada campo suspeito foi conferido no código da página.
| Loja | Errado | Causa | Agora |
|---|---|---|---|
| lupo | plataforma VTEX | 1 banner no VTEX de outra loja; é Shopify (32 marcas) | vence a plataforma com mais marcas |
| vivara | pagamento Cielo | "Coleção Cielo" é joia | Cielo só por domínio, Braspag ou antifraude |
| gsuplementos | preço R$ 200 a 250 | "Frete grátis a partir de R$ 200" e "Adicione R$ 250 ao carrinho" | fora dos preços; faixa "não verificado" (preço em JS) |
| colcci | sem plataforma | Linx Commerce não era conhecida | reconhecida |
| fastshop | produtos com código ("...ir00c46250pix prd") | nome tirado do endereço do sitemap | códigos do fim tirados |
Conferido e certo: Mercado Pago da Sallve (plugin instalado), R$ 20 da Olicafes (produto real), CNPJs e políticas
achados. Sem CNPJ em granado, creamy, dezoitok e happypi: o número não está no HTML (loja em JavaScript), não é erro.
**Alexandre/Daniel:** o lote precisa rodar de novo para pegar isso (Lupo vira Shopify, o que muda o fit).

## A3.2: tempo por linha (coleta + fontes externas, sem IA), 4 em paralelo

- Meta de 30 s cumprida: nenhuma linha passa de 15 s. Coleta: mediana 1,8 s, máximo 8,6 s (integralmedica, colcci,
  insectashoes: 5 páginas ou várias tentativas). Fontes: mediana 0,5 s.
- O lento eram as fontes: o **Wayback recusou conexão em 77 das 100** (o Archive limitou nosso IP depois das rodadas
  do dia) e cada falha custava ~6,5 s (2 tentativas). Agora há um disjuntor: 3 recusas seguidas = 10 min sem consultar
  (checagem "não verificado" com o motivo, sem ir ao cache). As 100 sem IA: **212 s -> 87 s**.
- **Alexandre:** no lote final o Wayback pode sair "não verificado" em quase todas se o Archive ainda estiver
  limitando; é esperado e honesto. Evitem rodar lotes seguidos antes do final.

## A3.4 pronto: metodologia do A completa

**Alexandre:** `docs/metodologia/A-fontes-e-coleta.md` não tem mais `[pendente]`. Seções 6 (testado e descartado,
com A3.1, A3.2, entrada com dois sites, VPN e bateria de entradas) e 7 (onde a coleta erra, com o que a conferência
de 15 lojas mostrou). Pode juntar o `[pendente: A3.4]` da `docs/METODOLOGIA.md`.

## Fazendo

A4.2: prévia feita na planilha das 12:13; refaço as 10 linhas quando o lote final subir. A4.1: só corrigir erro
que aparecer nele.

## Para conferir em A3.1

Insider: PayPal vem da lista de cookies e Cielo de "Antifraude Cielo" (o trecho mostra); kabum ok sem plataforma nem CNPJ.

Preciso de (de quem): nada agora.
Mudei em arquivo compartilhado: nada.
