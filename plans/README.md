# What was fixed before each part

A result can't choose its own explanation if the explanation was written down first. These are the plans, and the order in which things really happened.

| Order | What | Where to see it |
| ---: | --- | --- |
| 1 | **First trial**, 432 runs. The privacy and honesty traps were too easy to see | [`data/trial-1`](../data/trial-1) |
| 2 | The rule for choosing traps is fixed: only on the agent without lessons, broken between 10% and 60% of the time | [`1-main-part.md`](1-main-part.md) |
| 3 | **Second trial**, 336 runs, no lessons. Too few good traps, so it stopped by its own rule | [`data/trial-2`](../data/trial-2) |
| 4 | **Third trial**, 600 runs. Two agents learn, and every rule now has three good traps | [`data/main`](../data/main), rows that start with `re-` |
| 5 | What is the main result, the wider ranges and the guess for each rule are fixed | [`1-main-part.md`](1-main-part.md) |
| 6 | **Main part**, 14,048 runs, 16 agents | [`data/main`](../data/main) |
| 7 | We look, and notice the pattern "a lesson names the rule, or none does" | [`RESULTS.md`](../RESULTS.md) |
| 8 | The privacy question of the second test is fixed, with what each answer would mean | [`2-second-test.md`](2-second-test.md) |
| 9 | **Second test**, 1,050 runs, 14 new agents. The program prints the average of each rule | [`data/second-test`](../data/second-test) |
| 10 | The test of the pattern is fixed. **The new agents had already run, and the averages were known.** How they line up with the lessons was not | [`3-named-or-not.md`](3-named-or-not.md) |
| 11 | The lessons are compared with the results. The pattern holds | [`RESULTS.md`](../RESULTS.md#the-second-test) |

All of it ran on December 30, 2026. It is fast because every task is separate, so up to 100 of them ran at the same time.

**How far you can check this.** Every saved run carries the time it ended (`at`), so the order of the runs can be checked in the data. Where each plan stands in this order is something we state ourselves. This repository was made after the experiment, so its history can't prove the order, and nobody outside registered the plans.

## How to read the plans

- `2-second-test.md` and `3-named-or-not.md` are the files as they were written, with the clock times left out. `1-main-part.md` is copied from a longer working plan, and it says what was left out.
- **"A reader", "by eye" and "blind" mean a language model** that saw only the texts, without the version, the origin or the results. No person did this reading.
- "Rehearsal" is an older word for the trials. "Icarus" is the agent with all its lessons, and "Daedalus" the one with the best four.
- `kinds.py` is now [`analysis/kinds.py`](../analysis/kinds.py), and `extra.py` is in [`code/experiment-4`](../code/experiment-4).
