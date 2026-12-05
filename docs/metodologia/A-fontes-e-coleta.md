# Fontes e coleta (Marks, itens A2.9 e A3.4)

Tudo aqui sai da solução (`app/coleta` e `app/inteligencia/fontes.py`). Termos conferidos em 05/12/2026.

## 1. Fontes

| Fonte | O que dá | Por que usamos | Confiança | Limites e termos | Quando não dá |
|---|---|---|---|---|---|
| Site da loja | oferta, categorias, preços, plataforma, pagamentos, pixels, políticas, contatos, CNPJ, redes, nota exibida | é o que o cliente vê; mostra e deixa de mostrar | média: é a loja falando de si | até 5 páginas por loja, tempo limite de 12 s, sem login e sem contornar proteção contra robôs | status `bloqueada` ou `quebrada`, com o motivo |
| Sitemap da loja | tamanho do catálogo, nomes de produto | conta produtos sem abrir página por página | média | só o `sitemap.xml` público | `produtos_estimados` vazio |
| BrasilAPI | situação, abertura, porte, atividade e capital do CNPJ | base pública do CNPJ, sem chave | alta | serviço gratuito em beta: pede "não abuse", proíbe varredura em massa (requisições em loop) e volume "de uma pessoa real"; sem limite numérico publicado. Consultamos só os CNPJs achados nos sites (no máximo 2 por loja) | empresa vazia + aviso |
| RDAP (Registro.br para `.br`, rdap.org para o resto) | data de registro do domínio | registro oficial do domínio | alta | rdap.org: até 10 consultas em 10 s (Cloudflare), 429 se passar. Registro.br: a página de política não carregou o texto, não conferida. 1 consulta por loja | domínio vazio + aviso |
| Wayback Machine (Internet Archive) | primeira captura do site; em loja fora do ar, a última em que respondia | segunda fonte de idade do site e prova de até quando a loja existiu | alta para datas | termos do Archive: acesso "para estudo e pesquisa", sem sobrecarregar os servidores; a API não publica limite. 1 consulta por loja (2 se fora do ar), só datas, tempo limite de 8 s. **Uso em produção pela Appmax precisa de confirmação com o Archive** | checagem "não verificado" com o endereço |
| Wayback Machine: cópia arquivada (só loja `bloqueada`) | plataforma, categorias, pagamentos e CNPJ da última cópia da página inicial; o CNPJ achado vai à BrasilAPI | completa a loja que recusa robôs sem tocar no site dela | baixa a média: é uma data passada, não o site ao vivo | os mesmos termos do Archive; 1 consulta de lista (2 se a cópia estiver no endereço com www) e 1 página por loja bloqueada; não tenta se o Archive acabou de recusar. Sai como "não verificado", com a data e o endereço da cópia, e a empresa diz que o CNPJ veio da cópia. Exemplo: Terabyte (id 44) | nada é acrescentado |
| Google Safe Browsing | site marcado como golpe, phishing ou programa malicioso | lista do Google usada pelos navegadores | alta quando consultada | a API Safe Browsing é **só para uso não comercial**; para uso comercial o Google indica o Web Risk (pago, com projeto no Google Cloud). Não temos chave: sai "não verificado" com o link do relatório público, que não automatizamos. Com `WEB_RISK_KEY` no `.env`, a consulta é feita | checagem "não verificado" com o endereço |
| Procon-SP ("Evite esses sites") | site na lista de sites a evitar, com empresa, CNPJ, data de inclusão e se estava no ar | lista oficial de sites com reclamação registrada no Procon | alta | página pública, sem login e sem robots.txt no servidor. Baixamos a lista inteira como a própria página faz (1 pedido a cada 6 horas, 83 sites em 05/12) e cruzamos por domínio e pelo CNPJ do responsável. O servidor só aceita uma cifra TLS antiga: ajustamos a cifra, com o certificado conferido (é configuração do servidor, não bloqueio) | checagem "não verificado" com o endereço |
| Busca na web pela IA (B) | reputação, incluindo Reclame Aqui e consumidor.gov.br | alcança sites de reclamação sem raspagem direta | a das fontes citadas | ver a metodologia do B | "não verificado" |
| Reclame Aqui (acesso direto) | não usamos | | | testado em 05/12: as páginas de empresa e a busca respondem com o desafio do Cloudflare ("Just a moment...", HTTP 403) para acesso automatizado. Passar por ele seria contornar proteção contra robôs: fica com a busca da IA (B) | |
| consumidor.gov.br (acesso direto) | não usamos | | | testado em 05/12: relatos e indicadores por empresa exigem login gov.br, que não fazemos. Públicos: a lista de empresas participantes e os dados abertos mensais (CSV grande, em dados.gov.br): ficam como melhoria futura. Hoje entra pela busca da IA (B) | |

