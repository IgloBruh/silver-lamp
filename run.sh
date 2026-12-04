#!/bin/sh
if [ "$1" = "test" ]; then
    python3 -m pytest -v
else
    python3 src/assembler.py "$@"
fi
