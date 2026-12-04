@echo off
if "%1"=="test" (
    python -m pytest -v
) else (
    python src\assembler.py %*
)
