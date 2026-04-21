#!/usr/bin/env python3
"""
Financial Analysis Tool — generates a structured prompt for AI financial suggestions.

Usage:
  python main.py                        # interactive mode
  python main.py --load financial_data.json  # load saved profile
  python main.py --csv paycheck.csv     # import from CSV
"""
import sys
from pathlib import Path

import click
from rich.console import Console

console = Console()


@click.command()
@click.option(
    "--load", "-l",
    type=click.Path(exists=True, path_type=Path),
    default=None,
    help="Load a previously saved financial profile (JSON).",
)
@click.option(
    "--csv", "-c",
    "csv_file",
    type=click.Path(exists=True, path_type=Path),
    default=None,
    help="Import income data from a CSV pay-stub export.",
)
@click.option(
    "--save/--no-save",
    default=True,
    show_default=True,
    help="Save the profile to financial_data.json after entry.",
)
def main(load: Path | None, csv_file: Path | None, save: bool) -> None:
    from analysis.summarizer import build_summary
    from inputs.json_loader import load_profile, save_profile
    from output.prompt_builder import save_and_print_prompt

    profile = None

    if load:
        console.print(f"[bold]Loading profile from[/bold] [cyan]{load}[/cyan]...")
        try:
            profile = load_profile(load)
            console.print("[green]Profile loaded successfully.[/green]")
        except Exception as e:
            console.print(f"[red]Failed to load profile:[/red] {e}")
            sys.exit(1)

    elif csv_file:
        console.print(f"[bold]Importing income from CSV:[/bold] [cyan]{csv_file}[/cyan]")
        from inputs.csv_loader import load_csv
        try:
            profile = load_csv(csv_file)
        except Exception as e:
            console.print(f"[red]CSV import failed:[/red] {e}")
            sys.exit(1)

    else:
        from inputs.manual import collect_income_profile
        try:
            profile = collect_income_profile()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Cancelled.[/yellow]")
            sys.exit(0)

    if save and not load:
        import questionary
        if questionary.confirm(
            "Save this profile to financial_data.json for future runs?", default=True
        ).ask():
            save_profile(profile)
            console.print("[green]Profile saved to financial_data.json[/green]")

    summary = build_summary(profile)
    save_and_print_prompt(summary, console)


if __name__ == "__main__":
    main()
