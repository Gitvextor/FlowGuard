"""Session lifecycle and generation-safe classification pipeline."""

from collections.abc import Callable
from datetime import datetime
from threading import RLock

from app.core.interfaces import (
    ActivityClassifier,
    ContextProvider,
    ResumeAnchorGenerator,
)
from app.core.models import (
    ActivityState,
    ClassificationResult,
    ContextSnapshot,
    HistoryEvent,
    ResumeAnchor,
)
from app.storage.session_store import SessionStore


class StaleContextError(RuntimeError):
    pass


class FlowGuardController:
    def __init__(
        self,
        context_provider: ContextProvider,
        classifier: ActivityClassifier,
        history_store: SessionStore,
        resume_generator: ResumeAnchorGenerator,
        on_result: Callable | None = None,
    ) -> None:
        self.context_provider = context_provider
        self.classifier = classifier
        self.history_store = history_store
        self.resume_generator = resume_generator
        self.on_result = on_result
        self.task: str | None = None
        self.running = False
        self.paused = False
        self._generation = 0
        self._state_lock = RLock()

    @property
    def generation(self) -> int:
        with self._state_lock:
            return self._generation

    def start(self, task: str) -> str:
        task = task.strip()
        if not task:
            raise ValueError("A non-empty task is required to start FlowGuard.")
        with self._state_lock:
            if self.task is not None:
                raise RuntimeError("End the current session before starting another.")
            session_id = self.history_store.start_session(task)
            self.task = task
            self.running = True
            self.paused = False
            self._generation += 1
            return session_id

    def pause(self) -> None:
        with self._state_lock:
            if not self.running:
                return
            self.history_store.set_status("paused")
            self.running = False
            self.paused = True
            self._generation += 1

    def resume(self) -> None:
        with self._state_lock:
            if not self.paused or not self.task:
                raise RuntimeError("No paused session to resume.")
            self.history_store.set_status("active")
            self.running = True
            self.paused = False
            self._generation += 1

    def process_once(
        self,
    ) -> tuple[ContextSnapshot, ClassificationResult, ResumeAnchor]:
        with self._state_lock:
            self._require_current(self._generation)
            task, generation = self.task, self._generation
        context = self.context_provider.capture(task)
        return self.process_snapshot(context, generation=generation)

    def _require_current(self, generation: int) -> None:
        if not self.running or generation != self._generation:
            raise StaleContextError(
                "Discarded context from an inactive or replaced session."
            )

    def process_snapshot(
        self, context: ContextSnapshot, *, generation: int | None = None
    ) -> tuple[ContextSnapshot, ClassificationResult, ResumeAnchor]:
        with self._state_lock:
            generation = self._generation if generation is None else generation
            self._require_current(generation)
            if context.task != self.task:
                raise StaleContextError(
                    "Snapshot task does not match the active session."
                )
            task = self.task
        result = self.classifier.classify(context)
        with self._state_lock:
            self._require_current(generation)
            event = HistoryEvent(
                context.timestamp,
                context.app_name,
                context.window_title,
                result.state,
                result.task_relation or result.reason,
                reason=result.reason,
            )
            history = self.history_store.get_events() + [event]
            anchor = self.resume_generator.generate(task, history)
            self._require_current(generation)
            self.history_store.append_event(event)
            if self.on_result:
                self.on_result(context, result, anchor)
            return context, result, anchor

    def stop(self) -> None:
        with self._state_lock:
            if self.task is not None:
                self.history_store.end_session()
            self._generation += 1
            self.running = False
            self.paused = False
            self.task = None


class MockContextProvider:
    def capture(self, task: str) -> ContextSnapshot:
        return ContextSnapshot(
            timestamp=datetime.now().astimezone(),
            task=task,
            app_name="MockCode.exe",
            window_title="main.py - Mock Editor",
            screenshot=b"mock-screenshot",
        )


class MockClassifier:
    def classify(self, context: ContextSnapshot) -> ClassificationResult:
        title = context.window_title.lower()
        if "stackoverflow" in title or "documentation" in title:
            state = ActivityState.NECESSARY_DETOUR
            relation = f"查阅资料：{context.window_title}"
        elif "bilibili" in title or "entertainment" in title:
            state = ActivityState.DISTRACTION
            relation = f"演示中的娱乐页面：{context.window_title}"
        else:
            state = ActivityState.MAIN_TASK
            relation = f"工作窗口：{context.window_title}"
        return ClassificationResult(
            state=state,
            confidence=0.4,
            reason="演示规则判断；未调用视觉模型。",
            task_relation=relation,
        )


class MockResumeGenerator:
    def generate(self, task: str, history: list[HistoryEvent]) -> ResumeAnchor:
        latest = history[-1] if history else None
        return ResumeAnchor(
            last_position=(
                f"{latest.window_title} ({latest.app_name})"
                if latest
                else "No productive context yet."
            ),
            current_problem="Mock mode does not infer an unresolved problem.",
            next_step=f"Return to: {task}",
        )
