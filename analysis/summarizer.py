from dataclasses import dataclass

from models.income import IncomeProfile, IncomeSource

# 2024 401(k) contribution limits
_401K_LIMIT_UNDER_50 = 23_000
_401K_LIMIT_OVER_50 = 30_500
_IRA_LIMIT = 7_000

# 2024 federal standard deductions
_STD_DEDUCTION = {
    "single": 14_600,
    "married_joint": 29_200,
    "married_separate": 14_600,
    "head_of_household": 21_900,
}

# 2024 federal brackets (simplified, married_joint / single)
_BRACKETS_SINGLE = [
    (11_600, 0.10),
    (47_150, 0.12),
    (100_525, 0.22),
    (191_950, 0.24),
    (243_725, 0.32),
    (609_350, 0.35),
    (float("inf"), 0.37),
]
_BRACKETS_MARRIED_JOINT = [(t * 2, r) for t, r in _BRACKETS_SINGLE]


@dataclass
class SourceSummary:
    source: IncomeSource
    gross_annual: float
    gross_monthly: float
    gross_per_period: float
    taxes_annual: float
    deductions_annual: float
    net_annual: float
    net_monthly: float
    effective_tax_rate: float


@dataclass
class ProfileSummary:
    sources: list[SourceSummary]
    total_gross_annual: float
    total_gross_monthly: float
    total_taxes_annual: float
    total_deductions_annual: float
    total_net_annual: float
    total_net_monthly: float
    effective_tax_rate: float
    savings_rate: float
    filing_status: str
    state: str
    # advisory fields
    retirement_contribution_gap: float
    ira_contribution_gap: float
    suggested_withholding_note: str


def _marginal_bracket(gross: float, filing_status: str) -> float:
    brackets = _BRACKETS_MARRIED_JOINT if filing_status == "married_joint" else _BRACKETS_SINGLE
    prev = 0.0
    for threshold, rate in brackets:
        if gross <= threshold:
            return rate
        prev = rate
    return prev


def build_summary(profile: IncomeProfile) -> ProfileSummary:
    source_summaries = [
        SourceSummary(
            source=s,
            gross_annual=s.gross_annual,
            gross_monthly=s.gross_annual / 12,
            gross_per_period=s.gross_per_period,
            taxes_annual=s.taxes_annual,
            deductions_annual=s.other_deductions_annual,
            net_annual=s.net_annual,
            net_monthly=s.net_monthly,
            effective_tax_rate=s.total_tax_rate,
        )
        for s in profile.sources
    ]

    total_gross = profile.total_gross_annual
    total_taxes = profile.total_taxes_annual
    total_deductions = profile.total_deductions_annual
    total_net = profile.total_net_annual
    effective_rate = profile.effective_tax_rate
    savings_rate = profile.savings_rate

    # Retirement gap analysis
    current_retirement = total_deductions  # assume all pre-tax deductions are retirement
    retirement_gap = max(0, _401K_LIMIT_UNDER_50 - current_retirement)
    ira_gap = _IRA_LIMIT  # always show IRA room separately

    # Withholding suggestion
    marginal = _marginal_bracket(total_gross, profile.filing_status)
    if effective_rate < marginal * 0.85:
        withholding_note = (
            f"Your effective rate ({effective_rate * 100:.1f}%) is well below your marginal bracket "
            f"({marginal * 100:.0f}%). You may be under-withholding. Consider reviewing your W-4."
        )
    elif effective_rate > marginal * 1.05:
        withholding_note = (
            f"Your effective rate ({effective_rate * 100:.1f}%) is above your marginal bracket "
            f"({marginal * 100:.0f}%). You may be over-withholding — adjust W-4 to increase take-home."
        )
    else:
        withholding_note = (
            f"Your effective rate ({effective_rate * 100:.1f}%) looks appropriate for your "
            f"marginal bracket ({marginal * 100:.0f}%)."
        )

    return ProfileSummary(
        sources=source_summaries,
        total_gross_annual=total_gross,
        total_gross_monthly=total_gross / 12,
        total_taxes_annual=total_taxes,
        total_deductions_annual=total_deductions,
        total_net_annual=total_net,
        total_net_monthly=total_net / 12,
        effective_tax_rate=effective_rate,
        savings_rate=savings_rate,
        filing_status=profile.filing_status.replace("_", " ").title(),
        state=profile.state,
        retirement_contribution_gap=retirement_gap,
        ira_contribution_gap=ira_gap,
        suggested_withholding_note=withholding_note,
    )
