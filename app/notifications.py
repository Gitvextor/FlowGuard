"""Confidence and cooldown policy shared by desktop notifications and tests."""

import math
import time
from app.core.models import ActivityState, ClassificationResult


class NotificationPolicy:
    def __init__(
        self,
        cooldown_seconds: float = 60,
        min_confidence: float = 0.75,
        *,
        clock=time.monotonic,
    ):
        if not math.isfinite(cooldown_seconds) or cooldown_seconds < 0:
            raise ValueError("Cooldown must be finite and non-negative.")
        if not math.isfinite(min_confidence) or not 0 <= min_confidence <= 1:
            raise ValueError("Confidence threshold must be between zero and one.")
        self.cooldown_seconds = cooldown_seconds
        self.min_confidence = min_confidence
        self.clock = clock
        self._last_sent = None

    def should_notify(self, result: ClassificationResult, *, live: bool) -> bool:
        if not live or result.state is not ActivityState.DISTRACTION:
            return False
        if (
            not math.isfinite(result.confidence)
            or result.confidence < self.min_confidence
        ):
            return False
        now = self.clock()
        if (
            self._last_sent is not None
            and now - self._last_sent < self.cooldown_seconds
        ):
            return False
        self._last_sent = now
        return True
