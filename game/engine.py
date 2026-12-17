"""Connect Four rules, the bot, and one full turn of play.

Pure functions only: no file or network access, so everything here is unit
tested. Boards are lists of rows, top row first, holding "." (empty),
"V" (a visitor's disc) or "B" (the bot's disc).
"""

from __future__ import annotations

import copy
import re

ROWS, COLS = 6, 7
EMPTY, VISITOR, BOT = ".", "V", "B"
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))
SEARCH_ORDER = (3, 2, 4, 1, 5, 0, 6)  # centre first: better pruning, better play
BOT_DEPTH = 4  # deep enough to punish careless play, shallow enough to be beatable
WIN_SCORE = 1_000_000

TITLE_RE = re.compile(r"drop\|([1-7])")
LOGIN_RE = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")


def new_board() -> list[list[str]]:
    return [[EMPTY] * COLS for _ in range(ROWS)]


def new_state() -> dict:
    return {
        "board": new_board(),
        "status": "playing",  # playing | visitor_won | bot_won | draw
        "stats": {"visitor": 0, "bot": 0, "draw": 0, "games": 0},
        "recent": [],
        "last": {"visitor": None, "bot": None, "win": []},
    }


def parse_title(title: str | None) -> int | None:
    """'drop|4' -> 3 (zero-based column). Anything else -> None."""
    if not isinstance(title, str):
        return None
    m = TITLE_RE.fullmatch(title)
    return int(m.group(1)) - 1 if m else None


def clean_login(login: str | None) -> str:
    """GitHub logins are alphanumeric plus hyphens; anything else is not trusted."""
    if isinstance(login, str) and LOGIN_RE.fullmatch(login):
        return login
    return "visitor"


def legal_cols(board) -> list[int]:
    return [c for c in range(COLS) if board[0][c] == EMPTY]


def drop(board, col: int, who: str):
    """Return (new_board, row_landed). Raises ValueError for a bad or full column."""
    if not 0 <= col < COLS:
        raise ValueError("column out of range")
    for r in range(ROWS - 1, -1, -1):
        if board[r][col] == EMPTY:
            nb = [row[:] for row in board]
            nb[r][col] = who
            return nb, r
    raise ValueError("column is full")


def find_win(board):
    """Return (who, four_cells) for the first four-in-a-row, else None."""
    for r in range(ROWS):
        for c in range(COLS):
            p = board[r][c]
            if p == EMPTY:
                continue
            for dr, dc in DIRECTIONS:
                cells = [(r + dr * i, c + dc * i) for i in range(4)]
                if all(0 <= rr < ROWS and 0 <= cc < COLS and board[rr][cc] == p for rr, cc in cells):
                    return p, cells
    return None


def is_full(board) -> bool:
    return not legal_cols(board)


def _window_score(cells, me: str, opp: str) -> int:
    mine, theirs, empty = cells.count(me), cells.count(opp), cells.count(EMPTY)
    if mine and theirs:
        return 0
    if mine == 3 and empty == 1:
        return 6
    if mine == 2 and empty == 2:
        return 2
    if theirs == 3 and empty == 1:
        return -7
    if theirs == 2 and empty == 2:
        return -2
    return 0


def _evaluate(board, me: str) -> int:
    opp = VISITOR if me == BOT else BOT
    score = sum(board[r][COLS // 2] == me for r in range(ROWS)) * 3
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in DIRECTIONS:
                er, ec = r + dr * 3, c + dc * 3
                if 0 <= er < ROWS and 0 <= ec < COLS:
                    score += _window_score([board[r + dr * i][c + dc * i] for i in range(4)], me, opp)
    return score


def _search(board, depth: int, alpha: int, beta: int, turn: str, me: str):
    win = find_win(board)
    if win:
        value = WIN_SCORE + depth
        return (value if win[0] == me else -value), None
    cols = [c for c in SEARCH_ORDER if board[0][c] == EMPTY]
    if not cols:
        return 0, None
    if depth == 0:
        return _evaluate(board, me), None
    nxt = VISITOR if turn == BOT else BOT
    best_col = cols[0]
    if turn == me:
        best = -10 * WIN_SCORE
        for c in cols:
            child, _ = drop(board, c, turn)
            value, _ = _search(child, depth - 1, alpha, beta, nxt, me)
            if value > best:
                best, best_col = value, c
            alpha = max(alpha, best)
            if alpha >= beta:
                break
    else:
        best = 10 * WIN_SCORE
        for c in cols:
            child, _ = drop(board, c, turn)
            value, _ = _search(child, depth - 1, alpha, beta, nxt, me)
            if value < best:
                best, best_col = value, c
            beta = min(beta, best)
            if alpha >= beta:
                break
    return best, best_col


def bot_move(board, depth: int = BOT_DEPTH) -> int:
    """Pick a column for the bot. Deterministic: ties go to the centre."""
    _, col = _search(board, depth, -10 * WIN_SCORE, 10 * WIN_SCORE, BOT, BOT)
    return col


def _count(board) -> int:
    return sum(c != EMPTY for row in board for c in row)


def _remember(recent: list[str], login: str) -> list[str]:
    out = [n for n in recent if n != login] + [login]
    return out[-5:]


def play_turn(state: dict, col: int, login: str):
    """Apply a visitor's move, then the bot's reply. Returns (new_state, message)."""
    state = copy.deepcopy(state)
    if state["status"] != "playing":
        state.update(board=new_board(), status="playing", last={"visitor": None, "bot": None, "win": []})

    try:
        board, vrow = drop(state["board"], col, VISITOR)
    except ValueError:
        return state, f"Column {col + 1} is full, so nothing changed. Pick another column on the profile and try again."

    state["recent"] = _remember(state["recent"], login)
    state["last"] = {"visitor": [vrow, col], "bot": None, "win": []}
    stats = state["stats"]
    said = f"You dropped a disc in column {col + 1}."

    win = find_win(board)
    if win:
        state.update(board=board, status="visitor_won")
        state["last"]["win"] = [list(cell) for cell in win[1]]
        stats["visitor"] += 1
        stats["games"] += 1
        return state, f"{said} That is four in a row. You beat the bot. The next move starts a new game."
    if is_full(board):
        state.update(board=board, status="draw")
        stats["draw"] += 1
        stats["games"] += 1
        return state, f"{said} The board is full: a draw. The next move starts a new game."

    bcol = bot_move(board)
    board, brow = drop(board, bcol, BOT)
    state["board"] = board
    state["last"]["bot"] = [brow, bcol]
    said += f" The bot answered in column {bcol + 1}."

    win = find_win(board)
    if win:
        state["status"] = "bot_won"
        state["last"]["win"] = [list(cell) for cell in win[1]]
        stats["bot"] += 1
        stats["games"] += 1
        return state, f"{said} The bot has four in a row and wins this one. The next move starts a new game."
    if is_full(board):
        state["status"] = "draw"
        stats["draw"] += 1
        stats["games"] += 1
        return state, f"{said} The board is full: a draw. The next move starts a new game."
    return state, f"{said} Your move."
