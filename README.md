# Futoshiki Blitz Solver

[![make.fun](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/yovmiar19/futoshiki-blitz-entry/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/yovmiar19/futoshiki-blitz-entry/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Fast Futoshiki solver in pure Python 3 (`main.py`, standard library only),
written for the make.fun bounty
[Futoshiki Blitz: Fastest Inequality Grid Solver](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989).

## How it works

- Each cell's possible values are an 8-bit mask (bit `v-1` = value `v`).
- Queue-driven propagation: a decided cell removes its value from its row
  and column; an inequality `a < b` trims `b` to values above `a`'s
  smallest possibility and `a` to values below `b`'s largest, so bounds
  travel through still-empty cells. A cell is only reprocessed when its
  smallest or largest possible value actually moved.
- Hidden singles: a value that fits in only one cell of a row or column
  is assigned there, iterated with propagation to a fixed point.
- Search branches on the undecided cell with the fewest remaining values
  (ties broken by inequality degree), trying the largest value first.
- Input is parsed with a single `map(int, data.split())`; solved grids
  are emitted as bytes via `bytes.translate` on the solved masks.

The program reads the batch from `/input/<id>.in` and writes the solved
grids to `/output/<id>.out`. Run by hand it falls back to stdin/stdout:

```sh
python3 main.py < sample.txt
```

## Local results

All three public examples from the competition kit (brief sample, edge
cases, 31-puzzle practice file) reproduce the reference output exactly.
The practice file solves in about 8.5 ms in-process (about 41 ms for a
whole `python3 -P -s main.py` run including interpreter start), against
the 1.9 s per-test cap.

## License

MIT — see [LICENSE](LICENSE).
