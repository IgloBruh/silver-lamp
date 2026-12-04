"""Тесты этапа 2: формирование машинного кода."""

from pathlib import Path

import pytest

from assembler import EXIT_SUCCESS, load_program, main
from encoder import (
    encode_instruction,
    encode_program,
    format_bytes,
    format_machine_code,
)
from instruction import Instruction

PROGRAMS_DIR = Path(__file__).resolve().parent.parent / "programs"
SPEC_PROGRAM = PROGRAMS_DIR / "spec_test.json"

SPEC_LOAD_CONST = bytes([0xDA, 0xD0, 0x02, 0x00, 0x00])
SPEC_READ_MEM = bytes([0x89, 0x73, 0x03])
SPEC_WRITE_MEM = bytes([0xAA])
SPEC_POPCNT = bytes([0xC7, 0xBE, 0x02])
SPEC_MACHINE_CODE = [
    SPEC_LOAD_CONST, SPEC_READ_MEM, SPEC_WRITE_MEM, SPEC_POPCNT,
]

SPEC_TEXT = (
    "0xDA, 0xD0, 0x02, 0x00, 0x00\n"
    "0x89, 0x73, 0x03\n"
    "0xAA\n"
    "0xC7, 0xBE, 0x02"
)
SPEC_COUNT_LINE = "Ассемблировано команд: 4"


@pytest.mark.parametrize("instruction, expected", [
    (Instruction(a=218, b=720), SPEC_LOAD_CONST),
    (Instruction(a=137, b=883), SPEC_READ_MEM),
    (Instruction(a=170), SPEC_WRITE_MEM),
    (Instruction(a=199, b=702), SPEC_POPCNT),
])
def test_encode_matches_spec(instruction, expected):
    """Каждая команда кодируется как в тесте спецификации."""
    assert encode_instruction(instruction) == expected


def test_encode_max_operands():
    """Максимальные операнды занимают все биты поля B."""
    load_const = Instruction(a=218, b=(1 << 28) - 1)
    read_mem = Instruction(a=137, b=(1 << 15) - 1)
    assert encode_instruction(load_const) == bytes(
        [0xDA, 0xFF, 0xFF, 0xFF, 0x0F]
    )
    assert encode_instruction(read_mem) == bytes([0x89, 0xFF, 0x7F])


def test_spec_program_machine_code():
    """Файл spec_test.json транслируется во все тестовые байты."""
    machine_code = encode_program(load_program(str(SPEC_PROGRAM)))
    assert machine_code == SPEC_MACHINE_CODE


def test_format_bytes():
    """Байты выводятся в шестнадцатеричном формате спецификации."""
    assert format_bytes(SPEC_READ_MEM) == "0x89, 0x73, 0x03"
    assert format_machine_code(SPEC_MACHINE_CODE) == SPEC_TEXT


def test_main_writes_binary_file(tmp_path, capsys):
    """CLI записывает машинный код в файл и печатает число команд."""
    output = tmp_path / "out.bin"
    exit_code = main([str(SPEC_PROGRAM), str(output)])
    assert exit_code == EXIT_SUCCESS
    assert output.read_bytes() == b"".join(SPEC_MACHINE_CODE)
    assert capsys.readouterr().out.strip() == SPEC_COUNT_LINE


def test_main_test_mode_prints_bytes(tmp_path, capsys):
    """В режиме тестирования CLI печатает байты команд."""
    output = tmp_path / "out.bin"
    exit_code = main([str(SPEC_PROGRAM), str(output), "--test"])
    assert exit_code == EXIT_SUCCESS
    expected = f"{SPEC_TEXT}\n{SPEC_COUNT_LINE}"
    assert capsys.readouterr().out.strip() == expected


def test_main_empty_program(tmp_path, capsys):
    """Пустая программа даёт пустой файл и ноль команд."""
    source = tmp_path / "empty.json"
    source.write_text("[]", encoding="utf-8")
    output = tmp_path / "out.bin"
    exit_code = main([str(source), str(output)])
    assert exit_code == EXIT_SUCCESS
    assert output.read_bytes() == b""
    assert "Ассемблировано команд: 0" in capsys.readouterr().out
