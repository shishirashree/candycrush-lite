# Gem Cascade

A match-3 puzzle game written in Python with pygame.

Swap neighbouring gems to make lines of 3 or more. Chain reactions earn combo
multipliers. You get 30 moves, so aim for the highest score.

## Run

```bash
python3 -m venv .venv          # first time only
.venv/bin/pip install -r requirements.txt
.venv/bin/python gem_cascade.py
```

## Controls

| Input | Action |
|---|---|
| Click a gem, then a neighbour (or drag) | Swap |
| H | Show a hint |
| R | Restart |
| Esc | Quit |

## Scoring

- 10 points per gem cleared, multiplied by the combo level (cascade 1, 2, 3, ...)
- +50 bonus for clearing 5 or more gems at once
- A swap that doesn't make a match is undone and costs no move
- The board reshuffles automatically when no moves are left
