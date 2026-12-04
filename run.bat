@echo off
if "%1"=="test" (
    python -m pytest -v
) else if "%1"=="asm" (
    python src\assembler.py %2 %3 %4
) else if "%1"=="vm" (
    python src\interpreter.py %2 %3 %4
) else (
    echo Usage: run.bat test ^| asm SOURCE OUTPUT [--test] ^| vm PROGRAM DUMP START:END
)
