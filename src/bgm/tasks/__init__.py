"""Tasks: the digital suite, the analog tone task and the plugin API (``get_task(name, **params)``)."""

from bgm.tasks import digital, pulsecount, tone_analog, varmax  # noqa: F401  (register the tasks)
from bgm.tasks.base import TASKS, Episode, Score, Task, balanced_accuracy, get_task, register_task

__all__ = ["TASKS", "Episode", "Score", "Task", "balanced_accuracy", "get_task", "register_task"]
