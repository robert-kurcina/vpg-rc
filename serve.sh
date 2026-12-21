#!/bin/sh
set -eu

cd "$(dirname "$0")"
for interpreter in python python3 py; do
    set --
    if [ "$interpreter" = py ]; then
        set -- -3
    fi
    if "$interpreter" "$@" -c 'import sys; sys.exit(sys.version_info < (3, 7))' 2>/dev/null; then
        exec "$interpreter" "$@" serve.py
    fi
done

echo 'Python 3.7 or newer is required. Install Python 3 and reopen your terminal.' >&2
exit 1
