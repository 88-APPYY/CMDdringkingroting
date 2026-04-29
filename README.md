# 💧 命令行时钟 & 喝水提醒

一个运行在终端里的时钟工具，实时显示时间日期，并按设定间隔提醒你喝水。

## 功能

- 实时显示当前时间、日期、星期
- 倒计时显示距下次喝水提醒还有多久
- 时间到了终端高亮提示 + 系统桌面通知
- 可随时修改喝水间隔，配置自动持久化

## 项目结构

```
water-reminder/
├── main.py        # 入口，UI 渲染与交互
├── clock.py       # 时间/日期展示
├── reminder.py    # 喝水提醒计时逻辑
├── config.py      # 配置读写
├── config.json    # 运行后自动生成，保存用户配置
└── requirements.txt
```

## 安装

```bash
pip install -r requirements.txt
```

依赖：
- `rich` — 终端 UI 渲染
- `plyer` — 系统桌面通知（可选，缺失时仅终端提示）

## 使用

```bash
python main.py
```

运行后界面快捷键：

| 按键 | 功能 |
|------|------|
| `s`  | 设置喝水间隔（分钟） |
| `q`  | 退出 |
| `Ctrl+C` | 退出 |

## 配置

首次运行后会生成 `config.json`，也可以手动编辑：

```json
{
  "interval_minutes": 60,
  "reminder_message": "该喝水了！保持健康，记得补充水分 💧"
}
```

默认间隔为 60 分钟。
