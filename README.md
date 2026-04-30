# Angry Assignment Deadline Scheduler

A Windows desktop assignment scheduler where the character gets angrier as deadlines get closer.

## Features

- Add assignments with due dates.
- Sort assignments by remaining days.
- Show a different character state depending on urgency.
- Send Windows notifications for upcoming deadlines.
- Keep running from the system tray.
- Store assignment data in the user's AppData folder.

## Character States

| Deadline status | Character asset |
| --- | --- |
| 8+ days left | `chopper_happy.png` |
| 4-7 days left | `fine chopper.gif` |
| 2-3 days left | `chopper_crying/` |
| 1 day left | `chopper flag transparent.gif` |
| Due today | `bomb_explosion.gif` |
| Overdue | `ace death.gif` |

## Run From Source

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the app:

```powershell
python scheduler_app.py
```

## Build Windows EXE

Build with PyInstaller:

```powershell
pyinstaller --noconfirm .\스마트과제마감스케줄러.spec
```

The executable is generated inside the `dist/` folder.

## Data Location

Assignment data is stored here:

```text
%APPDATA%\SmartScheduler\assignments.json
```

This keeps user data separate from the executable, so assignments remain available even after rebuilding or moving the app.

## Repository Notes

The GitHub repository should include source files and required assets only. Build outputs such as `build/`, `dist/`, `*.exe`, cache folders, and temporary image/script files are intentionally ignored.
