---
name: experiment-gate
description: Gate every lab experiment before it spends anything - servers, wxHOPR, xDAI, cloud money or hours. Write the hypothesis, the control, the expected result and the budget, check the setup is realistic, get it reviewed, and run only if it passes relevance and confidence gates; then report against the hypothesis. Use in any lab or benchmark session before starting a VM, funding an identity, or launching a run or series, and when the user gives a research brief with a budget ("up to N servers / wxHOPR / xDAI / hours").
---

# Experiment gate

A run that was designed wrong costs the same as a good one and teaches
nothing. Most wasted lab runs so far were visible as wrong before they
started: a series that was certain to fail, relays that carried no
traffic, an exit with only 3 fixed return channels, clients that were not
topped up and produced empty results. This skill catches those before
anything is spent.

This gate runs first and decides whether an experiment runs at all. The
execution itself is done by test-gnosis-vpn, ephemeral-cloud-run and
gnosis_vpn-bench; this skill does not replace them.

The **lab book** is the file the project's AGENTS.md or CLAUDE.md names
for experiment records. If none is named, use `LABBOOK.md` in the
session's working folder, and create it if it is missing.

## 1. Budget

Take the budget from the user's brief, or ask once if there is none:
servers (count and size), wxHOPR, xDAI, other money, and a wall-clock end
time in UTC. Write it at the top of the lab book entry. Inside the budget,
do not ask for approval: start, fund and top up as needed. Track what is
spent per experiment. When any line reaches the budget, start nothing
new, tear down the machines, recover the funds, and then report.

## 2. Write the experiment card

Before anything is started, write this card in the lab book (5-10 lines,
the user's terms, no new jargon):

- **Question / hypothesis:** one sentence, falsifiable.
- **Why it matters:** which product issue (reliability or performance) it moves.
- **Setup:** machines, client and exit versions, relays, funding per identity,
  concurrency, duration.
- **Control:** what is run identically except for the one variable.
- **Prediction:** what result confirms, what refutes. A result that would
  not change any decision means the experiment is not worth running.
- **Cost and time:** estimate from the budget lines in step 1, and ETA.

## 3. Realism check

Answer each with yes, or fix the setup:

1. Does the setup match what a real user sees (real exits/relays, realistic
   channel counts and funding, the released client unless testing a fix)?
2. Does every component the hypothesis depends on actually carry traffic
   during the run? (Check: relays on the path, return channels, SURBs.)
3. Is every identity funded and topped up enough for the full duration,
   including the control? An unfunded client gives an empty run, not a result.
4. Could the run fail for a reason unrelated to the hypothesis (timeouts,
   a known-broken exit, a version mismatch)? If a series is certain to fail,
   do not run it; say why instead.
5. Is the expected effect larger than the run-to-run noise seen before? If
   not, add repetitions or drop it.
6. Does it honour every instruction the user gave earlier in this session
   (naming, versions, exits, funding)?

## 4. Review and gates

Have the card reviewed by an independent agent that did not write it (a
fresh subagent given only the card and the lab book's earlier results,
asked to find why it would waste the budget). Fix what it finds, then
score two gates, each 1-5 with one line of reasoning:

- **Relevance:** if the prediction holds, does it change what gets built,
  fixed or reported?
- **Confidence:** will the run, as designed, actually discriminate between
  confirm and refute?

Run only if both are at least 4. Otherwise redesign the card once and
take it through this step again (review and both gates). If it still does
not pass, drop it and record why in the lab book. Prefer the quickest experiment that can decide the question.

## 5. Run

- State in one line what is running and the ETA.
- Check after the first minutes that data is flowing (non-empty results,
  traffic on the components under test). Abort early if not, rather than
  letting a broken run finish.
- Tear down and recover funds as soon as the run is done.
- On finish, failure or anything needing the user: send a push notification
  with one line of result.

## 6. Report

Against the card: hypothesis, prediction, what happened, confirmed /
refuted / inconclusive, what was spent, what to do next. Short; links to
the raw data. Then update the lab book so the next experiment starts from
it.
