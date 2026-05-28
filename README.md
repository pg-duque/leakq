# LeakQ

LeakQ is a small Windows desktop automation experiment built with Python. It watches a configurable region of the screen, looks for a known button image using OpenCV template matching, and can trigger a single mouse click when the match is stable.

The project was built as a "vibe coding" prototype with ChatGPT, and is intentionally simple: no model training, no OCR, no tracking, and no background network activity.

## Features

- Region-based screen capture with `mss`
- OpenCV template matching against `assets/templates/accept_button.png`
- Finite state machine with confirmation, debounce, and cooldown controls
- Optional system tray toggle
- Optional global hotkey toggle, default `ctrl+alt+q`
- PyInstaller configuration for building a Windows executable

## Safety Notes

LeakQ controls the mouse when armed. Use it only in contexts where automation is allowed.

- The app starts disarmed by default.
- Move the mouse to a screen corner to trigger PyAutoGUI's failsafe.
- Set `"mouse_mode": "disabled"` in `config/settings.json` to test detection without clicking.
- Review and adjust the capture region before arming the app.

## Project Structure

```text
action/          Mouse movement and click execution
assets/          Icon and template image assets
capture/         Screen capture and settings loading
config/          Runtime configuration
decision/        Detection state machine
detection/       OpenCV template matching
leakq_utils/     Resource path helpers for dev and PyInstaller
ui/              Tray icon and hotkey controls
main.py          Application entry point
LeakQ.spec       PyInstaller build spec
```

## Requirements

- Windows
- Python 3.11+
- A visible target image that matches `assets/templates/accept_button.png`

Python dependencies are listed in `requirements.txt`.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Configuration

Edit `config/settings.json` before running.

Important options:

- `capture.monitor`: MSS monitor index. `1` is usually the first physical monitor; `0` is the full virtual desktop.
- `capture.region`: Area to scan, either relative ratios or absolute pixels.
- `detection.threshold`: Template matching confidence threshold.
- `detection.confirmations_required`: Number of consecutive detections required.
- `safety.enabled_by_default`: Keep this `false` unless you are very sure.
- `safety.cooldown_seconds`: Minimum delay after a click before another action can happen.
- `safety.mouse_mode`: Use `disabled`, `click_only`, or `move_and_click`.
- `hotkey.toggle`: Global hotkey for arming/disarming.

## Run

```powershell
python main.py
```

Use the tray menu or configured hotkey to toggle LeakQ on and off.

## Build an Executable

Install PyInstaller:

```powershell
python -m pip install pyinstaller
```

Build:

```powershell
pyinstaller LeakQ.spec
```

The generated executable will be placed in `dist/`.

## Development Notes

Generated files such as `dist/`, `build/`, `logs/`, `debug_frames/`, `.venv/`, and `__pycache__/` are ignored by Git. Keep template images and source files committed; keep runtime output out of the repository.

## License

No license has been selected yet. Add one before publishing if you want other people to be able to reuse or modify the code under clear terms.
