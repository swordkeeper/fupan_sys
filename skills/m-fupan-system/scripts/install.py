#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把本 skill 安装到用户级 WorkBuddy skills 目录。

用法：python install.py
目标：~/.workbuddy/skills/m-fupan-system/
Works on Windows / macOS / Linux.
"""
import shutil
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent          # .../skills/m-fupan-system
DST = Path.home() / ".workbuddy" / "skills" / "m-fupan-system"


def main():
    if DST.exists():
        shutil.rmtree(DST)
    DST.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print(f"OK -> {DST}")
    print("重启 WorkBuddy 后生效。")


if __name__ == "__main__":
    main()
