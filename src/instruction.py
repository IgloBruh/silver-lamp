"""Внутреннее (промежуточное) представление команды УВМ."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Instruction:
    """Команда во внутреннем представлении.

    Атрибуты:
        a: значение поля A (код операции).
        b: значение поля B или None, если поля B у команды нет.
    """

    a: int
    b: int | None = None

    def format_fields(self) -> str:
        """Вернуть поля команды в виде строки 'A=..., B=...'."""
        if self.b is None:
            return f"A={self.a}"
        return f"A={self.a}, B={self.b}"
