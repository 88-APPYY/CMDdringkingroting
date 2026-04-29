"""喝水提醒逻辑"""
import threading
import time
from datetime import datetime
from typing import Callable, Optional
from water_log import WaterLog


class WaterReminder:
    def __init__(self, interval_minutes: int, on_remind: Callable, cup_capacity_ml: int = 500, default_drink_amount_ml: int = 250):
        self.interval_minutes = interval_minutes
        self.on_remind = on_remind
        self.cup_capacity_ml = cup_capacity_ml
        self.default_drink_amount_ml = default_drink_amount_ml
        self._timer: threading.Timer | None = None
        self._running = False
        self.last_remind_time: datetime | None = None
        self.next_remind_time: datetime | None = None
        
        # 水杯填充状态
        self._cup_fill_level_ml = 0
        self._water_log = WaterLog()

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

    def drink_water(self, amount_ml: int = None) -> int:
        """
        记录一次喝水，并更新水杯填充状态
        
        Args:
            amount_ml: 喝水量（毫升），默认为配置的默认值
        
        Returns:
            实际记录的喝水量
        """
        if amount_ml is None:
            amount_ml = self.default_drink_amount_ml
        
        # 限制单次喝水量不超过水杯容量
        amount_ml = min(amount_ml, self.cup_capacity_ml)
        
        # 记录到日志
        self._water_log.record_drink(amount_ml)
        
        # 更新水杯填充状态（模拟喝完水后水杯变空，然后慢慢填充）
        # 这里我们简化为：每次喝水后，水杯变空，然后随着时间推移慢慢填充
        # 实际逻辑可以根据需求调整
        self._cup_fill_level_ml = 0
        
        # 重置提醒计时器
        self.reset()
        
        return amount_ml

    def get_cup_fill_percentage(self) -> float:
        """
        计算水杯当前填充百分比
        基于距离上次喝水的时间和提醒间隔来动态计算
        
        Returns:
            填充百分比（0-100）
        """
        if self.last_remind_time is None:
            # 还没有提醒过，计算从启动开始的时间
            if self.next_remind_time is None:
                return 0.0
            
            # 计算已过时间占总间隔的比例
            total_interval = self.interval_minutes * 60
            time_since_start = total_interval - self.time_until_next()
            percentage = (time_since_start / total_interval) * 100
        else:
            # 从上次提醒开始计算
            total_interval = self.interval_minutes * 60
            time_since_last_remind = total_interval - self.time_until_next()
            percentage = (time_since_last_remind / total_interval) * 100
        
        return min(max(percentage, 0.0), 100.0)

    def get_daily_stats(self) -> dict:
        """获取今日统计"""
        return self._water_log.get_daily_stats()

    def get_drinking_frequency(self, hours: int = 24) -> dict:
        """
        获取喝水频率统计
        
        Args:
            hours: 统计的小时数
        
        Returns:
            统计信息字典
        """
        return self._water_log.get_drinking_frequency(hours)

    def set_cup_capacity(self, capacity_ml: int):
        """设置水杯容量"""
        if capacity_ml > 0:
            self.cup_capacity_ml = capacity_ml

    def set_default_drink_amount(self, amount_ml: int):
        """设置默认喝水量"""
        if amount_ml > 0:
            self.default_drink_amount_ml = amount_ml
