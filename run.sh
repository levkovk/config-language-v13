#!/bin/sh
cd "$(dirname "$0")" || exit 1
if [ -x .venv/bin/python ]; then
    exec .venv/bin/python -m src.main "$@"
fi
exec python3 -m src.main "$@"
