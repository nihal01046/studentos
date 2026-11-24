import os
import sys

from django.core.management import execute_from_command_line


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    os.environ.setdefault("ANSICON", "1")
    os.environ.setdefault("DJANGO_COLORS", "nocolor")
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
