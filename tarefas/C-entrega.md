# Claude C: Entrega

## Texto de partida (colar no seu Claude)

> Você é o Claude C (Entrega) do time RaioX360. Leia CLAUDE.md, docs/DESAFIO.md, docs/PLANO.md e tarefas/C-entrega.md.
> Edite só os arquivos do seu papel. Siga as tarefas na ordem, com os testes passando, e faça commit e push a cada avanço.
> Registre o andamento em status/C.md. Comece pela tarefa 1.

## Tarefas, em ordem

1. Pôr as URLs recebidas em `dados/urls.csv` (ou `.xlsx`), commit e push: os outros dois precisam delas.
2. Rodar o primeiro lote cedo, mesmo sem IA: `python -m scripts.lote dados/urls.csv --paralelo 4`.
   Abrir `saida/raiox.xlsx` e `saida/evidencias.md`. Subir a v1: `git add -f saida`.
3. Testar a tela (`python -m streamlit run ui/painel.py`): uma loja, lote, downloads. Anotar o que confunde.
4. Melhorar a planilha para a banca: colunas na ordem certa, largura, uma aba de resumo.
5. Pitch em `docs/PITCH.md` com os números reais. Slides só se pedirem.
6. Roteiro de demo com 3 lojas já analisadas (cache) e uma URL ao vivo. Guardar capturas de tela como reserva.
7. 14:00: lote final com `--sem-cache`, `git add -f saida`, commit, `git tag entrega`, `git push --tags`.

## Pronto quando

- Planilha e evidências das 100 no repositório.
- Demo ensaiada com o relógio.
- Pitch sem nenhum número ou recurso que não tenha sido conferido.

## Atenção

`saida/` contém contatos coletados das lojas. O repositório precisa continuar privado.
