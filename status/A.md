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
Fazendo: A1.2, conferindo os "não ok" e os "ok" suspeitos.
Suspeitos já vistos (A1.2):
- "ok" falso por domínio que hoje é de outro: www.insectashoes.com -> fveap.org; 123importados.com -> novelinhas.tv.
- lustresgenesis.com.br: "rede interna" provavelmente é domínio desativado apontando para IP local; deveria ser quebrada.
- 429 (issonaoeumjogo, vegpet, happypi): limite de acessos; tentar de novo com calma, respeitando o site.
- link embrulhado (google.com/url) cai de volta no Google quando o site de dentro não abre.
- Para A3.1: pagamentos da Insider listaram PayPal, Cielo e Vindi (pode ser texto solto); kabum ok sem plataforma nem CNPJ.
Preciso de (de quem): nada agora.
Mudei em arquivo compartilhado: nada.
