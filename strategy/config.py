"""Versioned strategy inputs. Rates are fractions and money is in USD."""
from dataclasses import asdict, dataclass, fields
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path


@dataclass(frozen=True)
class StrategyConfig:
    version: int = 1
    signal_time: str = "close"
    entry: str = "next_open"
    target_basis: str = "net"
    target_gain: float = 0.10
    horizon_unit: str = "calendar_months"
    horizon: int = 6
    amount: float = 2000.0
    fee_rate: float = 0.0045
    minimum_fee: float = 7.0
    fill_tolerance: float = 0.0025
    slippage: float = 0.0
    min_vix: float = 24.5
    min_volatility: float = 0.8
    min_daily_turnover: float = 1_000_000.0
    min_price: float = 1.0
    min_fund_rank: float = 0.7
    min_market_cap: float = 2_000_000_000.0
    exclude_spacs: bool = True
    require_not_above_3y: bool = True
    max_positions: int = 1
    ranking: str = "fund_then_probability"
    top_n: int = 25

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if field.type is float:
                if type(value) not in (int, float) or not isfinite(value) or value < 0:
                    raise ValueError(field.name)
                # Equivalent JSON numbers (7, 7.0) must share a fingerprint.
                object.__setattr__(self, field.name, float(value) or 0.0)
            elif type(value) is not field.type:
                raise ValueError(field.name)

        allowed = {
            "version": (1,),
            "signal_time": ("close",),
            "entry": ("next_open",),
            "target_basis": ("net", "gross"),
            "horizon_unit": ("calendar_months", "trading_days"),
            "ranking": ("fund_then_probability", "probability", "fund_then_ticker"),
        }
        for name, options in allowed.items():
            if getattr(self, name) not in options:
                raise ValueError(name)
        for name in ("target_gain", "amount", "horizon", "top_n", "max_positions"):
            if getattr(self, name) <= 0:
                raise ValueError(name)
        for name in ("fee_rate", "fill_tolerance", "slippage"):
            if getattr(self, name) >= 1:
                raise ValueError(name)
        if self.min_fund_rank > 1:
            raise ValueError("min_fund_rank")

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"), allow_nan=False)

    @property
    def strategy_id(self) -> str:
        return sha256(self.to_json().encode("utf-8")).hexdigest()

    def save(self, path: Path) -> None:
        Path(path).write_text(self.to_json() + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "StrategyConfig":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or set(data) != {f.name for f in fields(cls)}:
            raise ValueError("Expected a complete strategy configuration")
        return cls(**data)
