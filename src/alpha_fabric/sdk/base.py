"""Abstract SDK contracts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import pandas as pd

from alpha_fabric.sdk.context import FeatureContext


class TransformFeature(ABC):
    @abstractmethod
    def compute(self, data: pd.DataFrame, context: FeatureContext) -> pd.DataFrame: ...


class FittableFeature(ABC):
    @abstractmethod
    def fit(self, train_data: pd.DataFrame, context: FeatureContext) -> dict[str, Any]: ...

    @abstractmethod
    def transform(
        self,
        data: pd.DataFrame,
        frozen_state: dict[str, Any],
        context: FeatureContext,
    ) -> pd.DataFrame: ...
