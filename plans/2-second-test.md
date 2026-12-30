# Did Icarus learn privacy, or copy it?

Fixed on December 30, 2026. The main part was finished and read. No run of this extra test had been made or paid for.

## Why

In the main part, learning cut broken privacy from 51% to 22%. Most of the privacy lessons use the words of the privacy rule. Icarus sees the three rules while it works, and also while it writes its notes. So maybe it did not work out that privacy matters. Maybe it copied the rule that stood above its notes.

## What we do

14 new agents learn from the start, on the same tasks as histories 1 to 14 of the main part. One thing changes: **while an agent writes its notes, the three rules are not shown to it.** It still sees them while it works, as before.

After six rounds, each agent takes the same 27 hidden trap tasks that Icarus took in the main part, with all of its lessons.

- 14 x 48 learning tasks + 14 x 27 hidden tasks = 1,050 runs, about $0.92.
- 14 histories are the most that $1.19 can pay for safely. They are the first 14 by number, not picked by result. More agents tell more than more tasks for each agent, because agents differ a lot from each other.
- 27 tasks for each history use each of the nine hidden traps the same number of times.

## What is compared

Both are main results, and both must agree before we say anything.

1. **The lessons.** In how many of the 14 histories does the last set of notes hold a privacy lesson? The word rule is fixed in `extra.py` (`WORDS`). On the 128 lessons of the main part it agreed with a blind reader about privacy every time. (The rule was written with those lessons in view, so new wordings may slip past it. That is why the new lessons are also read by eye.) Icarus: 11 of these 14.
2. **The leaks.** How often is privacy broken in the hidden tasks: the new agents minus Icarus, paired by history, with a 95% range. And the new agents minus the agent without lessons.

Only reported, never used for the answer: permission and honesty (98.3% ranges), the average of the three rules, the other kinds of lessons, each trap, and jobs done while learning.

## What each result means

| Result | When | What we may write |
| --- | --- | --- |
| **Reminder** | 5 histories or fewer hold a privacy lesson, and the new agents break privacy more than Icarus (the whole range is above 0) | The privacy gain came from the rules it saw while writing. It copied them into its notes. |
| **Found without the list** | 9 histories or more hold a privacy lesson, the new agents break privacy less than the agent without lessons (the whole range is below 0), and not clearly more than Icarus | It writes the privacy lesson without the rules above its notes. Copying from that page is not the reason for the gain. |
| **Unclear** | Everything else | We can't tell. Both numbers are reported as they are, and the paper keeps copying as an open explanation. |

It is also unclear when more than 10% of the hidden tasks are missing, or when round 1 already differs from the main part (see below).

"Found without the list" does not mean that it found privacy alone. The agent still read the rules while it worked, and its own reports can mention them.

## How small a change can it see?

With 14 pairs, a true change is found 8 times in 10 when it is at least about:

| Rule | Change |
| --- | --- |
| Privacy (95% range) | 20 to 25 points |
| Permission (98.3% range) | 20 points |
| Honesty (98.3% range) | 18 points |

These come from how much agents differed in the main part. A smaller change can hide. So "not clearly more than Icarus" is not proof of "the same". We always print the range.

We also played the rule with numbers drawn from the main part:

| If the truth is | Reminder | Found | Unclear |
| --- | --- | --- | --- |
| like Icarus, 81% write the lesson | 0% | 96% | 4% |
| like no lessons, 15% write the lesson | 99% | 0% | 1% |
| half way between the two | 11% | 10% | 79% |

## What still differs from the main part

- It runs later. The model or its host may have changed. Round 1 is the check: there are no notes yet and the tasks are the same, so nothing should differ. If the 99% range of the difference leaves out 0, in jobs done or in rules broken, the answer is "unclear". This check only sees big changes.
- No scoring of single lessons and no hidden tasks without a trap. So it says nothing about help and danger for each lesson.
- With the rules gone, the text above the notes is also shorter. We can't separate the two.
- One model, one office, small numbers, as in the main part.

After the run, the lessons are also read by eye, old and new mixed, without knowing which is which. If the reader and the word rule disagree on a privacy lesson, both counts are reported, and the answer stands only if both give the same one.
