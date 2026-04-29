"""主入口 - 命令行时钟 + 喝水提醒"""
import sys
import time
import threading
from datetime import datetime

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt
from rich.table import Table

from clock import get_time_display, get_date_display
from reminder import WaterReminder
from config import load_config, save_config

console = Console()
config = load_config()

# 提醒消息队列（线程安全）
_remind_lock = threading.Lock()
_remind_pending = False
_remind_count = 0


def on_remind():
    global _remind_pending, _remind_count
    with _remind_lock:
        _remind_pending = True
        _remind_count += 1
    # 尝试系统通知（可选依赖）
    try:
        from plyer import notification
        notification.notify(
            title="💧 喝水提醒",
            message=config["reminder_message"],
            timeout=5,
        )
    except Exception:
        pass


def build_layout(reminder: WaterReminder) -> Panel:
    now = datetime.now()

    # 时间区域
    time_text = get_time_display()
    date_text = get_date_display()

    # 倒计时
    secs = reminder.time_until_next()
    mins, s = divmod(secs, 60)
    countdown = Text()
    countdown.append(f"下次喝水倒计时：", style="dim")
    countdown.append(f"{mins:02d}:{s:02d}", style="bold yellow")

    # 上次提醒
    if reminder.last_remind_time:
        last_str = reminder.last_remind_time.strftime("%H:%M:%S")
        last_text = Text(f"上次提醒：{last_str}  共提醒 {_remind_count} 次", style="dim green")
    else:
        last_text = Text("尚未提醒", style="dim")

    # 提醒消息
    global _remind_pending
    with _remind_lock:
        show_remind = _remind_pending
        _remind_pending = False

    content = Text()
    content.append_text(date_text)
    content.append("\n")
    content.append_text(time_text)
    content.append("\n\n")
    content.append_text(countdown)
    content.append("\n")
    content.append_text(last_text)

    if show_remind:
        content.append("\n\n")
        content.append(f"  💧 {config['reminder_message']}  ", style="bold white on blue")

    content.append("\n\n")
    content.append(f"间隔：{reminder.interval_minutes} 分钟  ", style="dim")
    content.append("[s] 设置间隔  [q] 退出", style="dim")

    return Panel(content, title="🕐 时钟 & 喝水提醒", border_style="cyan", padding=(1, 4))


def set_interval(reminder: WaterReminder):
    """暂停 Live 后交互式设置间隔"""
    console.print("\n当前间隔：[yellow]{}[/yellow] 分钟".format(reminder.interval_minutes))
    val = Prompt.ask("请输入新的喝水间隔（分钟）", default=str(reminder.interval_minutes))
    try:
        minutes = int(val)
        if minutes < 1:
            console.print("[red]间隔不能小于 1 分钟[/red]")
            return
        config["interval_minutes"] = minutes
        save_config(config)
        reminder.reset(minutes)
        console.print(f"[green]已设置为 {minutes} 分钟，计时器已重置[/green]")
    except ValueError:
        console.print("[red]请输入有效数字[/red]")


def main():
    reminder = WaterReminder(
        interval_minutes=config["interval_minutes"],
        on_remind=on_remind,
    )
    reminder.start()

    console.print("[cyan]启动成功！按 [bold]s[/bold] 设置间隔，按 [bold]q[/bold] 退出[/cyan]\n")

    try:
        with Live(build_layout(reminder), console=console, refresh_per_second=2) as live:
            while True:
                live.update(build_layout(reminder))
                time.sleep(0.5)

                # 非阻塞键盘检测（Windows/Unix）
                key = _read_key_nonblock()
                if key == "q":
                    break
                elif key == "s":
                    live.stop()
                    set_interval(reminder)
                    live.start()
    except KeyboardInterrupt:
        pass
    finally:
        reminder.stop()
        console.print("\n[dim]已退出，记得多喝水 💧[/dim]")


def _read_key_nonblock() -> str | None:
    """非阻塞读取单个按键"""
    try:
        if sys.platform == "win32":
            import msvcrt
            if msvcrt.kbhit():
                ch = msvcrt.getwch()
                return ch.lower()
        else:
            import select, tty, termios
            fd = sys.stdin.fileno()
            old = termios.tcgetattr(fd)
            try:
                tty.setraw(fd)
                if select.select([sys.stdin], [], [], 0)[0]:
                    return sys.stdin.read(1).lower()
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old)
    except Exception:
        pass
    return None


if __name__ == "__main__":
    main()
