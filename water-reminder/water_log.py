"""水记录管理器 - 存储和统计喝水记录"""
import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional


class WaterLog:
    def __init__(self, log_file: str = None):
        if log_file is None:
            log_file = os.path.join(os.path.dirname(__file__), "water_log.json")
        self.log_file = log_file
        self.records: List[Dict] = []
        self._load()

    def _load(self):
        """从文件加载记录"""
        if os.path.exists(self.log_file):
            try:
                with open(self.log_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.records = [
                        {**r, "time": datetime.fromisoformat(r["time"])}
                        for r in data
                    ]
            except (json.JSONDecodeError, ValueError, KeyError):
                self.records = []

    def _save(self):
        """保存记录到文件"""
        try:
            data = [
                {**r, "time": r["time"].isoformat()}
                for r in self.records
            ]
            with open(self.log_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def record_drink(self, amount: int = 250) -> Dict:
        """
        记录一次喝水
        
        Args:
            amount: 喝水量（毫升），默认250ml（约一杯水）
        
        Returns:
            记录的字典
        """
        record = {
            "time": datetime.now(),
            "amount": amount
        }
        self.records.append(record)
        self._save()
        return record

    def get_records_since(self, since_time: datetime) -> List[Dict]:
        """
        获取指定时间以来的所有记录
        
        Args:
            since_time: 起始时间
        
        Returns:
            记录列表
        """
        return [r for r in self.records if r["time"] >= since_time]

    def get_drinking_frequency(self, hours: int = 24) -> Dict:
        """
        计算喝水频率统计
        
        Args:
            hours: 统计的小时数，默认24小时
        
        Returns:
            包含统计信息的字典
        """
        since_time = datetime.now() - timedelta(hours=hours)
        recent_records = self.get_records_since(since_time)
        
        if not recent_records:
            return {
                "count": 0,
                "total_ml": 0,
                "average_hours_between": 0,
                "frequency_per_hour": 0,
                "hours": hours
            }
        
        count = len(recent_records)
        total_ml = sum(r["amount"] for r in recent_records)
        
        # 计算平均间隔
        if count > 1:
            times = sorted([r["time"] for r in recent_records])
            intervals = []
            for i in range(1, len(times)):
                delta = times[i] - times[i-1]
                intervals.append(delta.total_seconds() / 3600)  # 转换为小时
            average_hours = sum(intervals) / len(intervals) if intervals else 0
        else:
            average_hours = 0
        
        # 每小时喝水频率
        frequency_per_hour = count / hours if hours > 0 else 0
        
        return {
            "count": count,
            "total_ml": total_ml,
            "average_hours_between": round(average_hours, 2),
            "frequency_per_hour": round(frequency_per_hour, 2),
            "hours": hours,
            "last_drink_time": recent_records[-1]["time"] if recent_records else None
        }

    def get_daily_stats(self) -> Dict:
        """
        获取今日统计
        
        Returns:
            今日统计信息
        """
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_records = self.get_records_since(today)
        
        return {
            "count": len(today_records),
            "total_ml": sum(r["amount"] for r in today_records) if today_records else 0,
            "last_drink_time": today_records[-1]["time"] if today_records else None
        }

    def clear_old_records(self, days: int = 30):
        """
        清理旧记录（默认保留30天）
        
        Args:
            days: 保留的天数
        """
        cutoff_time = datetime.now() - timedelta(days=days)
        self.records = [r for r in self.records if r["time"] >= cutoff_time]
        self._save()
