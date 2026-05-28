import sys
from pathlib import Path

def resource_path(relative: str) -> str:
    """
    Get absolute path to resource, works for dev and PyInstaller.
    """
    if getattr(sys, 'frozen', False):
        base_path = Path(sys._MEIPASS)  # type: ignore[attr-defined]
    else:
        base_path = Path(__file__).resolve().parents[1]

    return str(base_path / relative)
