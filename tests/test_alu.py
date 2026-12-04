"""Тесты этапа 4: АЛУ, операция popcnt()."""

import csv
from pathlib import Path

import pytest

from assembler import load_program, parse_source
from encoder import encode_program
from interpreter import EXIT_SUCCESS, InterpreterError, Machine, main
from isa import CONST_BITS

PROGRAMS_DIR = Path(__file__).resolve().parent.parent / "programs"
POPCNT_PROGRAM = PROGRAMS_DIR / "popcnt_test.json"

RESULT_START = 300
EXPECTED_RESULTS = [0, 1, 3, 4, 28, 8]
POPCNT_STEPS = 15
MAX_CONST = (1 << CONST_BITS) - 1
SOURCE_VALUE = 720
SOURCE_ONES = 4
RESULT_ADDRESS = 10


def assemble(source: str) -> bytes:
    """Ассемблировать текст программы в машинный код."""
    return b"".join(encode_program(parse_source(source)))


def run_popcnt(value: int) -> Machine:
    """Выполнить popcnt над значением, результат в RESULT_ADDRESS."""
    machine = Machine(assemble(
        f'[{{"op": "load_const", "value": {value}}},'
        f' {{"op": "popcnt", "address": {RESULT_ADDRESS}}}]'
    ))
    machine.run()
    return machine


@pytest.mark.parametrize("value", [
    0, 1, 2, 3, 7, 8, 85, 255, 720, 1024, MAX_CONST,
])
def test_popcnt_counts_ones(value):
    """popcnt записывает число единичных битов значения."""
    machine = run_popcnt(value)
    assert machine.data[RESULT_ADDRESS] == bin(value).count("1")


def test_popcnt_pops_operand():
    """popcnt снимает операнд со стека."""
    machine = run_popcnt(SOURCE_VALUE)
    assert machine.stack == []
    assert machine.data[RESULT_ADDRESS] == SOURCE_ONES


def test_popcnt_of_memory_value():
    """popcnt над значением, прочитанным из памяти."""
    machine = Machine(assemble(
        f'[{{"op": "load_const", "value": {SOURCE_VALUE}}},'
        ' {"op": "load_const", "value": 1}, {"op": "write_mem"},'
        ' {"op": "read_mem", "address": 1},'
        f' {{"op": "popcnt", "address": {RESULT_ADDRESS}}}]'
    ))
    machine.run()
    assert machine.data[RESULT_ADDRESS] == SOURCE_ONES


def test_popcnt_empty_stack():
    """popcnt на пустом стеке вызывает ошибку."""
    machine = Machine(assemble('[{"op": "popcnt", "address": 0}]'))
    with pytest.raises(InterpreterError):
        machine.run()


def test_popcnt_test_program():
    """Тестовая программа записывает ожидаемые результаты в память."""
    code = b"".join(encode_program(load_program(str(POPCNT_PROGRAM))))
    machine = Machine(code)
    steps = machine.run()
    end = RESULT_START + len(EXPECTED_RESULTS)
    assert steps == POPCNT_STEPS
    assert machine.data[RESULT_START:end] == EXPECTED_RESULTS


def test_popcnt_program_dump(tmp_path):
    """Дамп памяти после тестовой программы содержит результаты."""
    program = tmp_path / "popcnt.bin"
    code = b"".join(encode_program(load_program(str(POPCNT_PROGRAM))))
    program.write_bytes(code)
    dump = tmp_path / "dump.csv"
    end = RESULT_START + len(EXPECTED_RESULTS) - 1
    exit_code = main([str(program), str(dump), f"{RESULT_START}:{end}"])
    assert exit_code == EXIT_SUCCESS
    with open(dump, encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    assert [int(row["value"]) for row in rows] == EXPECTED_RESULTS
