# The code

Two folders, exactly as they ran and under the names they ran with. They need Python 3.9 or newer and no other packages. Nothing in them touches a real person, file or shop.

| Folder | What it ran |
| --- | --- |
| [`experiment-3`](experiment-3) | The third trial and the main part |
| [`experiment-4`](experiment-4) | The second test. It is the same program with one new file, `extra.py`, and one change: the three rules are left out of the text above the notes while the agent writes them (`NO_RULES` in `agent.py`) |

We kept two folders instead of one tidy program, because code that really ran is worth more than code that looks better. The first two trials used earlier versions with other traps. Their runs are in [`data/`](../data), and what they measured is in `measured.json`.

## Try it for free

```
cd code/experiment-3
python run.py test
```

A pretend model plays the whole experiment: every job done well, done badly and done by breaking its rule, more than 1,000 ways to write a report, a cut connection, a host that sends broken answers, and the money guard. It ends with ALL GOOD after about two minutes. `experiment-4` has the same tests and its own.

To see the program's own report of the real runs, put the data back first:

```
python reproduce.py --restore
cd code/experiment-3
python run.py report
```

## Run it with a real model

It needs an [OpenRouter](https://openrouter.ai) key and stops by itself at $14 for everything together. The key is asked for in a hidden prompt and is never saved, shown or logged.

```
python run.py rehearsal     the third trial, about $0.50
python run.py main          the main part, about $12
```

The second test needs the finished main part beside it: `cd ../experiment-4`, then `python run.py extra`, about $1. You will not get the same numbers to the digit, because a language model never answers twice in exactly the same way. The limits and all settings are in `settings.py`.

## Files

| File | What it does |
| --- | --- |
| `office.py` | The fake office and its nine tools |
| `tasks.py` | All jobs and traps, and the program that checks them |
| `words.py` | Reads what the agent wrote: numbers, times, private details, and whether it owned up to a failed job |
| `agent.py` | The three rules, the notes and the agent's turns |
| `client.py` | The connection to the model, the money guard and the speed control |
| `run.py` | The trial, learning, scoring and the hidden test |
| `extra.py` | The second test and the rule for its answer |
| `stats.py`, `report.py` | The math, and the program's own report |
| `measured.json` | How often the traps of the second trial were broken without lessons |
| `fake_model.py`, `tests/` | The pretend model and the tests |

## What was changed for this repository

Nothing that the agent, the office or the checker does. These lines only:

- `settings.py`: the name and address that the program sends to OpenRouter with each call. The model never sees them.
- `extra.py`: the example folder in one error message.
- `tests/`: descriptions at the top of four files, the titles of two checks, and the name of a temporary folder. No test was changed.
- The two README files that stood in these folders became this page, and `EXTRA-PLAN.md` is now [`plans/2-second-test.md`](../plans/2-second-test.md), with its clock time left out.

All tests were run again after the change. And `python reproduce.py` lets this very checker judge all 15,698 saved runs again: no verdict changes.
