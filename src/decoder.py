"""Перевод машинного кода УВМ обратно во внутреннее представление."""

from instruction import Instruction
from isa import BYTE_ORDER, OPCODE_BITS, OPCODES


class DecodeError(Exception):
    """Ошибка разбора машинного кода."""


def decode_instruction(code: bytes, position: int) -> tuple[Instruction, int]:
    """Декодировать команду, начинающуюся с байта position.

    Возвращает команду во внутреннем представлении и её размер
    в байтах.
    """
    opcode = code[position]
    spec = OPCODES.get(opcode)
    if spec is None:
        raise DecodeError(
            f"адрес {position}: неизвестный код операции {opcode}"
        )
    end = position + spec.size
    if end > len(code):
        raise DecodeError(f"адрес {position}: команда обрезана")
    if spec.operand_name is None:
        return Instruction(a=opcode), spec.size
    word = int.from_bytes(code[position:end], BYTE_ORDER)
    mask = (1 << spec.operand_bits) - 1
    return Instruction(a=opcode, b=(word >> OPCODE_BITS) & mask), spec.size


def decode_program(code: bytes) -> list[Instruction]:
    """Декодировать весь машинный код в список команд."""
    instructions = []
    position = 0
    while position < len(code):
        instruction, size = decode_instruction(code, position)
        instructions.append(instruction)
        position += size
    return instructions
