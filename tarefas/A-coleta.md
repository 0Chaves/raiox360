# Claude A: Coleta

## Texto de partida (colar no seu Claude)

> Você é o Claude A (Coleta) do time RaioX360. Leia CLAUDE.md, docs/DESAFIO.md, docs/PLANO.md e tarefas/A-coleta.md.
> Edite só os arquivos do seu papel. Siga as tarefas na ordem, com os testes passando, e faça commit e push a cada correção.
> Registre o andamento em status/A.md. Comece pela tarefa 1 e me mostre a contagem por status.

## Tarefas, em ordem

1. Com as 100 URLs em `dados/urls.csv` (ou `.xlsx`), rodar `python -m scripts.coletar dados/urls.csv`.
2. Abrir no navegador uma amostra de cada "quebrada", "erro", "bloqueada" e "invalida". Se abre no navegador e a
   ferramenta diz que não, é bug: criar o teste em `tests/test_coleta.py` com aquela entrada e corrigir.
3. Cada ruído novo vira uma linha no `test_limpeza` e uma correção em `limpeza.py`.
4. Redes sociais e agregadores sem site encontrado: ver o que a página pública entrega (metadados, link da bio) e
   melhorar `social.py`. Sem login e sem contornar bloqueio. Um site só vale se houver ligação com o perfil.
5. "Por trás de VPN": conferir os exemplos reais e a resposta do mentor; ajustar o desembrulho.
6. Conferir à mão 15 lojas "ok": plataforma, pagamentos, CNPJ, políticas, preço e quantidade de produtos (`extracao.py`).
7. Se sobrar tempo: sites montados em JavaScript ("quase sem texto"). Playwright como dependência opcional
   (`requirements.txt` é compartilhado: avisar).

## Pronto quando

- As 100 entradas passam sem erro interno.
- Cada entrada que não é "ok" tem um motivo que vocês conferiram.
- A amostra de 15 lojas bate com o que se vê no site.

## O que ainda não foi testado

Nenhum site de loja real. Os testes usam uma loja falsa local; espere ajustes nos padrões.
