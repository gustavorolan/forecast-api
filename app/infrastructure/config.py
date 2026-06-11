from __future__ import annotations

import os

DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://toto:toto@localhost:5432/toto")
MODEL_NAME: str = "Datadog/Toto-2.0-22m"
ALERT_STEP_SECONDS: int = int(os.getenv("ALERT_STEP_SECONDS", "30"))
DEFAULT_QUANTILES: list[float] = [0.1, 0.5, 0.9]
DEFAULT_SIGMA: float = float(os.getenv("ALERT_SIGMA", "3.0"))
