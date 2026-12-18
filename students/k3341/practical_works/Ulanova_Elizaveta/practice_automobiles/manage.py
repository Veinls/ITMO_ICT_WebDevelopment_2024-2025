#!/usr/bin/env python3
import os
import sys


def main() -> None:
    """Запускает команды отдельного учебного проекта."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "django_project_ulanova.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
