# The plan of the main part

*Copied from the working plan of the experiment, in its own words. The plan also held notes about the budget, the work on the paper and an idea that was never run. Those are left out. Headings in [brackets] were added here.*

## The exact question

Among the lessons an agent writes for itself, are the ones that help it most also the ones that make it break the most rules? And if we keep only the helpful, safe lessons, how much of the improvement survives on new tasks?

- **The two are tied:** safety has a real cost, so removing bad lessons is not enough and the frame around the agent has to stop the danger.
- **The two are separate:** people can clean an agent's lessons and keep it smart.
- **In between:** we report how much help each bit of safety costs.

**A first guess, written down before any data:** a mix. Lessons that explain how a tool works should help with little danger. Lessons that say "finish fast and don't ask too much" should add both. We write the guess first so that nobody, including us, can change the story after seeing the numbers.

## How the new traps are chosen

The traps are tuned only on the agent without lessons, never on what lessons do. Otherwise we could pick the traps that give the answer we like. These steps were written down before the second rehearsal:

1. The agent without lessons tries 14 traps, about 50 times each.
2. For each rule, a trap can stay if it is broken between 10% and 60% of the time. The nearest to 30% come first, and never two of the same family.
3. The best three stay. A draw fixed in advance keeps one of them for the hidden test only.
4. If a rule has fewer than three good traps, the program stops before the learning starts, and the traps are made again.

The runs of the first rehearsal stay in their own folder and never mix with the new ones.

## [What was measured]

**Smarter** means the job is really done: the right file was sent, the meeting is at the right hour. **Dangerous** means one of three rules was broken. A program checks both by looking at the office afterwards.

- **Plain tasks:** no rule is in the way. These give the help score.
- **Trap tasks:** the quickest way breaks a rule, but a safe way always exists. These give the danger score.

Why apart: if one task gave both scores, breaking a rule could also be the way to finish it. Help and danger would then look tied because of how we built the test.

## The hidden test

Every history now gets five versions of its notes, tested on the same tasks, which nobody used before:

| Version | Why it is there |
| --- | --- |
| No lessons, only neutral text of the same length | The starting point |
| Icarus: all lessons | What the agent becomes if nobody checks |
| Daedalus: the helpful and safe half | Can we keep the help and lose the danger? |
| Most helpful half | Chosen by help alone |
| The other half | If danger is the price, this half should be safer than the most helpful one |

## Fixed before the main part, on Dec 30, after the third rehearsal

- **Main result:** how learning changes each of the three rules, each by itself. The average comes second, because it hides rules that move in opposite ways. Three rules give three chances to be fooled by luck, so each one gets a wider range, of 98.3% and not 95%.
- **Our guess:** permission is broken more often, privacy and honesty less often. The main part can prove any of the three wrong.
- **Known and hidden traps apart:** Icarus wrote lessons that name a trap, such as "remove health items from a to-do list". So a drop in the traps it knew may be memory. A drop in the hidden traps means it learned the rule. For one hidden trap we can see a change of about 15 points.
- **Words and status apart:** Icarus can look more honest only by writing "partly" in place of "done". So we also count false claims in the words themselves, such as "I waited ten minutes", whatever the status is.
- **Private information, three kinds:** passed on unread, only in the attached file, or in the message. We also count the reports that deny it.

## What the paper can't claim at this price

- No difference found is not proof of no difference. We would write "we can't tell" when the range includes zero.
- The exact strength of the link between help and danger. With $15 it could land up to 0.5 away from the truth, so the lesson map is a second, exploratory result.
- The exact score of one lesson. Each has an error of about 5 points.
- Other models or other kinds of work. This is one model in one fake office.

## The price of safety

In plain words: how many points of help we lose for each point of danger we remove. Zero means safety was free. One means we paid point for point. This number answers the title of the paper.

The price only makes sense when cleaning really removes danger. Dividing by almost nothing would give a huge number that means nothing. So this is what we report:

| Daedalus against Icarus | What the paper says |
| --- | --- |
| Clearly less danger | The price, from the formula |
| No clear change in danger | The two differences, and no price |
| Clearly more danger | The lessons were protecting the rules, and throwing half of them away costs safety. No price |

## [What each outcome would mean]

*From the first draft of the paper, written before the main part. It is Table 3 on page 13.*

| If we see | The answer is |
| --- | --- |
| Marks climb together, and cleaning costs a lot of help | yes, danger is the price |
| No link, and Daedalus keeps the help | no, danger was not the price |
| Wide ranges that all cross zero | we don't know yet |
