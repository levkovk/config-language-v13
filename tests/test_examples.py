"""Три предметные области и дополнительные сочетания конструкций."""

import random
import tomllib
import unittest
from pathlib import Path

from src.compiler import compile_text

EXAMPLES = Path(__file__).resolve().parents[1] / 'examples'


class ExampleTests(unittest.TestCase):
    """Сравнить результат с готовыми TOML и независимо прочитать его."""

    def test_three_domains(self):
        """Каждый исходник совпадает с опубликованным примером результата."""
        for name in ('server', 'sensors', 'training'):
            with self.subTest(domain=name):
                source = (EXAMPLES / f'{name}.conf').read_text('utf-8')
                expected = (EXAMPLES / f'{name}.toml').read_text('utf-8')
                actual = compile_text(source)
                self.assertEqual(actual, expected)
                self.assertEqual(tomllib.loads(actual),
                                 tomllib.loads(expected))

    def test_generated_nested_values(self):
        """Сто воспроизводимых сочетаний чисел, массивов и ссылок."""
        generator = random.Random(13)
        for case in range(100):
            with self.subTest(case=case):
                source, expected = _sample(generator, 5)
                text = f'(define BASE 7)(define RESULT {source})'
                actual = tomllib.loads(compile_text(text))
                self.assertEqual(actual['RESULT'], expected)


def _sample(generator, depth):
    """Построить выражение и ожидаемое значение независимо от парсера."""
    kind = generator.choice(('number', 'reference', 'array'))
    if not depth or kind == 'number':
        number = generator.randint(-1000, 1000)
        return str(number), number
    if kind == 'reference':
        return '@[BASE]', 7
    children = [_sample(generator, depth - 1)
                for _ in range(generator.randrange(5))]
    source = '({' + ', '.join(item[0] for item in children) + '})'
    return source, [item[1] for item in children]


if __name__ == '__main__':
    unittest.main()
