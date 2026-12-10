"""Stable shared schemas. Later milestones must import, never redefine, these."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ActivityState(str, Enum):
    MAIN_TASK = "MAIN_TASK"
    NECESSARY_DETOUR = "NECESSARY_DETOUR"
    DISTRACTION = "DISTRACTION"


@dataclass
class ContextSnapshot:
    timestamp: datetime
    task: str
    app_name: str
    window_title: str
    screenshot: bytes


@dataclass
class ClassificationResult:
    state: ActivityState
    confidence: float
    reason: str
    task_relation: str


@dataclass
class HistoryEvent:
    timestamp: datetime
    app_name: str
    window_title: str
    state: ActivityState
    summary: str
    reason: str = ""

    @property
    def judgment_details(self) -> str:
        corrected = self.summary.startswith("用户更正：")
        details = []
        if self.reason:
            heading = "原判依据" if corrected else "判定依据"
            details.append(f"{heading}：{self.reason}")
        if corrected:
            details.append(self.summary)
        elif self.summary and self.summary != self.reason:
            label = "任务关联" if self.reason else "当时记录"
            details.append(f"{label}：{self.summary}")
        return "\n".join(details) or "这条记录没有保存判断说明。"


@dataclass
class ResumeAnchor:
    last_position: str
    current_problem: str
    next_step: str
