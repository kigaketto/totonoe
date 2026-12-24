# 📌 モジュール実行入口
"""python -m kigaketto_totonoe で起動する。"""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
