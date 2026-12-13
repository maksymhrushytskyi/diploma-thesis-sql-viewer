"""Launcher: ``python main.py`` (same as ``python -m sql_viewer``)."""

import sys

from sql_viewer.app import main

if __name__ == "__main__":
    sys.exit(main())
