"""Тесты этапа 3: интерпретатор и операции с памятью."""

import argparse
import csv
from pathlib import Path

import pytest

from assembler import load_program, parse_source
from decoder import DecodeError, decode_program
from encoder import encode_program
from instruction import Instruction
from interpreter import (
    EXIT_FAILURE,
    EXIT_SUCCESS,
    InterpreterError,
    Machine,
    main,
    parse_range,
)
from isa import DATA_MEMORY_SIZE

PROGRAMS_DIR = Path(__file__).resolve().parent.parent / "programs"
SPEC_PROGRAM = PROGRAMS_DIR / "spec_test.json"
COPY_PROGRAM = PROGRAMS_DIR / "copy_array.json"

SOURCE_START = 100
TARGET_START = 200
ARRAY = [11, 22, 33, 44, 55]
COPY_STEPS = 30
LAST_ADDRESS = DATA_MEMORY_SIZE - 1
CONST_VALUE = 720
STORED_VALUE = 7
STORE_ADDRESS = 5


def assemble(source: str) -> bytes:
    """Ассемблировать текст программы в машинный код."""
    return b"".join(encode_program(parse_source(source)))


def assemble_file(path: Path) -> bytes:
    """Ассемблировать файл с программой в машинный код."""
    return b"".join(encode_program(load_program(str(path))))


def run_source(source: str) -> Machine:
    """Ассемблировать и выполнить программу, вернуть машину."""
    machine = Machine(assemble(source))
    machine.run()
    return machine


def test_decode_spec_program():
    """Декодер восстанавливает команды из тестов спецификации."""
    code = assemble_file(SPEC_PROGRAM)
    assert decode_program(code) == load_program(str(SPEC_PROGRAM))


def test_decode_unknown_opcode():
    """Неизвестный код операции вызывает DecodeError."""
    with pytest.raises(DecodeError):
        decode_program(bytes([0x01]))


def test_decode_truncated_command():
    """Обрезанная команда вызывает DecodeError."""
    with pytest.raises(DecodeError):
        decode_program(bytes([0xDA, 0xD0]))


def test_load_const_pushes_value():
    """Загрузка константы кладёт значение на стек."""
    machine = run_source(
        f'[{{"op": "load_const", "value": {CONST_VALUE}}}]'
    )
    assert machine.stack == [CONST_VALUE]


def test_write_and_read_memory():
    """Запись и чтение памяти данных."""
    machine = run_source(
        f'[{{"op": "load_const", "value": {STORED_VALUE}}},'
        f' {{"op": "load_const", "value": {STORE_ADDRESS}}},'
        ' {"op": "write_mem"},'
        f' {{"op": "read_mem", "address": {STORE_ADDRESS}}}]'
    )
    assert machine.data[STORE_ADDRESS] == STORED_VALUE
    assert machine.stack == [STORED_VALUE]


def test_write_to_last_address():
    """Запись в последнюю ячейку памяти данных допустима."""
    machine = run_source(
        f'[{{"op": "load_const", "value": {STORED_VALUE}}},'
        f' {{"op": "load_const", "value": {LAST_ADDRESS}}},'
        ' {"op": "write_mem"}]'
    )
    assert machine.data[LAST_ADDRESS] == STORED_VALUE


def test_copy_array_program():
    """Программа копирования массива переносит все элементы."""
    machine = Machine(assemble_file(COPY_PROGRAM))
    steps = machine.run()
    end = len(ARRAY)
    assert steps == COPY_STEPS
    assert machine.data[SOURCE_START:SOURCE_START + end] == ARRAY
    assert machine.data[TARGET_START:TARGET_START + end] == ARRAY
    assert machine.stack == []


def test_memories_are_separate():
    """Запись в память данных не меняет память команд."""
    code = assemble_file(COPY_PROGRAM)
    machine = Machine(code)
    machine.run()
    assert machine.code == code


@pytest.mark.parametrize("source", [
    '[{"op": "write_mem"}]',
    '[{"op": "load_const", "value": 1}, {"op": "write_mem"}]',
    '[{"op": "load_const", "value": 1},'
    ' {"op": "load_const", "value": 40000}, {"op": "write_mem"}]',
    '[{"op": "popcnt", "address": 0}]',
])
def test_runtime_errors(source):
    """Пустой стек и выход за пределы памяти — ошибки."""
    with pytest.raises(InterpreterError):
        run_source(source)


def test_read_outside_small_memory():
    """Чтение за пределами памяти данных вызывает ошибку."""
    machine = Machine(assemble('[{"op": "read_mem", "address": 9}]'), 4)
    with pytest.raises(InterpreterError):
        machine.run()


def test_parse_range_valid():
    """Корректный диапазон разбирается в пару чисел."""
    expected = (SOURCE_START, SOURCE_START + len(ARRAY) - 1)
    assert parse_range("100:104") == expected


@pytest.mark.parametrize("text", [
    "100", "1:2:3", "a:b", "5:1", "-1:3", f"0:{DATA_MEMORY_SIZE}",
])
def test_parse_range_invalid(text):
    """Некорректный диапазон отклоняется."""
    with pytest.raises(argparse.ArgumentTypeError):
        parse_range(text)


def test_main_writes_csv_dump(tmp_path, capsys):
    """CLI выполняет программу и сохраняет дамп памяти в CSV."""
    program = tmp_path / "copy.bin"
    program.write_bytes(assemble_file(COPY_PROGRAM))
    dump = tmp_path / "dump.csv"
    exit_code = main([str(program), str(dump), "200:204"])
    assert exit_code == EXIT_SUCCESS
    with open(dump, encoding="utf-8", newline="") as source:
        rows = list(csv.reader(source))
    expected = [["address", "value"]] + [
        [str(TARGET_START + index), str(value)]
        for index, value in enumerate(ARRAY)
    ]
    assert rows == expected
    assert f"Выполнено команд: {COPY_STEPS}" in capsys.readouterr().out


def test_main_reports_error(tmp_path, capsys):
    """CLI сообщает об ошибке выполнения и возвращает код 1."""
    program = tmp_path / "bad.bin"
    program.write_bytes(bytes([0xAA]))
    exit_code = main([str(program), str(tmp_path / "d.csv"), "0:1"])
    assert exit_code == EXIT_FAILURE
    assert "стек пуст" in capsys.readouterr().err


def test_instruction_from_decoder_has_fields():
    """Декодер возвращает команды во внутреннем представлении."""
    assert decode_program(bytes([0xAA])) == [Instruction(a=170)]
