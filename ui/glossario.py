"""Glossário da aba "Glossário": o que é cada métrica e cada dado, e de onde vem. (Dono: Claude C)

tests/test_fluxo.py confere que toda coluna da planilha (abas "raio-x", "fit por produto" e "percepção") tem verbete.
"""

# (grupo, termo, o que é, de onde vem)
GLOSSARIO = [
    # Notas e decisão
    ("Notas e decisão", "prioridade", "A ir atrás · B vale em escala · C só com análise de risco · D não prospectar · R revisar à mão.",
     "Calculada por código (app/inteligencia/pontuacao.py) a partir de potencial, risco e verificado %, nessa ordem de regras: "
     "sinal crítico vira D, loja não lida vira R, risco 50+ vira C ou D. A IA não muda a letra. Ver a aba Critérios."),
    ("Notas e decisão", "o que fazer", "A prioridade em palavras (por exemplo, A = \"ir atrás\").", "Tradução fixa da letra da prioridade."),
    ("Notas e decisão", "potencial", "De 0 a 100: quanto a loja tende a gerar de volume para a Appmax.",
     "Começa em 20 e soma os pontos dos sinais de potencial: plataforma, catálogo, ticket, anúncios, redes, pagamento, porte e "
     "capital do CNPJ, número de avaliações. Fica vazio quando a loja não pôde ser lida."),
    ("Notas e decisão", "risco", "De 0 a 100: quanto a loja pede cuidado antes de virar cliente.",
     "Começa em 15 e soma os sinais de risco: situação e idade do CNPJ, idade do domínio, o que falta na página (com teto de 25), "
     "HTTPS, desconto agressivo, política de produtos da Appmax e reputação. Sinais bons (empresa antiga, boa reputação) descontam."),
    ("Notas e decisão", "verificado %", "Quanto do raio-x foi conferido, e não só lido no site da loja.",
     "Site lido 40 (20 se a página tem pouco texto) + CNPJ consultado 25 + reputação com fonte 25 + idade do domínio 10. "
     "Abaixo de 50% não existe A; abaixo de 35% não existe B."),
    ("Notas e decisão", "posição na fila", "A ordem de atendimento: 1 é a primeira loja a procurar.",
     "Analisáveis primeiro, na ordem A, B, C, D, R; dentro da letra, pelo índice potencial × (100 − risco) / 100. As que não "
     "puderam ser analisadas vão ao fim. Linha do mesmo parceiro fica com a posição da primeira."),
    ("Notas e decisão", "matriz potencial × risco", "O gráfico da aba Lote: cada ponto é uma loja.",
     "Potencial no eixo horizontal, risco no vertical, cor pela prioridade. Bom lead fica embaixo à direita."),
    ("Notas e decisão", "vale a pena?", "Resposta curta à pergunta \"vale a pena ir atrás?\", com os sinais que mais pesaram.",
     "Texto escrito pela IA (Anthropic) sobre os números do código; sem IA, montado por regra. Não muda a nota."),
    ("Notas e decisão", "alertas (com fonte)", "Os sinais de risco, a política de produtos, as listas oficiais em que a loja consta e "
     "as fontes que discordam, cada um com o endereço da prova.",
     "Sinais de risco com peso positivo, alertas da política da Appmax, consultas externas com resultado \"consta\" "
     "(Procon-SP, Safe Browsing) e divergências entre fontes."),
    ("Notas e decisão", "evidências das notas", "Todos os sinais que somaram ou descontaram pontos: eixo, pontos, descrição, evidência e fonte.",
     "Gravados pelo próprio cálculo em cada raio-x. Permitem refazer a conta de potencial e risco à mão."),
    # Identificação
    ("Identificação", "id", "O número da linha na planilha original (dados/urls.csv).", "A coluna id do arquivo enviado; sem ela, o número da linha."),
    ("Identificação", "loja", "O nome da empresa.", "Razão social do CNPJ quando há; senão, o título do site; senão, a entrada."),
    ("Identificação", "empresa", "O mesmo que \"loja\", na tabela da tela.", "Razão social do CNPJ, título do site ou a entrada."),
    ("Identificação", "url_bruta", "A entrada como veio na planilha, suja ou não (URL, @perfil, texto).", "Arquivo enviado, sem alteração."),
    ("Identificação", "status", "Se o site pôde ser lido: ok, bloqueada, quebrada, sem_site, invalida ou erro.",
     "Resultado do acesso ao site. bloqueada = o site recusa acesso automatizado (não contornamos); quebrada = domínio não "
     "existe ou leva a outro dono; sem_site = perfil sem link legível; invalida = a entrada não é endereço."),
    ("Identificação", "motivo", "Por que a loja não pôde ser lida (vazio quando o status é ok).", "Resposta do acesso: por exemplo, HTTP 403."),
    ("Identificação", "mesmo parceiro que", "A outra linha da planilha que é a mesma loja (mesmo domínio ou CNPJ).",
     "Chave do parceiro calculada na coleta. A loja é analisada uma vez e a cópia aponta para a primeira."),
    ("Identificação", "site analisado", "O endereço que de fato foi lido.", "Endereço final depois de redirecionamentos."),
    ("Identificação", "como chegou ao site", "Como a entrada virou um site: direto, por um perfil de rede social, por um agregador de links…",
     "Coleta (app/coleta): limpa a entrada e segue o link da bio quando a rede mostra sem login."),
    ("Identificação", "site", "O site da loja.", "Endereço final lido pela coleta."),
    ("Identificação", "plataforma", "A plataforma de e-commerce em que a loja roda (VTEX, Shopify, Nuvemshop…).",
     "Marcas no código da página (scripts, metadados, endereços de imagem)."),
    ("Identificação", "CNPJ", "O CNPJ achado no site.", "Rodapé e páginas institucionais do site; conferido na BrasilAPI (base pública da Receita)."),
    ("Identificação", "razão social", "O nome oficial da empresa.", "BrasilAPI, a partir do CNPJ achado no site."),
    ("Identificação", "resumo", "O que a loja vende, em uma ou duas frases.", "Atividade do CNPJ, descrição e título do site e catálogo; texto da IA."),
    # Squad
    ("Squad (time da Appmax)", "squad", "O time que cuida: E Enterprise, G Growth, D Digital, L Long tail.",
     "Regra: D se vende produto digital; E se usa VTEX ou Salesforce, ou é de grande porte com capital de R$ 1 mi+, ou tem 3.000+ "
     "produtos; G se potencial 45+ ou anuncia com 30+ produtos; L o resto."),
    ("Squad (time da Appmax)", "squad: justificativa", "Por que a loja caiu nesse squad.", "Os sinais que acionaram a regra; texto da IA ou da regra."),
    # Lentes
    ("Lente comercial", "comercial: o que vende", "Categorias e exemplos de produtos.", "Menu e páginas de produto do site."),
    ("Lente comercial", "comercial: para quem", "O público provável.", "Inferido do ticket e das categorias; \"não verificado\" quando não há base."),
    ("Lente comercial", "comercial: faixa de preço", "Preço típico dos produtos.", "Mediana dos preços lidos nas páginas de produto e nos dados estruturados."),
    ("Lente comercial", "comercial: tamanho", "Catálogo, porte, capital e idade da empresa.", "Sitemap do site (número de produtos) e BrasilAPI (porte, capital, abertura)."),
    ("Lente comercial", "comercial: presença digital", "Pixels de anúncio, ferramentas, redes e plataforma.", "Código da página (Meta Pixel, Google Ads, TikTok, Tag Manager) e links de redes."),
    ("Lente CS", "CS: quem vai cuidar", "O tipo de atendimento que a loja pede.", "Squad e porte; texto da IA ou da regra."),
    ("Lente CS", "CS: oferecer depois", "O que oferecer depois da entrada (venda adicional).", "Produtos do catálogo Appmax com fit, fora os já recomendados."),
    ("Lente suporte", "suporte: o que vai dar trabalho", "O esforço de ativação: integração, catálogo, análise de risco.",
     "Regra sobre plataforma, squad, catálogo e risco (Baixo / Médio / Alto)."),
    ("Lente suporte", "suporte: pontos de atenção", "Integração, volume de pedidos, produto digital, contato.", "Plataforma, catálogo, porte e contatos achados no site."),
    ("Lente risco", "risco: dá para confiar?", "Resposta curta à pergunta \"dá para confiar?\".", "Nota de risco, sinais críticos e verificado %."),
    ("Lente risco", "risco: política Appmax", "Se o que a loja vende é proibido, restrito ou zona cinzenta pela política da Appmax.",
     "Política do kit (págs. 23 e 24, em conhecimento/politica_appmax.json), procurada no título, CNPJ, descrição, categorias e produtos."),
    ("Lente risco", "risco: fontes que discordam", "Quando duas fontes dizem coisas diferentes (por exemplo, nota do site × nota de fora).",
     "Comparação automática entre site, CNPJ, domínio e reputação; as duas versões aparecem."),
    # Desafio 01
    ("Desafio 01: fit de produto", "produtos Appmax (fit)", "Os produtos Appmax que mais combinam com a loja, com a nota de fit e o porquê.",
     "Catálogo dos 10 produtos do kit (conhecimento/produtos_appmax.json): cada produto tem sinais com pontos; a nota é a soma."),
    ("Desafio 01: fit de produto", "nota de fit", "De 0 a 100: quanto um produto Appmax combina com a loja.",
     "Soma dos pontos dos sinais do produto que a loja tem. Loja com sinal crítico fica com zero."),
    ("Desafio 01: fit de produto", "produto", "Um dos 10 produtos Appmax do kit.", "conhecimento/produtos_appmax.json."),
    ("Desafio 01: fit de produto", "posição", "A ordem da loja dentro daquele produto (1 = quem mais ganha).", "Ordenado pela nota de fit."),
    ("Desafio 01: fit de produto", "como foi medido", "Se a ordem saiu da nota de fit ou só da recomendação.", "Nota de fit quando existe; senão, a ordem da recomendação."),
    ("Desafio 01: fit de produto", "por quê", "A ligação entre os sinais da loja e o produto.", "Lógica do catálogo de produtos; texto da IA ou da regra."),
    ("Desafio 01: fit de produto", "sinais", "Os sinais da loja que deram pontos ao produto.", "Mesmos sinais da coleta, com os pontos do catálogo."),
    ("Desafio 01: fit de produto", "abordagem", "Como puxar a conversa com a loja.", "Texto da IA a partir do fit; não muda nota."),
    # Desafio 02
    ("Desafio 02: percepção", "reputação", "Se a reputação foi verificada com fonte.",
     "Busca na web da Anthropic (até 4 consultas por loja, no máximo 20 por rodada); só fica o que a busca de fato leu. "
     "Sem isso: \"não verificado\", que é diferente de \"está bom\"."),
    ("Desafio 02: percepção", "nota (0 a 10)", "Nota de reputação de fora (por exemplo, Reclame Aqui).", "Busca na web; o Reclame Aqui não é acessado direto (tem proteção anti-robô)."),
    ("Desafio 02: percepção", "avaliações", "Quantas avaliações ou reclamações a nota resume.", "Busca na web."),
    ("Desafio 02: percepção", "respondidas", "Porcentagem das reclamações que a loja respondeu.", "Busca na web."),
    ("Desafio 02: percepção", "resolvidas", "Porcentagem das reclamações resolvidas.", "Busca na web."),
    ("Desafio 02: percepção", "positivas", "Porcentagem de avaliações positivas.", "Busca na web."),
    ("Desafio 02: percepção", "onde falam (canais)", "Os sites em que os clientes falam da loja, com nota e endereço.", "Busca na web; só canais cuja página foi lida."),
    ("Desafio 02: percepção", "do que reclamam", "Os temas negativos mais citados.", "Busca na web."),
    ("Desafio 02: percepção", "o que elogiam", "Os temas positivos mais citados.", "Busca na web."),
    ("Desafio 02: percepção", "tendência", "Se a percepção está melhorando, estável ou piorando.",
     "A IA propõe; o código só aceita com a base escrita e pelo menos dois pontos datados. Senão, \"sem dados\"."),
    ("Desafio 02: percepção", "tendência: base", "Os períodos ou números que mostram a mudança.", "Busca na web."),
    ("Desafio 02: percepção", "exemplos", "Até 4 trechos curtos de opiniões reais, com data e endereço.", "Busca na web; só exemplos cuja página foi lida."),
    ("Desafio 02: percepção", "opinião real ou falsa?", "Pistas de avaliação não espontânea.",
     "Código: nota 9,8+, 99%+ positivas, 3 elogios em 3 dias, textos 85% iguais, menos de 50% respondidas. É pista, não prova, e não muda a nota."),
    ("Desafio 02: percepção", "nota exibida no site", "A nota que a própria loja mostra.", "Dados estruturados do site e widgets de avaliação. Declarada pela loja: não é independente."),
    ("Desafio 02: percepção", "voz do cliente", "Resumo da reputação em uma frase: nota, respondidas, do que reclamam.", "Montado pelo código a partir da reputação."),
    ("Desafio 02: percepção", "fontes", "Os endereços que a busca leu.", "Busca na web."),
    ("Desafio 02: percepção", "fontes de reputação", "Os endereços que a busca leu.", "Busca na web."),
    # Técnico
    ("Execução", "análise por", "Quem escreveu os textos: o provedor de IA (anthropic), \"regras\" ou \"contingência\" (a IA falhou).",
     "Registro da execução. As notas são sempre do código."),
    ("Execução", "erros", "Avisos de falha durante a análise (rede, IA, fonte fora do ar).", "Registro da execução: falha vira aviso, nunca derruba o lote."),
    ("Execução", "segundos", "Quanto tempo a análise da loja levou.", "Registro da execução."),
    # Fontes externas
    ("Fontes externas", "BrasilAPI", "Situação, abertura, porte, capital e atividade do CNPJ; matriz quando é filial.",
     "Base pública da Receita Federal. No máximo 2 consultas por loja."),
    ("Fontes externas", "RDAP", "Data de registro do domínio.", "Registro.br e rdap.org. 1 consulta por loja."),
    ("Fontes externas", "Procon-SP", "Lista oficial \"Evite esses sites\".", "Lista inteira num pedido, cruzada por domínio e CNPJ. 6 das 100 constam (ids 91 a 96)."),
    ("Fontes externas", "Google Safe Browsing", "Se o site é marcado como golpe ou malicioso.", "API do Google; sem chave, sai \"não verificado\" com o link do relatório público."),
    ("Fontes externas", "Wayback Machine", "Primeira captura do site; em loja fora do ar, a última em que respondia.", "Internet Archive. 1 consulta por loja."),
    ("Fontes externas", "não verificado", "O dado não pôde ser conferido.", "Regra do produto: nada é inventado. Não verificado não é bom nem ruim."),
]

GRUPOS = list(dict.fromkeys(g for g, _, _, _ in GLOSSARIO))
TERMOS = {t for _, t, _, _ in GLOSSARIO}


def tabela(grupo: str = "", busca: str = "") -> list[dict]:
    busca = busca.strip().lower()
    return [{"termo": t, "o que é": o, "de onde vem": d} for g, t, o, d in GLOSSARIO
            if (not grupo or g == grupo) and (not busca or busca in f"{t} {o} {d}".lower())]
