"""Mascara dados pessoais antes de enviar texto de sites a um provedor de IA. Proteção básica, não é LGPD completa."""
import re

_EMAIL = re.compile(r"\b[\w.+-]+@([\w-]+\.[\w.-]+)\b")
_CARTAO = re.compile(r"\b(?:\d{4}[ -]\d{4}[ -]\d{4}[ -]\d{4}|\d{15,19})\b")
_CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
_TELEFONE = re.compile(r"(?<!\d)(?:\+55\s?)?\(?\d{2}\)?\s?9\d{4}[- ]?\d{4}(?!\d)")


def mascarar_texto(texto: str) -> str:
    texto = _EMAIL.sub(r"[email]@\1", texto)  # o domínio fica: ele é sinal
    texto = _CARTAO.sub("[cartao]", texto)
    texto = _TELEFONE.sub("[telefone]", texto)
    return _CPF.sub("[cpf]", texto)
