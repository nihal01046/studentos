import os
import sys

from django.core.management import execute_from_command_line


def main():
    default_settings = "config.settings.test" if len(sys.argv) > 1 and sys.argv[1] == "test" else "config.settings.dev"
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", default_settings)
    os.environ.setdefault("ANSICON", "1")
    os.environ.setdefault("DJANGO_COLORS", "nocolor")
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
