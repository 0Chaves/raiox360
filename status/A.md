# Status A · Marks

Atualizado: 05/12, etapa 0 concluída
Feito:
- A0.1: testes passando (40) no Windows.
- A0.2: 3 lojas reais, sem IA (LLM_PROVIDER=simulado):
  - insiderstore.com.br: ok, Shopify, CNPJ achado e confirmado na BrasilAPI, ~665 produtos, prioridade A, Growth, 8 s.
  - granado.com.br/?utm_source=ig: rastreio limpo; "bloqueada" (HTTP 403 do site). Não contornamos.
  - instagram.com/insiderstore: chegou ao site pelo palpite do nome, confirmado pelo link de volta; mesmo raio-x do site, 10 s.
- Achado para A1.2: link embrulhado (google.com/url?q=...) cujo site de dentro não abre cai de volta no próprio Google e sai "ok". Vou corrigir.
- Para conferir em A3.1: pagamentos da Insider listaram PayPal, Cielo e Vindi; pode ser texto solto no código da página.
Fazendo: esperando a planilha (C0.2) para o A1.1.
Preciso de (de quem): planilha das 100 URLs no repositório (Alexandre, C0.2).
Mudei em arquivo compartilhado: nada.
