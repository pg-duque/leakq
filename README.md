# LeakQ

LeakQ is a tiny Windows desktop helper for a very specific Dota 2 problem: you start queueing, step away from the desk for a minute, and the match confirmation appears while you are gone.

The name is the joke: **leak + queue**. It was built so you can leave Dota 2 searching for a match, take a quick bathroom break, and have the app recognize the queue confirmation button in the middle of the screen, move the cursor to it, and click once.

This is a personal "vibe coding" project built with ChatGPT. It is intentionally simple: no AI model, no OCR, no memory reading, no Dota API calls, and no network activity. It only looks at pixels on your screen.

## What It Does

LeakQ watches a configurable region of your monitor and compares it against a saved button template image:

```text
assets/templates/accept_button.png
```

When the template appears with enough confidence for long enough, LeakQ:

1. Confirms the detection across multiple frames.
2. Moves the mouse toward the detected button.
3. Clicks once.
4. Enters cooldown so it cannot spam clicks.

The app can be armed or disarmed from the Windows tray icon, or with the default hotkey:

```text
Ctrl + Alt + Q
```

## Why It Exists

Dota 2 queue times can be long enough that you stop staring at the screen, but short enough that walking away is risky. LeakQ is a small quality-of-life experiment for that awkward window.

It is not a gameplay bot. It does not play the game, issue commands, read game memory, bypass anything, or automate repeated behavior. It only performs one desktop click when a known on-screen button appears.

## Features

- Region-based screen capture with `mss`
- OpenCV template matching for the Dota 2 queue confirmation button
- Configurable confidence threshold, debounce, confirmations, FPS, and cooldown
- Optional system tray toggle
- Optional global hotkey toggle
- PyAutoGUI failsafe support
- PyInstaller configuration for building a Windows executable

## Safety And Responsibility

LeakQ controls your mouse when armed. Use it carefully, and only in contexts where you are comfortable with desktop automation.

- The app starts disarmed by default.
- Test first with `"mouse_mode": "disabled"`.
- Move the mouse to a screen corner to trigger PyAutoGUI's failsafe.
- Keep the capture region tight around the Dota 2 confirmation button area.
- Review Dota 2/Steam rules yourself before using automation with your account.

## Project Structure

```text
action/          Mouse movement and click execution
assets/          Icon and Dota 2 button template image
capture/         Screen capture and settings loading
config/          Runtime configuration
decision/        Detection state machine and cooldown logic
detection/       OpenCV template matching
leakq_utils/     Resource path helpers for dev and PyInstaller
ui/              Tray icon and hotkey controls
main.py          Application entry point
LeakQ.spec       PyInstaller build spec
```

## Requirements

- Windows
- Python 3.11+
- Dota 2 running in a display mode where the confirmation button is visible to screen capture
- A template image matching your Dota 2 queue confirmation button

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
- `capture.region`: Area of the monitor to scan. For Dota 2, this should cover the center confirmation button area.
- `capture.fps`: How often to scan the region.
- `detection.threshold`: Template matching confidence threshold.
- `detection.confirmations_required`: Number of consecutive detections required before action.
- `detection.debounce_seconds`: Minimum time the button must remain visible.
- `safety.enabled_by_default`: Keep this `false` unless you are very sure.
- `safety.cooldown_seconds`: Minimum delay after a click before another action can happen.
- `safety.mouse_mode`: Use `disabled`, `click_only`, or `move_and_click`.
- `hotkey.toggle`: Global hotkey for arming/disarming.

## First Test

Start in no-click mode:

```json
"mouse_mode": "disabled"
```

Then run:

```powershell
python main.py
```

Arm LeakQ from the tray icon or with `Ctrl + Alt + Q`, start a Dota 2 queue, and check `logs/leakq.log` to confirm whether the button is being detected.

When detection works reliably, switch to:

```json
"mouse_mode": "move_and_click"
```

Run it again and keep your hand near the mouse for the first real test.

## Updating The Button Template

If Dota 2 changes its UI, resolution, language, scaling, or theme, the existing template may stop matching.

To update it:

1. Take a screenshot while the queue confirmation button is visible.
2. Crop the button tightly.
3. Save it as `assets/templates/accept_button.png`.
4. Re-test with `"mouse_mode": "disabled"` before enabling clicks.

## Build An Executable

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
