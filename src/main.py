"""Командная строка: входной файл учебного языка и выходной TOML."""

import argparse
import os
import sys
import tempfile
from pathlib import Path

from src.compiler import compile_text
from src.errors import ConfigError

EXIT_OK = 0
EXIT_ERROR = 1


def build_parser():
    """Описать обязательные ключи файлов и встроенную справку."""
    parser = argparse.ArgumentParser(
        description='Перевод учебного языка варианта 13 в TOML.',
    )
    parser.add_argument(
        '-i', '--input', required=True, type=Path,
        help='путь к исходному файлу UTF-8',
    )
    parser.add_argument(
        '-o', '--output', required=True, type=Path,
        help='путь к выходному файлу TOML',
    )
    return parser


def main(argv=None):
    """Преобразовать файл; ожидаемые ошибки вывести без traceback."""
    _configure_console()
    args = build_parser().parse_args(argv)
    try:
        convert_file(args.input, args.output)
    except (ConfigError, OSError, UnicodeError) as err:
        print(f'ошибка: {err}', file=sys.stderr)
        return EXIT_ERROR
    return EXIT_OK


def _configure_console():
    """Сделать русскую справку и ошибки доступными в любой локали."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, 'reconfigure', None)
        if reconfigure is not None:
            reconfigure(encoding='utf-8')


def convert_file(input_path, output_path):
    """Прочитать UTF-8, выполнить трансляцию и атомарно записать TOML."""
    input_path = Path(input_path)
    output_path = Path(output_path)
    _check_paths(input_path, output_path)
    text = input_path.read_text(encoding='utf-8-sig')
    result = compile_text(text)
    _write_atomic(output_path, result)


def _check_paths(input_path, output_path):
    """Запретить перезапись входного файла, в том числе через ссылку."""
    same = input_path.resolve() == output_path.resolve()
    if input_path.exists() and output_path.exists():
        same = same or input_path.samefile(output_path)
    if same:
        raise ConfigError('входной и выходной файлы должны различаться')


def _write_atomic(path, text):
    """Заменить выходной файл только после успешной записи результата."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='w', encoding='utf-8', newline='\n',
            dir=path.parent, prefix='.config-', delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(text)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


if __name__ == '__main__':
    sys.exit(main())
