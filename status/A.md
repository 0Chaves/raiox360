# Status A · Marks

Atualizado: 05/12, A1.1 concluído
Feito:
- A0.1: testes passando (40) no Windows.
- A0.2: 3 lojas reais sem IA (insiderstore ok; granado sem www deu 403; instagram.com/insiderstore chegou ao site).
- A1.1: `scripts.coletar dados/urls.csv` nas 100, em 48 s, **zero erro interno**.
  - ok 59 · bloqueada 30 · quebrada 8 · sem_site 2 · erro 1
  - bloqueadas: 26 por HTTP 403, 3 por HTTP 429 (limite de acessos), 1 "rede interna".
  - quebradas: 8 por DNS (domínio não existe), incluindo os dois de teste (.example e .invalid).
  - erro: gelniche.com.br (certificado inválido).
  - sem_site: instagram.com/magazineluiza e instagram.com/oboticario (Instagram não mostra a bio sem login).
- A1.2 (parte 1), corrigido com teste e rodado de novo nas 100 (51 s, zero erro interno):
  - **ok 60 · bloqueada 26 · quebrada 12 · sem_site 2**
  - ids 22 e 91: domínio que redireciona para site de outro dono (fveap.org, novelinhas.tv) agora é "quebrada", não "ok".
    Mesma marca em domínio novo continua ok (hopelingerie -> hopeoficial, maismu -> lojamaismu); encurtador continua ok.
  - id 77 (lustresgenesis): DNS aponta para 203.0.113.250 (faixa reservada): agora "quebrada". IP interno digitado continua "bloqueada".
  - 429 (issonaoeumjogo, vegpet, happypi): uma nova tentativa respeitando o Retry-After (máx. 5 s): agora ok.
  - link embrulhado (google.com/url): o embrulho não vira mais alternativa; se o site de dentro não abre, é quebrada.
  - gelniche.com.br: instável (antes certificado inválido, agora conexão recusada nos dois servidores).
Fazendo: A1.2 (parte 2), conferir no navegador as 26 bloqueadas, 12 quebradas e 2 sem_site.
- Para A3.1: pagamentos da Insider listaram PayPal, Cielo e Vindi (pode ser texto solto); kabum ok sem plataforma nem CNPJ.
Preciso de (de quem): nada agora.
Mudei em arquivo compartilhado: nada.
