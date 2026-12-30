"""Talks to OpenRouter and guards the money. The key comes from the environment and is never saved or shown."""
import http.client, json, os, random, ssl, threading, time, urllib.error, urllib.request
import settings as S

BUSY = (404, 408, 429, 500, 502, 503, 504, 524, 529)       # worth waiting for. 404 only after this host has worked

URL = "https://openrouter.ai/api/v1/chat/completions"


class Stop(Exception):
    """A clean stop: the money limit, a refused key, or a problem that trying again won't fix."""


class BadAnswer(Exception):
    """This one request was not accepted. Other tasks can go on."""


class Ledger:
    """Counts every cent in a file, so a restart remembers what was spent."""
    def __init__(self, folder, limit, phase, before=None):
        self.path, self.limit, self.phase = os.path.join(folder, "spent.jsonl"), limit, phase
        before = S.SPENT_BEFORE if before is None else before           # money that is counted in another folder
        self.lock, self.held, self.spent, self.phase_spent = threading.Lock(), 0.0, before, before if phase == "rehearsal" else 0.0
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                for line in f:
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    self.spent += row["usd"]
                    self.phase_spent += row["usd"] if row["phase"] == phase else 0

    def hold(self, usd):
        """Set the worst case aside before a call, so calls running together can't pass the limit."""
        with self.lock:
            if self.spent + self.held + usd > S.TOTAL_LIMIT:
                raise Stop(f"Money limit reached: ${self.spent:.2f} of ${S.TOTAL_LIMIT:.2f} is used.")
            if self.phase_spent + self.held + usd > self.limit:
                raise Stop(f"The limit for this part is reached: ${self.phase_spent:.2f} of ${self.limit:.2f}.")
            self.held += usd

    def settle(self, held, usd, sure=True):
        with self.lock:
            self.held -= held
            self.spent += usd
            self.phase_spent += usd
            if usd:
                line = json.dumps(dict(usd=usd, phase=self.phase, sure=sure, at=int(time.time()))) + "\n"
                for attempt in range(6):
                    try:
                        with open(self.path, "a", encoding="utf-8") as f:
                            f.write(line)
                        return
                    except OSError as e:             # an antivirus or a backup program may hold the file for a moment
                        why = e
                        time.sleep(.2 * attempt)
                raise Stop(f"The program can't write to {self.path}, so it can't count the money and stops. ({why})")


