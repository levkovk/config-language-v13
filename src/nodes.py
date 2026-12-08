"""Узлы, полученные после синтаксического разбора."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Number:
    """Целое число и его положение в исходном тексте."""

    text: str
    line: int
    column: int


@dataclass(frozen=True)
class Reference:
    """Ссылка на объявленную константу."""

    name: str
    line: int
    column: int


@dataclass(frozen=True)
class Array:
    """Массив произвольной вложенности."""

    items: tuple


@dataclass(frozen=True)
class Definition:
    """Объявление именованной константы."""

    name: str
    value: object
    line: int
    column: int
