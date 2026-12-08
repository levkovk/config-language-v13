"""Вычисление констант и независимая проверка результата TOML."""

import tomllib
import unittest

from src.compiler import compile_text
from src.errors import ConfigError
from src.evaluator import MAX_INTEGER, MIN_INTEGER


class CompilerTests(unittest.TestCase):
    """Значения, вложенность, ссылки и ошибки вычисления."""

    def test_integer_normalization(self):
        """Знак плюс и отрицательный ноль нормализуются."""
        text = '(define A +15)(define B -0)(define C -7)'
        self.assertEqual(compile_text(text), 'A = 15\nB = 0\nC = -7\n')

    def test_signed_integer_bounds(self):
        """Обе границы знакового 64-битного числа допустимы."""
        for value in (MIN_INTEGER, MAX_INTEGER):
            with self.subTest(value=value):
                result = compile_text(f'(define A {value})')
                self.assertEqual(tomllib.loads(result), {'A': value})

    def test_integer_overflow(self):
        """Слишком большие числа дают понятную ошибку, а не traceback."""
        values = (str(MIN_INTEGER - 1), str(MAX_INTEGER + 1), '9' * 5000)
        for value in values:
            with self.subTest(length=len(value)):
                with self.assertRaisesRegex(ConfigError, 'диапазона'):
                    compile_text(f'(define A {value})')

    def test_arrays(self):
        """Поддерживаются пустые, вложенные и неоднородные массивы."""
        text = '(define A ({1, ({2, -3}), ({}), +4}))'
        result = compile_text(text)
        self.assertEqual(result, 'A = [1, [2, -3], [], 4]\n')
        self.assertEqual(tomllib.loads(result)['A'], [1, [2, -3], [], 4])

    def test_scalar_reference_chain(self):
        """Ссылки могут последовательно ссылаться друг на друга."""
        text = '(define A 3)(define B @[A])(define C @[B])'
        self.assertEqual(tomllib.loads(compile_text(text)),
                         {'A': 3, 'B': 3, 'C': 3})

    def test_array_reference_is_not_flattened(self):
        """Ссылка на массив остается одним вложенным элементом."""
        text = '(define A ({1, 2}))(define B ({@[A], @[A], 3}))'
        values = tomllib.loads(compile_text(text))
        self.assertEqual(values['A'], [1, 2])
        self.assertEqual(values['B'], [[1, 2], [1, 2], 3])

    def test_references_at_all_levels(self):
        """Ссылки разрешаются внутри вложенных массивов."""
        text = '(define N -2)(define A ({@[N], ({@[N], ({@[N]})})}))'
        self.assertEqual(tomllib.loads(compile_text(text))['A'],
                         [-2, [-2, [-2]]])

    def test_empty_array_reference(self):
        """Пустой массив также может быть значением константы."""
        text = '(define A ({}))(define B @[A])'
        self.assertEqual(tomllib.loads(compile_text(text)),
                         {'A': [], 'B': []})

    def test_comments_do_not_change_result(self):
        """Комментарии игнорируются при вычислении."""
        text = '# начало\n(define A 2) # число\n(define B ({@[A]}))'
        self.assertEqual(tomllib.loads(compile_text(text)),
                         {'A': 2, 'B': [2]})

    def test_empty_document(self):
        """Пустой вход дает корректный пустой TOML-документ."""
        self.assertEqual(compile_text('# только комментарий'), '')
        self.assertEqual(tomllib.loads(compile_text('')), {})

    def test_definition_order(self):
        """Порядок объявлений сохраняется в выходном документе."""
        self.assertEqual(compile_text('(define Z 2)(define A 1)'),
                         'Z = 2\nA = 1\n')

    def test_names_are_case_sensitive(self):
        """Имена с разным регистром после первой буквы различаются."""
        text = '(define Name 1)(define NAME 2)(define _x @[Name])'
        self.assertEqual(tomllib.loads(compile_text(text)),
                         {'Name': 1, 'NAME': 2, '_x': 1})

    def test_invalid_constant_use(self):
        """Неизвестные, будущие и циклические ссылки запрещены."""
        invalid = (
            '(define A @[Missing])',
            '(define A @[B])(define B 1)',
            '(define A @[A])',
            '(define A @[B])(define B @[A])',
            '(define A ({1, ({@[Unknown]})}))',
        )
        for text in invalid:
            with self.subTest(text=text):
                with self.assertRaisesRegex(ConfigError, 'не объявлена'):
                    compile_text(text)

    def test_duplicate_definition(self):
        """Константу нельзя объявить повторно."""
        with self.assertRaisesRegex(ConfigError, 'уже объявлена'):
            compile_text('(define A 1)\n(define A 2)')

    def test_semantic_error_position(self):
        """Семантическая ошибка указывает на имя проблемной ссылки."""
        with self.assertRaises(ConfigError) as caught:
            compile_text('(define A 1)\n(define B @[Missing])')
        self.assertEqual(caught.exception.line, 2)
        self.assertEqual(caught.exception.column, 13)

    def test_calls_are_independent(self):
        """Константы одного запуска не попадают в следующий."""
        compile_text('(define A 1)')
        with self.assertRaises(ConfigError):
            compile_text('(define B @[A])')

    def test_deep_nesting(self):
        """Разбор, вычисление и запись не зависят от рекурсии Python."""
        depth = 1200
        text = '(define A ' + '({' * depth + '1' + '})' * depth + ')'
        expected = 'A = ' + '[' * depth + '1' + ']' * depth + '\n'
        self.assertEqual(compile_text(text), expected)


if __name__ == '__main__':
    unittest.main()
