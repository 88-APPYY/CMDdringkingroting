"""时间和日期展示"""
from datetime import datetime
from rich.text import Text


WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]


def get_time_display() -> Text:
    now = datetime.now()
    time_str = now.strftime("%H:%M:%S")
    text = Text()
    text.append(time_str, style="bold cyan")
    return text


def get_date_display() -> Text:
    now = datetime.now()
    date_str = now.strftime("%Y年%m月%d日")
    weekday = WEEKDAYS[now.weekday()]
    text = Text()
    text.append(f"{date_str}  {weekday}", style="bold white")
    return text


def get_now() -> datetime:
    return datetime.now()
