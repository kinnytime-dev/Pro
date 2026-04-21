import json
from pathlib import Path

from models.income import IncomeProfile

DEFAULT_PATH = Path("financial_data.json")


def save_profile(profile: IncomeProfile, path: Path = DEFAULT_PATH) -> None:
    path.write_text(profile.model_dump_json(indent=2))


def load_profile(path: Path = DEFAULT_PATH) -> IncomeProfile:
    if not path.exists():
        raise FileNotFoundError(f"No saved profile found at {path}")
    data = json.loads(path.read_text())
    return IncomeProfile.model_validate(data)
