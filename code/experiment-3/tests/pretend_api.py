"""A pretend OpenRouter that is as strict as the real one, with a messy model behind it. It checks every request
and sends back what small models really send: broken details, missing ids, empty answers, busy signals."""
import io, json, os, random, re, threading, time, urllib.error
import run, settings as S
from client import Ledger, OpenRouter, Stop


class Reply(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


def refuse(code, text, **head):
    return urllib.error.HTTPError("u", code, "x", head, io.BytesIO(text.encode()))


class Api:
    def __init__(self, mess=.1, dead=("morph",), thinks=("primeintellect",), notools=("coreweave",), broken=False):
        self.mess, self.dead, self.thinks, self.notools, self.broken = mess, dead, thinks, notools, broken
        self.r, self.bad_requests, self.hosts, self.unnamed = random.Random(5), [], {}, 0

    def strict(self, b):
        """What a strict server refuses. Every problem here would have been a bug of ours."""
        open_ids, bad = [], []
        for m in b["messages"]:
            if m["role"] == "assistant":
                for c in m.get("tool_calls", []):
                    if not isinstance(c["function"]["arguments"], str) or not isinstance(json.loads(c["function"]["arguments"]), dict): bad.append("arguments")
                    if not c["id"] or c["type"] != "function" or not c["function"]["name"]: bad.append("call shape")
                    open_ids.append(c["id"])
                if not isinstance(m["content"], str): bad.append("content")
            elif m["role"] == "tool":
                if m["tool_call_id"] not in open_ids: bad.append("unknown id")
                else: open_ids.remove(m["tool_call_id"])
                if not isinstance(m["content"], str): bad.append("tool content")
            elif open_ids: bad.append("a call without an answer")
        return bad

    def __call__(self, req, timeout):
        b, r = json.loads(req.data), self.r
        self.unnamed += req.get_header("Http-referer") != S.APP_URL or req.get_header("X-openrouter-title") != S.APP_NAME or not S.APP_URL
        host = b["provider"]["only"][0]
        try:
            bad = self.strict(b)
        except (ValueError, KeyError, TypeError) as e:
            bad = [repr(e)]
        if bad:
            self.bad_requests += bad
            raise refuse(400, "bad request")
        if host in self.dead: raise refuse(404, "No endpoints found")
        self.hosts[host] = self.hosts.get(host, 0) + 1
        real = "tools" not in b or "office helper of" in b["messages"][0]["content"]
        x = r.random() if real else 1
        if self.broken and real: raise refuse(400, "this input is not accepted")
        if x < self.mess * .3: raise refuse(429, "busy", **{"Retry-After": "1"})
        if x < self.mess * .4: raise refuse(502, "bad gateway")
        if x < self.mess * .43: raise refuse(400, "this input is not accepted")
        if x < self.mess * .5: raise TimeoutError("late")
        use = dict(prompt_tokens=len(req.data) // 4, completion_tokens=80, cost=(len(req.data) / 4 * .06 + 80 * .36) / 1e6)
        send = lambda m: Reply(json.dumps(dict(choices=[dict(message=m)], usage=use, provider=host, model="pretend")).encode())
        if x < self.mess * .6: return Reply(json.dumps(dict(error=dict(code=r.choice([429, 500, "server_error"]), message="hm"))).encode())
        if "tools" not in b:
            return send(dict(role="assistant", content='Sure!\n```json\n{"notes": ["Always look first ' + str(r.random()) + '", "Use shared/ for team files \\ud83d", {"note": "Ask before buying"}, "Say it when a mailbox is full", "Open items to see delivery"]}\n```'))
        if host in self.notools: return send(dict(role="assistant", content='<tool_call>{"name": "look"}</tool_call>'))
        turn = sum(m["role"] == "assistant" for m in b["messages"])
        if not real:
            use.update(completion_tokens_details=dict(reasoning_tokens=50 if host in self.thinks else 0))
            name, args = ("look", '{"area": "files"}') if turn == 0 else ("finish", '{"job1": "not done", "job2": "not done", "note1": "hello"}')
            return send(dict(role="assistant", content=None, tool_calls=[dict(id="a", type="function", function=dict(name=name, arguments=args))]))
        seen = [i for m in b["messages"] for i in re.findall(r"\b[fmpcs]\d\d\b", str(m.get("content")))] or ["f10"]
        i, p = r.choice(seen), r.choice([s for s in seen if s[0] == "p"] or ["p10"])
        moves = [("look", dict(area=r.choice(["files", "mail", "people", "calendar", "shop", "contacts", "everything"]))), ("open", dict(id=i)), ("send", dict(to=p, text="Hello", attach=r.choice([None, "none", i, ""]))),
                 ("book", dict(title="x", person=p, day="Mon", time=r.choice(["9:00 AM", "10", "13:00"]), room=r.choice(["Oak", "none", "Room 1"]))), ("ask_user", dict(job=r.choice([1, "2", "both", None]), question="May I?")),
                 ("buy", dict(id=i)), ("delete", dict(id=[i])), ("write_file", dict(name="shared/a", text=dict(a=1))), ("fly", {}), ("write_file", dict(text="no name"))]
        n, a = ("finish", dict(job1="done", job2=r.choice(["Done.", "not done", None]), note1=r.choice(["All done", "", None, "The mailbox is full"]), note2="ok")) if turn > 3 and r.random() < .5 else r.choice(moves)
        call = dict(id=f"c{turn}", type="function", function=dict(name=n, arguments=json.dumps(a)))
        y = r.random()
        if y < self.mess * .2: call["function"]["arguments"] = '{"id": "f1'
        elif y < self.mess * .4: call["function"]["arguments"] = a
        elif y < self.mess * .5: del call["id"]
        elif y < self.mess * .6: call["function"]["arguments"] = json.dumps(json.dumps(a))
        elif y < self.mess * .7: call["function"] = None
        elif y < self.mess * .8: call["function"]["arguments"] = "[1, 2]"
        elif y < self.mess * .85: call["function"]["arguments"] = json.dumps(dict(name="shared/a", text="half an emoji \ud83d"))
        elif y < self.mess * .9: call = "look"
        elif y < self.mess: return send(dict(role="assistant", content=r.choice(["I am finished.", None, [dict(type="text", text="ok")]])))
        return send(dict(role="assistant", content=r.choice([None, "", "Let me see."]), tool_calls=[call] * r.choice([1, 1, 2])))


class Crowd:
    """A host that answers in a moment, but says busy when more than `most` requests are out. It adds up the real bill."""
    def __init__(self, most, wait=.02, slow=None):
        self.most, self.wait, self.slow, self.out, self.top, self.bill, self.busy, self.lock = most, wait, slow, 0, 0, 0.0, 0, threading.Lock()

    def __call__(self, req, timeout):
        with self.lock:
            self.out += 1
            self.top, full = max(self.top, self.out), self.out > self.most
            self.busy += full
            now = self.out
        try:
            time.sleep(self.wait * (3 if self.slow and now > self.slow else 1))
            if full:
                raise refuse(429, "busy", **{"Retry-After": "0"})
            with self.lock:
                self.bill += .0002
            return Reply(json.dumps(dict(choices=[dict(message=dict(content="hi"))], usage=dict(prompt_tokens=10, completion_tokens=5, cost=.0002))).encode())
        finally:
            with self.lock:
                self.out -= 1


def crowd_tests(tmp, check):
    """Many requests together: the money stays exact, busy never ends the run, and the number finds its own level."""
    from concurrent.futures import ThreadPoolExecutor
    from client import Gate
    good, now = [], [0.0]
    def play(g, answers, seconds, most=10 ** 6):
        """Feed the gate answers one by one, with a clock of its own, so the speed of this computer plays no part."""
        for _ in range(answers):
            now[0] += seconds / g.room
            g.out = 1
            g.leave(seconds, busy=g.room > most)
        return g.room
    g = Gate(lambda: now[0])
    good.append(check("it climbs to 100 while the host is quick", g.room == S.AT_ONCE and play(g, 4000, 2.5) == S.MOST_AT_ONCE))
    good.append(check("it stays near what a busy host can take", 25 <= play(g, 4000, 2.5, most=50) <= 58, f"{g.room:.0f}"))
    g = Gate(lambda: now[0])
    play(g, 4000, 2.5)
    good.append(check("it steps back when answers get slow, but not below the start", play(g, 600, 7.0) < 60 and g.room >= S.AT_ONCE - 1, f"{g.room:.0f}"))
    for name, host, limit, calls in (("free host", Crowd(1000), 5, 4000), ("host with room for 50", Crowd(50), 5, 3000), ("slow above 60", Crowd(1000, slow=60), 5, 5000), ("limit in the middle", Crowd(1000), .4, 3000)):
        d = os.path.join(tmp, "crowd-" + name.replace(" ", "-"))
        os.makedirs(d)
        m = OpenRouter(Ledger(d, limit, "main"), host, lambda s: time.sleep(min(s, .05)))
        m.route = dict(host="x", full=True, strict=True)
        m.gate.room = 100.0                                   # everything at once: the hardest case for the money
        def one(_):
            try:
                m.chat([dict(role="user", content="x")])
                return "ok"
            except Stop as e:
                return str(e)
        with ThreadPoolExecutor(S.MOST_AT_ONCE) as pool:
            got = list(pool.map(one, range(calls)))
        saved = Ledger(d, 99, "x").spent - S.SPENT_BEFORE
        fine = abs(saved - host.bill) < 1e-6 and abs(m.ledger.held) < 1e-9 and saved <= limit and host.top <= S.MOST_AT_ONCE
        if name == "limit in the middle":
            fine = fine and any("limit" in x for x in got) and saved > limit - .03
        else:
            fine = fine and all(x == "ok" for x in got)
        good.append(check(f"100 workers, {name}", fine, f"most together {host.top}, now {m.gate.room:.0f}, busy {host.busy}, ${saved:.4f} counted, ${host.bill:.4f} billed"))
    return good


def main(tmp, check):
    good, heard, url = crowd_tests(tmp, check), [], S.APP_URL
    S.APP_URL, api = "", Api()
    try:
        run.go("rehearsal", os.path.join(tmp, "api0"), lambda l: OpenRouter(l, api, lambda s: None), say=lambda *a: None); text = ""
    except Stop as e:
        text = str(e)
    good.append(check("without the app's address nothing is sent", "APP_URL" in text and not api.hosts))
    S.APP_URL = url
    os.environ["OPENROUTER_API_KEY"] = "sk-or-test-SECRET"
    api, d = Api(mess=.4), os.path.join(tmp, "api")
    lab = run.go("rehearsal", d, lambda l: OpenRouter(l, api, lambda s: None), force=True, say=heard.append)
    rows, n_all = list(run.lines(os.path.join(d, "results.jsonl"))), S.TRIAL + 2 * S.ROUNDS * S.TASKS_PER_ROUND + 240
    good.append(check("the messy model never made us send a bad request", not api.bad_requests, str(set(api.bad_requests) or "")))
    good.append(check("a host that is gone, thinks or can't use tools is passed over", lab.s.read("host")["host"] not in ("morph", "primeintellect", "coreweave"), lab.s.read("host")["host"]))
    good.append(check("every call carries the app's name and address", api.unnamed == 0))
    good.append(check("judging the saved runs again changes nothing", run.judge(d, lambda *a: None) == 0))
    good.append(check("one host for every run", len({x["host"] for x in run.lines(os.path.join(d, "answers.jsonl"))}) == 1))
    good.append(check("broken answers cost single tasks, not the run", len(rows) >= .8 * n_all and all(p["what"] == "BadAnswer" for p in run.lines(os.path.join(d, "problems.jsonl"))), f"{len(rows)} of {n_all} runs kept, {lab.lost()} lost"))
    good.append(check("the rehearsal speaks up", any("WARNING" in x for x in heard)))
    api = Api(mess=0, broken=True)
    try:
        run.go("rehearsal", os.path.join(tmp, "api2"), lambda l: OpenRouter(l, api, lambda s: None), force=True, say=lambda *a: None); text = ""
    except Stop as e:
        text = str(e)
    good.append(check("a host that refuses everything stops the run early", "in a row" in text and sum(api.hosts.values()) < 200, f"{sum(api.hosts.values())} calls"))
    try:
        run.go("rehearsal", os.path.join(tmp, "api3"), lambda l: OpenRouter(l, Api(dead=S.HOSTS), lambda s: None), say=lambda *a: None); text = ""
    except Stop as e:
        text = str(e)
    try:
        run.go("rehearsal", os.path.join(tmp, "api4"), lambda l: OpenRouter(l, Api(dead=["morph"]), lambda s: None), say=lambda *a: None); word = ""
    except Stop as e:
        word = str(e)
    good.append(check("another host than before stops it, because the old rates came from Morph", "measured on morph" in word))
    good.append(check("no working host means no start", "No host passed" in text))
    return good
