#!/bin/sh
command="$1"
[ $# -gt 0 ] && shift
case "$command" in
    test) python3 -m pytest -v ;;
    asm) python3 src/assembler.py "$@" ;;
    vm) python3 src/interpreter.py "$@" ;;
    *) echo "Usage: ./run.sh test | asm SOURCE OUTPUT [--test]" \
            "| vm PROGRAM DUMP START:END" ;;
esac
