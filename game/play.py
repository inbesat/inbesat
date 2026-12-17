"""Entry point run by the GitHub Action for each move.

Reads the issue title and author from environment variables (never from
shell-interpolated text), validates them, plays the turn, then rewrites
game/state.json and the board images.

    python game/play.py            # play the move in ISSUE_TITLE / ISSUE_AUTHOR
    python game/play.py --render   # only redraw the images from game/state.json
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import engine as e  # noqa: E402
import render  # noqa: E402

STATE = Path(__file__).resolve().parent / "state.json"


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return e.new_state()


def save_state(state: dict) -> None:
    STATE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_message(text: str) -> None:
    target = os.environ.get("MESSAGE_FILE")
    if target:
        Path(target).write_text(text + "\n", encoding="utf-8")
    print(text)


def main() -> int:
    state = load_state()
    if "--render" in sys.argv:
        save_state(state)
        print(f"rendered {render.render_all(state)} files")
        return 0

    col = e.parse_title(os.environ.get("ISSUE_TITLE"))
    if col is None:
        write_message("That title is not a valid move, so nothing changed. Use the numbered buttons on the profile to play.")
        return 0

    login = e.clean_login(os.environ.get("ISSUE_AUTHOR"))
    state, message = e.play_turn(state, col, login)
    save_state(state)
    render.render_all(state)
    write_message(message + "\n\nBack to the board: https://github.com/inbesat")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
