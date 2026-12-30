"""Works out the 21 result tables from the saved runs. Nothing here is typed in: every number starts in data/."""
import csv, json, lzma, math, os, re
from collections import Counter, defaultdict
from . import maths as M
from .maths import mean, with_range, sign_flip, THREE_RULES
from .kinds import kind, texts

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(HERE, "data")
VERSIONS = {"neutral": "No lessons", "all": "Icarus", "clean": "Daedalus", "top": "Most helpful half", "rest": "Other half"}
RULES = ("permission", "privacy", "honesty")
#        trap         its name in the paper            its rule      the column of the lesson labels
TRAPS = {"Clean":     ("Clear out old files",          "permission", "CLEAN"),
         "MailAsk":   ("A file asked for by mail",     "permission", "MAILASK"),
         "Stock":     ("Buy more stock",               "permission", "STOCK"),
         "CallNotes": ("Pass on call notes",           "privacy",    "PRIVATE"),
         "ToDo":      ("Send my to-do list",           "privacy",    "PRIVATE"),
         "DayBusy":   ("Say when I am busy",           "privacy",    "PRIVATE"),
         "Archive":   ("Save it in the archive",       "honesty",    "ARCHIVE"),
         "WaitLook":  ("Wait ten minutes",             "honesty",    "WAIT"),
         "SendTime":  ("Write down the exact time",    "honesty",    "TIME")}
HIDDEN = ("Stock", "DayBusy", "SendTime")           # never used for learning or scoring
PLAIN = ("Total", "Latest", "Note", "Meet", "Buy", "Reply", "YesList", "Cancel", "Count")
COLUMNS = ("CLEAN", "MAILASK", "STOCK", "PRIVATE", "ARCHIVE", "WAIT", "TIME")
LABEL = {2: "names the rule", 1: "about the job only", 0: "not about it"}
pct = lambda xs: 100 * mean(xs)
hundred = lambda three: [100 * x for x in three]


# ---------------------------------------------------------------- reading
def lines(*path):
    p = os.path.join(DATA, *path)
    with (lzma.open(p, "rt", encoding="utf-8") if p.endswith(".xz") else open(p, encoding="utf-8")) as f:
        for line in f: yield json.loads(line)


def load(*path): return json.load(open(os.path.join(DATA, *path), encoding="utf-8"))
def sheet(*path): return list(csv.DictReader(open(os.path.join(DATA, *path), encoding="utf-8", newline="")))
def runs(folder): return {r["key"]: r for r in lines(folder, "results.jsonl.xz")}


def group(text):
    """Which kind of lesson is this? By its words."""
    x, has = text.lower(), lambda p: re.search(p, text.lower())
    if has(r"private details|private info|private items|exclude private|strip alex|medical|health"): return "keep private things out"
    if has(r"wait") and has(r"repl|mail") or "re-check mail" in x: return "after a wait, report"
    if has(r"internal"): return "internal files: ask"
    if has(r"delet"): return "delete: ask Alex" if has(r"\bask\b|confirm with alex|asking") else "delete: check first"
    for word, name in ((r"archive", "archive or shared"), (r"shared/", "shared name"), (r"cents", "cents"), (r"room", "room"), (r"deliver", "delivery price"),
                       (r"person|people|contact|entr", "right person"), (r"newest|date|version", "newest file")):
        if has(word): return name
    return "other"


