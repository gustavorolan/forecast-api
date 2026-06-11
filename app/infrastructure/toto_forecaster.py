from __future__ import annotations

import torch

from toto2 import Toto2Model

from app.domain.forecast import ForecastResult
from app.use_cases.ports import Forecaster

_MODEL_NAME = "Datadog/Toto-2.0-22m"
# Quantis fixos retornados pelo toto2, em ordem
_TOTO2_QUANTILES = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]


class TotoModelForecaster(Forecaster):
    """Implementação usando Datadog/Toto-2.0-22m."""

    def __init__(self) -> None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
        self._device = device
        print(f"[TOTO] Carregando modelo {_MODEL_NAME} em {device}...")
        self._model = Toto2Model.from_pretrained(_MODEL_NAME).to(device).eval()
        print("[TOTO] Modelo carregado.")

    def forecast(
        self,
        series: list[float],
        horizon: int,
        quantiles: list[float],
        interval_seconds: int = 30,
    ) -> ForecastResult:
        # TOTO patch size = 32; context must be a multiple of 32
        _PATCH = 32
        if len(series) % _PATCH != 0:
            series = series[-(len(series) // _PATCH * _PATCH):] if len(series) >= _PATCH else series + [series[-1]] * (_PATCH - len(series) % _PATCH)

        # shape (batch=1, n_variates=1, time_steps)
        target = (
            torch.tensor(series, dtype=torch.float32)
            .unsqueeze(0)
            .unsqueeze(0)
            .to(self._device)
        )
        target_mask = torch.ones_like(target, dtype=torch.bool)
        series_ids = torch.zeros(1, 1, dtype=torch.long, device=self._device)

        with torch.inference_mode():
            output = self._model.forecast(
                {"target": target, "target_mask": target_mask, "series_ids": series_ids},
                horizon=horizon,
                decode_block_size=768,
                has_missing_values=False,
            )

        # output shape: (9, 1, 1, horizon) — quantis [0.1..0.9]
        mean_arr: list[float] = output[4, 0, 0].cpu().tolist()  # q=0.5

        qmap: dict[str, list[float]] = {}
        for q in quantiles:
            nearest = min(_TOTO2_QUANTILES, key=lambda x: abs(x - q))
            idx = _TOTO2_QUANTILES.index(nearest)
            qmap[f"p{int(q * 100)}"] = output[idx, 0, 0].cpu().tolist()

        return ForecastResult(horizon=horizon, mean=mean_arr, quantiles=qmap)
