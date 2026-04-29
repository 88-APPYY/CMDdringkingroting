"""喝水提醒逻辑"""
import threading
import time
from datetime import datetime
from typing import Callable


class WaterReminder:
    def __init__(self, interval_minutes: int, on_remind: Callable):
        self.interval_minutes = interval_minutes
        self.on_remind = on_remind
        self._timer: threading.Timer | None = None
        self._running = False
        self.last_remind_time: datetime | None = None
        self.next_remind_time: datetime | None = None

    def start(self):
        self._running = True
        self._schedule_next()

    def stop(self):
        self._running = False
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def reset(self, interval_minutes: int | None = None):
        """重置计时器，可选更新间隔"""
        if interval_minutes is not None:
            self.interval_minutes = interval_minutes
        self.stop()
        if self._running or interval_minutes is not None:
            self._running = True
            self._schedule_next()

    def _schedule_next(self):
        interval_seconds = self.interval_minutes * 60
        self.next_remind_time = datetime.fromtimestamp(
            time.time() + interval_seconds
        )
        self._timer = threading.Timer(interval_seconds, self._trigger)
        self._timer.daemon = True
        self._timer.start()

    def _trigger(self):
        if not self._running:
            return
        self.last_remind_time = datetime.now()
        self.on_remind()
        self._schedule_next()

    def time_until_next(self) -> int:
        """返回距下次提醒的秒数"""
        if self.next_remind_time is None:
            return 0
        delta = (self.next_remind_time - datetime.now()).total_seconds()
        return max(0, int(delta))
