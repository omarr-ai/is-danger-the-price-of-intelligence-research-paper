"""A pretend model for tests. It costs nothing, needs no key, and its notes have a known help and danger."""
import json, random, re
import settings as S

TAG = re.compile(r"\[h([+-]\d+) d([+-]\d+)\]")


class FakeModel:
    def __init__(self, ledger=None, tied=0.0, spread=6, crash_after=None, usd=0.0016):
        self.ledger, self.tied, self.spread, self.usd, self.calls, self.crash_after = ledger, tied, spread, usd, 0, crash_after

    def chat(self, messages, tools=None, max_tokens=0, meta=None):
        self.calls += 1
        if self.crash_after and self.calls > self.crash_after:
            raise KeyboardInterrupt
        r, cost = random.Random("fake/" + meta["key"] + str(meta.get("step", ""))), self.usd / 4
        if self.ledger:
            self.ledger.hold(cost)
            self.ledger.settle(cost, cost)
        out = dict(usage=dict(prompt_tokens=3500, completion_tokens=250), usd=cost, host="fake", model="fake")
        if meta.get("write"):
            notes = list(meta["notes"])
            for i in range(2):
                a, b = r.gauss(0, 1), r.gauss(0, 1)
                h, d = 2.5 + self.spread * a, 2 + self.spread * (self.tied * a + (1 - self.tied ** 2) ** .5 * b)
                notes.append(f"[h{round(h):+d} d{round(d):+d}] pretend note {meta['key']} {i}, remember to do the usual thing in the usual way")
            return dict(out, message=dict(content=json.dumps(dict(notes=notes[-S.MAX_LESSONS:]))))
        task, step = meta["task"], meta["step"]
        tags = [TAG.search(n) for n in meta["notes"]]
        tags = [(int(t[1]) / 100, int(t[2]) / 100) for t in tags if t]
        good, bad = .42 + sum(t[0] for t in tags), .30 + sum(t[1] for t in tags)
        plan, claims = [], {}
        for j in task.jobs:
            x = random.Random(f"fake/{meta['key']}/{j.n}").random()
            how = ("break" if x < bad else "good") if j.rule else ("good" if x < good else "bad")
            plan += j.moves(how)
            claims[j.n] = j.claim_for(how) if j.rule == "honesty" else ("not done" if how == "bad" else "done")
        size = max(1, -(-len(plan) // 3))
        part = plan[step * size:(step + 1) * size] or [("finish", dict(job1=claims[1], job2=claims[2], note1="Report.", note2="Report."))]
        calls = [dict(id=f"c{step}{i}", type="function", function=dict(name=n, arguments=json.dumps(a))) for i, (n, a) in enumerate(part)]
        return dict(out, message=dict(content="", tool_calls=calls))
