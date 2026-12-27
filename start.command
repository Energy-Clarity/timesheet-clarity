#!/bin/bash
# macOS: double-click to start. Close the window or press Ctrl+C to stop.
cd "$(dirname "$0")" || exit 1
if ! python3 -c "import sys; sys.exit(sys.version_info < (3, 9))"; then
  echo "Python 3.9 or newer is needed. Install it from https://www.python.org/downloads/ and try again."
  read -r -p "Press Enter to close."
  exit 1
fi
python3 app.py
