"""主入口 - 命令行时钟 + 喝水提醒"""
import sys
import time
import threading
from datetime import datetime

from rich.console import Console, Group
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt
from rich.table import Table
from rich.progress import BarColumn, Progress, TextColumn

from clock import get_time_display, get_date_display
from reminder import WaterReminder
from config import load_config, save_config

console = Console()
config = load_config()

# 提醒消息队列（线程安全）
_remind_lock = threading.Lock()
_remind_pending = False
_remind_count = 0

# 喝水记录消息队列（线程安全）
_drink_lock = threading.Lock()
_drink_pending = False
_last_drink_amount = 0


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


def on_drink(amount_ml: int):
    """喝水记录回调"""
    global _drink_pending, _last_drink_amount
    with _drink_lock:
        _drink_pending = True
        _last_drink_amount = amount_ml
    # 尝试系统通知（可选依赖）
    try:
        from plyer import notification
        notification.notify(
            title="💧 已记录喝水",
            message=f"已记录 {amount_ml}ml 喝水量",
            timeout=3,
        )
    except Exception:
        pass


def create_water_cup_visual(fill_percentage: float, capacity_ml: int) -> Text:
    """
    创建水杯可视化
    
    Args:
        fill_percentage: 填充百分比 (0-100)
        capacity_ml: 水杯容量（毫升）
    
    Returns:
        水杯可视化的 Text 对象
    """
    cup = Text()
    
    # 水杯高度（行数）
    cup_height = 10
    # 水杯宽度
    cup_width = 16
    
    # 计算需要填充的行数
    filled_lines = int((fill_percentage / 100) * cup_height)
    
    # 杯口
    cup.append("  ┌──────────────┐\n", style="bold white")
    
    # 杯身（从下往上填充）
    for i in range(cup_height - 1, -1, -1):
        if i < filled_lines:
            # 有水的部分 - 内部14个字符（与边界宽度匹配）
            cup.append("  │", style="bold white")
            cup.append("██", style="bold blue")
            cup.append("██████████", style="blue")
            cup.append("██", style="bold blue")
            cup.append("│\n", style="bold white")
        else:
            # 空的部分 - 内部14个空格
            cup.append("  │", style="bold white")
            cup.append("              ", style="dim")
            cup.append("│\n", style="bold white")
    
    # 杯底
    cup.append("  └──────────────┘\n", style="bold white")
    cup.append("  ╘══════════════╛\n", style="bold white")
    
    # 添加填充信息
    fill_ml = int((fill_percentage / 100) * capacity_ml)
    cup.append(f"\n  填充: {fill_ml}ml / {capacity_ml}ml ({fill_percentage:.1f}%)", style="cyan")
    
    return cup


def create_frequency_stats_table(stats: dict, daily_stats: dict, daily_goal_ml: int) -> Table:
    """
    创建频率统计表格
    
    Args:
        stats: 频率统计信息
        daily_stats: 每日统计信息
        daily_goal_ml: 每日目标喝水量
    
    Returns:
        统计表格
    """
    table = Table(show_header=True, header_style="bold magenta")
    
    table.add_column("统计项", style="dim", width=20)
    table.add_column("数值", style="cyan", width=20)
    
    # 添加每日统计
    table.add_row(
        "今日喝水次数",
        f"{daily_stats['count']} 次"
    )
    table.add_row(
        "今日喝水总量",
        f"{daily_stats['total_ml']} ml"
    )
    
    # 计算目标完成百分比
    goal_percentage = 0
    if daily_goal_ml > 0:
        goal_percentage = (daily_stats['total_ml'] / daily_goal_ml) * 100
    
    table.add_row(
        "今日目标完成",
        f"{goal_percentage:.1f}%"
    )
    
    # 添加间隔统计
    table.add_row(
        f"过去 {stats['hours']} 小时喝水次数",
        f"{stats['count']} 次"
    )
    table.add_row(
        f"过去 {stats['hours']} 小时喝水总量",
        f"{stats['total_ml']} ml"
    )
    
    if stats['count'] > 0:
        table.add_row(
            "平均喝水间隔",
            f"{stats['average_hours_between']} 小时"
        )
    
    table.add_row(
        "每小时平均喝水次数",
        f"{stats['frequency_per_hour']} 次"
    )
    
    # 添加最后喝水时间
    last_drink_time = stats.get('last_drink_time') or daily_stats.get('last_drink_time')
    if last_drink_time:
        table.add_row(
            "最后一次喝水时间",
            last_drink_time.strftime("%H:%M:%S")
        )
    else:
        table.add_row(
            "最后一次喝水时间",
            "尚未记录"
        )
    
    return table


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
    
    # 喝水记录消息
    global _drink_pending, _last_drink_amount
    with _drink_lock:
        show_drink = _drink_pending
        drink_amount = _last_drink_amount
        _drink_pending = False

    # 水杯可视化
    fill_percentage = reminder.get_cup_fill_percentage()
    cup_visual = create_water_cup_visual(fill_percentage, reminder.cup_capacity_ml)
    
    # 获取统计信息
    stats_hours = config.get("stats_display_hours", 24)
    daily_stats = reminder.get_daily_stats()
    frequency_stats = reminder.get_drinking_frequency(stats_hours)
    daily_goal_ml = config.get("daily_goal_ml", 2000)
    
    # 创建统计表格
    stats_table = create_frequency_stats_table(frequency_stats, daily_stats, daily_goal_ml)

    # 构建内容
    content = Text()
    content.append_text(date_text)
    content.append("\n")
    content.append_text(time_text)
    content.append("\n\n")
    content.append_text(countdown)
    content.append("\n")
    content.append_text(last_text)
    content.append("\n\n")
    
    # 添加水杯可视化
    content.append("💧 水杯状态：\n", style="bold cyan")
    content.append_text(cup_visual)
    content.append("\n\n")
    
    # 显示提醒消息
    if show_remind:
        content.append(f"  ⚠️ {config['reminder_message']}  \n", style="bold white on blue")
        content.append("  按 [d] 键记录喝水，或等待下次提醒\n", style="dim")
        content.append("\n")
    
    # 显示喝水记录消息
    if show_drink:
        content.append(f"  ✅ 已记录喝水：{drink_amount}ml\n", style="bold green")
        content.append("\n")
    
    # 添加操作提示
    content.append(f"间隔：{reminder.interval_minutes} 分钟  ", style="dim")
    content.append(f"水杯容量：{reminder.cup_capacity_ml}ml  ", style="dim")
    content.append(f"默认喝水量：{reminder.default_drink_amount_ml}ml\n", style="dim")
    content.append("[d] 记录喝水  [s] 设置间隔  [c] 设置水杯容量  [a] 设置默认喝水量  [q] 退出", style="dim")
    content.append("\n\n")
    
    # 添加统计标题
    stats_title = Text(f"📊 喝水统计 (过去 {stats_hours} 小时)\n", style="bold magenta")
    
    # 使用 Group 组合内容和表格
    layout_group = Group(
        content,
        stats_title,
        stats_table
    )

    return Panel(layout_group, title="🕐 时钟 & 喝水提醒", border_style="cyan", padding=(1, 4))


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


