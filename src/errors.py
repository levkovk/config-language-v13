"""Сообщения об ошибках исходного текста."""


class ConfigError(Exception):
    """Ошибка синтаксиса или вычисления с позицией в исходном файле."""

    def __init__(self, message, line=None, column=None):
        """Сохранить описание и необязательные координаты ошибки."""
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def __str__(self):
        """Подготовить сообщение для вывода в консоль."""
        if self.line is None:
            return self.message
        return (
            f'строка {self.line}, столбец {self.column}: {self.message}'
        )
