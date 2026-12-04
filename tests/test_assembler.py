"""Тесты этапа 1: трансляция JSON-ассемблера во внутреннее представление."""

from pathlib import Path

import pytest

from assembler import (
    EXIT_FAILURE,
    EXIT_SUCCESS,
    AssemblerError,
    Instruction,
    format_program,
    load_program,
    main,
    parse_source,
)

PROGRAMS_DIR = Path(__file__).resolve().parent.parent / "programs"
SPEC_PROGRAM = PROGRAMS_DIR / "spec_test.json"

SPEC_LOAD_CONST = Instruction(a=218, b=720)
SPEC_READ_MEM = Instruction(a=137, b=883)
SPEC_WRITE_MEM = Instruction(a=170)
SPEC_POPCNT = Instruction(a=199, b=702)

SPEC_FIELDS = "A=218, B=720\nA=137, B=883\nA=170\nA=199, B=702"


def test_load_const_matches_spec():
    """Загрузка константы: A=218, B=720."""
    program = parse_source('[{"op": "load_const", "value": 720}]')
    assert program == [SPEC_LOAD_CONST]


def test_read_mem_matches_spec():
    """Чтение из памяти: A=137, B=883."""
    program = parse_source('[{"op": "read_mem", "address": 883}]')
    assert program == [SPEC_READ_MEM]


def test_write_mem_matches_spec():
    """Запись в память: A=170, поля B нет."""
    program = parse_source('[{"op": "write_mem"}]')
    assert program == [SPEC_WRITE_MEM]


def test_popcnt_matches_spec():
    """Унарная операция popcnt: A=199, B=702."""
    program = parse_source('[{"op": "popcnt", "address": 702}]')
    assert program == [SPEC_POPCNT]


def test_spec_program_file():
    """Файл со всеми тестами спецификации даёт те же поля."""
    program = load_program(str(SPEC_PROGRAM))
    assert program == [
        SPEC_LOAD_CONST, SPEC_READ_MEM, SPEC_WRITE_MEM, SPEC_POPCNT,
    ]
    assert format_program(program) == SPEC_FIELDS


def test_max_operands_accepted():
    """Граничные значения полей B допускаются."""
    source = (
        '[{"op": "load_const", "value": 268435455},'
        ' {"op": "read_mem", "address": 32767}]'
    )
    expected = [Instruction(a=218, b=268435455), Instruction(a=137, b=32767)]
    assert parse_source(source) == expected


def test_empty_program():
    """Пустая программа транслируется в пустой список."""
    assert parse_source("[]") == []


@pytest.mark.parametrize("source", [
    '[{"op": "jump"}]',
    '[{"value": 1}]',
    '[{"op": "read_mem"}]',
    '[{"op": "read_mem", "address": 32768}]',
    '[{"op": "load_const", "value": 268435456}]',
    '[{"op": "load_const", "value": -1}]',
    '[{"op": "load_const", "value": "5"}]',
    '[{"op": "load_const", "value": true}]',
    '[{"op": "load_const", "value": 1.5}]',
    '[{"op": "write_mem", "address": 1}]',
    '[42]',
    '{"op": "write_mem"}',
    '[{"op": "write_mem"',
])
def test_invalid_program_rejected(source):
    """Ошибочные программы вызывают AssemblerError."""
    with pytest.raises(AssemblerError):
        parse_source(source)


def test_main_test_mode_prints_fields(tmp_path, capsys):
    """В режиме тестирования CLI печатает поля и значения команд."""
    output = tmp_path / "out.bin"
    exit_code = main([str(SPEC_PROGRAM), str(output), "--test"])
    assert exit_code == EXIT_SUCCESS
    assert capsys.readouterr().out.strip() == SPEC_FIELDS


def test_main_reports_error(tmp_path, capsys):
    """CLI сообщает об ошибке и возвращает ненулевой код."""
    source = tmp_path / "bad.json"
    source.write_text('[{"op": "jump"}]', encoding="utf-8")
    exit_code = main([str(source), str(tmp_path / "out.bin")])
    assert exit_code == EXIT_FAILURE
    assert "неизвестная команда" in capsys.readouterr().err


def test_main_missing_file(tmp_path):
    """Отсутствующий исходный файл даёт код ошибки."""
    missing = tmp_path / "missing.json"
    exit_code = main([str(missing), str(tmp_path / "out.bin")])
    assert exit_code == EXIT_FAILURE
