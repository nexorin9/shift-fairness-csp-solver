"""包入口点，支持 python -m src 运行"""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
