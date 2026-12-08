"""Запись целых чисел и массивов в формате TOML."""


def render(constants):
    """Превратить именованные значения в TOML с конечным переводом строки."""
    lines = []
    for name, value in constants.items():
        lines.append(f'{name} = {format_value(value)}')
    if not lines:
        return ''
    return '\n'.join(lines) + '\n'


def format_value(value):
    """Записать число или вложенный массив без рекурсивных вызовов."""
    parts = []
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            parts.append(item)
        elif isinstance(item, int):
            parts.append(str(item))
        else:
            _array_parts(item, pending)
    return ''.join(parts)


def _array_parts(items, pending):
    """Положить скобки и элементы в обратном порядке для стека."""
    pending.append(']')
    for index in reversed(range(len(items))):
        pending.append(items[index])
        if index:
            pending.append(', ')
    pending.append('[')