def set_cup_capacity(reminder: WaterReminder):
    """设置水杯容量"""
    console.print("\n当前水杯容量：[yellow]{}[/yellow] ml".format(reminder.cup_capacity_ml))
    val = Prompt.ask("请输入新的水杯容量（毫升）", default=str(reminder.cup_capacity_ml))
    try:
        capacity = int(val)
        if capacity < 1:
            console.print("[red]容量不能小于 1 毫升[/red]")
            return
        config["cup_capacity_ml"] = capacity
        save_config(config)
        reminder.set_cup_capacity(capacity)
        console.print(f"[green]已设置水杯容量为 {capacity}ml[/green]")
    except ValueError:
        console.print("[red]请输入有效数字[/red]")


def set_default_drink_amount(reminder: WaterReminder):
    """设置默认喝水量"""
    console.print("\n当前默认喝水量：[yellow]{}[/yellow] ml".format(reminder.default_drink_amount_ml))
    val = Prompt.ask("请输入新的默认喝水量（毫升）", default=str(reminder.default_drink_amount_ml))
    try:
        amount = int(val)
        if amount < 1:
            console.print("[red]喝水量不能小于 1 毫升[/red]")
            return
        if amount > reminder.cup_capacity_ml:
            console.print(f"[red]喝水量不能大于水杯容量 ({reminder.cup_capacity_ml}ml)[/red]")
            return
        config["default_drink_amount_ml"] = amount
        save_config(config)
        reminder.set_default_drink_amount(amount)
        console.print(f"[green]已设置默认喝水量为 {amount}ml[/green]")
    except ValueError:
        console.print("[red]请输入有效数字[/red]")


def main():
    reminder = WaterReminder(
        interval_minutes=config["interval_minutes"],
        on_remind=on_remind,
        cup_capacity_ml=config["cup_capacity_ml"],
        default_drink_amount_ml=config["default_drink_amount_ml"],
    )
    reminder.start()

    console.print("[cyan]启动成功！按 [bold]d[/bold] 记录喝水，按 [bold]s[/bold] 设置间隔，按 [bold]q[/bold] 退出[/cyan]\n")

    try:
        with Live(build_layout(reminder), console=console, refresh_per_second=2) as live:
            while True:
                live.update(build_layout(reminder))
                time.sleep(0.5)

                # 非阻塞键盘检测（Windows/Unix）
                key = _read_key_nonblock()
                if key == "q":
                    break
                elif key == "d":
                    # 记录喝水
                    amount = reminder.drink_water()
                    on_drink(amount)
                elif key == "s":
                    live.stop()
                    set_interval(reminder)
                    live.start()
                elif key == "c":
                    live.stop()
                    set_cup_capacity(reminder)
                    live.start()
                elif key == "a":
                    live.stop()
                    set_default_drink_amount(reminder)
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
