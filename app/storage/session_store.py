"""Atomic local session records; screenshots and credentials are never serialized."""

import json
import os
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from threading import RLock
from uuid import uuid4

from app.core.models import ActivityState, HistoryEvent


class SessionStore:
    def __init__(self, root_dir: Path | str | None = None) -> None:
        self.root_dir = Path(
            root_dir
            or os.getenv("FLOWGUARD_DATA_DIR")
            or Path.home() / ".flowguard" / "sessions"
        )
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self._session_dir: Path | None = None
        self._last_session_dir: Path | None = None
        self._lock = RLock()

    @property
    def session_dir(self) -> Path | None:
        return self._session_dir

    @property
    def current_directory(self) -> Path | None:
        return self._session_dir or self._last_session_dir

    def start_session(self, task: str) -> str:
        if not task.strip():
            raise ValueError("A non-empty task is required to start a session.")
        with self._lock:
            if self._session_dir is not None:
                raise RuntimeError("A session is already active.")
            session_id = (
                datetime.now().strftime("%Y%m%d_%H%M%S_%f") + "_" + uuid4().hex[:6]
            )
            directory = self.root_dir / session_id
            directory.mkdir(parents=True, exist_ok=False)
            self._write_json(directory / "history.json", [])
            self._write_json(directory / "corrections.json", [])
            self._write_json(
                directory / "session.json",
                {
                    "session_id": session_id,
                    "task": task.strip(),
                    "started_at": datetime.now().astimezone().isoformat(),
                    "ended_at": None,
                    "status": "active",
                    "mode": "unspecified",
                },
            )
            self._session_dir = directory
            self._last_session_dir = directory
            return session_id

    def set_metadata(self, **fields) -> None:
        allowed = {
            "mode",
            "provider",
            "model",
            "active_seconds",
            "analysis_attempts",
            "analysis_errors",
        }
        if not set(fields) <= allowed:
            raise ValueError("Unsupported session metadata field.")
        with self._lock:
            directory = self.current_directory
            if directory is None:
                raise RuntimeError("No session available.")
            path = directory / "session.json"
            data = self._read_json(path)
            data.update(fields)
            self._write_json(path, data)

    def set_status(self, status: str) -> None:
        if status not in {"active", "paused"}:
            raise ValueError("Invalid session status.")
        with self._lock:
            path = self._require_active_session() / "session.json"
            data = self._read_json(path)
            data["status"] = status
            self._write_json(path, data)

    def append_event(self, event: HistoryEvent) -> None:
        with self._lock:
            path = self._require_active_session() / "history.json"
            history = self._read_json(path)
            history.append(
                {
                    **asdict(event),
                    "timestamp": event.timestamp.astimezone().isoformat(),
                    "state": event.state.value,
                }
            )
            self._write_json(path, history)

    def list_sessions(self):
        sessions = []
        with self._lock:
            for path in sorted(self.root_dir.glob("*/session.json"), reverse=True):
                try:
                    data = self._read_json(path)
                    sessions.append((path.parent.name, str(data["task"]), str(data["started_at"])))
                except (OSError, ValueError, KeyError, TypeError):
                    continue
        return sessions

    def get_events(self, session_id: str | None = None) -> list[HistoryEvent]:
        with self._lock:
            directory = self.current_directory
            if session_id is not None:
                if not session_id or Path(session_id).name != session_id or session_id in {".", ".."}:
                    raise ValueError("无效的会话标识")
                directory = self.root_dir / session_id
            if directory is None:
                return []
            try:
                records = self._read_json(directory / "history.json")
                corrections = self._read_json(directory / "corrections.json")
                if not isinstance(records, list) or not isinstance(corrections, list):
                    raise ValueError("History and corrections must be lists.")
                for correction in corrections:
                    index = correction["event_index"]
                    if type(index) is not int or not 0 <= index < len(records):
                        raise ValueError("Invalid correction index.")
                    record = records[index]
                    record["state"] = correction["state"]
                    record["summary"] = "用户更正：" + correction["reason"]
                events = []
                for record in records:
                    if any(
                        not isinstance(record[key], str)
                        for key in (
                            "timestamp",
                            "app_name",
                            "window_title",
                            "state",
                            "summary",
                        )
                    ):
                        raise ValueError("Invalid event fields.")
                    events.append(
                        HistoryEvent(
                            datetime.fromisoformat(record["timestamp"]),
                            record["app_name"],
                            record["window_title"],
                            ActivityState(record["state"]),
                            record["summary"],
                            reason=record.get("reason", ""),
                        )
                    )
                return events
            except (KeyError, TypeError, IndexError, ValueError) as exc:
                raise ValueError(
                    "会话记录损坏，请保留原文件并检查 history.json / corrections.json。"
                ) from exc

    def get_recent_events(self, n: int = 5) -> list[HistoryEvent]:
        return self.get_events()[-n:] if n > 0 else []

    def correct_event(self, index: int, state: ActivityState, reason: str) -> None:
        with self._lock:
            directory = self.current_directory
            if directory is None:
                raise RuntimeError("No session available.")
            records = self._read_json(directory / "history.json")
            if not 0 <= index < len(records):
                raise ValueError("Unknown event.")
            if not isinstance(state, ActivityState) or not reason.strip():
                raise ValueError("A valid state and correction reason are required.")
            path = directory / "corrections.json"
            corrections = self._read_json(path)
            corrections.append(
                {
                    "event_index": index,
                    "original_state": records[index]["state"],
                    "state": state.value,
                    "reason": reason.strip(),
                    "timestamp": datetime.now().astimezone().isoformat(),
                }
            )
            self._write_json(path, corrections)

    def export(self, destination: Path | str) -> Path:
        with self._lock:
            directory = self.current_directory
            if directory is None:
                raise RuntimeError("No session available to export.")
            destination = Path(destination).resolve()
            if (
                destination == self.root_dir.resolve()
                or self.root_dir.resolve() in destination.parents
            ):
                raise ValueError("Export outside the session storage directory.")
            data = {
                "schema_version": 1,
                "session": self._read_json(directory / "session.json"),
                "history": self._read_json(directory / "history.json"),
                "corrections": self._read_json(directory / "corrections.json"),
                "notice": "事件数量不等于专注时长；演示记录不能作为模型准确率。",
            }
            self._write_json(destination, data)
            return destination

    def end_session(self) -> None:
        with self._lock:
            path = self._require_active_session() / "session.json"
            data = self._read_json(path)
            data.update(
                ended_at=datetime.now().astimezone().isoformat(), status="ended"
            )
            self._write_json(path, data)
            self._session_dir = None

    def _require_active_session(self) -> Path:
        if self._session_dir is None:
            raise RuntimeError("No active session. Call start_session(task) first.")
        return self._session_dir

    @staticmethod
    def _read_json(path: Path):
        return json.loads(path.read_text(encoding="utf-8"))

    @staticmethod
    def _write_json(path: Path, data: object) -> None:
        temporary = path.with_name(path.name + "." + uuid4().hex + ".tmp")
        try:
            with temporary.open("w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2, allow_nan=False)
                file.flush()
                os.fsync(file.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
