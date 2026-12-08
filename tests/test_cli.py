"""Файловый интерфейс и запуск настоящего процесса программы."""

import io
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from src.main import convert_file, main

ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    """Пути, кодировки, ошибки и сохранность файлов."""

    def setUp(self):
        """Каждый тест работает в отдельной временной папке."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.input = self.folder / 'вход с пробелами.conf'
        self.output = self.folder / 'выход с пробелами.toml'
        self.input.write_text('(define A 42)', encoding='utf-8')

    def invoke(self, *args):
        """Выполнить main и перехватить сообщения об ошибках."""
        errors = io.StringIO()
        with redirect_stderr(errors):
            code = main(list(args))
        return code, errors.getvalue()

    def test_file_conversion(self):
        """Ключи задают UTF-8 файлы, в том числе с пробелами в пути."""
        code, errors = self.invoke(
            '--input', str(self.input), '--output', str(self.output),
        )
        self.assertEqual((code, errors), (0, ''))
        self.assertEqual(self.output.read_bytes(), b'A = 42\n')
        self.assertEqual(tomllib.loads(self.output.read_text()), {'A': 42})

    def test_utf8_bom_and_crlf(self):
        """Поддерживается UTF-8 BOM и переводы строк Windows."""
        self.input.write_bytes(
            b'\xef\xbb\xbf# comment\r\n(define A ({1,\r\n2}))\r\n',
        )
        convert_file(self.input, self.output)
        self.assertEqual(self.output.read_bytes(), b'A = [1, 2]\n')

    def test_input_is_not_modified(self):
        """Успешная трансляция сохраняет исходный файл."""
        original = self.input.read_bytes()
        convert_file(self.input, self.output)
        self.assertEqual(self.input.read_bytes(), original)

    def test_same_file_is_rejected(self):
        """Одинаковые вход и выход не приводят к потере исходника."""
        code, errors = self.invoke(
            '-i', str(self.input), '-o', str(self.input),
        )
        self.assertEqual(code, 1)
        self.assertIn('должны различаться', errors)
        self.assertEqual(self.input.read_text(), '(define A 42)')

    def test_hard_link_is_rejected(self):
        """Другое имя того же файла также не допускается."""
        try:
            os.link(self.input, self.output)
        except OSError:
            self.skipTest('файловая система не поддерживает hard link')
        code, errors = self.invoke(
            '-i', str(self.input), '-o', str(self.output),
        )
        self.assertEqual(code, 1)
        self.assertIn('должны различаться', errors)

    def test_missing_input(self):
        """Отсутствующий вход дает код ошибки без выходного файла."""
        code, errors = self.invoke(
            '-i', str(self.folder / 'missing'), '-o', str(self.output),
        )
        self.assertEqual(code, 1)
        self.assertIn('ошибка:', errors)
        self.assertFalse(self.output.exists())

    def test_invalid_utf8(self):
        """Неправильная кодировка не приводит к traceback."""
        self.input.write_bytes(b'\xff\xfe\xff')
        code, errors = self.invoke(
            '-i', str(self.input), '-o', str(self.output),
        )
        self.assertEqual(code, 1)
        self.assertIn('ошибка:', errors)
        self.assertFalse(self.output.exists())

    def test_invalid_program_preserves_output(self):
        """Синтаксические и семантические ошибки сохраняют старый TOML."""
        for text in ('(define A', '(define A @[Unknown])'):
            with self.subTest(text=text):
                self.input.write_text(text, encoding='utf-8')
                self.output.write_text('OLD = 7\n', encoding='utf-8')
                code, errors = self.invoke(
                    '-i', str(self.input), '-o', str(self.output),
                )
                self.assertEqual(code, 1)
                self.assertIn('строка', errors)
                self.assertEqual(self.output.read_text(), 'OLD = 7\n')

    def test_missing_output_directory(self):
        """Не существующая папка выхода дает понятную ошибку."""
        code, errors = self.invoke(
            '-i', str(self.input),
            '-o', str(self.folder / 'missing' / 'result.toml'),
        )
        self.assertEqual(code, 1)
        self.assertIn('ошибка:', errors)

    def test_atomic_write_failure(self):
        """Ошибка замены файла сохраняет старый результат и убирает temp."""
        self.output.write_text('OLD = 7\n', encoding='utf-8')
        with patch('src.main.os.replace', side_effect=PermissionError()):
            code, errors = self.invoke(
                '-i', str(self.input), '-o', str(self.output),
            )
        self.assertEqual(code, 1)
        self.assertIn('ошибка:', errors)
        self.assertEqual(self.output.read_text(), 'OLD = 7\n')
        self.assertEqual(list(self.folder.glob('.config-*')), [])

    def test_existing_output_is_replaced(self):
        """Новый результат полностью заменяет старое содержимое."""
        self.output.write_text('LONG_OLD_VALUE = [1, 2, 3]\n')
        convert_file(self.input, self.output)
        self.assertEqual(self.output.read_bytes(), b'A = 42\n')

    def test_process_entry_point(self):
        """Проверяется настоящий запуск модуля, а не только функция."""
        process = subprocess.run(
            [sys.executable, '-m', 'src.main', '-i', str(self.input),
             '-o', str(self.output)],
            cwd=ROOT, capture_output=True,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stdout, b'')
        self.assertEqual(process.stderr, b'')
        self.assertTrue(self.output.is_file())

    def test_required_options(self):
        """Оба ключа обязательны; неизвестные ключи запрещены."""
        for args in ([], ['-i', 'x'], ['-o', 'y'], ['--wrong']):
            with self.subTest(args=args):
                with redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as caught:
                        main(args)
                self.assertEqual(caught.exception.code, 2)

    def test_help(self):
        """Справка доступна без входного и выходного файлов."""
        process = subprocess.run(
            [sys.executable, '-m', 'src.main', '--help'],
            cwd=ROOT, capture_output=True,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertIn(b'--input', process.stdout)
        self.assertIn(b'--output', process.stdout)

    def test_help_in_western_locale(self):
        """Русская справка работает даже при исходной кодировке cp1252."""
        process = subprocess.run(
            [sys.executable, '-m', 'src.main', '--help'],
            cwd=ROOT, capture_output=True,
            env=dict(os.environ, PYTHONIOENCODING='cp1252'),
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertIn('Перевод', process.stdout.decode('utf-8'))

    def test_errors_in_western_locale(self):
        """Ошибка исходника также выводится без сбоя кодировки."""
        self.input.write_text('(define A @[Missing])', encoding='utf-8')
        process = subprocess.run(
            [sys.executable, '-m', 'src.main', '-i', str(self.input),
             '-o', str(self.output)],
            cwd=ROOT, capture_output=True,
            env=dict(os.environ, PYTHONIOENCODING='cp1252'),
        )
        self.assertEqual(process.returncode, 1)
        self.assertIn('не объявлена', process.stderr.decode('utf-8'))
        self.assertNotIn(b'Traceback', process.stderr)


if __name__ == '__main__':
    unittest.main()
