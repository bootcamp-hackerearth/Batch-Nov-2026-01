
import argparse

from scheduling.api.app import create_app
from scheduling.domain.slots import generate_slots


def main():
    parser = argparse.ArgumentParser(
        description="Healthcare Scheduling CLI"
    )

    parser.add_argument(
        "command",
        choices=["generate-slots"],
        help="Operation to execute"
    )

    args = parser.parse_args()
    app = create_app()

    with app.app_context():
        if args.command == "generate-slots":
            result = generate_slots()
            print(f"Slot generation result: {result}")


if __name__ == "__main__":
    main()
