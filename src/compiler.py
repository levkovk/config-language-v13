"""Последовательность преобразования учебного языка в TOML."""

from src.evaluator import evaluate
from src.parser import parse
from src.toml_writer import render


def compile_text(text):
    """Проверить синтаксис, вычислить константы и вернуть текст TOML."""
    definitions = parse(text)
    constants = evaluate(definitions)
    return render(constants)