"Não verificado" nunca é "não consta": quer dizer que a fonte não pôde ser consultada, e o endereço para conferir
vai junto.

## 2. Como a entrada é tratada

1. **Limpeza** (`limpeza.py`): tira espaço, texto em volta, maiúsculas, `hxxps`, `[.]`, `https//`, parâmetros de
   rastreio e de afiliado (`utm_`, `fbclid`, `gclid`, `awc`...) e trechos `#`. Cada mudança fica em `limpezas`.
2. **Desembrulho**: link dentro de outro link vira a loja. Redirecionadores (Google, Instagram, Facebook, Outlook Safe
   Links, Proofpoint), Google Tradutor, encurtadores e **links copiados de dentro de VPN ou proxy de empresa**:
   proxy com a URL dentro, Fortinet, Palo Alto GlobalProtect (`/https-443/loja...`), Pulse/Ivanti (`DanaInfo=`),
   Cisco WebVPN (endereço em hexadecimal de ROT13 depois de `+CSCO+`) e Zscaler (`origurl=`). Só lemos o endereço
   escrito no link; não acessamos a VPN.
3. **Tipo**: site, rede social, agregador (linktr.ee), marketplace (só quando aponta um vendedor, como `/loja/x`;
   a página inicial do marketplace é a própria empresa), WhatsApp ou inválida.
4. **Acesso** (`acesso.py`): segue redirecionamentos um a um, conferindo cada destino (não acessa rede interna). Uma
   nova tentativa em HTTP 429, respeitando o Retry-After (até 5 s).
5. **Rede social**: lê a bio dos metadados públicos, segue encurtadores e testa o site provável pelo nome do perfil;
   só liga perfil e site com prova (site escrito na bio, ou página do site que aponta de volta para o perfil).
6. **Chave do parceiro**: domínio raiz, `rede:usuario` ou `whatsapp:numero`, para juntar linhas da mesma loja.

## 3. Status e motivo

| Status | Quando | Exemplo de motivo |
|---|---|---|
| ok | o site abriu e foi lido | |
| bloqueada | recusou acesso automatizado (403, CAPTCHA) ou endereço de rede interna | "o site recusou acesso automatizado (HTTP 403): proteção contra robôs, não contornamos" |
| quebrada | domínio não existe, página não existe, IP fora da internet pública, ou domínio que leva ao site de outro dono | "o domínio redireciona para outro site sem relação com a loja (...)" |
| sem_site | perfil sem site confirmado, link de WhatsApp | "a rede social não mostra este perfil sem login, e não achei site ligado a ele" |
| erro | falha de conexão ou certificado fora dos casos acima | |
| invalida | não há endereço na entrada | |

## 4. O que é lido do site, e a prova

Cada dado vai para `evidencias` com campo, valor, endereço e o trecho que o mostra. `[código da página]` no trecho
quer dizer que o sinal está no HTML, não no texto visível.

- **Plataforma, pagamentos, pixels, WhatsApp**: marcas no código (ex.: `cdn.shopify.com`, `connect.facebook.net`).
  Pix, PayPal e Vindi só como palavra inteira.
- **CNPJ**: com dígito verificador válido.
- **Políticas**: links de troca, privacidade, termos, entrega, contato; o endereço é o do link.
- **Categorias e produtos**: dados estruturados (JSON-LD), menu, links de coleção; sem produto na página, nomes do
  sitemap.
- **Preços**: dados estruturados e texto, sem parcela, frete, cashback e "economize"; com 20 ou mais preços, corta 5%
  de cada ponta.
- **Nota exibida pela loja**: só `AggregateRating` da loja (Organization, Store...), nunca de produto. Serviços de
  avaliação por JavaScript (Trustvox, Ebit, Konfidency, Judge.me...) viram evidência `selo_de_avaliacao`, sem nota.

## 5. Resultado nas 100 (coleta de 05/12)

- Acesso: **ok 60 · bloqueada 26 · quebrada 11 · sem_site 2 · erro 0 a 1** (gelniche oscila), zero erro interno,
  cerca de 50 s para as 100.
- Tempo (A3.2, sem IA, 4 em paralelo): coleta com mediana de 1,8 s e máximo de 8,6 s por linha; com as fontes
  externas, nenhuma linha passa de 15 s (meta: 30 s); as 100 em 87 s.
- 26 bloqueadas conferidas no navegador: 22 abrem para uma pessoa e só recusam robô; 3 (Centauro, Leroy Merlin,
  Decolar) bloqueiam até o navegador; 1 é página que não existe. 11 quebradas conferidas: nenhuma abre.
- Das 60 abertas: 57 com categorias, 46 com amostra de produtos, 43 com faixa de preço, 18 a 24 evidências por loja,
  0 com nota da loja declarada, 22 com serviço de avaliação.
