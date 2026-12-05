"""Protege o formato dos checklists: se um Claude quebrar, o teste avisa."""
from scripts.progresso import PASTA, ler, relatorio


def test_estados_do_checklist():
    texto = ("# X\n## Etapa 1\n- [x] **A1.1** a\n- [ ] **A1.2** (fazendo) b\n"
             "- [ ] **A1.3** (bloqueado: sem chave) c\n- [ ] **A1.4** d\n")
    assert [i[2] for i in ler(texto)] == ["feito", "fazendo", "bloqueado", "aberto"]


def test_checklists_do_time():
    arquivos = sorted(PASTA.glob("*.md"))
    itens = [i for a in arquivos for i in ler(a.read_text(encoding="utf-8"))]
    caixas = sum(a.read_text(encoding="utf-8").count("\n- [") for a in arquivos)
    assert len(itens) == caixas  # toda caixinha precisa do código no formato **A1.1**
    assert len({i[1] for i in itens}) == len(itens)  # sem código repetido
    assert all(nome in relatorio() for nome in ("Marks", "Daniel", "Alexandre"))