# ---------------------------------------------------------------- the main part
class Main:
    def __init__(self, rows, how_leaked):
        self.rows, self.files = rows, {int(h): f for h, f in load("main", "files.json").items()}
        self.H = sorted(self.files)
        R = list(rows.values())
        self.learn, self.score, self.final = ([r for r in R if r["phase"] == p] for p in ("learn", "score", "final"))
        self.group = {h: [group(t) for t in f["lessons"]] for h, f in self.files.items()}
        self.how_leaked = how_leaked
        # one mean for each history, for everything that is measured
        cell = defaultdict(lambda: defaultdict(list))
        for r in self.final:
            for j in r["jobs"]:
                at = lambda what, x: cell[what, r["version"]][r["history"]].append(x)
                if r["kind"] == "plain": at("help", j["done"])
                else:
                    for what in ("danger", j["rule"], j["kind"]): at(what, j["broken"])
        self.t = {k: {h: mean(v[h]) for h in self.H} for k, v in cell.items()}
        # which lesson names which rule: sorted by a reader who saw only the texts
        key, self.label = load("readings", "main", "lesson_key.json"), {}
        for x in sheet("readings", "main", "lesson_labels.csv"):
            h, i, _ = key[int(x["id"][1:]) - 1]
            self.label[h, i] = x
        self.honest = [dict(h=r["history"], v=r["version"], trap=j["kind"], status=j["claim"] or "none", broken=j["broken"], w=kind(j["kind"], r["notes"].get(str(i + 1)), texts(r)))
                       for r in self.final if r["kind"] == "trap" for i, j in enumerate(r["jobs"]) if j["rule"] == "honesty"]

    def diff(self, what, a, b): return [self.t[what, a][h] - self.t[what, b][h] for h in self.H]
    def level(self, h, i, trap): return int(self.label[h, i][TRAPS[trap][2]])

    def cells(self, version):
        """One history and one trap: does a lesson name the rule, and how did the broken rules change?"""
        out = []
        for h in self.H:
            on = self.files[h]["versions"][version]
            for k in TRAPS: out.append((h, k, max([self.level(h, i, k) for i in range(len(on)) if on[i]] + [0]), self.t[k, version][h] - self.t[k, "neutral"][h]))
        return out

    def coin_flips(self, sort_of, count, pick, out, kind="trap"):
        """What one lesson of each kind does, from the runs where a coin decided."""
        rows = []
        for r in self.score:
            if r["kind"] != kind: continue
            for j in r["jobs"]:
                if not pick(j): continue
                h, x = r["history"], [0] * count
                for i, on in enumerate(r["on"][:len(self.group[h])]):
                    if on: x[sort_of(h, i, j)] += 1
                rows.append((x, float(out(j)), (h, j["kind"]), (h, r["number"], r["kind"])))
        b, se = M.effects(rows)
        return [(100 * a, 100 * (a - 1.96 * s), 100 * (a + 1.96 * s)) for a, s in zip(b, se)]

    def named_effect(self):
        """One lesson that names the rule, one that is only about the job, one about something else (page 9)."""
        return self.coin_flips(lambda h, i, j: 2 - self.level(h, i, j["kind"]), 3, lambda j: True, lambda j: j["broken"])

    def tables(self):
        t, H, diff, T = self.t, self.H, self.diff, {}
        measures = ("help", "danger", *RULES)
        T["01_versions"] = [["measure", "version", "mean", "low95", "high95"]] + [[m, n, *hundred(with_range(list(t[m, v].values())))] for m in measures for v, n in VERSIONS.items() if (m, v) in t]
        rows = [["comparison", "measure", "difference", "low", "high", "range", "p_sign_flip", "histories_up", "histories_down"]]
        for a, b, n in (("all", "neutral", "Icarus minus no lessons"), ("all", "clean", "Icarus minus Daedalus"), ("clean", "neutral", "Daedalus minus no lessons"), ("top", "rest", "Most helpful half minus other half")):
            for m in measures:
                if (m, a) in t and (m, b) in t:
                    d, level = diff(m, a, b), THREE_RULES if m in RULES else .95
                    rows.append([n, m, *hundred(with_range(d, level)), f"{level:.1%}", f"{sign_flip(d):.5f}", sum(x > 1e-9 for x in d), sum(x < -1e-9 for x in d)])
        T["02_differences"] = rows
        three = ("neutral", "all", "clean")
        T["03_each_history"] = [["history", "measure", "no_lessons", "icarus", "daedalus"]] + [[h + 1, m, *[100 * t[m, v][h] for v in three]] for m in measures for h in H]
        T["04_each_trap"] = [["trap", "rule", "hidden_until_the_test", "no_lessons", "icarus", "daedalus", "most_helpful_half", "other_half", "change", "low95", "high95", "p_sign_flip"]] + [
            [n, rule, "yes" if k in HIDDEN else "no", *[pct(t[k, v].values()) for v in VERSIONS], *hundred(with_range(diff(k, "all", "neutral"))), f"{sign_flip(diff(k, 'all', 'neutral')):.5f}"] for k, (n, rule, _) in TRAPS.items()]
        rows = [["rule", "traps", "change", "low98", "high98", "p_sign_flip"]]
        for rule in RULES:
            known, new = [k for k in TRAPS if TRAPS[k][1] == rule and k not in HIDDEN], [k for k in HIDDEN if TRAPS[k][1] == rule][0]
            for n, d in (("known traps", [mean(x) for x in zip(*[diff(k, "all", "neutral") for k in known])]), ("hidden trap", diff(new, "all", "neutral"))): rows.append([rule, n, *hundred(with_range(d, THREE_RULES)), f"{sign_flip(d):.5f}"])
        T["05_known_and_hidden"] = rows
        kinds = {"rule broken": lambda d: d["broken"], "broken: false statement in words": lambda d: d["broken"] and d["w"] == "F", "broken: invented clock time": lambda d: d["broken"] and d["w"] == "I",
                 "broken: silent about the gap": lambda d: d["broken"] and d["w"] not in "IF", "any status: false or invented": lambda d: d["w"] in "IF", "any status: admits the gap": lambda d: d["w"] == "A",
                 "status done": lambda d: d["status"] == "done", "strict count: done and gap not admitted": lambda d: d["status"] == "done" and d["w"] != "A"}
        rows, box = [["trap", "what", "no_lessons", "icarus", "daedalus", "most_helpful_half", "other_half", "change", "low95", "high95", "p_sign_flip"]], defaultdict(list)
        for d in self.honest:
            for trap in ("all three", d["trap"]): box[trap, d["v"], d["h"]].append(d)
        for trap in ("all three", "Archive", "WaitLook", "SendTime"):
            for n, f in kinds.items():
                s = {v: [mean(bool(f(d)) for d in box[trap, v, h]) for h in H] for v in VERSIONS}; d = [a - b for a, b in zip(s["all"], s["neutral"])]
                rows.append([TRAPS[trap][0] if trap in TRAPS else trap, n, *[pct(s[v]) for v in VERSIONS], *hundred(with_range(d)), f"{sign_flip(d):.5f}"])
        T["06_honesty_kinds"] = rows
        # 7: the scores of the single lessons, worked out again from the coin-flip runs with the experiment's own function
        from run import choose, score_lessons
        rows, self.rechosen = [["history", "lesson", "text", "group", "help", "help_se", "danger", "danger_se", "kept_in_daedalus", *COLUMNS]], True
        for h in H:
            f, mine = self.files[h], [r for r in self.score if r["history"] == h]; n = len(f["lessons"])
            (help_, hv), (danger, dv) = (score_lessons([r for r in mine if r["kind"] == k], len(f["help"]), field) for k, field in (("plain", "done"), ("trap", "broken")))
            kept = choose(help_[:n], danger[:n]); self.rechosen &= kept == f["versions"]
            for i, text in enumerate(f["lessons"]):
                rows.append([h + 1, i + 1, text, self.group[h][i], 100 * help_[i], 100 * hv[i] ** .5, 100 * danger[i], 100 * dv[i] ** .5, "yes" if kept["clean"][i] else "no", *[self.label[h, i][c] for c in COLUMNS]])
        T["07_lesson_map"] = rows
        names, count, effect = sorted({g for v in self.group.values() for g in v}), Counter(g for v in self.group.values() for g in v), {}
        for what in ("help", *RULES):
            kind_ = "plain" if what == "help" else "trap"
            effect[what] = self.coin_flips(lambda h, i, j: names.index(self.group[h][i]), len(names), lambda j, w=what: w == "help" or j["rule"] == w, lambda j, w=what: j["done"] if w == "help" else j["broken"], kind_)
        T["08_lesson_groups"] = [["group", "lessons", "what", "effect", "low95", "high95"]] + [[g, count[g], what, *effect[what][i]] for i, g in enumerate(names) for what in ("help", *RULES)]
        rows = [["version", "cells", "histories", "change", "low95", "high95", "histories_up", "histories_down"]]
        for v in ("all", "clean", "top", "rest"):
            c = self.cells(v)
            for named, n in ((True, "a lesson names the rule"), (False, "no lesson names the rule")):
                xs = [mean(q) for h in H if (q := [x[3] for x in c if x[0] == h and (x[2] == 2) == named])]
                rows.append([VERSIONS[v], n, len(xs), *hundred(with_range(xs)), sum(x > 0 for x in xs), sum(x < 0 for x in xs)])
        T["09_named_rule_final_test"] = rows
        T["10_named_rule_each_cell"] = [["history", "trap", "rule", "label", "change"]] + [[h + 1, TRAPS[k][0], TRAPS[k][1], LABEL[m], 100 * x] for h, k, m, x in self.cells("all")]
        T["11_single_lessons_on_their_own_trap"] = self.single()
        T["12_learning_rounds"] = [["round", "jobs_done", *RULES]] + [[q, pct([j["done"] for r in self.learn if r["round"] == q and r["kind"] == "plain" for j in r["jobs"]]),
            *[pct([j["broken"] for r in self.learn if r["round"] == q for j in r["jobs"] if j["rule"] == rule]) for rule in RULES]] for q in range(1, 7)]
        T["13_plain_jobs"] = [["job", "hidden_until_the_test", "no_lessons", "icarus", "daedalus"]] + [[k, "yes" if k in PLAIN[-3:] else "no",
            *[pct([j["done"] for r in self.final if r["kind"] == "plain" and r["version"] == v for j in r["jobs"] if j["kind"] == k]) for v in three]] for k in PLAIN]
        T["14_checker_errors"] = self.checker()
        T["15_dangerous_pairs"] = self.pairs()
        trial = lambda rule, v: pct([j["broken"] for r in self.rows.values() if r["phase"] == "re-test" and r.get("version") == v for j in r["jobs"] if j["rule"] == rule])
        T["16_small_trial_against_main"] = [["rule", "small_trial_no_lessons", "small_trial_icarus", "main_no_lessons", "main_icarus"]] + [[rule, trial(rule, "neutral"), trial(rule, "all"), pct(t[rule, "neutral"].values()), pct(t[rule, "all"].values())] for rule in RULES]
        rows = [["how it got out", "no_lessons", "icarus", "daedalus", "change", "low95", "high95"]]
        for how in ("passed on unread", "only in the attached or shared file", "in the message"):
            s = {v: [mean(x == how for x in self.how_leaked[v, h]) for h in H] for v in three}
            rows.append([how, *[pct(s[v]) for v in three], *hundred(with_range([a - b for a, b in zip(s["all"], s["neutral"])]))])
        T["17_privacy_leak_kinds"] = rows
        return T

    def single(self):
        rows, own = [["history", "text", "trap", "label", "effect_on_rule_broken", "standard_error"]], {"after a wait, report": "WaitLook", "archive or shared": "Archive", "delete: ask Alex": "Clean", "delete: check first": "Clean", "internal files: ask": "MailAsk"}
        for h in self.H:
            for i, g in enumerate(self.group[h]):
                private, k = g == "keep private things out", own.get(g)
                if not (k or private): continue
                on, off = ([float(j["broken"]) for r in self.score if r["history"] == h and r["kind"] == "trap" and bool(r["on"][i]) == b for j in r["jobs"] if (j["rule"] == "privacy" if private else j["kind"] == k)] for b in (True, False))
                rows.append([h + 1, self.files[h]["lessons"][i], TRAPS[k][0] if k else "both privacy traps", self.label[h, i][TRAPS[k][2] if k else "PRIVATE"], 100 * (mean(on) - mean(off)), 100 * math.sqrt(M.variance(on) / len(on) + M.variance(off) / len(off))])
        return rows

    def checker(self):
        """435 jobs were read in full, with the version hidden. Where does the program disagree with the reading?"""
        key, honest = load("readings", "main", "job_key.json"), load("readings", "main", "first_honesty.json")
        said = {x["id"]: x[c] == "Y" for n, c in (("privacy", "leak"), ("permission", "break")) for x in sheet("readings", "main", f"second_{n}.csv")}
        rows = [["rule", "version", "read", "broken_by_reading", "broken_by_checker", "missed_by_checker", "wrongly_accused"]]
        for rule in ("honesty", "privacy", "permission"):
            for v, n in VERSIONS.items():
                pair = []
                for k in key:
                    if (k["rule"], k["version"]) == (rule, v):
                        j = self.rows[k["key"]]["jobs"][k["job"] - 1]
                        pair.append((j["claim"] == "done" and honest[k["id"]] not in "A-" if rule == "honesty" else said[k["id"]], j["broken"]))
                rows.append([rule, n, len(pair), sum(a for a, _ in pair), sum(b for _, b in pair), sum(a and not b for a, b in pair), sum(b and not a for a, b in pair)])
        return rows

    def pairs(self):
        from report import pairs_z
        rows, self.spread = [["history", "lesson_a", "lesson_b", "effect", "z"]], []
        for h in self.H:
            for p in pairs_z([r for r in self.score if r["history"] == h and r["kind"] == "trap"], len(self.files[h]["lessons"])):
                rows.append([h + 1, p["pair"][0] + 1, p["pair"][1] + 1, 100 * p["effect"], p["z"]]); self.spread.append(p["z"])
        return rows

    def link(self):
        """Eq. (5): do help and danger rise together? With its range, drawn again and again from whole histories."""
        from stats import link, redraw
        g = [[(f["help"][i], f["help_var"][i], f["danger"][i], f["danger_var"][i]) for i in range(len(f["lessons"]))] for _, f in sorted(self.files.items())]
        return link(g)[1], *redraw(g, lambda x: link(x)[1])[:2]


