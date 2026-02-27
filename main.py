"""Air Canvas Pro — thin entry point."""

import sys
import os

# Ensure project root is importable
sys.path.insert(0, os.path.dirname(__file__))

from core.app_controller import AppController


def main() -> None:
    app = AppController()
    app.run()


if __name__ == "__main__":
    main()