class Gate:
    """Decides how many requests may be out at the same time. It climbs while answers come quickly
    and steps back when the host says it is busy or gets slow. This changes the speed only, never the answers."""
    def __init__(self, clock=time.time):
        self.room, self.out, self.clock, self.top = float(min(S.AT_ONCE, S.MOST_AT_ONCE)), 0, clock, 0
        self.free, self.times, self.best, self.calm, self.cut = threading.Condition(), [], None, 0, 0.0

    def enter(self):
        with self.free:
            while self.out >= int(self.room):
                self.free.wait(1)
            self.out += 1
            self.top = max(self.top, self.out)

    def leave(self, seconds=None, busy=False):
        """seconds = how long a good answer took."""
        with self.free:
            self.out -= 1
            now = self.clock()
            if busy:
                if now - self.cut > 5:               # many busy answers at once are one signal
                    self.room, self.calm, self.cut = max(4.0, self.room * .7), 0, now
            elif seconds is not None:
                self.calm += 1
                self.times = (self.times + [seconds])[-60:]
                if self.calm >= max(20, self.room) and len(self.times) >= 20:
                    middle, self.calm = sorted(self.times)[len(self.times) // 2], 0
                    self.best = min((self.best or middle) * 1.005, middle)      # forgets one lucky fast moment over time
                    if middle > 1.8 * self.best:
                        self.room = max(min(self.room, float(S.AT_ONCE)), self.room * .85)     # slow alone never takes it below the start
                    elif now - self.cut > 20:
                        self.room = min(float(S.MOST_AT_ONCE), self.room + 4)
            self.free.notify_all()


class OpenRouter:
    def __init__(self, ledger, opener=None, sleep=time.sleep):
        if not S.APP_URL.startswith("http"):
            raise Stop(f"APP_URL in settings.py is empty. Put in the address that {S.APP_NAME} sends to OpenRouter as HTTP-Referer, so the runs show under its name. Nothing was paid.")
        self.key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if not self.key:
            raise Stop("No key found. Run the program in a normal terminal window and it asks for the key.")
        self.ledger, self.sleep, self.gate = ledger, sleep, Gate()
        # One shared security setup, because making a new one for every request is slow on Windows.
        self.open = opener or urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context())).open
        self.worked = False        # True after the first good answer from this host
        self.halted = lambda: None # set by the runner: the reason to stop, if there is one
        self.route = None          # the chosen host, set by the rehearsal and then never changed

    def _clean(self, text):
        return str(text).replace(self.key, "[key]")[:300]

    def chat(self, messages, tools=None, max_tokens=S.MAX_WORDS_OUT, meta=None, route=None, patience=None):
        route = route or self.route
        if not route:
            raise Stop("No host is chosen yet. The rehearsal does that: python run.py rehearsal")
        body = dict(model=S.MODEL, messages=messages, temperature=S.TEMPERATURE, max_tokens=max_tokens,
                    reasoning={"enabled": False}, usage={"include": True},
                    provider={"only": [route["host"]], "allow_fallbacks": False, "require_parameters": route["strict"],
                              **({"quantizations": S.FULL} if route["full"] else {}),
                              "max_price": {"prompt": S.PRICE["in"], "completion": S.PRICE["out"]}})
        if tools:
            body["tools"] = tools
        raw = json.dumps(body).encode("utf-8")
        worst = (len(raw) / 2.5 * S.PRICE["in"] + max_tokens * S.PRICE["out"]) / 1e6
        patience = S.PATIENCE if patience is None else patience
        last, empty, attempt, waited = "", 0, 0, 0.0
        while True:
            self.gate.enter()
            took, busy, cost, sure, pause, began = None, False, 0.0, True, 0.0, time.time()
            try:
                self.ledger.hold(worst)
            except Stop:
                self.gate.leave()
                raise
            try:
                req = urllib.request.Request(URL, raw, {"Authorization": "Bearer " + self.key, "Content-Type": "application/json",
                                                         "HTTP-Referer": S.APP_URL, "X-OpenRouter-Title": S.APP_NAME})
                with self.open(req, timeout=120) as r:
                    data = json.loads(r.read().decode("utf-8"))
                use = data.get("usage") or {}
                cost = use.get("cost")
                if cost is None:
                    sure = False
                    cost = (use["prompt_tokens"] * S.PRICE["in"] + use["completion_tokens"] * S.PRICE["out"]) / 1e6 if "prompt_tokens" in use else worst
                cost = float(cost)
                first = (data.get("choices") or [{}])[0]
                took = time.time() - began
                if isinstance(first.get("message"), dict) and not first.get("error"):
                    self.worked = True
                    return dict(message=first["message"], usage=use, usd=cost, host=data.get("provider"), model=data.get("model"))
                wrong = data.get("error") or first.get("error")
                last, code = self._clean(wrong or data), wrong.get("code") if isinstance(wrong, dict) else None
                if "cost" not in use and "prompt_tokens" not in use:
                    cost = 0.0 if wrong else worst          # an error with no usage was not billed
                busy = str(code) in map(str, BUSY)
                empty += not busy
                if empty >= 4:
                    raise BadAnswer(last)
            except urllib.error.HTTPError as e:
                try:
                    body = e.read().decode("utf-8", "replace")
                except Exception:
                    body = ""
                last = f"{e.code} " + self._clean(body)
                if e.code == 401:
                    raise Stop(f"The key was refused. ({last})") from None
                if e.code == 402 or e.code == 403 and ("limit" in body.lower() or "credit" in body.lower()):
                    raise Stop(f"The OpenRouter account or key has no credit left. ({last})") from None
                if e.code in (400, 403, 413, 422):
                    raise BadAnswer(last) from None
                if e.code == 404 and not self.worked:
                    raise Stop(f"The host {route['host']} does not offer {S.MODEL} at this price right now. ({last})") from None
                busy = e.code in BUSY
                try:
                    pause = min(300.0, float((e.headers or {}).get("Retry-After") or 0))
                except (TypeError, ValueError):
                    pass
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, ValueError, TypeError, AttributeError, KeyError, OSError) as e:
                # A URLError means the request never left, so nothing was billed. Later than that we can't know: worst case.
                off = isinstance(e, urllib.error.URLError)
                if off and isinstance(e.reason, ssl.SSLCertVerificationError):
                    raise Stop(f"This computer can't make a safe connection to OpenRouter. ({self._clean(e)})") from None
                cost, sure, last, busy = 0.0 if off else worst, False, self._clean(e), not off
            finally:
                try:
                    self.ledger.settle(worst, cost, sure)
                finally:
                    self.gate.leave(took, busy)
            pause = max(pause, min(120, 2 ** attempt * 2)) * random.uniform(1, 1.3)
            if waited + pause > patience:
                raise Stop(f"OpenRouter did not answer for {waited / 60:.0f} minutes. Start again later, nothing is lost. ({last})")
            for part in range(int(pause) + 1):               # short naps, so a stop is heard at once
                if self.halted():
                    raise Stop(str(self.halted()))
                self.sleep(min(1.0, pause - part))
            attempt, waited = min(attempt + 1, 7), waited + pause
