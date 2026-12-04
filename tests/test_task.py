"""Тесты этапа 5: поэлементный popcnt() над вектором длины 5."""

import csv
from pathlib import Path

import pytest

from assembler import load_program
from encoder import encode_program
from interpreter import EXIT_SUCCESS, Machine, main

PROGRAMS_DIR = Path(__file__).resolve().parent.parent / "programs"

VECTOR_LENGTH = 5
TASK_STEPS = 25

EXAMPLES = [
    (
        "vector_popcnt_1.json", 100,
        [720, 255, 0, 1, 7],
        [4, 8, 0, 1, 3],
    ),
    (
        "vector_popcnt_2.json", 500,
        [268435455, 1024, 85, 170, 65535],
        [28, 1, 4, 4, 16],
    ),
    (
        "vector_popcnt_3.json", 1000,
        [123456, 999999, 16777216, 3, 4095],
        [6, 12, 1, 2, 12],
    ),
]


def assemble_file(name: str) -> bytes:
    """Ассемблировать программу из каталога programs."""
    path = PROGRAMS_DIR / name
    return b"".join(encode_program(load_program(str(path))))


@pytest.mark.parametrize("name, start, source, expected", EXAMPLES)
def test_expected_values_are_popcnt(name, start, source, expected):
    """Ожидаемые значения в тестах действительно равны popcnt."""
    assert len(source) == VECTOR_LENGTH
    assert [bin(value).count("1") for value in source] == expected


@pytest.mark.parametrize("name, start, source, expected", EXAMPLES)
def test_vector_popcnt_in_place(name, start, source, expected):
    """Результат записан на место исходного вектора."""
    machine = Machine(assemble_file(name))
    steps = machine.run()
    end = start + VECTOR_LENGTH
    assert steps == TASK_STEPS
    assert machine.data[start:end] == expected
    assert machine.stack == []


@pytest.mark.parametrize("name, start, source, expected", EXAMPLES)
def test_only_vector_changes(name, start, source, expected):
    """Вне вектора память данных остаётся нулевой."""
    machine = Machine(assemble_file(name))
    machine.run()
    end = start + VECTOR_LENGTH
    outside = machine.data[:start] + machine.data[end:]
    assert not any(outside)


@pytest.mark.parametrize("name, start, source, expected", EXAMPLES)
def test_vector_popcnt_dump(tmp_path, name, start, source, expected):
    """CSV-дамп вектора соответствует требованиям задачи."""
    program = tmp_path / "task.bin"
    program.write_bytes(assemble_file(name))
    dump = tmp_path / "dump.csv"
    end = start + VECTOR_LENGTH - 1
    exit_code = main([str(program), str(dump), f"{start}:{end}"])
    assert exit_code == EXIT_SUCCESS
    with open(dump, encoding="utf-8", newline="") as output:
        rows = list(csv.DictReader(output))
    assert [int(row["address"]) for row in rows] == list(
        range(start, end + 1)
    )
    assert [int(row["value"]) for row in rows] == expected
