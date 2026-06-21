"""Punto de entrada de la aplicación."""

from __future__ import annotations

import argparse

from .ui.app import MandoApp


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="mando",
        description="Gestor amigable de servicios systemd (TUI).",
    )
    parser.add_argument(
        "--lang",
        default=None,
        help="Forzar el idioma (ej: es, en). Por defecto usa el del sistema.",
    )
    args = parser.parse_args()
    MandoApp(lang=args.lang).run()


if __name__ == "__main__":
    main()
