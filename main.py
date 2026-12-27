"""Punto de entrada principal de Trueketea (CLI)."""
from cli.interfaz_cli import InterfazCLI


def main() -> None:
    app = InterfazCLI()
    app.iniciar()


if __name__ == "__main__":
    main()
