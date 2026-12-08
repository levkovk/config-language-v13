"""Вычисление констант и ссылок до формирования TOML."""

from src.errors import ConfigError
from src.nodes import Array, Number, Reference

MIN_INTEGER = -(2 ** 63)
MAX_INTEGER = 2 ** 63 - 1


def evaluate(definitions):
    """Вычислить объявления по порядку, без переопределений."""
    constants = {}
    for definition in definitions:
        if definition.name in constants:
            raise ConfigError(
                f'константа {definition.name} уже объявлена',
                definition.line,
                definition.column,
            )
        constants[definition.name] = _value(definition.value, constants)
    return constants


def _value(root, constants):
    """Вычислить вложенное значение через стек, без рекурсии."""
    result = [None]
    pending = [(root, result, 0)]
    while pending:
        node, target, index = pending.pop()
        if isinstance(node, Number):
            target[index] = _number(node)
        elif isinstance(node, Reference):
            target[index] = _reference(node, constants)
        elif isinstance(node, Array):
            _expand(node, target, index, pending)
        else:
            raise TypeError('неизвестный узел значения')
    return result[0]


def _expand(node, target, index, pending):
    """Создать массив и поставить его элементы в стек вычисления."""
    items = [None] * len(node.items)
    target[index] = items
    for item_index in reversed(range(len(node.items))):
        pending.append((node.items[item_index], items, item_index))


def _number(node):
    """Проверить диапазон целого числа, поддерживаемый TOML."""
    try:
        value = int(node.text)
    except ValueError as err:
        raise _integer_error(node) from err
    if value < MIN_INTEGER or value > MAX_INTEGER:
        raise _integer_error(node)
    return value


def _integer_error(node):
    """Сообщение для числа за пределами знакового 64-битного типа."""
    return ConfigError(
        'число вне диапазона TOML: от -2^63 до 2^63-1',
        node.line,
        node.column,
    )


def _reference(node, constants):
    """Получить значение ранее объявленной константы."""
    if node.name not in constants:
        raise ConfigError(
            f'константа {node.name} не объявлена ранее',
            node.line,
            node.column,
        )
    return constants[node.name]
