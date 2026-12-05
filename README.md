# RaioX360

Raio-x de leads a partir de uma URL, mesmo suja: entende o negócio, mede potencial e risco, responde as quatro
perguntas do desafio e indica o produto Appmax. [Plano do time](docs/PLANO.md) · [Análise do kit](docs/ANALISE_KIT.md) ·
[Kit oficial](docs/Kit_dos_participantes_Raio-X_360.pdf) · checklists em [tarefas/](tarefas/).

## Rodar

Precisa de Python 3.10 ou mais novo.

| O que | Windows | Mac ou Linux |
|---|---|---|
| Tela | `.\iniciar.bat` | `bash iniciar.sh` |
| Testes | `.\iniciar.bat testes` | `bash iniciar.sh testes` |
| Lote | `.\iniciar.bat lote dados\urls.csv` | `bash iniciar.sh lote dados/urls.csv` |
| API (`/docs`) | `.\iniciar.bat api` | `bash iniciar.sh api` |
| Andamento do time | `.\iniciar.bat progresso` | `bash iniciar.sh progresso` |

Sem chave nenhuma, roda só com regras. Para ligar a IA e a busca de reputação, preencha o `.env`.

## O que acontece com cada entrada

1. **Limpeza:** corrige digitação, desfaz redirecionamento, VPN ou proxy no link, remove rastreio.
2. **Acesso:** ok, bloqueada, quebrada, sem site, inválida ou erro, sempre com o motivo.
3. **Redes sociais:** tenta chegar do perfil ou do link da bio até o site.
4. **Leitura:** plataforma, pagamentos, anúncios, CNPJ, políticas, contatos, preços e tamanho do catálogo.
5. **Fontes externas:** base pública do CNPJ, idade do domínio e, se ligada, reputação com fontes.
6. **Decisão:** potencial, risco, segmento (E, G, D, L) e prioridade, calculados com evidência.

| Prioridade | Significado |
|---|---|
| A | ir atrás: potencial alto, risco baixo, com verificação externa |
| B | vale em escala: potencial baixo e risco baixo |
| C | potencial alto e risco alto: só com análise de risco |
| D | não prospectar |
| R | revisar à mão: não deu para verificar o suficiente |

## Estado atual

Testado com uma loja falsa local (testes, linha de comando, lote e tela). **Ainda não testado:** lojas reais,
chaves reais de IA, busca de reputação real e os scripts no Windows.
