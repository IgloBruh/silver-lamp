"""Спецификация системы команд учебной виртуальной машины (вариант 9)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CommandSpec:
    """Формат одной команды УВМ.

    Атрибуты:
        name: мнемоника команды в языке ассемблера.
        opcode: значение поля A (биты 0-7).
        size: размер команды в байтах.
        operand_name: имя JSON-поля с операндом B или None,
            если у команды нет поля B.
        operand_bits: разрядность поля B.
    """

    name: str
    opcode: int
    size: int
    operand_name: str | None = None
    operand_bits: int = 0


CONST_BITS = 28
ADDRESS_BITS = 15
DATA_MEMORY_SIZE = 1 << ADDRESS_BITS

LOAD_CONST = CommandSpec("load_const", 218, 5, "value", CONST_BITS)
READ_MEM = CommandSpec("read_mem", 137, 3, "address", ADDRESS_BITS)
WRITE_MEM = CommandSpec("write_mem", 170, 1)
POPCNT = CommandSpec("popcnt", 199, 3, "address", ADDRESS_BITS)

ALL_COMMANDS = (LOAD_CONST, READ_MEM, WRITE_MEM, POPCNT)
COMMANDS = {spec.name: spec for spec in ALL_COMMANDS}
OPCODES = {spec.opcode: spec for spec in ALL_COMMANDS}

OPCODE_BITS = 8
BYTE_ORDER = "little"
