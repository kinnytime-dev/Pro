"""
CSV import for pay stubs / bank exports.

Supported column naming conventions (case-insensitive):
  - Gross pay:  gross, gross_pay, gross pay, gross_amount, total_pay
  - Net pay:    net, net_pay, net pay, take_home, amount
  - Taxes:      federal_tax, state_tax, taxes, tax_withheld, total_tax
  - Deductions: deductions, pre_tax_deductions, benefits, other_deductions
  - Date:       date, pay_date, check_date, period_end
"""
import csv
from pathlib import Path

from rich.console import Console
import questionary

from models.income import IncomeSource, IncomeProfile

console = Console()

_GROSS_KEYS = {"gross", "gross_pay", "gross pay", "gross_amount", "total_pay"}
_NET_KEYS = {"net", "net_pay", "net pay", "take_home", "amount"}
_TAX_KEYS = {"federal_tax", "state_tax", "taxes", "tax_withheld", "total_tax", "fed_tax"}
_DEDUCT_KEYS = {"deductions", "pre_tax_deductions", "benefits", "other_deductions"}


def _normalize(key: str) -> str:
    return key.strip().lower().replace(" ", "_")


def _find_col(headers: list[str], candidates: set[str]) -> str | None:
    normalized = {_normalize(h): h for h in headers}
    for c in candidates:
        if c in normalized:
            return normalized[c]
    return None


def _to_float(value: str) -> float:
    return float(value.replace(",", "").replace("$", "").replace("(", "-").replace(")", "").strip() or "0")


def load_csv(path: Path) -> IncomeProfile:
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if not rows:
        raise ValueError(f"CSV file {path} is empty.")

    headers = list(rows[0].keys())

    gross_col = _find_col(headers, _GROSS_KEYS)
    net_col = _find_col(headers, _NET_KEYS)
    tax_col = _find_col(headers, _TAX_KEYS)
    deduct_col = _find_col(headers, _DEDUCT_KEYS)

    if gross_col is None:
        console.print(f"[yellow]Could not auto-detect gross pay column. Available: {headers}[/yellow]")
        gross_col = questionary.select("Which column is gross pay?", choices=headers).ask()

    total_gross = sum(_to_float(r[gross_col]) for r in rows if r.get(gross_col))
    total_taxes = sum(_to_float(r[tax_col]) for r in rows if tax_col and r.get(tax_col))
    total_deductions = sum(_to_float(r[deduct_col]) for r in rows if deduct_col and r.get(deduct_col))

    num_periods = len(rows)
    console.print(f"[dim]Found {num_periods} pay periods. Annualizing...[/dim]")

    # Determine pay frequency from row count
    freq_map = {52: "weekly", 26: "biweekly", 24: "semimonthly", 12: "monthly"}
    closest = min(freq_map.keys(), key=lambda k: abs(k - num_periods))
    pay_frequency = freq_map[closest]

    annualize = closest / num_periods
    gross_annual = total_gross * annualize
    taxes_annual = total_taxes * annualize
    deductions_annual = total_deductions * annualize

    effective_tax = taxes_annual / gross_annual if gross_annual else 0.0

    console.print(f"  Detected pay frequency: [bold]{pay_frequency}[/bold]")
    console.print(f"  Annualized gross:       [bold]${gross_annual:,.2f}[/bold]")
    console.print(f"  Effective tax rate:     [bold]{effective_tax * 100:.1f}%[/bold]")

    source_name = questionary.text("Name for this income source:", default=path.stem).ask()

    source = IncomeSource(
        name=source_name,
        type="salary",
        gross_annual=gross_annual,
        pay_frequency=pay_frequency,
        federal_tax_rate=effective_tax * 0.7,  # rough split: 70% federal
        state_tax_rate=effective_tax * 0.3,    # 30% state
        fica_rate=0.0765,
        other_deductions_annual=deductions_annual,
    )

    filing_status = questionary.select(
        "Tax filing status?",
        choices=[
            questionary.Choice("Single", "single"),
            questionary.Choice("Married filing jointly", "married_joint"),
            questionary.Choice("Married filing separately", "married_separate"),
            questionary.Choice("Head of household", "head_of_household"),
        ],
    ).ask()

    state = questionary.text("State? (e.g. CA, TX, NY)").ask()

    return IncomeProfile(
        sources=[source],
        filing_status=filing_status,
        state=state.upper(),
    )