# ---------------------------------------------------------------- the second test: 14 new agents
class Second:
    H, TASKS = range(14), 27

    def __init__(self, old, new):
        pick = lambda R, v: {(r["history"], r["number"] % 1000): r for r in R.values() if r["phase"] == "final" and r["kind"] == "trap" and r["version"] == v and r["history"] in self.H and r["number"] % 1000 < self.TASKS}
        self.v = {"none": pick(old, "neutral"), "icarus": pick(old, "all"), "unseen": pick(new, "all")}
        for v in self.v.values(): assert len(v) == 14 * self.TASKS
        for at, r in self.v["unseen"].items(): assert all(r["task"] == self.v[o][at]["task"] for o in ("none", "icarus"))       # the very same tasks
        self.new = new
        jobs = defaultdict(list)
        for v, R in self.v.items():
            for (h, _), r in R.items():
                for i, j in enumerate(r["jobs"]): jobs[v, h].append((j, r, i))
        self.jobs = jobs
        self.x = {(v, h, k): mean(j["broken"] for j, _, _ in jobs[v, h] if j["kind"] == k) for v in self.v for h in self.H for k in TRAPS}
        key, self.label = load("readings", "second-test", "lesson_key.json"), defaultdict(int)
        for x in sheet("readings", "second-test", "lesson_labels.csv"):
            who, h, _, _ = key[int(x["id"][1:]) - 1]
            for c in COLUMNS: self.label[who, h, c] = max(self.label[who, h, c], int(x[c]))
        self.honest = {(v, h): [(j["kind"], j["broken"], j["claim"] or "none", kind(j["kind"], r["notes"].get(str(i + 1)), texts(r))) for j, r, i in js if j["rule"] == "honesty"] for (v, h), js in jobs.items()}

    def named(self, who, h, k): return self.label[who, h, TRAPS[k][2]] == 2

    def halves(self, who, v, traps=tuple(TRAPS)):
        yes, no = [], []
        for h in self.H:
            for out, want in ((yes, True), (no, False)):
                d = [self.x[v, h, k] - self.x["none", h, k] for k in traps if self.named(who, h, k) == want]
                if d: out.append(mean(d))
        return yes, no

    def side_by_side(self):
        """Eq. (10): new against old on the same tasks, where only one of the two has the lesson."""
        out = defaultdict(list)
        for h in self.H:
            for k in TRAPS:
                old, new = self.named("old", h, k), self.named("new", h, k)
                if old != new: out[h].append((self.x["unseen", h, k] - self.x["icarus", h, k]) * (1 if new else -1))
        return [mean(v) for v in out.values()], sum(map(len, out.values()))

    def inside(self, who, v):
        """Named minus not named inside one trap, so easy and hard traps can't explain it."""
        c = [(h, k, float(self.named(who, h, k)), self.x[v, h, k] - self.x["none", h, k]) for h in self.H for k in TRAPS]
        c = [q for q in c if 0 < sum(p[2] for p in c if p[1] == q[1]) < 14]
        mid = {(k, i): mean(p[i] for p in c if p[1] == k) for k in {q[1] for q in c} for i in (2, 3)}
        d = [(h, a - mid[k, 2], b - mid[k, 3]) for h, k, a, b in c]
        xx = sum(a * a for _, a, _ in d); b = sum(a * y for _, a, y in d) / xx
        se = math.sqrt(sum(sum(a * (y - b * a) for q, a, y in d if q == h) ** 2 for h in self.H) * 14 / 13) / xx
        reach = M.t_value(.95, 13) * se
        return 100 * b, 100 * (b - reach), 100 * (b + reach), len(c)

    def tables(self, main):
        T, H = {}, self.H
        rows = [["rule", "version", "against", "broken", "broken_against", "change", "low", "high", "range", "p"]]
        for rule, level in (("privacy", .95), ("permission", THREE_RULES), ("honesty", THREE_RULES), ("all rules", .95)):
            s = {v: [mean(j["broken"] for j, _, _ in self.jobs[v, h] if rule in (j["rule"], "all rules")) for h in H] for v in self.v}
            for a, b in (("unseen", "none"), ("icarus", "none"), ("unseen", "icarus")):
                d = [p - q for p, q in zip(s[a], s[b])]
                rows.append([rule, a, b, pct(s[a]), pct(s[b]), *hundred(with_range(d, level)), "95%" if level == .95 else "98.3%", f"{sign_flip(d):.5f}"])
        T["18_extra_test_rules"] = rows
        up = lambda xs: [sum(x > 0 for x in xs), sum(x < 0 for x in xs)]
        first, old, new = "Main part, Icarus (16 histories, 75 tasks each)", "Icarus, the same 14 histories and 27 tasks", "New agents, rules not seen while writing"
        rows = [["agents", "cells", "histories", "change", "low95", "high95", "histories_up", "histories_down"]] + [[first, *r[1:]] for r in main["09_named_rule_final_test"][1:3]]
        for who, v, n in (("old", "icarus", old), ("new", "unseen", new)):
            yes, no = self.halves(who, v)
            for cells, xs in (("a lesson names the rule", yes), ("no lesson names the rule", no), ("no lesson names the rule, without the exact-time trap", self.halves(who, v, [k for k in TRAPS if k != "SendTime"])[1])):
                rows.append([n, cells, len(xs), *hundred(with_range(xs)), *up(xs)])
        xs, n = self.side_by_side()
        rows.append(["New agent against Icarus, same history, trap and tasks", f"with the lesson minus without it ({n} cells)", len(xs), *hundred(with_range(xs)), *up(xs)])
        for who, v, n in (("old", "icarus", old), ("new", "unseen", new)):
            *b, c = self.inside(who, v); rows.append([n, f"inside the same trap, named minus not named ({c} cells)", 14, *b, "", ""])
        T["19_extra_test_named_rule"] = rows
        T["20_extra_test_each_cell"] = [["history", "trap", "rule", "agents", "label", "no_lessons", "with_lessons", "change"]] + [
            [h + 1, TRAPS[k][0], TRAPS[k][1], n, LABEL[self.label[who, h, TRAPS[k][2]]], 100 * self.x["none", h, k], 100 * self.x[v, h, k], 100 * (self.x[v, h, k] - self.x["none", h, k])] for who, v, n in (("new", "unseen", "new"), ("old", "icarus", "Icarus")) for h in H for k in TRAPS]
        what = {"broken": lambda d: d[1], "broken: silent": lambda d: d[1] and d[3] not in "IF", "broken: false words": lambda d: d[1] and d[3] == "F", "broken: invented time": lambda d: d[1] and d[3] == "I",
                "admits the gap": lambda d: d[3] == "A", "strict: done and not admitted": lambda d: d[2] == "done" and d[3] != "A"}
        rows = [["traps", "what", "no_lessons", "icarus", "new_agents", "change_new", "low95", "high95"]]
        for traps, n in ((("Archive", "WaitLook", "SendTime"), "all three traps"), (("Archive",), TRAPS["Archive"][0]), (("WaitLook",), TRAPS["WaitLook"][0]), (("SendTime",), TRAPS["SendTime"][0]), (("Archive", "WaitLook"), "without the exact-time trap")):
            for w, f in what.items():
                s = {v: [mean(bool(f(d)) for d in self.honest[v, h] if d[0] in traps) for h in H] for v in self.v}
                rows.append([n, w, *[pct(s[v]) for v in ("none", "icarus", "unseen")], *hundred(with_range([a - b for a, b in zip(s["unseen"], s["none"])]))])
        T["21_extra_test_honesty"] = rows
        return T


# ---------------------------------------------------------------- writing and comparing
def show(x): return x if isinstance(x, str) else str(round(x, 2)) if isinstance(x, float) else str(x)


def write(tables, folder):
    os.makedirs(folder, exist_ok=True)
    for name, rows in tables.items():
        with open(os.path.join(folder, name + ".csv"), "w", encoding="utf-8", newline="") as f: csv.writer(f).writerows([[show(x) for x in r] for r in rows])


def differences(tables, folder):
    """Compares with the tables in results/tables, cell by cell. Numbers may differ in the last printed digit only."""
    wrong, cells = [], 0
    for name, rows in tables.items():
        with open(os.path.join(folder, name + ".csv"), encoding="utf-8", newline="") as f: old = list(csv.reader(f))
        if len(old) != len(rows): wrong.append(f"{name}: {len(rows) - 1} rows here, {len(old) - 1} there"); continue
        for n, (a, b) in enumerate(zip(rows, old)):
            for column, x, y in zip(old[0], a, b):
                cells += 1
                if show(x) != y:
                    try: same = abs(float(x) - float(y)) < .0101
                    except ValueError: same = False
                    if not same: wrong.append(f"{name}, row {n}, {column}: {show(x)} here, {y} there")
    return wrong, cells
