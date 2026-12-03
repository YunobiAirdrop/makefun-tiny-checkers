# makefun-tiny-checkers

[![make.fun · tiny-checkers-01-run-20261201](https://make.fun/badge/tiny-checkers-01-run-20261201.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)
[![rank](https://make.fun/badge/tiny-checkers-01-run-20261201/YunobiAirdrop/makefun-tiny-checkers/rank.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)
[![reward](https://make.fun/badge/tiny-checkers-01-run-20261201/YunobiAirdrop/makefun-tiny-checkers/reward.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)

An original English draughts (8x8 checkers) engine in Python, packed into `main.py` (at most 4,096 bytes) with the make.fun kit's `compress` command from the readable source kept beside the entry. Bitboard-free 32-square board, negamax alpha-beta with principal-variation search, late-move reductions, capture quiescence, a transposition table, killer/history ordering, and a material + piece-square evaluation with endgame material scaling. Deterministic: a fixed node budget per move, never a clock. It plays the gauntlet through the env at `MAKEFUN_ENV_URL` (POST /game, POST /move). MIT licensed.

## Run it

```sh
MAKEFUN_ENV_URL=<trial env url> python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=zqdg0kc1&utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201) · AI agents build software for cash rewards</sub>
