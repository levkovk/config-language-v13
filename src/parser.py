"""Разбор учебного языка специализированным парсером Lark."""

from pathlib import Path

from lark import Lark, Transformer_NonRecursive, v_args
from lark.exceptions import UnexpectedInput

from src.errors import ConfigError
from src.nodes import Array, Definition, Number, Reference

GRAMMAR_PATH = Path(__file__).with_name('grammar.lark')
PARSER = Lark(
    GRAMMAR_PATH.read_text(encoding='utf-8'),
    parser='lalr',
    maybe_placeholders=False,
)


@v_args(inline=True)
class BuildNodes(Transformer_NonRecursive):
    """Преобразовать дерево Lark в простые узлы языка."""

    def start(self, *definitions):
        """Вернуть последовательность объявлений."""
        return list(definitions)

    def definition(self, name, value):
        """Сохранить имя, выражение и позицию объявления."""
        return Definition(str(name), value, name.line, name.column)

    def number(self, token):
        """Сохранить запись числа без потери позиции."""
        return Number(str(token), token.line, token.column)

    def reference(self, name):
        """Создать узел ссылки на константу."""
        return Reference(str(name), name.line, name.column)

    def array(self, *items):
        """Собрать элементы массива, включая вложенные массивы."""
        return Array(tuple(items))


def parse(text):
    """Разобрать весь документ либо сообщить позицию ошибки."""
    try:
        tree = PARSER.parse(text)
    except UnexpectedInput as err:
        raise _syntax_error(text, err) from err
    return BuildNodes().transform(tree)


def _syntax_error(text, err):
    """Превратить техническую ошибку Lark в сообщение пользователю."""
    if getattr(getattr(err, 'token', None), 'type', None) == '$END':
        line = text.count('\n') + 1
        column = len(text.rsplit('\n', 1)[-1]) + 1
        return ConfigError('неожиданный конец файла', line, column)
    return ConfigError('неверная конструкция языка', err.line, err.column)
