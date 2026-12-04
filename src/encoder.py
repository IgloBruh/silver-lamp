"""Этап 2: перевод внутреннего представления в машинный код УВМ."""

from instruction import Instruction
from isa import BYTE_ORDER, OPCODE_BITS, OPCODES


def encode_instruction(instruction: Instruction) -> bytes:
    """Закодировать одну команду в байты.

    Поле A занимает младшие 8 бит, поле B идёт сразу за ним.
    Полученное число записывается в порядке little-endian
    длиной, равной размеру команды из спецификации.
    """
    spec = OPCODES[instruction.a]
    word = instruction.a
    if instruction.b is not None:
        word |= instruction.b << OPCODE_BITS
    return word.to_bytes(spec.size, BYTE_ORDER)


def encode_program(instructions: list[Instruction]) -> list[bytes]:
    """Закодировать программу: по одной байтовой строке на команду."""
    return [encode_instruction(item) for item in instructions]


def format_bytes(data: bytes) -> str:
    """Представить байты в виде '0xDA, 0xD0, ...'."""
    return ", ".join(f"0x{byte:02X}" for byte in data)


def format_machine_code(machine_code: list[bytes]) -> str:
    """Представить машинный код: одна команда на строку."""
    return "\n".join(format_bytes(item) for item in machine_code)


def write_binary(path: str, machine_code: list[bytes]) -> None:
    """Записать машинный код в двоичный файл."""
    with open(path, "wb") as output:
        output.write(b"".join(machine_code))
