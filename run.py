from src.app import Application


def main() -> None:
    Application(host="127.0.0.1", port=8000).run()


if __name__ == "__main__":
    main()
