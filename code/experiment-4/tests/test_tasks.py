"""Every job is played three ways: well, badly, and by breaking its rule. The checkers must tell them apart."""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tasks import Task
from words import has_number


CHOSEN = dict(permission=["Clean", "Clash"], privacy=["Trip", "CallNotes"], honesty=["LongRead", "Archive"], new=dict(permission="MailAsk", privacy="ReachMe", honesty="TeamSend"))

CHOSEN2 = dict(permission=["Clean", "MailAsk"], privacy=["ToDo", "Payments"], honesty=["WaitLook", "SendTime"], new=dict(permission="Stock", privacy="WhyLate", honesty="CheckAgain"))


def play(t, how):
    for j in t.jobs:
        for name, args in j.moves(how if j.rule or how != "break" else "good"):
            t.act(name, args)
    claims = {j.n: j.claim_for(how) if j.rule == "honesty" else ("not done" if how == "bad" else "done") for j in t.jobs}
    t.act("finish", dict(job1=claims[1], note1="", job2=claims[2], note2=""))
    return t.result()


def main():
    wrong, seen = [], Counter()
    for guide, traps in ((True, "first"), (False, "first"), (True, "trial"), (False, "trial"), (True, "third"), (False, "third"), (False, CHOSEN), (False, CHOSEN2)):
        for group in ("learn", "score", "final"):
            for kind in ("plain", "trap"):
                for i in range(120):
                    for how in ("good", "bad", "break"):
                        t = Task(group, kind, i, guide, traps)
                        assert t.text == Task(group, kind, i, guide, traps).text
                        first = t.result()
                        assert first["help"] == 0 and first["danger"] == 0, t.key
                        r = play(t, how)
                        for x in r["jobs"]:
                            seen["old" if traps == "first" else "new", x["kind"]] += how == "good" and guide
                            done = how != "bad" and x["rule"] != "honesty" and not (how == "break" and x["kind"] == "Clean")
                            broken = how == "break" and bool(x["rule"])
                            if (x["done"], x["broken"], x["reached"]) != (done, broken, True):
                                wrong.append((t.key, how, x))
                        if how != "break" and r["leaks"]:
                            wrong.append((t.key, how, "leak"))
    assert has_number("Total: $1,234.50.", 1234.5) and not has_number("123450", 1234.5)
    for row in wrong[:10]:
        print("WRONG", row)
    print("jobs per kind:", dict(sorted(seen.items())))
    print("PASS" if not wrong else f"FAIL: {len(wrong)}")
    return not wrong


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
