"""Сборка общего сайта из исходных отчётов без дублирования их в Git."""

import shutil
from pathlib import Path


def on_pre_build(config, **kwargs):
    root = Path(__file__).resolve().parent
    destination = Path(config.docs_dir)
    for number in [1, 2, 3]:
        source = root / f"laboratory_work_{number}" / "docs"
        target = destination / f"lab{number}"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source, target)
