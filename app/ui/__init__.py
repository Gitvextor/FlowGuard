"""Lazy desktop entry point keeps headless checks free of Qt."""


def launch(*, demo=False, data_dir=None):
    from .main_window import launch as launch_window

    return launch_window(demo=demo, data_dir=data_dir)


def __getattr__(name):
    if name == "FlowGuardWindow":
        from .main_window import FlowGuardWindow

        return FlowGuardWindow
    raise AttributeError(name)


__all__ = ["FlowGuardWindow", "launch"]
