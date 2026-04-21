from typing import Literal
from pydantic import BaseModel, field_validator


PAY_PERIODS = {
    "weekly": 52,
    "biweekly": 26,
    "semimonthly": 24,
    "monthly": 12,
    "annual": 1,
}

INCOME_TYPES = Literal["salary", "hourly", "self_employed", "rental", "investment", "other"]
PAY_FREQUENCY = Literal["weekly", "biweekly", "semimonthly", "monthly", "annual"]
FILING_STATUS = Literal["single", "married_joint", "married_separate", "head_of_household"]


class IncomeSource(BaseModel):
    name: str
    type: INCOME_TYPES
    gross_annual: float
    pay_frequency: PAY_FREQUENCY
    federal_tax_rate: float   # effective rate as decimal, e.g. 0.22
    state_tax_rate: float
    fica_rate: float = 0.0765  # Social Security + Medicare default
    other_deductions_annual: float = 0.0  # 401k, health insurance, etc.

    @field_validator("federal_tax_rate", "state_tax_rate", "fica_rate")
    @classmethod
    def rate_as_decimal(cls, v: float) -> float:
        # Accept whole-number percentages (e.g. 22) and normalize to decimal
        if v > 1:
            return v / 100
        return v

    @property
    def pay_periods(self) -> int:
        return PAY_PERIODS[self.pay_frequency]

    @property
    def gross_per_period(self) -> float:
        return self.gross_annual / self.pay_periods

    @property
    def total_tax_rate(self) -> float:
        return self.federal_tax_rate + self.state_tax_rate + self.fica_rate

    @property
    def taxes_annual(self) -> float:
        return self.gross_annual * self.total_tax_rate

    @property
    def net_annual(self) -> float:
        return self.gross_annual - self.taxes_annual - self.other_deductions_annual

    @property
    def net_monthly(self) -> float:
        return self.net_annual / 12


class IncomeProfile(BaseModel):
    sources: list[IncomeSource]
    filing_status: FILING_STATUS
    state: str

    @property
    def total_gross_annual(self) -> float:
        return sum(s.gross_annual for s in self.sources)

    @property
    def total_taxes_annual(self) -> float:
        return sum(s.taxes_annual for s in self.sources)

    @property
    def total_deductions_annual(self) -> float:
        return sum(s.other_deductions_annual for s in self.sources)

    @property
    def total_net_annual(self) -> float:
        return sum(s.net_annual for s in self.sources)

    @property
    def total_net_monthly(self) -> float:
        return self.total_net_annual / 12

    @property
    def effective_tax_rate(self) -> float:
        if self.total_gross_annual == 0:
            return 0.0
        return self.total_taxes_annual / self.total_gross_annual

    @property
    def savings_rate(self) -> float:
        if self.total_gross_annual == 0:
            return 0.0
        return self.total_deductions_annual / self.total_gross_annual