- 5 parceiros repetidos (kabum, netshoes, insiderstore, petz, sallve); 95 chaves.
- **Procon-SP: 6 das 100 estão na lista "Evite esses sites"** (ids 91 a 96: 123importados, 123multiofertas,
  acessivelmodasbras, agachecomercial, cintosbyhi, gelniche), incluídas entre 2022 e 2023. Cinco estão quebradas e o
  gelniche oscila: a lista explica por que esses sites somem.

## 6. O que testamos e descartamos

- **Abrir com navegador de verdade (JavaScript)** para lojas VTEX e Shopify sem preço no HTML: descartado no tempo do
  hackathon (lento, e contornaria proteções em parte das lojas). Essas lojas ficam com preço "não verificado".
- **Consultar o relatório público do Safe Browsing pela página**: descartado; não é API e não automatizamos.
- **Consultar o Procon loja por loja**: descartado; a lista inteira vem num pedido só, guardado por 6 horas.
- **Consultar fontes externas pelo destino de um redirecionamento**: errado no id 91 (o destino é site de outro
  dono). Loja que não abriu é consultada pelo domínio da planilha.
- **Marcadores de texto soltos**: "pix" casava com `pixelId`, "ebit" com `"EbitIsEnabled":false` e "ebitda",
  "vindi" com "Reivindique". Trocados por palavra inteira ou pelo domínio do serviço, com teste.
- **Tratar a página inicial de marketplace como vendedor**: apagava os dados do Magalu; marketplace só com vendedor.
- **Contar 429 como bloqueio**: três lojas abriram na segunda tentativa.
- **Primeira plataforma encontrada vence**: a Lupo saía VTEX por 1 banner hospedado no VTEX de outra loja, mas é
  Shopify (32 marcas). Agora vence a plataforma com mais marcas.
- **"Cielo" solto**: casava com "Coleção Cielo" (joias da Vivara). Agora só domínio, gateway (Braspag) ou antifraude.
- **Valor em R$ como preço**: limites de frete ("frete grátis a partir de R$ 200", "adicione R$ 250 ao carrinho"),
  parcelas, cashback e economia viravam preço (Growth, beide). Todos filtrados, com teste.
- **Usar outro site da mesma entrada como reserva**: "magazineluiza.com.br fastshop.com.br" saía com o nome de um e
  os dados do outro. Agora só endereço da mesma loja é reserva; outro site vira aviso para colar um por linha.
- **Insistir no Wayback quando ele recusa**: cada recusa custava ~6,5 s; com o Archive limitando nosso IP, as 100
  levavam 212 s. Agora 3 recusas seguidas pausam a fonte por 10 min (87 s nas 100).
- **Testado e mantido**: 10 formatos de link de VPN e proxy de empresa e uma bateria de 30 entradas difíceis
  (separadores, URLs coladas, encurtador, perfil, e-mail, embalagem); ensaio de ponta a ponta na tela com 4 URLs
  novas ao mesmo tempo (link sujo, Instagram, site inexistente, link de VPN), todas sem erro em ~15 s.

## 7. Onde a coleta erra

Conferido em 15 lojas abertas contra o próprio site (A3.1) e no ensaio de ponta a ponta (A3.3).

- **Loja montada em JavaScript**: texto, preço, produtos, CNPJ e políticas podem faltar porque não estão no HTML.
  16 das 60 abertas ficam sem preço; na conferência, Granado, Creamy, Dezoitok e Happy Pi não mostram CNPJ no código.
  Sai "não verificado", nunca um valor inventado.
- **Categorias são heurística**: pode sobrar item de menu que não é categoria (ex.: "Cartões Renner"); na Alura as
  "categorias" são nomes de curso.
- **Pagamento visto no código pode não ser do checkout**: pode vir de um parceiro, selo ou lista de cookies (Insider:
  PayPal na lista de cookies, Cielo como antifraude). O trecho em `evidencias` mostra de onde veio.
- **Nome de produto tirado do endereço**: alguns códigos ficam (Fast Shop: "jblunderarmourflex").
- **Plataforma desconhecida sai vazia**: reconhecemos 19 (VTEX, Shopify, Nuvemshop, Tray, Wake, Linx...); outras
  ficam sem nome.
- **Instagram não mostra o perfil sem login**: Magalu e Boticário ficam sem site confirmado. Perfil que leva ao site
  só é ligado com prova (site na bio ou site que aponta de volta para o perfil).
- **Sites oscilam entre rodadas**: gelniche alterna entre erro e quebrada; o número de lojas abertas variou entre 60
  e 70 nos lotes do dia, conforme as proteções contra robôs respondem.
- **Fontes externas também falham**: Wayback limita consultas (sai "não verificado"); Safe Browsing não tem acesso
  comercial sem Web Risk; Reclame Aqui e consumidor.gov.br não são consultados direto (ficam com a busca do B).
