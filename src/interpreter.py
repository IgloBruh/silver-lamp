"""Интерпретатор УВМ (вариант 9).

Загружает двоичную программу в память команд, выполняет её
и сохраняет заданный диапазон памяти данных в CSV-файл.
"""

import argparse
import csv
import sys

from decoder import DecodeError, decode_instruction
from instruction import Instruction
from isa import (
    DATA_MEMORY_SIZE,
    LOAD_CONST,
    POPCNT,
    READ_MEM,
    WRITE_MEM,
)

MIN_ADDRESS = 0
RANGE_SEPARATOR = ":"
RANGE_PARTS = 2
DUMP_HEADER = ("address", "value")
EXIT_SUCCESS = 0
EXIT_FAILURE = 1


class InterpreterError(Exception):
    """Ошибка во время выполнения программы."""


class Machine:
    """Модель УВМ.

    Атрибуты:
        code: память команд (байты программы, только для чтения).
        data: память данных (список ячеек, адресуемых с нуля).
        stack: стек операндов.
        pc: счётчик команд — адрес текущей команды в памяти команд.
    """

    def __init__(self, code: bytes, data_size: int = DATA_MEMORY_SIZE):
        """Загрузить программу в память команд и обнулить данные."""
        self.code = bytes(code)
        self.data = [0] * data_size
        self.stack: list[int] = []
        self.pc = 0
        self.handlers = {
            LOAD_CONST.opcode: self.load_const,
            READ_MEM.opcode: self.read_mem,
            WRITE_MEM.opcode: self.write_mem,
            POPCNT.opcode: self.popcnt,
        }

    def push(self, value: int) -> None:
        """Положить значение на вершину стека."""
        self.stack.append(value)

    def pop(self) -> int:
        """Снять значение с вершины стека."""
        if not self.stack:
            raise InterpreterError(f"адрес {self.pc}: стек пуст")
        return self.stack.pop()

    def check_address(self, address: int) -> None:
        """Проверить, что адрес лежит в памяти данных."""
        if address < MIN_ADDRESS or address >= len(self.data):
            raise InterpreterError(
                f"адрес {self.pc}: обращение к ячейке {address} "
                "вне памяти данных"
            )

    def load_const(self, instruction: Instruction) -> None:
        """Загрузка константы: положить поле B на стек."""
        self.push(instruction.b)

    def read_mem(self, instruction: Instruction) -> None:
        """Чтение: положить на стек значение ячейки с адресом B."""
        self.check_address(instruction.b)
        self.push(self.data[instruction.b])

    def write_mem(self, instruction: Instruction) -> None:
        """Запись: снять адрес, затем значение и записать его."""
        address = self.pop()
        value = self.pop()
        self.check_address(address)
        self.data[address] = value

    def popcnt(self, instruction: Instruction) -> None:
        """АЛУ, popcnt: снять значение и записать по адресу B.

        Результат — число единичных битов в двоичной записи значения.
        """
        value = self.pop()
        self.check_address(instruction.b)
        self.data[instruction.b] = value.bit_count()

    def step(self) -> None:
        """Выполнить одну команду: прочитать, декодировать, исполнить."""
        instruction, size = decode_instruction(self.code, self.pc)
        handler = self.handlers.get(instruction.a)
        if handler is None:
            raise InterpreterError(
                f"адрес {self.pc}: команда A={instruction.a} "
                "не поддерживается"
            )
        handler(instruction)
        self.pc += size

    def run(self) -> int:
        """Выполнять команды до конца программы; вернуть их число."""
        steps = 0
        while self.pc < len(self.code):
            self.step()
            steps += 1
        return steps


def parse_range(text: str) -> tuple[int, int]:
    """Разобрать диапазон адресов вида 'START:END' (включительно)."""
    parts = text.split(RANGE_SEPARATOR)
    if len(parts) != RANGE_PARTS:
        raise argparse.ArgumentTypeError("ожидается диапазон START:END")
    try:
        start, end = (int(part) for part in parts)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "границы диапазона должны быть целыми числами"
        ) from error
    if start < MIN_ADDRESS or end >= DATA_MEMORY_SIZE or start > end:
        raise argparse.ArgumentTypeError(
            f"диапазон должен лежать в [{MIN_ADDRESS}, "
            f"{DATA_MEMORY_SIZE - 1}] и START <= END"
        )
    return start, end


def write_dump(path: str, data: list[int], start: int, end: int) -> None:
    """Сохранить ячейки памяти данных start..end в CSV-файл."""
    with open(path, "w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(DUMP_HEADER)
        for address in range(start, end + 1):
            writer.writerow((address, data[address]))


def build_arg_parser() -> argparse.ArgumentParser:
    """Создать разборщик аргументов командной строки."""
    parser = argparse.ArgumentParser(description="Интерпретатор УВМ")
    parser.add_argument("program", help="путь к двоичному файлу программы")
    parser.add_argument("dump", help="путь к CSV-файлу дампа памяти")
    parser.add_argument(
        "range", type=parse_range,
        help="диапазон адресов дампа START:END (включительно)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Точка входа CLI интерпретатора; возвращает код завершения."""
    args = build_arg_parser().parse_args(argv)
    start, end = args.range
    try:
        with open(args.program, "rb") as source:
            machine = Machine(source.read())
        steps = machine.run()
        write_dump(args.dump, machine.data, start, end)
    except (DecodeError, InterpreterError, OSError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return EXIT_FAILURE
    print(f"Выполнено команд: {steps}")
    print(f"Дамп памяти {start}:{end} сохранён в {args.dump}")
    return EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
