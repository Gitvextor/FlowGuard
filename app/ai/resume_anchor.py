"""Evidence-based Resume Anchor generation from the recorded session trail."""

from app.core.models import ActivityState, HistoryEvent, ResumeAnchor


class HistoryResumeAnchorGenerator:
    """Build a short recovery cue without inventing unrecorded task details."""

    def generate(self, task: str, history: list[HistoryEvent]) -> ResumeAnchor:
        # Reconstruct the current stretch of work from effective (user-corrected)
        # history. A return event must not overwrite the pre-interruption context.
        main = detour = None
        interrupted = False
        for event in history[:-1]:
            if event.state is ActivityState.MAIN_TASK:
                main, detour, interrupted = event, None, False
            elif event.state is ActivityState.NECESSARY_DETOUR:
                detour = event
            else:
                interrupted = True

        latest = history[-1] if history else None
        if latest is None or (
            latest.state is ActivityState.DISTRACTION and main is None and detour is None
        ):
            return ResumeAnchor(
                last_position="还没有可恢复的工作轨迹。",
                current_problem="当前记录里没有明确的问题线索。",
                next_step=f"回到任务“{task}”，从任务目标开始。",
            )

        previous = main or detour
        if latest.state is ActivityState.NECESSARY_DETOUR:
            return ResumeAnchor(
                _position(main or latest),
                _clue(latest),
                f"这一步完成后，回到「{_position(main)}」继续。" if main else f"这一步完成后，继续任务“{task}”。",
            )
        if latest.state is ActivityState.DISTRACTION:
            return ResumeAnchor(
                _position(previous),
                _clue(detour or main),
                f"准备好时，回到「{_position(previous)}」接着做。",
            )
        if previous and (interrupted or detour):
            return ResumeAnchor(
                _position(previous),
                _clue(detour or main),
                f"已回到「{_position(latest)}」。"
                + ("可以结合刚才的线索继续。" if detour else "可以接着中断前的工作继续。"),
            )
        return ResumeAnchor(_position(latest), _clue(latest), f"在当前窗口继续任务“{task}”。")


def _position(event: HistoryEvent) -> str:
    return event.window_title.strip() or event.app_name.strip() or "工作窗口"


def _clue(event: HistoryEvent) -> str:
    summary = " ".join(event.summary.split())[:180]
    # Older demo sessions stored classifier diagnostics in the summary field.
    if summary and "演示关键词" not in summary and "演示规则命中" not in summary:
        return summary
    return f"最近记录的窗口是「{_position(event)}」。"
