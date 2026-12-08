"""Проверки каждой конструкции грамматики варианта 13."""

import unittest

from src.errors import ConfigError
from src.nodes import Array, Number, Reference
from src.parser import parse


class ParserTests(unittest.TestCase):
    """Корректные конструкции и синтаксические ошибки."""

    def test_signed_integers(self):
        """Разрешены ноль, знак плюс и отрицательные числа."""
        for value in ('0', '+0', '-0', '17', '+17', '-17'):
            with self.subTest(value=value):
                node = parse(f'(define A {value})')[0]
                self.assertIsInstance(node.value, Number)
                self.assertEqual(node.value.text, value)

    def test_names(self):
        """Начальный символ заглавный или подчеркивание."""
        for name in ('A', '_', '_x', 'Abc_123', 'PORT'):
            with self.subTest(name=name):
                self.assertEqual(parse(f'(define {name} 1)')[0].name,
                                 name)

    def test_nested_arrays_and_reference(self):
        """Массив может содержать числа, ссылки и другие массивы."""
        nodes = parse('(define A ({1, ({-2, @[B]}), ({})}))')
        array = nodes[0].value
        self.assertIsInstance(array, Array)
        self.assertIsInstance(array.items[1].items[1], Reference)
        self.assertEqual(array.items[2].items, ())

    def test_comments_and_whitespace(self):
        """Комментарии разрешены между элементами и после объявления."""
        text = '# начало\n(define A\n ({1, # элемент\n 2})) # конец'
        self.assertEqual(len(parse(text)[0].value.items), 2)

    def test_empty_document(self):
        """Пустой файл и файл только с комментарием допустимы."""
        self.assertEqual(parse(''), [])
        self.assertEqual(parse('# комментарий'), [])

    def test_multiple_definitions(self):
        """Документ содержит последовательность объявлений."""
        self.assertEqual(len(parse('(define A 1)(define B @[A])')), 2)

    def test_reject_invalid_syntax(self):
        """Ошибочные числа, имена, разделители и выражения запрещены."""
        invalid = (
            '(define A 01)', '(define A -01)', '(define A +01)',
            '(define A 1.5)', '(define A 1e2)', '(define A --1)',
            '(define a 1)', '(define 1A 1)', '(define А 1)',
            '(defineA 1)', '(define A "text")', '(define A true)',
            '(define A [1, 2])', '(define A ({1 2}))',
            '(define A ({1,}))', '(define A ({,1}))',
            '(define A ({1,,2}))', '(define A @A)',
            '(define A @[a])', '(define A 1', '(define A ({1})',
            '(define A (define B 1))', '(define A 1) garbage',
            '123', '@[A]', '({1, 2})',
        )
        for text in invalid:
            with self.subTest(text=text):
                with self.assertRaises(ConfigError):
                    parse(text)

    def test_error_position(self):
        """Сообщение содержит строку и столбец ошибки."""
        with self.assertRaises(ConfigError) as caught:
            parse('(define A 1)\n(define b 2)')
        self.assertEqual(caught.exception.line, 2)
        self.assertEqual(caught.exception.column, 9)

    def test_unexpected_end(self):
        """Незакрытые конструкции имеют понятное сообщение."""
        with self.assertRaises(ConfigError) as caught:
            parse('(define A 1\n')
        self.assertIn('конец файла', str(caught.exception))
        self.assertEqual(caught.exception.line, 2)


if __name__ == '__main__':
    unittest.main()
