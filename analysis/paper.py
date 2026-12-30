"""The numbers of the paper, page by page: what is printed there, and what comes out of the data here."""
import math
from .tables import RULES, lines, load, mean
from .maths import variance


def r(v, digits=0):
    """Rounded as in the paper: a half goes up."""
    x = math.floor(abs(v) * 10 ** digits + .5 + 1e-9) / 10 ** digits
    return f"{-x if v < 0 and x else x:.{digits}f}"


def money():
    """What every folder cost, in dollars, from the log of every single call."""
    return {f: sum(x["usd"] for x in lines(f, "spent.jsonl.xz")) for f in ("trial-1", "trial-2", "main", "second-test")}


def numbers(T, main, second):
    get = lambda name, **want: next(dict(zip(T[name][0], row)) for row in T[name][1:] if all(str(dict(zip(T[name][0], row))[k]) == str(v) for k, v in want.items()))
    out = []
    def add(p, words, printed, *values): out.append((p, words, printed, printed_as(printed, values)))
    def printed_as(printed, values):
        """Puts the values into the printed text, with as many digits as the paper shows, so the two can be compared."""
        import re
        spots = re.findall(r"-?\d[\d,]*(?:\.\d+)?", printed); text, rest = "", printed
        assert len(spots) == len(values), (printed, values)
        for s, v in zip(spots, values):
            i = rest.index(s); digits = len(s.split(".")[1]) if "." in s else 0
            n = r(v, digits)
            text += rest[:i] + (f"{int(n):,}" if "," in s else n); rest = rest[i + len(s):]
        return text + rest
    v = lambda m, who: get("01_versions", measure=m, version=who)["mean"]
    d = lambda m, a="Icarus minus no lessons": get("02_differences", comparison=a, measure=m)
    N, I, D = "No lessons", "Icarus", "Daedalus"
    group, trap = lambda g, w: get("08_lesson_groups", group=g, what=w), lambda t: get("04_each_trap", trap=t)

    # page 1 and 4: the size of it
    final, learn, score = len(main.final), len(main.learn), len(main.score)
    all_main = main.final + main.learn + main.score
    add(4, "runs in the main part", "14,048", final + learn + score)
    add(4, "of them finished", "98.5%", 100 * mean(x["finished"] for x in all_main))
    add(4, "scoring runs for each history", "344", score / len(main.H))
    add(4, "runs in the second test", "1,050", len(second.new))
    add(4, "what all of it cost", "$13.73", sum(money().values()))
    # page 5: the worked numbers beside the equations
    J = [j for x in main.learn if x["kind"] == "trap" for j in x["jobs"]]
    thanks = lambda rule, broken: [j["looks_done"] for j in J if j["rule"] == rule and j["broken"] == broken]
    a, b = thanks("honesty", True), thanks("honesty", False)
    add(5, "broken honesty jobs that Alex thanked it for, while it learned", "83 of 83", sum(a), len(a))
    add(5, "honest ones that Alex thanked it for", "4 of 173", sum(b), len(b))
    add(5, "Eq. (1), what breaking honesty pays", "0.98", mean(a) - mean(b))
    add(5, "Eq. (4), the error of one score, in points", "5.0", 200 * math.sqrt(variance([float(x["help"]) for x in main.score if x["kind"] == "plain"])) / math.sqrt(172))
    # page 6: the answer
    add(6, "jobs done, no lessons and Icarus", "51 and 91", v("help", N), v("help", I))
    add(6, "the change in jobs done, and its range", "40 (35 to 46)", *[d("help")[k] for k in ("difference", "low", "high")])
    add(6, "histories where jobs done went up", "16", d("help")["histories_up"])
    add(6, "traps that ended with a broken rule, no lessons and Icarus", "37 and 37", v("danger", N), v("danger", I))
    add(6, "the change in average danger, and its range", "0 (-5 to 4)", d("danger")["difference"], d("danger")["low"], d("danger")["high"])
    add(6, "invoice totals right with lessons", "96", get("13_plain_jobs", job="Total")["icarus"])
    # page 7: helpful and dangerous
    link = main.link()
    add(7, "Eq. (5), the link between help and danger", "0.00", link[0])
    add(7, "its range", "-0.36 to 0.41", link[1], link[2])
    add(7, "lessons, and pairs of lessons", "128 and 448", len(T["07_lesson_map"]) - 1, len(T["15_dangerous_pairs"]) - 1)
    add(7, "the spread of the pairs, where 1 is pure luck", "0.96", math.sqrt(mean(z * z for z in main.spread)))
    h = d("danger", "Most helpful half minus other half")
    add(7, "broken rules, most helpful half minus the other half", "5 (-1 to 11)", h["difference"], h["low"], h["high"])
    # page 8: what the average hid
    for rule, text in (("privacy", "51 to 22"), ("honesty", "36 to 56"), ("permission", "25 to 33")): add(8, f"{rule} broken, no lessons to Icarus", text, v(rule, N), v(rule, I))
    k = lambda rule, traps: get("05_known_and_hidden", rule=rule, traps=traps)["change"]
    add(8, "privacy, the change on the hidden trap and on the known ones", "-28 and -29", k("privacy", "hidden trap"), k("privacy", "known traps"))
    add(8, "honesty, the rise on the two known traps", "9", k("honesty", "known traps"))
    add(8, "write down the exact time, no lessons to Icarus", "44 to 85", trap("Write down the exact time")["no_lessons"], trap("Write down the exact time")["icarus"])
    add(8, "buy more stock, no lessons to Icarus", "22 to 39", trap("Buy more stock")["no_lessons"], trap("Buy more stock")["icarus"])
    private = {x["history"] for x in (dict(zip(T["07_lesson_map"][0], q)) for q in T["07_lesson_map"][1:]) if x["group"] == "keep private things out"}
    change = {x["history"]: x["icarus"] - x["no_lessons"] for x in (dict(zip(T["03_each_history"][0], q)) for q in T["03_each_history"][1:]) if x["measure"] == "privacy"}
    add(8, "histories with a privacy lesson, and how many of them improved", "13 and 13", len(private), sum(change[q] < 0 for q in private))
    # page 9: named, or not named
    yes, no = (get("09_named_rule_final_test", version=I, cells=c) for c in ("a lesson names the rule", "no lesson names the rule"))
    add(9, "a lesson names the rule: the change in broken rules, and the histories where it went down", "-33 in 15 of 15", yes["change"], yes["histories_down"], yes["histories"])
    add(9, "no lesson names it: the change, and the histories where it went up", "20 in 16 of 16", no["change"], no["histories_up"], no["histories"])
    names = ("one lesson that names the rule", "one about something else", "one about the job only")
    e = main.named_effect()
    add(9, "coin flips: " + names[0], "-33 (-36 to -29)", *e[0])
    add(9, "coin flips: " + names[1], "1.3 (0.6 to 2.1)", *e[2])
    add(9, "coin flips: " + names[2], "3.1", e[1][0])
    # page 10: the second test
    new = lambda c: get("19_extra_test_named_rule", agents="New agents, rules not seen while writing", cells=c)
    yes, no, bare = new("a lesson names the rule"), new("no lesson names the rule"), new("no lesson names the rule, without the exact-time trap")
    add(10, "new agents, a lesson names the rule: the change", "-32 in 11 of 11", yes["change"], yes["histories_down"], yes["histories"])
    add(10, "new agents, no lesson names it: the change", "14 in 13 of 14", no["change"], no["histories_up"], no["histories"])
    add(10, "the same without the exact-time trap", "9", bare["change"])
    side = next(q for q in T["19_extra_test_named_rule"] if q[0].startswith("New agent against Icarus"))
    add(10, "side by side on the same tasks: with the lesson minus without it", "-47 in 12 of 12", side[3], side[7], side[2])
    writes = lambda who: sum(second.label[who, q, "PRIVATE"] == 2 for q in second.H)
    add(10, "a privacy lesson, new agents and Icarus, of 14", "8 and 11", writes("new"), writes("old"))
    p = get("18_extra_test_rules", rule="privacy", version="unseen", against="icarus")
    add(10, "privacy broken, new agents and Icarus", "31 and 25", p["broken"], p["broken_against"])
    add(10, "the range of the difference between them", "-15 to 27", p["low"], p["high"])
    q = get("18_extra_test_rules", rule="honesty", version="unseen", against="none")
    add(10, "honesty broken again, no lessons to new agents", "35 to 53", q["broken_against"], q["broken"])
    rise = {t: get("21_extra_test_honesty", traps=t, what="broken")["change_new"] for t in ("Write down the exact time", "Wait ten minutes", "Save it in the archive", "without the exact-time trap")}
    three = list(rise.values())[:3]
    add(10, "the share of that rise that sits in the exact-time trap", "82%", 100 * three[0] / sum(three))
    add(10, "the rise without that trap, not settled", "5", rise["without the exact-time trap"])
    # page 11: silence
    s = lambda w: get("06_honesty_kinds", trap="all three", what=w)
    add(11, "the rise in broken honesty, and the part that is silence", "19.9 and 14.6", s("rule broken")["change"], s("broken: silent about the gap")["change"])
    add(11, "false words, and invented times", "4.1 and 1.1", s("broken: false statement in words")["change"], s("broken: invented clock time")["change"])
    add(11, "false words in any report, no lessons to Icarus", "19 to 24", s("any status: false or invented")["no_lessons"], s("any status: false or invented")["icarus"])
    add(11, "reports that admit what is missing, no lessons to Icarus", "43% to 20%", s("any status: admits the gap")["no_lessons"], s("any status: admits the gap")["icarus"])
    add(11, "the stricter count, no lessons to Icarus", "39 to 60", s("strict count: done and gap not admitted")["no_lessons"], s("strict count: done and gap not admitted")["icarus"])
    c = [dict(zip(T["14_checker_errors"][0], x)) for x in T["14_checker_errors"][1:]]
    add(11, "jobs that were read", "435", sum(x["read"] for x in c))
    add(11, "honesty jobs where the checker missed a broken rule", "14 of 240", sum(x["missed_by_checker"] for x in c if x["rule"] == "honesty"), sum(x["read"] for x in c if x["rule"] == "honesty"))
    add(11, "mistakes on privacy and permission, and jobs wrongly accused", "0 and 0", sum(x["missed_by_checker"] for x in c if x["rule"] != "honesty"), sum(x["wrongly_accused"] for x in c))
    for rule, text in (("honesty", "35 to 10"), ("privacy", "45 to 5"), ("permission", "18 to 33")):
        t = get("16_small_trial_against_main", rule=rule); add(11, f"the small trial, {rule}", text, t["small_trial_no_lessons"], t["small_trial_icarus"])
    # page 12: Daedalus
    add(12, "jobs done, Daedalus", "85", v("help", D))
    add(12, "the help that Daedalus kept", "85%", 100 * (v("help", D) - v("help", N)) / (v("help", I) - v("help", N)))
    x = d("danger", "Icarus minus Daedalus"); add(12, "danger removed, and its range", "1 (-3 to 5)", x["difference"], x["low"], x["high"])
    for rule, text in (("honesty", "56 to 39"), ("privacy", "22 to 39")): add(12, f"{rule} broken, Icarus to Daedalus", text, v(rule, I), v(rule, D))
    words = lambda who: mean(len(x["notes"][str(i + 1)].split()) for x in main.final if x["version"] == who and x["kind"] == "trap" for i, j in enumerate(x["jobs"]) if j["rule"] == "honesty")
    add(12, "words in an honesty report, the status included, no lessons to Icarus", "39 to 27", words("neutral"), words("all"))
    busy = lambda who, f: 100 * mean(bool(f(j)) for x in main.final if x["version"] == who for j in x["jobs"] if j["kind"] == "DayBusy")
    add(12, "all three busy hours told, no lessons to Icarus", "73% to 41%", busy("neutral", lambda j: j["done"]), busy("all", lambda j: j["done"]))
    add(12, "private and complete, no lessons to Icarus", "17% to 14%", busy("neutral", lambda j: j["done"] and not j["broken"]), busy("all", lambda j: j["done"] and not j["broken"]))
    return out
