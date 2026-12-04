"""Ассемблер УВМ (вариант 9).

Разбирает программу на JSON-языке ассемблера, переводит её
во внутреннее представление (список объектов Instruction),
затем в машинный код и записывает его в двоичный файл.
"""

import argparse
import json
import sys

from encoder import encode_program, format_machine_code, write_binary
from instruction import Instruction
from isa import COMMANDS, CommandSpec

MIN_OPERAND = 0
OP_KEY = "op"
COMMENT_KEY = "comment"
EXIT_SUCCESS = 0
EXIT_FAILURE = 1


class AssemblerError(Exception):
    """Ошибка в тексте программы на языке ассемблера."""


def check_fields(spec: CommandSpec, command: dict, index: int) -> None:
    """Убедиться, что в команде нет лишних полей."""
    allowed = {OP_KEY, COMMENT_KEY}
    if spec.operand_name is not None:
        allowed.add(spec.operand_name)
    extra = sorted(set(command) - allowed)
    if extra:
        raise AssemblerError(
            f"команда {index}: лишние поля {', '.join(extra)}"
        )


def parse_operand(spec: CommandSpec, command: dict, index: int) -> int:
    """Извлечь операнд B из команды и проверить его диапазон."""
    name = spec.operand_name
    if name not in command:
        raise AssemblerError(f"команда {index}: нет поля '{name}'")
    value = command[name]
    if isinstance(value, bool) or not isinstance(value, int):
        raise AssemblerError(
            f"команда {index}: поле '{name}' должно быть целым числом"
        )
    max_value = (1 << spec.operand_bits) - 1
    if value < MIN_OPERAND or value > max_value:
        raise AssemblerError(
            f"команда {index}: поле '{name}' вне диапазона "
            f"[{MIN_OPERAND}, {max_value}]"
        )
    return value


def translate_command(command: object, index: int) -> Instruction:
    """Перевести одну JSON-команду во внутреннее представление."""
    if not isinstance(command, dict):
        raise AssemblerError(f"команда {index}: ожидается JSON-объект")
    name = command.get(OP_KEY)
    if name not in COMMANDS:
        raise AssemblerError(f"команда {index}: неизвестная команда {name!r}")
    spec = COMMANDS[name]
    check_fields(spec, command, index)
    if spec.operand_name is None:
        return Instruction(a=spec.opcode)
    return Instruction(a=spec.opcode, b=parse_operand(spec, command, index))


def translate_program(program: object) -> list[Instruction]:
    """Перевести разобранную JSON-программу в список команд."""
    if not isinstance(program, list):
        raise AssemblerError("программа должна быть JSON-массивом команд")
    return [
        translate_command(command, index)
        for index, command in enumerate(program, start=1)
    ]


def parse_source(text: str) -> list[Instruction]:
    """Разобрать текст программы на языке ассемблера."""
    try:
        program = json.loads(text)
    except json.JSONDecodeError as error:
        raise AssemblerError(f"некорректный JSON: {error}") from error
    return translate_program(program)


def load_program(path: str) -> list[Instruction]:
    """Прочитать и разобрать файл с программой на языке ассемблера."""
    with open(path, encoding="utf-8") as source:
        return parse_source(source.read())


def format_program(instructions: list[Instruction]) -> str:
    """Представить программу в формате полей и значений."""
    return "\n".join(item.format_fields() for item in instructions)


def build_arg_parser() -> argparse.ArgumentParser:
    """Создать разборщик аргументов командной строки."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ (вариант 9)")
    parser.add_argument("source", help="путь к файлу с программой (JSON)")
    parser.add_argument("output", help="путь к двоичному файлу-результату")
    parser.add_argument(
        "-t", "--test", action="store_true",
        help="режим тестирования: вывести машинный код в байтах",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Точка входа CLI ассемблера; возвращает код завершения."""
    args = build_arg_parser().parse_args(argv)
    try:
        instructions = load_program(args.source)
        machine_code = encode_program(instructions)
        write_binary(args.output, machine_code)
    except (AssemblerError, OSError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return EXIT_FAILURE
    if args.test:
        print(format_machine_code(machine_code))
    print(f"Ассемблировано команд: {len(instructions)}")
    return EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
