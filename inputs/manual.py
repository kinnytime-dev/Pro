import questionary
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from models.income import IncomeSource, IncomeProfile

console = Console()

INCOME_TYPE_CHOICES = [
    questionary.Choice("Salary (fixed annual)", "salary"),
    questionary.Choice("Hourly wage", "hourly"),
    questionary.Choice("Self-employed / freelance", "self_employed"),
    questionary.Choice("Rental income", "rental"),
    questionary.Choice("Investment income (dividends, etc.)", "investment"),
    questionary.Choice("Other", "other"),
]

PAY_FREQ_CHOICES = [
    questionary.Choice("Biweekly (every 2 weeks) — most common", "biweekly"),
    questionary.Choice("Weekly", "weekly"),
    questionary.Choice("Semi-monthly (twice a month)", "semimonthly"),
    questionary.Choice("Monthly", "monthly"),
    questionary.Choice("Annual (one lump sum)", "annual"),
]

FILING_STATUS_CHOICES = [
    questionary.Choice("Single", "single"),
    questionary.Choice("Married filing jointly", "married_joint"),
    questionary.Choice("Married filing separately", "married_separate"),
    questionary.Choice("Head of household", "head_of_household"),
]


def _ask_float(prompt: str, default: float | None = None) -> float:
    while True:
        default_str = str(default) if default is not None else None
        raw = questionary.text(prompt, default=default_str).ask()
        if raw is None:
            raise KeyboardInterrupt
        try:
            return float(raw.replace(",", "").replace("$", "").replace("%", "").strip())
        except ValueError:
            console.print("[red]Please enter a valid number.[/red]")


def _collect_income_source(index: int) -> IncomeSource:
    console.print(f"\n[bold cyan]Income Source #{index}[/bold cyan]")

    name = questionary.text(
        "Name this income source (e.g. 'Day Job', 'Freelance'):",
        default=f"Income {index}",
    ).ask()

    income_type = questionary.select(
        "Type of income:", choices=INCOME_TYPE_CHOICES
    ).ask()

    gross_annual = _ask_float("Gross annual income ($):")

    pay_freq = questionary.select(
        "How often are you paid?", choices=PAY_FREQ_CHOICES
    ).ask()

    console.print("\n[dim]Tax rates — enter as a percentage (e.g. 22 for 22%) or decimal (0.22)[/dim]")
    federal = _ask_float("Federal effective tax rate (%):", default=22.0)
    state = _ask_float("State effective tax rate (%):", default=5.0)

    use_default_fica = questionary.confirm(
        "Use default FICA rate of 7.65%? (Social Security + Medicare)", default=True
    ).ask()
    fica = 7.65 if use_default_fica else _ask_float("FICA rate (%):", default=7.65)

    has_deductions = questionary.confirm(
        "Any pre-tax deductions (401k, HSA, health insurance, etc.)?", default=False
    ).ask()
    deductions = _ask_float("Total annual pre-tax deductions ($):") if has_deductions else 0.0

    return IncomeSource(
        name=name,
        type=income_type,
        gross_annual=gross_annual,
        pay_frequency=pay_freq,
        federal_tax_rate=federal,
        state_tax_rate=state,
        fica_rate=fica,
        other_deductions_annual=deductions,
    )


def _show_source_table(sources: list[IncomeSource]) -> None:
    table = Table(title="Income Sources", show_header=True, header_style="bold magenta")
    table.add_column("#", style="dim", width=3)
    table.add_column("Name")
    table.add_column("Type")
    table.add_column("Gross/Year", justify="right")
    table.add_column("Taxes/Year", justify="right")
    table.add_column("Deductions/Year", justify="right")
    table.add_column("Net/Year", justify="right")
    table.add_column("Net/Month", justify="right")

    for i, s in enumerate(sources, 1):
        table.add_row(
            str(i),
            s.name,
            s.type.replace("_", " ").title(),
            f"${s.gross_annual:,.0f}",
            f"${s.taxes_annual:,.0f}",
            f"${s.other_deductions_annual:,.0f}",
            f"${s.net_annual:,.0f}",
            f"${s.net_monthly:,.0f}",
        )

    console.print(table)


def collect_income_profile() -> IncomeProfile:
    console.print(Panel.fit(
        "[bold green]Financial Analysis Tool — Income Setup[/bold green]\n"
        "Enter your income sources one at a time.",
        border_style="green",
    ))

    num_sources = 1
    while True:
        raw = questionary.text("How many income sources do you have?", default="1").ask()
        try:
            num_sources = int(raw)
            if num_sources >= 1:
                break
        except (ValueError, TypeError):
            pass
        console.print("[red]Please enter a whole number >= 1.[/red]")

    sources: list[IncomeSource] = []
    for i in range(1, num_sources + 1):
        sources.append(_collect_income_source(i))

    filing_status = questionary.select(
        "\nWhat is your tax filing status?", choices=FILING_STATUS_CHOICES
    ).ask()

    state = questionary.text("What state do you live in? (e.g. CA, TX, NY)").ask()

    profile = IncomeProfile(sources=sources, filing_status=filing_status, state=state.upper())

    console.print("\n[bold]Summary:[/bold]")
    _show_source_table(profile.sources)

    console.print(Panel(
        f"[green]Total Gross Annual:[/green]  ${profile.total_gross_annual:>12,.2f}\n"
        f"[red]Total Taxes Annual:[/red]   ${profile.total_taxes_annual:>12,.2f}\n"
        f"[yellow]Pre-Tax Deductions:[/yellow]   ${profile.total_deductions_annual:>12,.2f}\n"
        f"[cyan]Total Net Annual:[/cyan]    ${profile.total_net_annual:>12,.2f}\n"
        f"[cyan]Monthly Take-Home:[/cyan]   ${profile.total_net_monthly:>12,.2f}\n"
        f"[dim]Effective Tax Rate:[/dim]   {profile.effective_tax_rate * 100:>11.1f}%\n"
        f"[dim]Savings Rate:[/dim]         {profile.savings_rate * 100:>11.1f}%",
        title="[bold]Key Metrics[/bold]",
        border_style="cyan",
    ))

    confirmed = questionary.confirm("Does this look correct?", default=True).ask()
    if not confirmed:
        console.print("[yellow]Re-run the tool to re-enter your data.[/yellow]")
        raise SystemExit(0)

    return profile
