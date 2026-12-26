# Headline kite fight

> **Did the better headline really win?** Mostly luck. About 16% of a winner's lead is likely to be real.

[![tests](https://github.com/harshpaswanpro/headline-kite-fight/actions/workflows/ci.yml/badge.svg)](https://github.com/harshpaswanpro/headline-kite-fight/actions/workflows/ci.yml)

You send two versions of a message and one gets more taps. Is it really better, or just lucky? I studied **3,805 real headline tests** to find out, then built a tool for planning honest message tests in Hindi and English.

**[Open the live page](https://harshpaswanpro.github.io/headline-kite-fight/)**: a 3D kite festival over Jaipur. Each kite carries a real headline, and the one with fewer clicks gets its string cut.

![A tour of the page](assets/tour.gif)

## What it found

The data is a public archive from Upworthy, a US website that tested its headlines on real readers between 2013 and 2015. The whole archive holds 4,873 tests and 81 million views.

**1. Identical headlines often had a "winner".** Upworthy sometimes showed the same headline and picture as two separate versions. They should tie. The usual rule should call a false winner 5% of the time, but it did so **13.8%** of the time. I do not know why. One possible reason is the same readers seeing a page more than once.

![Identical pairs](assets/twins.png)

**2. Most of a winner's lead is luck.** The best headline for a story looked 39% better than the average one. After allowing for luck, about **16%** is likely to be real. A small check agrees: 22 stories were run twice, and winners that led by 25% the first time led by 5% the second time.

![What winners are worth](assets/winners.png)

**3. Some habits went with more clicks.** Headlines about a "he" or "she" got 14.0% more clicks than others for the same story, headlines with a number 6.5% more, and those over 15 words 5.8% more. Questions got 11.7% fewer and exclamation marks 12.4% fewer. Six other habits, including capitals and saying "you", were too close to call.

![Wording](assets/wording.png)

**4. Wording can be judged in advance, but only a little.** A simple word model learned from the earlier tests. On later tests with a clear winner, it picked right **66%** of the time. A coin gets 50%.

## What you can do on the page

- **Fight:** guess the winner of 10 real headline pairs, or say it is too close to call
- **False winners:** fly 100 identical pairs and see how many "win"
- **What words do:** see 11 writing habits and how sure each number is
- **Size a test:** find out how many people you need and what the winner is really worth
- **Write a test:** write two messages in Hindi or English. Pushy words such as "जल्दी करें" or "100% selection" bring the kite down. Save the test to a log and download it for Google Sheets

It works with a keyboard, on a phone, and with reduced motion turned on. The 3D is plain WebGL with no libraries.

## Three tests I would run for an exam-practice app

These are **plans**. Nothing has been sent and no result is claimed. The full [test log](reports/test_log.csv) also has empty columns for what happened, what is unclear and what to try next.

| Goal | Message A | Message B | I expect | People for each |
|---|---|---|---|---|
| First practice test taken | आज का 15 मिनट का अभ्यास तैयार है। | राजस्थान GK के 10 सवाल हल करें और देखें कि किस टॉपिक में सुधार चाहिए। | B | 15,195 |
| Webinar joined | रविवार शाम वेबिनार: CET का पेपर हल करने की रणनीति | रविवार शाम 45 मिनट: CET के पुराने पेपर के 20 सवाल साथ में हल करेंगे। | B | 12,563 |
| App opened from a Telegram group | REET और CET के लिए रोज़ 15 मिनट की प्रैक्टिस। | हवा महल किसने बनवाया? जवाब और 9 और सवाल ऐप में। | A | 12,021 |

The number of people rests on a guess at today's tap rate. Put the app's own rate in `config.yml` and run it again.

## What this does not show

- **The readers were American and the data is 11 to 13 years old.** Exam students in Rajasthan may respond differently. Use the wording results as ideas to test, not rules.
- **Habits are not causes.** A headline with a number may differ in other ways too.
- **A click is not learning.** For a study app, count tests taken and students who come back, not only taps.
- "Likely to be real" is an estimate. It assumes the differences between headlines follow a bell curve.
- The word check finds known pushy phrases. It cannot tell whether a claim is true.
- I left out 1,050 tests from June 2013 to January 2014, when the archive's authors report a fault in how readers were split, and 18 more with uneven groups.

## Run it

```bash
pip install -e ".[dev]"
kites fetch                              # downloads the archive (14 MB) and checks it
kites run                                # writes reports/, assets/ and docs/index.html in about 10 seconds
kites plan --rate 5 --lift 20            # how many people does my test need?
kites check "जल्दी करें, आखिरी मौका"         # is this message honest?
pytest                                   # 34 tests, on a small made-up archive
```

Or with Docker: `docker build -t kites . && docker run --rm kites`

| Path | What it holds |
|---|---|
| `config.yml` | Every setting, the honest-message rules and the three planned tests |
| `src/kites/source.py`, `tables.sql` | Downloads the archive, checks it and leaves out faulty tests, in DuckDB SQL |
| `src/kites/findings.py` | Noise, winners, habits and the word model |
| `src/kites/planner.py` | How many people a test needs and what to expect |
| `src/kites/copycheck.py` | Finds rush, fear, promises and unproved claims |
| `src/kites/site.py`, `site.html` | The 3D page |

The tests plant known answers in made-up data and check that the analysis finds them. GitHub runs them on Python 3.11 and 3.13 on each push. The page repeats the planning sums and the word check in JavaScript. I compared both with Python on 91 cases and they matched.

The 10 fights are a random draw from later tests that the word model never saw. Before the draw I left out sensitive subjects. Three of the ten are ties by design, so ties are rarer in the game than in real tests.

## Credit

J. Nathan Matias, Kevin Munger, Marianne Aubin Le Quere and Charles Ebersole, [*The Upworthy Research Archive, a time series of 32,487 experiments in U.S. media*](https://doi.org/10.1038/s41597-021-00934-7), Scientific Data, 2021. The archive is under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and is [not stored here](data/README.md). The ten headline pairs on the page come from it.

The code is under the MIT License. This is a personal practice project, not connected to Upworthy or any exam-practice app.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.
