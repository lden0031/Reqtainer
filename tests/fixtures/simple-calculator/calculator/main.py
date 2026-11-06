import sys
import click
from colorama import Fore, Style
from calculator.engine import evaluate_expression


@click.command()
@click.argument("expression", required=False)
def main(expression: str):
    """Run interactive or one-off calculations."""
    if expression:
        try:
            res = evaluate_expression(expression)
            print(f"{Fore.GREEN}Result: {res}{Style.RESET_ALL}")
        except Exception as err:
            print(f"{Fore.RED}Error: {err}{Style.RESET_ALL}", file=sys.stderr)
            sys.exit(1)
        return

    print("Interactive Calculator (type 'exit' to quit)")
    while True:
        try:
            user_in = input("> ")
            if user_in.strip().lower() in ("exit", "quit"):
                break
            res = evaluate_expression(user_in)
            print(f"{Fore.GREEN}{res}{Style.RESET_ALL}")
        except Exception as err:
            print(f"{Fore.RED}Error: {err}{Style.RESET_ALL}")


if __name__ == "__main__":
    main()