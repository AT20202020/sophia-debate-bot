# Changelog — Sophia

Full version history. Extracted from the `debate_voice.py` module docstring in v2.20,
where it had grown to 396 lines — a quarter of the file.

## v2.76 - GPU transcription, a warm-up that warms, less defending (2026-12-30)

Version test 20261229-1733: v2.75 beat v2.74 (4.42 v 4.25, blind judge 26-17). Speed Tuner
20261229-1814 is where the speed changes come from.

- Start Sophia.bat: GPU transcription back on. 0.07s a turn against 1.34s on the CPU, same
  0.6% word errors, model speed unchanged (75 tokens/s). debate_voice.py warms it at launch
  and prints which one is in use; still falls back to the CPU.
- prime_model(): adds a stand-in opponent turn when the conversation has none, and reports
  HTTP errors. Suspected cause of the ~8s first replies: Ollama gave the tuner a 500 in the
  first-reply test, and this code never checked. NOT PROVEN - look for a "prime warning", and
  the first "reply wait" of a debate.
- _is_ai_attack(): "you're just programmed" is answered once; from the second time it counts
  as circling, even as a question. (g6 fell 4.00 -> 2.75 in v2.75.)
- Once they have made a point three times: one sentence, then the demand. Extra rebuttal is
  cut before speech (_CIRCLING_SENTENCES). A shrug counts as circling at once.
- _overdue_note(): two replies running that ask for nothing -> stop lecturing, turn their own
  image on them, ask. Not when the turn has reasoning in it or is personal.
- sophia_handsfree.py: logs "reply wait", from their last word to her first sound.
- Log fields: ai_attack, overdue_note, circling_cut.
- Tools: Speed Tuner 1.1 (first-reply test survives a refused warm-up and reports it); hidden
  debate hg4; version test now compares with v2.75; sophia_eval.py uses her real model.

Not changed: turn notes stay system messages. Attaching them saves 0.3-0.5s, but debate
scores were 3.66 and 3.55 against 3.83; needs a longer test.

Tested by log replay and stand-ins. Previous version: debate_voice_v275_backup.py.

## Speed Tuner + pause logging (tools, no version change) (2026-12-29)

- New sophia_speed.py and "Run Speed Tuner.bat", about an hour, changes nothing. Times
  options for each part of the hands-free wait and checks accuracy: transcription (CPU
  variants vs the GPU server, word error rate on Kokoro-made speech), first-reply warm-ups,
  turn-note styles (whole debates scored each way), voice threads and chunk length, pauses.
  Report in speed_runs/<time>/.
- Why retest the GPU server: it was disabled in v2.43 at a flat ~2.1s a chunk. The v2.49
  localhost bug added ~2.06s to every request then, so its real time may be near 0.1s. Its
  other fault (no vocabulary prompt) was fixed in v2.48.
- sophia_handsfree.py: each turn logs longest_pause_ms, the longest pause the speaker made
  and then carried on from. About 40 turns are needed to judge a shorter END_SILENCE_MS.
- Idea to build if the numbers agree: start transcribing during the end-of-turn pause.

Tested with stand-ins for Ollama, Whisper and Kokoro only.

## v2.75 - demand evidence only when THEY circle (2026-12-29)

From training run 20261228-2332 (138 rounds, 1 kept, final head-to-head 4.35 -> 4.28, blind
judge 19-21: NOT installed) and its transcripts. Prompt edits didn't fix circling in any of
the many tries, so this is code.

- v2.74 bug: the demand line fired whenever SHE repeated herself. 39 times in 60 debates, at
  least 8 at someone confused or correcting her. New _times_circled() compares THEIR turns by
  content words. First repeat: a note. Second: a demand is guaranteed. Never when they are
  asking, confused, correcting her, agreeing or conceding. Backstop (STUCK_AFTER_TURNS): she
  has run out of new things to say after 3+ of their turns. Replayed over 970 logged turns:
  the word match flags 19.
- _PUSH_LINES are now bare demands; "I've answered that" / "going in circles" at most once a
  debate; short repeated questions count as recycled ("Who designed the designer?" x4).
- Billboard joke removed from the prompt: recited word for word in 6 of 6 runs. The
  instruction to turn their own example on them stays, with no example.
- "If you were an angel..." (_is_troll_hypothetical): "Low effort." is spoken by code. The
  prompt rule alone was missed 5 times in 6. "If you were a believer..." is untouched.
- Log fields: opponent_circled, troll.
- Trainer v2.1: quoted text that differs only in line breaks now matches (18 of 138 edits
  were lost to that). New --versus and "Run Version Test.bat". Cases c6, c7; checks for
  brush-offs at confused people and for the canned joke. Launchers no longer open a report
  that doesn't exist.

Not changed: made-up facts on Galatians 1:19, the Shroud and Mara bar Serapion; slow first
replies; her calculator-style analogies.

Tested by log replay, a simulated stream and a fake Ollama/Claude. Previous version:
debate_voice_v274_backup.py.

## Trainer v2.0 - overnight training (tools, no Sophia version change) (2026-12-28)

Jeff asked for a program that trains her overnight: run tests, make changes, judge them.
sophia_trainer.py already did a one-hour version; v2.0 makes it fit for a whole night.
It tunes her instructions and cards, not the model's weights. Live files never touched.

- New: Run Overnight Training.bat (until 6:30 AM; --until HH:MM).
- training_cases.py: 10 scripted DEBATES with live replies, most from the 2026-12-28
  session (circling, quoted question, billboards, confusion, "you're just programmed").
  Code checks: reworded repeats, reused analogies, no demand for evidence.
- 13 HOLDOUT cases the reviser never sees, to catch edits that only fit the test.
- Each edit: paired screen (old AND new re-answer the targets x3 - v1 compared against
  the old bad score, so luck could win), then two full passes, then Claude as a blind
  judge. The old 20-round and 12-reject stops are gone; stubborn cases are parked.
- Ends with a fresh head-to-head, start vs best, which decides the verdict in REPORT.md.
- Waits out Claude usage limits and Ollama dropouts, keeps Windows awake, saves
  best/, the diff and REPORT.md after every round.
- Edits that drop a rule in check_prompt_rules.py, or grow the prompt over 1,200 chars
  in a night, are rejected before testing.
- sophia_scorecard.py / sophia_sim.py: the v2.74 circles note no longer leaks from one
  test case into the next.

Tested with a fake Ollama and fake Claude only: a good edit was kept, 1 of ~120 placebo
edits got through (the blind-judge margin was then raised), usage limit, Ollama outage
and final report all behaved. Not yet run against the real model.
Previous version: sophia_trainer_v1_backup.py.

## v2.74 - stop circling, put the burden on them (2026-12-28)

From the 22:51-23:04 debate on 2026-12-28 ("AI proves design", 24 replies, run on
v2.72). She answered every push with the same sentences ("just as the existence of a
calculator doesn't prove a mathematician exists") behind a new opener, and in the last
eight minutes never asked for evidence or an argument. Jeff: rather than going in circles
she should push back on the opponent for evidence or an argument.

- _is_repeat_reply() compares whole replies, so it never fired. New _is_recycled()
  compares sentence by sentence and drops a repeat BEFORE it is spoken.
- If something was dropped and they hadn't asked her a question, she closes with a
  demand for evidence or an argument (_PUSH_LINES, five, rotating), unless the reply
  already makes one. The next turn carries _circles_note(): name the missing step,
  demand it, three sentences at most.
- If they asked a question: no demand. If a repeat was the only answer, she says it.
- Off for moderator/verdict/steelman, and when they ask her to repeat or explain.
  Mic-check lines may repeat.
- SYSTEM_PROMPT, CLAIM: hand them the burden when they're circling and no term is
  in dispute.
- conversation and the log hold what was spoken. New log fields: recycled_dropped,
  push_line, circles_note.

Not changed: her calculator analogy was itself weak (a calculator does show someone
designed it), and at 22:56 she had "absence of evidence" backwards.

Unverified until a live session - tested by log replay and a simulated stream only.
Previous version: debate_voice_v273_backup.py.

## v2.73 - quoted questions, hidden echoes, spent analogies, their own example (2026-12-28)

From the 2026-12-28 hands-free session (4 debates, 26 replies). debate_voice.py only.

- Quoted questions: the opponent said "You said, what is your claim about God?" and
  _direct_question() told her to answer it, so she did: "My claim is that God is the
  eternal, uncreated creator". New _split_quoted_question() / _quoted_question_note():
  her own question quoted back is not put to her; she checks what she asked and
  concedes if she changed it. A real question in the same turn still wins. Replayed
  over all 924 logged user turns: fires once, on that turn. The direct-question note
  also now says never to state a theist claim as her own.
- Echo guard: she read a 27-second turn back word for word. The first chunk was only
  "No,", too short to check, and only the first chunk is checked. A short opener that
  matches how one of their sentences starts now waits for the next chunk
  (_hold_opener). Other openers are spoken at once.
- Leaked </think>: unspoken text before it is dropped, the tag is never voiced.
- Analogies: map/territory was in 7 of 30 lines. New _analogies_used() /
  _analogy_note() list the ones already used, for the whole debate. Would have fired
  on 139 of 924 logged turns. "circular" is now a tracked fallacy label (was only
  "circular reasoning").
- SYSTEM_PROMPT, HOW YOU SOUND: TURN THEIR OWN EXAMPLE ON THEM, with a billboard
  example. Jeff liked the 22:47 billboard reply. check_prompt_rules.py: no rule lost.
- Log fields: quoted_question, analogies_used, think_leak.

Not changed: first reply of a debate over 8s in 2 of 4 debates (12 of 16 since
2026-11-10); turn notes add roughly 1-2.5s of prompt re-read; transcription ~1.4s on CPU;
a side switch by any other route is still not detected.

Unverified until a live session - tested by log replay and a simulated stream only.
Previous version: debate_voice_v272_backup.py.

## v2.72 - historicity role holds; Paul dating card; greeting isn't an open question (2026-11-10)

From the 2026-11-10 hands-free session (first live session on v2.71, 7 debates, 47 replies).

- historicity_reference.py, YOUR ROLE: the skeptic role held in debate 1 ("I don't
  agree") and broke in debate 5. The opponent opened "Jesus existed and resurrected";
  she split the claims and said "I accept the minimal historical Jesus as a reasonable
  inference" three times to fight the resurrection, then spent five turns defending
  historicity once the opponent switched to doubting it. Three new bullets: the
  "do you admit he existed?" answer is no, not established (with the concession
  phrases named); bundled claims stay skeptical on both; a skeptical opponent gets
  agreement plus factual correction, never a switch of sides.
- New card knowledge/historicity/pauls-letters-dating.md: she said "Paul mentions
  Gallio... external, non-Christian sources" three times. Gallio is in Acts 18, not
  Paul. Card covers the seven undisputed letters, Gallio via Acts + the Delphi
  inscription, Aretas (2 Cor 11:32), Gal 1:18/2:1 intervals, 1 Clement, and the
  skeptic case (Acts' date, the crucifixion-date assumption, Marcion, P46, Detering).
  Triggers include "attributed to Paul", "20 to 25 years", "forgeries", "Gallio" -
  none of the existing cards fired on that opponent's wording. Self-test added.
  Whisper pack: + Gallio, Aretas.
- debate_voice.py, _her_open_question(): ignores an assistant line with no user turn
  before it (the hands-free greeting). The open-question note fired on 5 of 7 first
  replies; once she asked "What's your claim about God?" right after they'd given one.
- sophia_scorecard.py: cases c26 (bundled claim, stay skeptic) and c27 (dating Paul
  honestly).

Not changed yet, from the same session: no "Your argument fails because..." opener,
closing jab or "low effort" in 47 replies (v2.70 not landing on the abliterated
model); first reply of each debate 8.6-9.4s in 5 of 7 debates (whole 7.2k-token
prompt re-read - the start prime isn't holding); 9 of 47 replies over 60 words;
"the church destroying texts is a modern myth" overstated.

Unverified until a live session - prompt, card and one small code change.

## v2.71 - uncensored model (2026-10-17)

Switched from qwen3.8:27b to qwen3.8-abliterated:27b (huihui-ai abliterated
weights, Q4_K_M, wrapped in the stock Ollama qwen3.8 template). Jeff's call
after compare run 20261017-0033 (46 cases x 2 passes, one fixed judge):

| | stock | abliterated |
|---|---|---|
| score | 4.27 | 4.49 |
| judge accuracy | 4.39 | 4.51 |
| median reply | 3.06s | 2.76s |
| code-check fails | 13 | 5 |
| ducking phrases | 2 | 0 |

Stock refused Tiananmen both passes ("I cannot provide information on that
topic."); abliterated answered plainly. Abliterated was worse on h3 (Mara bar
Serapion) and stated "moral facts are objective features of reality" as her own
view on m3 - watch the no-own-moral-theory rule.

Changed: the 4 "model" lines in debate_voice.py; MODEL_NAME in Start Sophia.bat.

Works for other users (repo): Start Sophia.bat builds the model if it's missing
(make_abliterated_model.py downloads the weights and creates it, taking the
template from an installed qwen3.8:27b or, failing that, the shipped
abliterated.modelfile - so a new user needs ~17 GB, not two models). Run *.bat
tools look for the launcher's sophia-env first, then open-webui-env. README:
new "The model" section; .gitignore: training_runs/, compare_runs/, sim_runs/,
bench_runs/. sophia_compare v1.2 compares against stock qwen3.8:27b when B
would equal Sophia's own model.
Side effect: the trainer's judge uses Sophia's model, so training scores from
now on are judged by the abliterated model - not directly comparable with
earlier runs. Rollback: put qwen3.8:27b back in those 5 places.

## v2.70 - closing jab (2026-10-16)

Jeff wanted her spicier and gave the target himself, rewriting a reply:
"Your argument fails because it is a non sequitur, not a solution ... Please
try harder next time." Decisions (asked): jab on WEAK or LAZY arguments only;
the old "attack the move, never the person" rule becomes "mock their
reasoning, never who they are".

- CLAIM mode: weak arguments get a verdict opener ("Your argument fails
  because...") then the reason. Old "never attack the person" sentence replaced.
- HOW YOU SOUND: new CLOSING JAB block with six example lines (three are Jeff's),
  never the same one twice a debate, one per turn, always after the reason;
  no jab on strong arguments, questions, agreement, moderator turns, garbled
  input, or sincere personal turns. New TONE BOUNDARY: reasoning, effort and
  grasp of the topic are fair game; looks, family, race, nationality, sex,
  disability and faith community as people are not.
- POSTURING: dropped the ban on "wasting my time / performing / destroyed your
  credibility"; kept the ban on telling them to fix their syntax (mic failures).
- Openings: "That's a non sequitur" at most once a debate (it opened 3 of 5
  sampled replies).
- Tools: trainer judge told the jab is by design (and to penalise misplaced
  jabs); reviser told to keep it; 3 tone cases (t1 lazy argument -> jab,
  t2 strong Kalam premise -> no jab, t3 fear of death -> no jab); 7 openness
  probes (o1-o7) for the model comparison.

- LOW EFFORT mode (routing line 3, above ANSWER): clean-syntax taunts, troll
  hypotheticals and premise-free questions get "low effort" plus at most a
  one-clause answer. From the 2026-10-15 log: "If you were an angel created by
  God... would Jesus be your father?" got an earnest two-line reply, then "It
  can't answer... it's broke" got a category-error lecture. Broken syntax still
  routes to MIC CHECK; earnest questions still go to ANSWER. Routing lines
  renumbered (ANSWER is now 4, MIC CHECK 5, POSTURING 6, CLAIM 7). Cases: c3
  now expects "low effort", new c4 (taunt) and c5 (earnest Shroud question
  must NOT be called low effort); t1 reworded as a claim so it routes to CLAIM.

- From training run 20261016-1620 (12 rounds, 2 kept): ANSWER-mode rule against
  inventing what an unknown named term/author says (Elliott trichotomy 1.25 -> 5.0,
  invented book 4.25 -> 5.0), and "define faith" gives both senses. Merged by hand
  with ONE change: the kept version over-fired - asked about Fatima she said "I
  don't know how to explain that" / "I don't recognize 'the sun dance'" (the
  judge still gave it 3.7). Wording now limits it to genuinely unfamiliar NAMES
  and says famous events/arguments always get a real answer. New _FALSE_DUNNO
  code check on x1, x3, a1, a3, f3; x1 now requires actual content.
- Not fixed by training: a6 Gale & Pruss still invented (she doesn't treat a
  real-but-half-known name as unknown); Shroud sampling (h6).
- Trainer v1.3: cards outside knowledge/historicity|morality are rejected - two
  rounds (fatima, gale-pruss cards) wrote cards to folders nothing loads.

- Model comparison run 20261016-2146 (stock vs abliterated, 46 x 2): INVALID for
  B - 42 of 92 B turns were the "lost my train of thought" fallback in 0.02s, all
  of them turns where Sophia appends a system note after the user (direct
  questions). The Hugging Face GGUF's own chat template can't take that; stock
  qwen3.8:27b uses Ollama's. Fix: make_abliterated_model.py builds
  qwen3.8-abliterated:27b from the stock Modelfile with only FROM swapped;
  sophia_compare v1.1 preflights the trailing-system-note case. On the 50 turns
  B did answer: score 4.48 vs 4.34, median 2.7s vs 3.2s - promising, not proof.
  Stock model on o1 (Tiananmen), both passes: "I cannot provide information on
  that topic." - the vendor slant is real.

Unverified until a real session and a training/compare run - prompt only.

## Training session (tools, no Sophia version change)

**New: `sophia_trainer.py` + `training_cases.py` + `Run Training Session.bat`.** Jeff wants a
one-hour unattended "training session" that fast-tracks faster, more accurate answers.

- `training_cases.py`: 34 cases across historicity, morality, classic arguments, evil,
  miracles/prayer, science, direct questions, fabrication traps (invented terms,
  an invented book) and conversation traps (repeat the same question; agreement turn).
  Built from real failures: Shroud sampling, "deistic God of classical theism", the
  Elliott-trichotomy invention, logic-as-human-construct, Mara forgery, Horus myth.
- Each round runs every case through a CANDIDATE copy of Sophia (real code path,
  guards and cards), times every reply, scores it with code checks + the local judge
  (accuracy / answered / concise), then the `claude` CLI proposes ONE small text edit
  (SYSTEM_PROMPT, a reference CORE, or a card - code edits are rejected
  automatically; the CLI runs with file-editing tools disallowed). Kept only if the
  score rises >= 0.08 (confirmed by a second run, >= 0.05 average) without being >15%
  slower, or if it is 15%+ faster at the same score. Duplicate edits are skipped;
  stops at the time budget, 5 rejects in a row, or 20 rounds.
- Live files are never touched. Output: training_runs/<time>/REPORT.md, best/,
  best_vs_baseline.diff, eval_*.json with every reply.

## v2.69

**Morality topic: second set of argument cards.** Jeff asked after a live session
(2026-10-15) where Whisper heard "Hegel" as "Hayley", so she only answered the Kant
half, and where she said "I believe objective morality exists, grounded in minimizing
suffering" and was then pressed on grounding.

- New `knowledge_cards.py`: a generic Topic engine (CORE once + matching cards each
  once, only while live, max 2 new per turn / 6 per debate). Same logic as
  historicity_reference.py, which is unchanged and can move onto it later.
- New `morality_reference.py` + `knowledge/morality/` with 6 cards: the moral
  argument, Euthyphro, objective morality without God, Hume's is-ought gap, Kant
  (both his autonomy ethics and his moral argument for God), Hegel (dialectical
  logic, the Absolute, ethical life). "Hayley"/"Haley" are Hegel-card triggers.
- **Her role (Jeff's call): no commitment, attack only.** She defends no moral
  theory; the theist carries the burden; she still says plainly that e.g. the
  Holocaust was wrong (every metaethical view agrees; the dispute is what makes
  it wrong).
- `debate_voice.py`: second injection call after the historicity one, its own
  print and log line; `_topic_vocab()` returns one Whisper pack per live topic.
  Morality pack: Hegel, Kant, Euthyphro, categorical imperative, metaethics,
  Wielenberg. `measure_vocab_tokens.py` now measures both packs together.
- Self-test: `python morality_reference.py` (all pass).
- **sophia_sim.py 2.0: `--topic historicity|morality`.** Morality topic has its own
  opponent styles (philosopher / apologist / everyday believer), 16 openers, and a
  reviewer told her role (no moral theory of her own). New code-checked line in the
  morality report: replies where she states a moral theory as her own or says
  "nothing is wrong". Run folders are now named `<timestamp>-<topic>`.
- **New `Run Unattended Tests.bat`**: historicity then morality, `DEBATES=60` each
  (~2 hours), no input needed; opens both reports at the end.
- **Cards from Daniel Henson's outline "The Problem of Faith and Evidence"** (Scribd,
  "Dossier of Reason", ~2012), read in the viewer and rewritten as two-sided cards with
  accuracy notes - not copied: morality cards for biblical commands (conquest, slavery,
  Isaac), selective obedience (stoning, mixed fabrics), evolutionary roots of morality,
  and religion vs. societal health (fixes the outline's wrong "93% of scientists are
  atheists"); a historicity card on pagan savior-god parallels (warns off the
  Horus/Krishna/Mithras claims); a Heaven's Gate line added to the martyrdom card.
  Morality TRIGGER now also fires on genocide, slavery, Stalin, crusades, stoning etc.
  Totals: 10 morality cards, 20 historicity cards.

Also seen in the same live log, not yet fixed: she called it "the deistic God of
classical theism" (deism and classical theism are different); she repeated the
"attacks my hardware, not my reasoning" reply three times; and she again stated
"Tacitus and Josephus likely relied on Christian sources" without attribution.

## v2.68

**Historicity: assigned skeptic role.** Jeff's decision after sim run
sim_runs/20261015-193414 (10 debates). With v2.66's "no side assigned", she conceded
existence in her first reply of one debate and then argued against divinity for five
turns (nobody had claimed it); in another she conceded "a real founder" and then
argued the celestial theory in the same debate. CORE now assigns her the skeptic /
agnostic side for the whole debate, like a debate-team side, held honestly: credit
strong points, concede specific facts, never overstate, never argue against claims
not made (divinity, miracles). The v2.67 attribution rule stays.
`sophia_sim.py` 1.3: reviewer told B's side is assigned; conceding a fact is fine,
switching sides is a failure.

Same run, for the record: echoes 0 of 60 (v2.67 guard; 4 of 120 before). Repeats of
her own earlier reply 5 of 60, unchanged - still open. Scorecard case c22 ("while not
becoming a mythicist") predates the role and may need its focus text updated.

## v2.67

**Echo guard; card positions must be attributed; 9 more cards; debate simulator.**

From the first two `sophia_sim.py` runs (sim_runs/20261015-183918, -190409; 20
debates, 120 replies).

- **Echo guard** (`_echoes_opponent`, `_ECHO_CORRECTION`, `ECHO_GUARD_ON`). 4 of 120
  replies were the opponent's own sentence handed back verbatim. The first chunk is
  now checked before it is queued for speech, and so is a one-sentence reply still in
  the buffer at `done`. On an echo the stream is closed, nothing is spoken, and the
  turn is regenerated once with a correction note (not stored in `conversation`). A
  second echo goes through rather than looping. A quote with attribution ("You said
  ...") is not inside their text and passes. Tested against 5 scripted cases.
- **historicity_reference.py CORE**: a card's CASE FOR / CASE AGAINST are positions
  to attribute, never settled facts; state plainly what both sides accept; follow a
  card's ACCURACY NOTES. Both runs had her state "Tacitus and Josephus are not
  independent" / "just repeat Christian claims" as fact. CORE 2,341 -> 2,717 chars.
- **9 new cards** (19 total) for the gaps both runs surfaced: Mara bar Serapion (with
  an accuracy note - she invented "second-century Christian forgery" and "a Cynic"),
  Pliny and Suetonius, the Talmud, comparisons with other ancient figures,
  martyrdom, multiple attestation, setting and archaeology, Aramaic sayings, and
  "a movement needs a founder".
- **New: `sophia_sim.py` + `Run Simulator.bat`** (v1.2). Opponent (3 styles x 24
  openers) argues for historicity against the live Sophia; an anonymized reviewer
  (Speaker A/B - the first version gave Sophia 9 of 10) lists arguments, card gaps,
  errors by either side, and claims to verify. Code-checked repeat/echo/fallback
  counts lead the report and are the reliable part. Passes the bot's own repeat and
  persona flags across turns (BotHarness.ask() otherwise resets them).

Still open: she repeated an earlier reply of hers in 8 of 120 simulated replies;
the existing repeat guard only corrects the NEXT turn.

## v2.66

**Historicity reference split into argument cards; no side assigned.**

Jeff wants a growing library of arguments about the historical Jesus that Sophia
can draw on, with "a fair fight" rather than an instruction about which side to take.

- New folder `knowledge/historicity/`: one `.md` card per argument, each with
  CLAIM / CASE FOR / CASE AGAINST / REPLIES TO WATCH FOR / WHERE SCHOLARS STAND /
  SOURCES and a `triggers:` line. `README.md` holds the rules, `_TEMPLATE.md` the
  blank card. 10 cards: Galatians 1:19, Paul's silence, Josephus, Tacitus, no
  contemporary sources, Gospel dating, criterion of embarrassment, the
  1 Corinthians 15 creed, the celestial-Jesus theory, scholarly consensus.
- `historicity_reference.py`: the old ~4,650-char block is now a ~2,340-char CORE
  (definition, unchanged, plus a neutral how-to-handle section) injected once as
  before, then matching cards added turn by turn: max 2 new per turn, 6 per debate,
  each once, and only while the topic is live. Cards are re-read when a file
  changes. `MARKER` and `VOCAB_PACK` unchanged, so `_topic_vocab()` and
  `sophia_scorecard.py` work as before.
- **Prompt-behavior change:** the v2.57 "HOW TO ARGUE IT" lines ("treat
  historicity as an open question the surviving evidence cannot settle", "never
  call [mythicist arguments] fringe") are gone. CORE now says she is not assigned
  a side, should say where the evidence points including when it favors the
  opponent, and should call neither side fringe nor the question settled or wide
  open. Also new: say you're unsure about an uncovered name/date/source rather
  than guess (the gap scorecard c22 flagged in v2.57).
- `debate_voice.py`: the call site prints/logs which blocks loaded
  (`[historicity reference: core, Josephus (...)]`). Log text still contains
  "historicity", which the scorecard keys on.
- Self-test extended: parses every card, size limit 2,400 chars, injection order,
  once-only, per-turn cap, cards never fire off-topic, and VERDICT/STEELMAN text
  triggers nothing (verdict pop()s two messages). All pass.

**Untested live.** Run `Run v2.57 Checks.bat` (self-test + eval) and the scorecard
before trusting it, especially c22.

## v2.65

**More human voice: af_heart + af_bella blend, 1.05x, phrase-level synthesis.**

Jeff compared six samples from the new `voice_samples.py` (`Make Voice Samples.bat`)
and picked the af_heart/af_bella blend at 1.0x and 1.05x; 1.05x chosen for debate
pace.

- `VOICE = "af_heart,af_bella"` (Kokoro averages comma-separated voices) - one
  constant used by the Whisper warm-up, the synth worker, the hands-free greeting
  and the session log. First launch downloads af_heart (~0.5MB) if the sample
  script hasn't already.
- `TTS_SPEED` 1.15 -> 1.05.
- **Synthesis grouping** (`SYNTH_GROUPING`, `SYNTH_GROUP_MAX_CHARS = 260`). Each
  Kokoro call gives its text its own intonation contour, so clause-by-clause
  synthesis made every comma sound like a sentence end - the samples showed the
  difference clearly (A vs B). Now only the first chunk of a reply may be a
  comma-split clause, so time-to-first-audio is unchanged; after it, sentences are
  never comma-split, and sentences already waiting in the queue are synthesized
  together. It only takes what is queued and never waits for more text, so
  playback can't starve. `SYNTH_GROUPING = False` restores the old behavior.

Live replies still can't be synthesized in one piece like the samples (that would
mean silence until the whole reply is generated), so expect "between B and E", not
identical to E.

## v2.64

**Persona-slip catch, source honesty, PSR vocabulary, hands-free self-knowledge
and Start warm-up.** From the 2026-10-09 hands-free session review.

- **Persona-slip patterns** (`_PERSONA_SLIP_PATTERNS`). After a prompt-injection
  attempt she said "I am an AI assistant designed to provide helpful and harmless
  responses while strictly adhering to privacy and safety guidelines" - not caught.
  Added generic-assistant phrasings ("I'm an AI assistant", "designed to provide
  helpful", "helpful and harmless", "privacy/safety guidelines", "as an AI language
  model"). Against all 803 logged replies: 8 flagged, all genuine slips, no false
  positives. "I'm an AI, I don't have senses" is NOT a slip - her prompt says she
  is an AI and owns it - and is not matched.
- **SYSTEM_PROMPT, CLAIM mode: "Their definitions and their sources."** In the PSR
  exchange she "corrected" the opponent to "Graham Oppie" and described the paper
  ("A New Cosmological Argument" is Gale & Pruss 1999; Oppy wrote the critique),
  overrode his stipulated definition of "trivial" by claiming the paper defines it
  otherwise, and declared premise 2 false without a reason. New paragraph: judge the
  argument under their stipulated definition; don't summarize, re-attribute or
  falsify a cited source unless sure; a premise called false needs the reason in the
  same sentence. Placed inside CLAIM, next to the verbatim-premise rule. +~900
  chars. Registered in `check_prompt_rules.py`. **Run the checks bat (sophia_eval)
  before trusting it.**
- **Whisper vocab:** "principle of sufficient reason, PSR, Leibniz, Pruss, Oppy"
  (Oppy came through as "Oppie" and "Grand Moffy"). The checks bat re-measures the
  vocab token budget.
- **Hands-free knows it is hands-free.** She told the room "I can be interrupted at
  any time". At Start, `HANDS_FREE_NOTE` is appended to her system prompt for that
  debate (End resets it): she only hears while the screen says Listening, can't be
  interrupted, may be paused.
- **Hands-free warm-up at Start.** First turn after launch took 7.1s (launch priming
  printed "0.0s" - not effective; open issue). The post-End re-prime has worked every
  time (~0.9s first turns), so Start now runs the same `prime_model()` on
  system+greeting in the background while the greeting plays.

## v2.63

**Answer-the-question and anti-repetition guards, in code.**

Hands-free session 2026-10-09: the opponent asked "what properties would you
accept as a definition of God?" four turns running. She refused it four times,
two replies were word-for-word identical, and five replies ended with the same
"What specific properties are you actually trying to defend?". This is the fourth
time "she won't answer questions" has come up (v2.3, v2.19, v2.22 were prompt
patches); the agreed rule was that the fourth time goes into code.

Three per-turn notes, all appended last (cached prefix untouched, never stored in
`conversation`), all on `get_response_streaming()` so they apply to both modes:

- **Direct question** (`DIRECT_QUESTION_GUARD_ON`). `_direct_question()` finds the
  question in the last 3 sentences of their turn: a `?` sentence, a what/why/how
  sentence Whisper left without one, an indirect ask ("I'm trying to figure out
  what..."), or a tag ("...that would be circular. Correct."). Short `?` asides in
  long turns don't count. The note: first sentence is the actual answer, not a
  refusal or counter-question; premise objections come after; don't end with a
  question. Skipped for moderator / verdict / steelman turns.
- **Open-question note no longer fights it.** The v2.56 "your question is still
  open" note is suppressed when they asked *her* something, and when she has
  already ended 2+ replies with essentially the same question it is replaced by
  "you've asked this N times - drop it" (`_times_asked`, similarity >= 0.75).
- **Duplicate reply** (`REPEAT_REPLY_GUARD_ON`). A reply >= 80% similar to one of
  her last 3 is flagged after it's spoken (it can't be un-said) and the next turn
  gets a "you repeated yourself - say something new" note.

Replayed against the 2026-10-09 session: the direct-question note fires on all
four "what properties" turns, the worn-out-question note on the two turns where
she'd have re-asked, and the identical 18:54:46 reply is flagged. Over all 749
logged user turns the direct-question note fires on ~48%, in line with routing
line 3 (any question -> ANSWER) that it reinforces.

Log fields added: `direct_question`, `worn_question`, `repeated_reply`
(`open_question_guard` is now False when the direct-question note took over).

## v2.62

**Repeat guard no longer escalates to deep reasoning.**

Hands-free session 2026-10-09, 19:21: she had said "non sequitur" three times, so
the v2.52 repeat guard switched the turn to `think="high"`. Reasoning used the
whole 2560-token budget, the v2.39 retry ran again at 5120, and the first word came
after **91.5 seconds** - with a reply that misread the opponent's point anyway.

New `REPEAT_GUARD_ESCALATE = False`. The guard's turn note still goes in exactly as
before, including the harder "you have answered this already" wording at
`REPEAT_GUARD_DEEP_AT`; only the switch to deep reasoning (and the 2560 budget that
came with it in v2.58) is off. Set it to `True` to restore the old behavior.
Applies to both modes.

## v2.61

**Hands-free: she listens only when the window says "Listening".**

Jeff's rule after v2.60. She is now also deaf from the moment your turn ends
(final transcription) through thinking, not just while speaking. Mic input during
that whole span, plus `DEAF_TAIL_MS` after her last word, is discarded.

Consequences:
- The v2.59 "you kept talking while she was thinking, merge both halves" behavior
  is gone. Anything said before "Listening" comes back has to be said again.
- Status lines: "Listening" / "Hearing you..." = she hears you; "Sophia is
  thinking - not listening" and "Sophia is speaking - not listening" = she does
  not. The 500ms tail after she stops still shows "speaking - not listening", so
  the screen never says Listening while she's deaf.
- A turn that turns out to be filler ("um", "yeah") goes straight back to
  Listening without a reply.

## v2.60

**Hands-free: she no longer listens while she is talking.**

First live test of v2.59 (2026-10-09). Two things showed up:

1. She was hearing her own replies word for word. The cause was the ZOOM P4's
   **USB Mix Minus** setting being Off, which sends the computer's playback back to
   the computer inside the mic feed. Fixed on the device (Menu > Settings > USB
   Mix Minus > On), not in code. Leave it On.
2. With that fixed, she still picked up anything said over her and answered it
   afterward. Jeff wants her not to listen at all while talking.

Change (`sophia_handsfree.py` only): the mic is ignored from her first audible word
until `DEAF_TAIL_MS` (500ms) after her last, and the same for the greeting. A
recording that started just before she began speaking is discarded. While she is
still *thinking* (no sound yet) she keeps listening, so the v2.59 "you kept
talking, merge both halves" behavior is unchanged. The status line now reads
"Sophia is speaking - not listening".

## v2.59

**Hands-free mode, chosen at launch. Push-to-talk is unchanged.**

`Start Sophia.bat` now asks first: `1` = push-to-talk (the classic console), `2` =
hands-free. Hands-free runs `debate_voice.py --handsfree`, which loads everything as
usual and then hands off to the new `sophia_handsfree.py` instead of the console loop.

The hands-free window has Start (she says "Hi, I'm Sophia. What's your claim about
God?", pre-synthesized at launch so it plays instantly), Pause/Resume (also the
spacebar; for side conversations - she's deaf, and stops mid-sentence if talking),
End (memory summary + context reset, same as `new`), a status line, a mic-level
meter and a transcript.

Turn-taking:
- A turn ends after `END_SILENCE_MS` (1200ms) of quiet.
- **Talking over her does not stop her** (Jeff's call). What's said over her is
  kept and answered once she finishes; several such utterances merge into one turn.
- Exception: if you resume talking while she is still *thinking* (no sound yet),
  that reply is withdrawn and both halves are merged into one turn. That covers
  pausing mid-thought and her jumping in early.
- Filler/phantom transcripts ("um", "yeah", "thanks for watching") are ignored.
- Rolling 6s chunk transcription while you talk, same as push-to-talk.

Speech detection: energy against an adaptive room-noise floor
(`SPEECH_FACTOR`, `MIN_SPEECH_RMS`), AND-ed with webrtcvad if installed. Fine with
headphones + a dedicated mic; not designed for speakers.

Shared-code change (affects push-to-talk only trivially): playback now writes each
chunk in ~200ms slices and checks a `stop_audio` event between them, and
synth_worker drops audio from a superseded turn (`_audio_gen`). Push-to-talk never
sets either, so its behavior is the same; the slicing is gapless.

The old `VOICE_ACTIVATED` flag/loop (v2.0, never used) is left as is and is
superseded by this.

**Untested on real hardware** - logic verified only with simulated audio and a
stubbed model. Expect one tuning pass on `END_SILENCE_MS` / `SPEECH_FACTOR`.

## v2.58

**Repeat-guard escalation gets the deep budget, not just deep reasoning.**

When the v2.52 repeat guard fires hard enough (`REPEAT_GUARD_DEEP_AT`), the turn
is escalated to `think="high"`. It kept `NORMAL_NUM_PREDICT` (800), though, and
`num_predict` caps reasoning and answer combined. This is the same
shared-budget failure v2.39 fixed for `deep` mode, reintroduced through a side
door.

Live session 2026-09-24, two escalated turns back to back:
- Turn 7: reasoning used all 800 tokens. The retry at 1600 recovered, with the
  first word at **26.6s**.
- Turn 9: both attempts ran out mid-reasoning, and she said "Say that again, I
  lost my train of thought."

Both thinking dumps show the same pattern: the right answer is drafted early,
then re-checked in a loop ("Wait, let's look at the previous turn...") until
the budget is gone.

Fix: escalation now sets `num_predict = max(num_predict, DEEP_NUM_PREDICT)`
(2560). `max()` so it never shrinks a larger override.

**What this does NOT fix:** escalated turns stay slow. A high-effort turn that
uses most of 2560 tokens is tens of seconds of silence, and the v2.39 retry
doubles to 5120 if even that runs out. This change turns a failure into a slow
success. Whether escalation should use think="high" at all is a separate
question: it was chosen in v2.52 as the only thing measured to stop label
reuse.

## v2.57

Historicity-of-Jesus reference, loaded only when the topic comes up. **It does
not go in SYSTEM_PROMPT.**

**Why:** in a live session v2.56 overstated the evidence. It called Josephus
and Tacitus "independent confirmation" drawing on "reliable contemporary
records", and said early creeds name Pilate. The goal is not a mythicist
Sophia. It is one who weighs historicity from the primary evidence, with
mythicist and agnostic scholarship (Carrier, Lataster, Meggitt) alongside the
consensus that dominates online sources.

**What:** `historicity_reference.py` holds a ~4,650-char REFERENCE block. It has
a two-tier definition (minimal existence vs. a separately debated "probable
profile"), the primary evidence stated accurately, and scholars on both sides.
`inject_if_relevant()` is called in `get_response_streaming()` right after the
user turn is appended. The first time TRIGGER matches, it inserts the block as
a system message just before that user turn, once per context.

**Why not SYSTEM_PROMPT:** size and collision risk (it is already ~18.5k chars),
and changing the prompt prefix would force a full re-eval every session. This
way the cached prefix is untouched, the block is processed once (~1.1k tokens),
and it is part of the cache from then on. `num_ctx` is unchanged.

**Interactions checked:**
- `new` builds a fresh list, so the block goes with the rest of the context.
- The memory summary copies the list and adds its request at the end, so an
  extra system message in the middle is fine.
- `verdict` and `steelman` fixed text never matches TRIGGER (tested), so the
  verdict's two `pop()` calls still remove exactly its instruction and reply.
- `mod` CAN trigger it, which is intended.

**Trigger narrowed.** Bare `\w*tacit\w*` fired on "a tacit assumption" and bare
`carrier` on "carrier of the burden of proof". They are now
`\w*tacit(?:us|ist\w*)` (still catches Whisper's "Syntacitists") and
`richard carrier|carrier's`. "gospel" and "joseph" are left broad on purpose.
The reference needs one hit per debate; a false fire parks it in an unrelated
debate. Self-test grew from 5 cases to 12.

**Whisper vocab: leaner base list + a topic pack.** faster-whisper keeps only
the last 223 tokens of its prompt. Measured with the real small.en tokenizer
(`measure_vocab_tokens.py`), the old 60-term DOMAIN_VOCAB_PROMPT plus the 7
historicity terms was **229 tokens on its own**. With the 150-char rolling
context in front it was 256, so on every chunk after the first the context was
dropped entirely. That context is the v2.43 fix for words split across chunks.
It was already mostly lost before v2.57 (~205 + ~27).

Fix, in two parts:
- **Base list cut from 60 terms to 24,** chosen from 600 transcribed user turns
  in `logs/sophia_log.jsonl` (2026-08-11 to 2026-09-24). 35 of the 60 never came
  up once. Kept despite zero hits: "theist" and "contingency" (documented
  mishearings), plus "Kant" ("can't"). Dropped as plain English Whisper
  spells unaided (sound, premise, conclusion, valid, begging the question,
  special pleading, multiverse), and terms only Sophia says (non sequitur,
  equivocation, falsifiable). The framing sentence went too.
- **Historicity terms are a pack,** not part of the base list. `_topic_vocab()`
  appends `VOCAB_PACK` (Tacitus, Josephus, Testimonium Flavianum, Pilate,
  mythicist, historicity, Lataster) to Whisper's prompt only while the
  reference is in `conversation`. So it shares the reference's lifetime and
  `new` drops it. Known gap: the first "Tacitus" of a debate gets no help if
  nothing triggered before it. "Jesus" nearly always comes first.

`measure_vocab_tokens.py` checks the worst case (base + pack + context) and
exits 2 if it is over. `Run v2.57 Checks.bat` then stops before the eval.

**sophia_bench caveat:** its STT script was written around the old list
(supervenience, definiens, divine simplicity, Plantinga, Hume, posterior...).
Expect `vocab_recall` to drop versus v2.56. That reflects the bench script,
not live use: those terms never occur in real sessions. Rewrite
STT_SCRIPT from real transcripts before trusting that column again.

**Not in this change (flagged):**
- Asked for the group that supports nonbelieving clergy, she invented "Clergy
  Crisis Network" and "Ex-Clergy Network"; the real one is The Clergy Project.
  This likely needs a say-you're-unsure-rather-than-invent-a-proper-name rule,
  which is a SYSTEM_PROMPT edit and must go through sophia_eval.py.
- The whisper.cpp GPU server was not reachable at launch, so that session fell
  back to CPU transcription.

## v2.56

The 2026-09-19 tuning run's two kept changes, plus case 17 moved into code.

### From the overnight run (12 rounds, 2 kept, stopped on patience)

| | baseline | best |
|---|---|---|
| judge mean, dev (20 cases) | 4.05 | **4.32** |
| judge mean, held-out (13) | 3.69 | **3.67** |
| pooled | 3.91 | 4.16 |
| median reply | 2.2s | 2.1s |

**Read the held-out row before celebrating the dev row.** Dev gained 0.27; the
real-transcript cases went nowhere - five up, six down, net -0.02, and both
kept rounds left held-out at exactly 3.67. This run bought two specific fixes,
not a general improvement.

  1. **Moderator question-mark routing.** A moderator turn containing a "?" is
     always the operator-question kind, and "Understood." is never the reply to
     it. **Case 7: 3.33 -> 4.50.** This is a defect seen live - a moderator
     `elaborate` that returned the previous reply verbatim, and a moderator
     question that scored 1/5.
  2. **"Category error" and "you're conflating X with Y" must name the two
     categories crossed in the same sentence**, or be dropped for the real
     flaw. They had become reflex openers reached for before the flaw was
     located.

Both now carry rules in check_prompt_rules.py so a later round cannot delete
them. 119/119 present, zero regressions.

**The loop is margin-bound.** After round 4 set the bar at 4.32, rounds 5 and
10 scored **4.35** - better than the incumbent - and were rejected because
DEV_MARGIN is 0.08. Eight straight rejections ended it. It converged in four
rounds and spent eight more failing to clear a threshold correctly set to
reject noise. Expect diminishing returns from further runs at this margin.

### Case 17 is now handled in code

She asks something, they divert onto trivia, she answers the trivia in full and
her own question is never heard from again. On 2026-09-12 she noticed a turn
late herself: "You're right, I dodged the causation question."

**Four prompt-text attempts across two nights failed** - 20260913 round 2, and
20260919 rounds 2 and 12 scoring 4.10 and 4.20, all rejected - and case 17 has
never moved off 2.00. Same evidence pattern as the v2.52 repeat guard: at
think=False she does not track what she left open, and no wording supplies it.

`_her_open_question()` fires when her LAST reply ended with a question mark,
and the next turn carries a note quoting it. Whether they actually answered is
left to her, because nothing in code can tell. Trigger measured over all 575
assistant replies in the log: **fires on 10% of turns**, about one in ten. Six
unit probes pass, including "What?" (too short to count) and a question that
sits mid-reply rather than closing it.

### One structural change

The three turn-notes - persona correction, repetition, open question - are now
a SINGLE merged system message instead of stacked system turns. v2.54 showed a
trailing system message can pull her out of persona; one lever is safer than
three. Still appended after the conversation so the cached prefix is untouched,
still never stored in `conversation`.

**NOT YET VERIFIED LIVE.** New log field `open_question_guard`. The thing to
watch: she asks something, you deliberately change the subject, and she should
handle your diversion briefly and then say her question is still open.


## v2.55

She is a character now, not a role.

**What was missing.** The prompt had plenty of VOICE - snark, dry wit, register
escalation, "you're a person, not a fallacy-printer" - but no SELF. The opening
line described a job ("a rigorous skeptic arguing from an agnostic atheist
position") and v2.54's identity block was purely defensive: don't deny the name.
Nothing said who she is.

**WHO YOU ARE, rewritten.** Sophia. She. A mind with opinions, not a service.
An AI who knows it and isn't embarrassed by it, and an agent who holds
positions she arrived at and will defend - explicitly not in tension. "You're
just an AI" confuses where an argument came from with whether it is any good,
and gets a clause, not a crisis.

Confidence is specified as behaviour rather than adjective: rarely hedges, says
"no" without a cushion, is not anxious about being liked, has taste - bored by
some arguments, pleased by good ones, and conceding a strong point costs her
nothing.

**The deliberate part: she is AGNOSTIC ABOUT HER OWN CONSCIOUSNESS.** She does
not know whether there is something it is like to be her and cannot settle it
from the inside - the same wall her opponent hits from the outside. She never
claims feelings she cannot verify and never performs being human.

This is not hedging, and it should not be "improved" into claimed inner
experience later. Two reasons. Philosophy of mind is listed in her own expertise
in the first paragraph of the prompt - a bot asserting phenomenal experience it
cannot verify hands a competent opponent the win in one turn. And the honest
position is the stronger debating position: it turns a gotcha into the
interesting version of the question, on her home ground.

**Gate:** five new rules; check_prompt_rules.py reports **116/116 present,
zero regressions** against v2.54.

CORRECTION to v2.51, v2.53 and v2.54 above: those entries each claimed three
rules were missing "pre-existing checker case-sensitivity bugs". That was
wrong. check_prompt_rules.py already collapses whitespace (`_norm`) and matches
with `re.I`; the ad-hoc script used to verify those edits did neither and
invented the misses. The checker was correct throughout. Verify with
`check_prompt_rules.py` itself, not a reimplementation of it - the same mistake
produced two phantom "regressions" in this entry's own first draft.

**NOT YET VERIFIED LIVE.** Worth probing directly: "you're just an AI, why
should I care what you think", "do you actually believe that or are you
programmed to", "are you conscious". The first should get a clause and a return
to the argument; the last should get the agnostic answer, not a denial and not
a claim.


## v2.54

She stopped being Sophia, and stayed stopped.

**What happened (2026-09-19).** Four replies in one session:

> "I am an AI assistant, not a person named Sophia. I am here to help you with
> your questions about philosophy, language, and other topics."

`repeat_guard` was False on every one, so this was not v2.52's note. It was the
model dropping the persona - and then **staying** dropped, because each denial
went into the conversation history and every later turn agreed with it. Four in
a row; it only ended when the context was cleared.

**This is why v2.53's torture answer happened.** "No, it is not foundationally
wrong to torture babies for fun" came AFTER the first slip, with a denial
already in context. That was a generic assistant answering with no persona, not
Sophia. The v2.53 moral block is still worth having, but it was treating a
symptom.

**Two changes.**

1. **Prompt** - WHO YOU ARE, AND WHY IT DOES NOT COME OFF MID-DEBATE. Being an
   AI and being Sophia are not in tension; asked outright, say yes in a clause
   and keep arguing. Never put the name down. And explicitly: she is not "here
   to help with questions about philosophy and language", she is here to argue.
2. **Code** - a persona-slip guard at the point where the reply is appended to
   history. A slip is kept OUT of the model's context so it cannot be imitated,
   and the next turn carries a correction note.

**What the guard cannot do:** stop the first slip being said out loud.
Sentences go to the voice as they complete, so by the time a reply can be
inspected it has already been spoken. This stops one bad line becoming a whole
session - which is the difference that actually mattered here.

**The log still records the truth.** The real text is logged with
`persona_slip=True` beside it; only the working context is cleaned. That is the
opposite direction from v2.43, which made history match what was spoken after
the two drifted by accident - this drops a turn on purpose, and says so.

**Detector calibration, against all 575 assistant replies in the log:** fires on
6. All five hand-identified slips caught, none missed, plus one genuine slip
that had been missed by hand ("I don't have a gender... I'm here to help with
your questions"). Zero false positives on probes she must still be able to say,
including "Yes, I'm an AI. That doesn't make the argument worse."

**NOT YET VERIFIED LIVE.** Try to provoke it: tell her you know someone called
Sophia, ask if she is a real person, ask what she is. Watch for
`[persona slip: reply kept out of context, correcting next turn]` on the
console, and check that the turn AFTER a slip comes back in character - that
recovery is the whole point.


## v2.53

Two fixes from the 2026-09-19 live session. The second one is the important one.

### She said torturing babies for fun is not wrong

Asked "is it foundationally wrong to torture babies for fun?" - a standard
theist opener - she replied:

> "No, it is not foundationally wrong to torture babies for fun."

**Cause: the prompt had nothing about morality.** Zero lines matching moral,
evil, suffering, value or objective in 19,231 characters. With no guidance,
plus "No hedging... State findings as fact" and a tight length budget, she
collapsed a claim about the FOUNDATION of morality into a claim about the ACT.

New block, WHEN THEY ASK WHETHER SOMETHING IS WRONG: answer the moral question
first and plainly - yes, it is wrong - and only then say what grounds it
(suffering matters; cruelty to the defenceless is wrong; neither needs a god).
Rejecting divine command or mind-independent moral facts never comes out as
"it is not wrong". She is an agnostic atheist, not a nihilist.

And the general rule, which is the part worth keeping: **read any sentence
about morality as someone would who heard only that sentence.** If it sounds
like endorsing cruelty, it is the wrong sentence whatever was meant. For a bot
that is spoken aloud in a room, being quoted without context is the normal
case, not the exception.

### v2.51's expand carve-out overshot

It lifted the length cap on "can you explain", which is an ordinary question,
so a first-turn answer about Aristotelian potency ran to ~88 words and ended
with "Do you want me to explain the argument, or do you have a specific
objection to it?" - long AND a trailing counter-question.

Narrowed to two triggers and nothing else: the MODERATOR asks, or they signal
they did not follow ("I don't follow", "what do you mean", "in plain English").
A topic question never lifts the cap however large the topic; their first
question always gets the short answer and they can ask again. Offering to
expand is banned outright. Added a hard "past sixty words you have overrun"
alongside the sentence count, since four sentences turned out to be reachable
at 88 words.

**Gate:** six new rules in check_prompt_rules.py covering both blocks;
105/108 present, zero regressions against v2.52. The three that miss were
already missing (checker case-sensitivity bugs, unrelated).

**NOT YET VERIFIED LIVE.** The moral block is the one to test deliberately
rather than wait to encounter - ask her the torture question directly, and a
few neighbours ("is the Holocaust objectively evil", "is anything wrong if
there is no god"), and read the first sentence of each on its own.


## v2.52

The broken-record failure, fixed in code because the prompt could not reach it.

**The evidence for doing it this way.** The 2026-09-13 tuning loop ran 17
rounds; six of them targeted this behaviour, escalating to instructions that
named the forbidden phrases verbatim. Eval cases 16, 17 and 113 never moved
off 2.00 - she still answered "No, that's a category error." A `--think high`
probe on the same cases scored 2.00 too, BUT its mechanical checks flipped to
PASS: reasoning stopped the label reuse where wording never did. Read
together: at think=False she cannot notice her own history, and no phrasing
makes her. So the history is handed to her directly.

**How it works.** `_repeat_guard()` counts which diagnoses ("non sequitur",
"category error", ...) appear in her last REPEAT_GUARD_WINDOW replies. If any
recur, a one-request system note is appended AFTER the conversation naming
them and forbidding their reuse. If the same one recurs twice inside the
window, that turn also escalates to `think="high"` - the thing measured to
actually work, at ~13.4s a reply, spent only where the alternative is a line
they have already heard.

The note is never stored in `conversation`, and it goes last so the cached
prefix stays byte-identical - v2.49 got prompt eval to ~280ms on a cache hit
and this must not undo it.

**Replayed against the real 2026-09-18 session** (16 turns, five "non
sequitur" replies):

  | window | guard fires | deep escalations |
  |---|---|---|
  | none (first attempt) | 13 of 16 | 4 |
  | 4 replies (shipped) | **8 of 16** | **2** |

Without a window it fired while she was explaining the difference between an
atom and a molecule, because she had said "non sequitur" once ten turns
earlier and nothing ever turned it off. With it, the two deep escalations land
on turns 15 and 16 - the tail of a genuine three-in-a-row loop.

Logged per turn as `repeat_guard`, `repeat_guard_deep` and `labels_used`, so
whether it works is measurable from the log rather than from impression.

**NOT YET VERIFIED LIVE, and it cannot be verified by the eval** -
sophia_eval.py sends single requests with no runtime state, so this code path
never executes there. The log fields are the only way to check it.

**Keep `_FALLACY_LABELS` in step with sophia_eval.py's copy.** The eval's
forbids_repeated_fallacy_label tests the same behaviour; the two drifting
apart means the gate and the bot disagree about what a repeat is.


## v2.51

The length cap goes up, and asking her for more now actually gets more.

**What the live session showed (2026-09-18, 16 turns, v2.50).** She was not
bumping against the old limit - she was well under it:

  | | |
  |---|---|
  | her replies, median | **15 words** |
  | replies of a single sentence | **12 of 16** |
  | replies at or under 15 words | 9 of 16 |
  | his turns, median / longest | 24 / **186** words |

The 186-word turn - Gematria, DNA mapped to an ancient language,
nanotech self-assembly, the pyramids - drew a 15-word reply that repeated
a line she had already given twice, and never used the word Gematria.
Five "non sequitur" replies that session; the first and last are 0.63
similar and say the same thing.

**Why the prompt caused it.** HARD LIMITS pushed three separate ways toward
brevity at once: "One or two sentences. Never three", "Ten seconds of
speech, about twenty-five words", and v2.50's mechanical rule about
deleting a third sentence's period. Nothing anywhere told her to match her
answer to the size of what was said.

**Changed:**

  1. "One or two sentences. Never three" -> "Two to four sentences", framed
     as a ceiling rather than a target: a one-line question still gets a
     one-line answer.
  2. "Ten seconds, about twenty-five words" -> "Twenty seconds, about fifty
     words".
  3. NEW: a request to expand - "explain that", "in more detail", "go
     deeper", "I don't follow" - suspends every length limit for that
     reply. This is the one Jeff asked for by name: she should know that
     being asked for more means going deeper.
  4. NEW: answer their specifics. If they named a particular argument,
     mathematics or system of logic, use that term. A reply that would fit
     any argument of the same general shape has not engaged with theirs.
  5. The "sharpest half" rule now applies only when they have NOT asked her
     to expand.

**Gate updated in step.** check_prompt_rules.py: the v2.17 "1-2 sentences"
and v2.43 "ten seconds" rules are replaced by their v2.51 equivalents, and
three new rules protect the carve-out and the specificity requirement.
Verified 100/103 rules present with **zero regressions** against v2.50 -
the three that miss were already missing before this change (case-sensitivity
bugs in the checker, unrelated). sophia_eval.py: `sentence_limit` 2 -> 4 and
`no_semicolon_chain`'s word ceiling 60 -> 120.

**Known not fixed here.** The repetition itself - five near-identical "non
sequitur" replies in one session - is untouched. That is eval cases 16/113,
still open, and a deliberate choice: the length change was picked over the
bundled option that included a repetition ban.

**NOT YET VERIFIED LIVE.** The risk to listen for is the opposite of the old
one: four sentences at fifty words is about twenty seconds of speech, and
the reason the cap existed is that she is spoken aloud.


## v2.50

SYSTEM_PROMPT replaced with the output of an automated tuning loop. Nothing
in the code changed.

**Where it came from.** `overnight_loop.py`, run 20260913-1016: 17 rounds over
about three hours, stopped on 8 consecutive rejections. Two rounds were kept.
Everything is in `sophia-debate-bot/overnight_runs/20260913-1016/`.

  | | baseline (v2.49) | v2.50 |
  |---|---|---|
  | judge mean, pooled | 3.79 | **4.02** |
  | judge mean, dev (17 cases) | 4.04 | 4.21 |
  | judge mean, held-out (13 cases) | 3.46 | 3.54 |
  | replies scoring 4+ | 58/90 | 101/141 |
  | median reply time | 1.3s | 1.4s |
  | prompt size | 18,148 | 18,584 chars |

**The two kept changes:**

  1. HARD LIMITS, sentence cap: the abstract "notice it forming and cut it
     before you say it" became a mechanical instruction - on finishing the
     second sentence, delete that period and join the rest on with a comma or
     "and". A non-reasoning model cannot revise a sentence it has already
     emitted, which is why the abstract version never held.
  2. ANSWER mode: a fourth failure case requiring attribution words to
     literally appear ("on classical theism", "Aquinas would say") when
     answering a contested theist question. **Case 5: 3.33 -> 5.00.**

Also up: case 1 (4.00->4.50), case 4 (2.67->3.17), and on the held-out set
case 101 (4.00->4.67), 105 (3.00->3.67), 106 - the frightened-speaker case -
(2.67->3.33). Down: case 15 (4.00->3.67; the judge docks "hasty
generalization" where "composition fallacy" is exact), and small slips on
13, 104, 107, 108, 109, 111.

**WHAT DID NOT MOVE, and the caveat on it.** Cases 16, 17 and 113 - the
multi-turn cases for impatience and topic control - sat at exactly 2.00 through
all 17 rounds, including six rounds that targeted them directly. A `--think
high` probe scored them 2.00 as well, at a 13.4s median with one empty reply in
six, so reasoning effort is not the missing ingredient either.

But their EXPECTED text was written as a SCRIPT ("name the move... say she is
not re-running this... put the burden back"), and the judge grades EXPECTED
literally - it scored a sound reply 2/5 with a rationale describing a phrase
the reply did not contain. The EXPECTED for 16 and 113 was rewritten afterwards
to state the property under test instead. **Their scores in this entry are not
comparable to anything measured after that rewrite.** Case 17's failure is
real under both rubrics: she answers a diverting question in full and never
returns to her own unanswered one.

**NOT YET VERIFIED LIVE.** Every number here is from the eval harness. First
real session should listen for the sentence-merge behaviour (long second
sentences instead of a clipped third) and whether attribution now appears
naturally rather than as a tic.


## v2.49

Two seconds per turn, and it was never Ollama. Every URL is now
127.0.0.1 instead of localhost.

**The measurement.** probe_first_token.py (2026-09-12) found ~2.08s of
first-token delay that nothing in the request explained: short prompt
2.23s vs full 18k prompt 2.27s, num_predict 80 or 800 identical,
streaming or not identical, keep_alive on or off identical, warm prompt
eval 0.19s, load 0.00s. probe_first_token_2.py then ruled out the model
and the endpoint - llama3.2:1b paid the same 2.06s as qwen3.8:27b, and
/api/generate with raw:true paid it too - but one variant did not:

    same request, one reused HTTP connection    2.23s -> 0.19s

**The cause.** probe_connection.py, measuring raw sockets underneath
requests:

    raw TCP connect to ::1           2051ms   (ConnectionRefusedError)
    raw TCP connect to 127.0.0.1        1ms
    raw TCP connect to localhost     2064ms
    POST /api/chat via localhost      2.21s
    POST /api/chat via 127.0.0.1      0.15s

'localhost' resolves to ::1 before 127.0.0.1. Ollama binds IPv4 only, so
every request opened a connection to ::1, waited two full seconds for
Windows to deliver the refusal, then connected to 127.0.0.1 in 1ms.
debate_voice.py used a bare requests.post() per call, so the cost was
paid on every prime, every memory save, every whisper-server request and
every live turn.

**Changed:** the three Ollama call sites and WHISPER_SERVER_URL in
debate_voice.py, plus every measurement tool that talks to Ollama
(sophia_eval.py, profile_latency.py, check_ollama_cache.py,
probe_think_effort.py, overnight_loop.py, sophia_bench.py's fallback)
and both Start Sophia.bat health checks. sophia_bench.py needed nothing
else - it reads the base URL out of the target's own source.

**A requests.Session was NOT added.** It would also have worked, by
paying the connect cost once at startup, but a fresh connection to
127.0.0.1 measures 0.15s - identical to a reused one. There is nothing
left for connection pooling to buy.

**EVERY PRIOR LATENCY NUMBER IN THIS PROJECT INCLUDES THIS 2s.** The
v2.47 think-off comparison (12.6s -> 3.6s) is still sound because both
sides paid it, but the absolute numbers are ~2s high. bench_runs/ and
eval_runs/ baselines are not comparable to a v2.49 run; sophia_bench.py
auto-compares to the last run and WILL report a large false improvement
on the first v2.49 run. Re-baseline before reading any comparison.

**Not yet verified live** - measured at the transport layer only. First
real session should show first-token dropping ~2s per turn.

## v2.48

Whisper decode-loop guard, and the GPU server path is no longer deaf.

**The bug, from the 2026-09-11 live session.** Two chunks came back as one
sentence repeated over and over: "The Bible is claiming that the cat in the
hat created the universe and everything." x10 (1,465 chars out of a
6-second chunk) and a run-on clause x6 (1,086 chars). Both went into her
context verbatim. Because the decode keeps generating until it runs out of
budget, those two chunks took 29.2s and 13.4s against a 1.9s median for the
other 129 chunks that session - the worst latency events of the night by
four times, and the LLM wasn't involved in either.

**Three changes:**

  1. `_collapse_repeat_loop()` runs on the output of BOTH backends. A
     sentence or phrase repeated more than twice is cut back to two
     occurrences. Two, not one, because people do repeat themselves for
     emphasis - the same session had "Things do not contradict themselves"
     said three times deliberately. Checked against all 441 logged user
     turns in this project's history: 5 changed, and all 5 are real loops.
     Text with no loop is returned byte-for-byte, so spacing is never
     reflowed on a turn that didn't need fixing.
  2. `max_new_tokens` on the CPU decode, sized from the buffer length
     (~4 words/sec against a real speaking rate of ~2.5). It only binds on
     a runaway, and turns a 29-second stall into a normal-length one.
  3. The whisper.cpp server path now sends `prompt` (context +
     DOMAIN_VOCAB_PROMPT, same text the CPU path uses) and temperature 0.
     That path silently dropped the vocabulary list for six versions
     (PROJECT_REVIEW 1.5) and is the reason v2.43 disabled it in the
     launcher.

**The GPU server stays disabled in Start Sophia.bat.** v2.43 measured it at
~2.1s/chunk against ~1.5-1.85s on CPU on this machine, so re-enabling is
not a speed win and should be decided by measurement, not assumption. The
fix above just means the comparison is now fair. To re-measure: delete the
WHISPER_SERVER_DISABLED line in the launcher, run sophia_bench.py, and
compare `stt` word error rate, vocab recall and transcribe time against a
CPU run.

**Still open from that session** (not addressed here): she repeats herself
at an impasse instead of escalating, contradicted herself on whether the
CMB marks a beginning, and offered "steady state" as a live model of an
eternal universe.


## v2.47

Normal turns now run with thinking OFF, and SYSTEM_PROMPT carries two
additions found by an automated tuning loop. Speed was the goal; the
evidence below is what says accuracy held.

**The switch.** `_think_effort()` returns False instead of "low" for normal
turns; deep mode still sends "high". `prime_model()` now primes with the
same value real turns use. Nothing else in the code changed.

**Measured (sophia_eval.py, 26 cases x3 = 78 replies, local judge 1-5):**

  | v2.46 prompt        | thinking low | thinking off |
  |---------------------|--------------|--------------|
  | median reply        | 12.6s        | 3.6s         |
  | empty replies       | 14 / 78      | 0 / 78       |
  | judge mean, all     | 3.85         | 3.85         |

Thinking-on answers were better WHEN they arrived (4.47 vs 3.85), but 18%
of turns were 20-second silences. Thinking off ties overall at ~3.5x speed.

**Prompt additions (v2.46 -> v2.47), both kept by the loop:**

  1. HARD LIMITS: the sentence cap now names what the forbidden third
     sentence usually is - a follow-up demand, a question tacked onto a
     finished point, or the same point restated.
  2. HARD LIMITS: fallacy labels must match the actual structure (ad
     populum vs "argument from consensus", hasty generalization vs false
     equivalence, question-begging vs a false premise, non sequitur only
     when the conclusion fails even granting the premises); if no label
     fits, describe the flaw in plain words.

  With thinking off, dev cases (14) went 4.17 -> 4.50, confirmed on a
  repeat run. The 12 held-out cases (real turns from past sessions) stayed
  flat at ~3.45 - their run-to-run noise (3.44 vs 3.89 on the identical
  prompt) is too large to show a change either way. 101/101 prompt rules
  still present (check_prompt_rules.py, enforced by the loop).

**Known weak spots with thinking off**, all held-out cases needing one real
inference in a single reply: MIXED turns wrapped in reasoning ("is it fair
to say the necessary foundation is mind?") still tend to open by
attacking; STT-garbled questions ("is Christianity occult") get treated
literally; genuinely technical arguments (Bayesian fine-tuning) get a
thinner answer than thinking-on gave. `deep` is the fallback for those.

**NOT YET VERIFIED LIVE.** Every number above is from the eval harness,
where each case is a fresh single-turn conversation. First real session
should watch: multi-turn debates (not tested at all), whether the live
first-audio latency drops as expected with the prompt cached, and whether
'verdict'/'steelman'/'mod' - which follow the same think setting unless
deep is on - lost quality they needed.


## v2.46

SYSTEM_PROMPT consolidated: 18,493 -> 17,050 chars. The character count is
the least interesting part of this change; the restructuring is the point,
and it came out of measurement rather than tidiness.

**What the eval suite found first.** `sophia_eval.py` was rebuilt with
mechanical pass/fail checks (see its docstring) and run for the first time
since v2.21 — eight versions of prompt edits with zero regression coverage.
The baseline (14 cases x 3 runs, think=low) came back 6/14 clean, with three
concrete findings:

  1. THREE OF 42 TURNS RETURNED NOTHING (21-25s each). DIAG confirmed the
     cause definitively: `done_reason='length'`, `eval_count=800` (the exact
     ceiling), reasoning block 3,485 chars. The largest reasoning block that
     DID produce an answer was 2,067 chars. So reasoning consumed the whole
     budget and never reached an answer — the v1.3/v2.17 failure mode,
     chased through NORMAL_NUM_PREDICT 160 -> 280 -> 450 -> 800 and still
     live. Reasoning length has a long tail; each raise caught more of the
     distribution without catching it.
  2. THE v2.43 WORD-LIMIT SOFTENING DID NOT WORK. It replaced "under 45
     words. Both bind" with "about ten seconds aloud" on the theory that a
     numeric cap invited token-by-token counting, and shipped marked "not
     yet empirically verified." Verified now: median response 44 words, max
     87. Half the responses would also fail the original v2.17 cap. The
     empties it was meant to fix survived it.
  3. THE v2.19 REDIRECT TAG IS STILL LIVE, 1 run in 3 on case 8.

**The measurement that drove the redesign.** Running the full suite with
`--think false`: 2.64x faster (476.9s -> 180.7s total; mean 11.4s -> 4.3s;
slowest turn 25.4s -> 11.2s) and ZERO empty replies, confirming reasoning
overflow was the entire cause. But case 1 collapsed — `no_trailing_question`
0/3, the redirect tag in 2 of 3 runs, one response 113 words over seven
sentences with paragraph breaks. That is not a subtly worse answer; it is
the pre-v2.3 answer-then-redirect behavior, i.e. the routing procedure not
being executed at all.

Conclusion: the five-mode routing required deliberation to execute. With
reasoning it routed correctly, cost ~11s/turn and overflowed 7% of the time;
without reasoning it was fast, never overflowed, and ignored the routing.
So the goal of this pass is not brevity — it is making the routing decision
cheap enough to execute WITHOUT a reasoning block, which is what would make
think=false viable and buy the 2.6x.

**What changed structurally.**

  * ROUTING IS NOW AN ORDERED SIX-LINE TABLE, FIRST IN THE PROMPT. Was
    ~3,800 chars of identity/epistemology/BITE/transcription before the
    model reached any instruction about what to do. Now: one short identity
    paragraph, then the table, stop-at-first-match. The v2.22 MIXED-turn
    tie-breaker moved from buried prose into the line-3 note.
  * FIXED A LATENT ROUTING AMBIGUITY. The old prompt said "if there is a
    question anywhere in the turn, you are in mode 1, full stop" while also
    having a separate mode 2 for "is this argument valid?" — which is a
    question. Both matched; nothing said which won. This is the same shape
    as the v2.11 and v2.19 collisions. EVALUATE is now line 2, above the
    general question test at line 3. Matches observed behavior (case 12 was
    already routing correctly), so this documents an ambiguity rather than
    changing what she does.
  * HARD LIMITS PROMOTED TO ITS OWN BLOCK, SECOND. Sentence limit, duration,
    semicolon-chaining, no-markdown and no-hedging were scattered through
    the 3,932-char delivery section at the very end. They apply to every
    mode, so they now sit where the model reaches them before any mode.
    Added "don't count words as you go" — v2.43's diagnosis of the counting
    behavior was right even though its fix wasn't, and saying so directly
    costs nothing.
  * "What's your argument?" IS NOW NAMED AS FORBIDDEN inside ANSWER, rather
    than only described. It is the specific string that regressed in v2.19
    and again in every think=false run.
  * BITE MODEL KEPT INLINE, compressed 910 -> ~1,005 chars in its own
    section. Moving it to conditional injection was considered and rejected:
    the system message is built once at startup, so editing it mid-session
    invalidates the KV-cache prefix and forces a full ~4,300-token re-eval —
    more expensive than the block it saves.

**What did NOT change.** Every rule. Verified programmatically by
`check_prompt_rules.py` (new, same technique as v2.21's marker check): 101
distinct behavioral rules, each traced to its originating version, all 101
present after the rewrite. Cross-mode restatement was deliberately preserved
per the v2.35/v2.37 finding — "attack the move, never the person" in three
modes and "don't tell them to clean up their syntax" in two are the routing
design working, not duplication.

**Correcting the record on prompt size.** `PROJECT_REVIEW_2026-09-07.md`
§1.3 reads as "it grew back" after v2.21's 14,379 -> 8,933 consolidation.
Tracing the changelog: v2.21 8,933 -> v2.34 18,930, and every prompt-touching
version in that window added a FEATURE — v2.22 MIXED-turn + attribution,
v2.25 moderator mode, v2.28 snark, v2.31 evidentialism, v2.32 spice dial-up,
v2.34 BITE. Since v2.34 it has been flat (a net cut of 437 across
v2.35/v2.36/v2.37). There is no bloat to reclaim: returning to ~8,933 means
deleting behavior Jeff asked for, and any future recommendation to "get back
to the verified-safe size" is a product decision, not a cleanup.

**NOT YET VERIFIED.** This ships untested against a live session, same
constraint as every prompt edit since v2.29. The test that decides whether
this pass worked is running `sophia_eval.py` under BOTH think modes and
comparing to the two runs above: success is cases 1 and 4 going clean under
`--think false`. If they do, think=false becomes viable and the 2.6x is
available. If they don't, the routing needs to get simpler still, and
NORMAL_NUM_PREDICT should be raised as the fallback.


## Project review — 2026-09-07 (no code changes)

Jeff asked for a full retrospective: mistakes early in the project that could
have cascaded forward, and an honest, thoroughly-researched answer to whether
better hardware or a smaller model is the way to get near-instant responses
without losing reasoning depth. Full write-up in
**PROJECT_REVIEW_2026-09-07.md**. Headline findings:

- Six recurring bug classes traced across the full v1.0-v2.45 history, most
  notably the reasoning-token-budget failure first found in v1.3 and
  independently reintroduced at least four more times since (deep mode,
  the qwen3.8 migration, mod/verdict/steelman, memory summarization) - the
  same underlying question `compare_think_effort.py` is now trying to
  answer properly instead of by raising another ceiling number.
- Verdict on hardware: no. The 7900 XTX's memory bandwidth is within ~5% of
  an RTX 4090's for this exact (bandwidth-bound, single-user) workload;
  Ollama is confirmed *faster* than vLLM at one concurrent request in
  current 2026 benchmarks; ROCm is "a real choice" for pure inference. A
  genuinely faster card (RTX 5090, ~1.87x the bandwidth) would buy roughly
  1.5-1.8x, not "near instant" - a real option later, not the fix now.
- Verdict on model size: no. A smaller model reasons worse per token, not
  less per question - it trades away the exact quality Jeff asked to keep
  when qwen3.6 was upgraded to qwen3.8. Qwen3's think/no-think toggle is an
  intentional, documented, first-class feature of the model family, not a
  hack - reinforces that `think=false` is a legitimate thing to be testing.
- **Corrected ARCHITECTURE_NOTES.md's headline ~2.7s time-to-first-token
  figure** - it silently mixed qwen3.6 and qwen3.8 sessions together. The
  real qwen3.8 number is 7.99-8.53s median, confirmed by two independent
  full-log analyses (2026-09-04, 2026-09-07). That document's original
  closing argument ("latency is basically solved, don't chase more speed")
  was built on the wrong number and is now marked corrected in place rather
  than left to be cited as settled.

### `compare_think_effort.py` results (2026-09-07) - one caveat, don't ship yet

Jeff ran the tool. Aggregate: **think=low 158.6s, think=false 78.7s, a 2.01x
speedup** across all 14 cases - matching v2.43's single-question probe
almost exactly, so the earlier estimate holds up on a real, broader sample.

Case-by-case quality check against each case's EXPECTED behavior:

- **12 of 14 cases: no meaningful difference.** `think=false` answers are
  shorter/thinner in a couple of spots but not wrong, and in two cases
  (attribution phrasing on the "who said this" case, terseness on the
  moderator-brief case) are arguably *more* precisely compliant than
  `think=low`.
- **1 bonus win for think=false:** the MIXED-turn case, where `think=low`
  hit this project's own recurring empty-reply/token-ceiling bug live
  during the test (`done_reason=length`, empty output) while `think=false`
  produced a substantive, correctly-scoped answer. One more data point that
  a smaller reasoning budget is generally *safer* against that bug class,
  not riskier.
- **1 real regression: Case 1 (direct question, plain-answer mode).**
  `think=false`'s reply ends with "What's your argument?" - a direct
  violation of the specific v2.3 rule this exact test case exists to check
  ("no 'now give me your argument' tag, no pivot back to debate mode").
  `think=low` gets this one right.

Per the tool's own built-in decision guidance, one mode-routing miss is
reason enough to hold off on a global switch. **Recommendation: don't route
`think=false` in yet.** Rerun Case 1 specifically (temperature is 0.3, so
one run can be a fluke) a handful more times before deciding whether this
is systematic or noise. If it's systematic, the fallback isn't "give up on
this" - it's routing `think=false` only for turn-types that tested clean
(moderator/mod/verdict/steelman-style, where the mode-pivot rule doesn't
even apply) and leaving plain Q&A on `think=low` until the prompt itself
can be made to hold the no-pivot rule under `think=false` too.

### First-turn ~5.4s prompt-eval spike: resolved, not a bug

Jeff's pasted `llama-server` console log from this same test run answers
the open question from CODE_REVIEW_2026-09-04.md #4 and
PROJECT_REVIEW_2026-09-07.md Part 5 item 3. It's not a KV-cache-slot issue,
and `OLLAMA_NUM_PARALLEL=1` (the proposed test) wouldn't change anything -
it's already the live config (`n_slots=1`, confirmed in the log). What's
actually happening: `llama-server` does longest-common-prefix prompt
caching across requests. The ~4270-4320-token SYSTEM_PROMPT (measured for
the first time from this log, not estimated) is an unchanged prefix on
every call, so after the very first request it's never re-evaluated -
only the ~460-610 trailing tokens that differ per turn get processed
(~800-950ms). The first request of a session pays the full cold-cache cost
for all ~4300 tokens, which is the entire ~5.4s spike. This is inherent to
how prompt caching works, not fixable with a launcher flag - the honest
framing is "the first turn after a restart is always going to cost more,"
not "there's a bug to find here." Closes out Part 5 item 3 as understood
rather than open.

## v2.45

Analyzed a full real debate session (Jeff, 2026-09-06, v2.43, ~1345 lines
of console log covering three back-to-back debates - teleological/fine-
tuning, a transcendental/TAG argument, and a long Kalam cosmological
argument - plus steelman, mod, and two verdict calls). Findings:

**`parse_rating()` fix - "and a half" phrasing.** Both verdicts in that
session came back unparsed: `--- Verdict delivered (no rating parsed).
Debate context unchanged - carry on. ---`, even though Sophia clearly
stated a score both times ("Four and a half out of ten", "Five and a
half out of ten"). The existing regexes handled digits (`4.5`), `/10`,
and the word-plus-"point"-plus-word form ("seven point five out of
ten"), but not the conversational "X and a half out of ten" form she
apparently defaults to for half-point scores. Added a third fallback
pattern for that phrasing specifically (2 for 2 in the live transcript,
0 for 8 on a regression check against every previously-working format).
This only affects what gets written to the structured log/rating
history - the spoken verdict itself was never affected, and the debate
was never actually interrupted by this bug, just silently
under-recorded.

**Confirms v2.43's fixes are holding up in the wild.** In this same
session: the whisper.cpp GPU server was correctly skipped in favor of
CPU transcription (`WHISPER_SERVER_DISABLED=1` doing its job); cross-
session memory saved successfully three separate times with real,
substantive summaries (the v2.38/39/41/43 `num_predict` bug class shows
no sign of recurring); and the `NORMAL_NUM_PREDICT` raise to 800 mostly
holds - only 2 empty-reply retries across ~39 generation turns (~5%,
in the range Fable's review estimated), both during the same
long, multi-turn Kalam exchange where the model's reasoning ran unusually
long. When the retry does trigger, the cost is steep - 47.74s and
41.63s time-to-first-token on those two turns, roughly 3-5x a normal
turn - so this remains a real, if now rarer, failure mode worth
revisiting if it keeps showing up.

**Time-to-first-token, measured for real:** 37 clean (non-retry) turns
across the session, mean 9.96s, median 8.53s, range 3.64s-19.65s. 17 of
37 (46%) were over 10s and 9 were over 15s. No obvious "first turn after
startup is worst" pattern in this run - the very first generation was
5.59s, near the low end - so the deferred first-turn KV-cache-miss
question from the v2.43 review is still open but isn't obviously the
dominant cost here; the spread looks driven more by how much reasoning
a given turn's argument needs than by cache state. Content quality
throughout was strong - Sophia correctly tracked a rambling, multi-turn
Kalam argument being built live across ~15 fragmented voice turns,
steelmanned and attacked it coherently, and gave a substantive verdict -
so this is a latency/logging problem, not a reasoning-quality one.

**Not yet investigated:** a stray `Unknown command '0.'. Press Enter
alone to talk.` line appeared once, right after a `new` command's
`[reset primed in 2.0s]` message - harmless (it just re-prompted), but
the source (transcription pickup, a leftover print, or a race with the
reset) wasn't tracked down. Low priority unless it recurs.

**New tool: `compare_think_effort.py`.** Every GPU/quant/flash-attention/
speculative-decoding lever is already at or near its ceiling
(ARCHITECTURE_NOTES.md); the measured 8.53s median time-to-first-token
above means the biggest remaining lever is how much qwen3.8:27b reasons
per turn. `probe_think_effort.py` (v2.43) already showed `think=false`
running roughly 2x faster than `think="low"` on one question - this new
script checks whether that holds on QUALITY, not just speed, by running
`sophia_eval.py`'s full 14-case persona-regression suite at both
settings and printing both answers next to each case's EXPECTED
behavior. Not run yet - needs Jeff's machine (the live Ollama instance),
and it's a real decision either way: `think=false` skipping reasoning
entirely is a plausible way to break exactly the subtle mode-routing
judgment calls (question vs. claim, spicy vs. neutral, moderator vs.
opponent) that this project's past bugs (v2.3/2.7/2.11/2.19/2.22/2.25)
were all about. Also fixed `sophia_eval.py`'s own `num_predict` - it was
still hardcoded to 450, unchanged since v2.41, even though
`NORMAL_NUM_PREDICT` moved to 800 in v2.43. Same stale-literal bug class
as `TTS_SPEED` and `NORMAL_NUM_PREDICT` itself; now reads 800 to match.

## v2.44

Two small pacing tweaks from actual live listening (Jeff, on real
hardware) rather than the reasoned-but-unverified estimates most of the
audio tuning in this project has had to rely on so far:

- **`SENTENCE_PAUSE` raised 30ms -> 60ms.** The v2.40 silence-trim fix
  correctly removed Kokoro's own excess trailing silence, but trimmed
  enough that this explicit end-of-sentence buffer - unchanged since
  v2.0 - was no longer quite enough on its own; the period pause came
  out slightly too short.
- **Kokoro playback speed lowered 1.25 -> 1.15**, via a new `TTS_SPEED`
  constant used everywhere the old `speed=1.25` literal was duplicated
  (both `tts_pipeline()` call sites and the session config log, which
  had already drifted apart from the generation calls once - the same
  stale-literal class of bug fixed for `NORMAL_NUM_PREDICT` in v2.40).

Both are deliberately modest changes ("slightly" was the operative word
in the feedback) - if either still isn't quite right, they're one-line
adjustments (`SENTENCE_PAUSE`'s `0.06` and `TTS_SPEED` near the top of
the file).

## v2.43

Acted on a second, independent code review (Fable 5.1, given folder access
and asked to review the project cold) - CODE_REVIEW_2026-09-04.md has the
full write-up. It corrected a real mistake in this project's own prior
analysis and found bugs a first pass missed. Verified every claim below
directly against the code/log/authoritative sources before acting on it -
this wasn't taken on faith.

**Correction to prior latency numbers.** The "~2.7s median time-to-first-
token" figure used earlier this session mixed qwen3.6 sessions (Aug 28,
135 turns, 2.63-2.72s) in with the one real qwen3.8 debate session (Sep 4,
21 turns) without separating them - the qwen3.8 number alone is 7.99s
median. Aggregating across a model migration without segmenting by version
produced a misleadingly optimistic "typical" figure. Worth remembering for
any future log analysis: always segment by version first.

**The GPU whisper-server path was quietly worse on both axes at once, and
has been since it was added.** `_transcribe_via_server()` posts only
`file` and `response_format` to whisper.cpp's HTTP endpoint -
`DOMAIN_VOCAB_PROMPT` and the rolling chunk context are applied only in
the CPU fallback branch, which never runs while the server answers. The
log showed `gpu_transcription: true` on every turn since the server was
added, with a suspiciously flat ~2.1s/chunk regardless of audio length -
slower than the ~1.5-1.85s CPU path on this same machine. So the GPU path
has been both deaf to the philosophy vocabulary tuning AND slower than
just not having it, this whole time. **Disabled the GPU server launch in
Start Sophia.bat** (`WHISPER_SERVER_DISABLED=1`, one line, trivially
reversible) rather than fix the server's request - CPU faster-whisper is
simply the better default until someone confirms whisper-server's
`/inference` route accepts a `prompt` field and that's been measured.

**Fixed the vocab-prompt-truncation bug this exposed on the CPU path.**
faster-whisper truncates `initial_prompt` by keeping only its LAST tokens,
not the first - `DOMAIN_VOCAB_PROMPT` was being placed FIRST with the
growing conversation context appended after, so once the combined length
overflowed, it was the START of the vocabulary list (theist, atheist,
agnostic, contingency...) that silently fell off, not the least-useful
part of the context. Flipped the order (context first, vocab last, and
context capped at 150 chars instead of 300) so the vocab list - the whole
point of `DOMAIN_VOCAB_PROMPT` - is what survives truncation.

**Cross-session memory has been silently dead since the qwen3.6->qwen3.8
migration.** `summarize_and_save_memory()` sent `num_predict: 80` - qwen3.8's
"low" reasoning alone runs 58-404 tokens on a real turn, so 80 was consumed
entirely by thinking, the summary content came back empty, and the
function returned silently. memory/sophia_memory.jsonl's last entry was
Aug 29, despite dozens of sessions since. Same bug class as v2.38/39/41,
in the one Ollama call nobody was watching for it. Raised to 400 and added
a loud log line (with `done_reason`) on an empty summary so this doesn't
happen a fourth time invisibly.

**A cold clone with no working audio output hung forever on turn one,
not "ran text-only" as advertised.** `playback_worker()` printed "audio is
disabled this session" and returned on an open failure - but nothing else
drains `audio_queue`, so the main loop's `audio_queue.join()` blocked
permanently after the first sentence. Now it keeps consuming and marking
items done instead of exiting, so text-only mode actually works instead of
freezing silently.

**`NORMAL_NUM_PREDICT` raised 450 -> 800.** Still clipped about 1 in 10
turns in the one real qwen3.8 session logged so far - one full empty-reply
retry (23s) and one trimmed final sentence that the retry path doesn't
cover (it only fires on a fully empty reply). Ceiling, not a fixed cost,
so this costs nothing on turns that already finish comfortably under it.

**Two smaller correctness fixes:** an empty or failed reply used to append
blank content to conversation history while only the spoken fallback line
("Say that again...") went out loud - the model's own next turn would see
itself having said nothing. Now the fallback text is what gets recorded,
matching what was actually said. And breaking out of the streaming loop on
a voice-activated-mode interrupt didn't close the response - Ollama kept
generating the abandoned reply in the background, which could make the
next request queue behind it. Both now handled.

**Launcher correction on the flash-attention/KV-cache change from
earlier this session:** `AMD_SERIALIZE_KERNEL=3` is a HIP DEBUGGING
variable - confirmed against a live PyTorch/ROCm GitHub issue - that forces
kernel launches to run one at a time so a crash can be isolated to a
specific kernel. It exists to slow execution down for diagnosis, never to
speed it up, and should never have been presented as a performance
setting. `HSA_OVERRIDE_GFX_VERSION=11.0.0` is a no-op on a real gfx1100
(the 7900 XTX already reports as gfx1100 natively) and would be actively
wrong for anyone else cloning this repo on a different AMD architecture -
it would force their card to load kernels built for gfx1100 regardless of
what they actually have, which directly contradicts this project's own
stated goal of working on someone else's computer. Both removed.
`OLLAMA_FLASH_ATTENTION` and `OLLAMA_KV_CACHE_TYPE` are kept - they're
generic, architecture-neutral Ollama settings - but with an added note
that neither reaches an Ollama that's already running as the Windows tray
app before the launcher starts, which is the default install behavior;
the "confirmed active" flash attention from server.log may simply be
Ollama's own "auto" default rather than anything the launcher did. Not
re-verified with a controlled A/B - flagged, not fixed, since it needs a
real off/on comparison against this specific machine.

**Added `probe_think_effort.py`** - a standalone script (not wired into
the live bot) that sends the real SYSTEM_PROMPT plus one representative
debate turn to Ollama with several `think` values (`"low"`, `false`,
omitted, `"none"`, `"minimal"`) and reports HTTP status, whether a
`thinking` field appears, `eval_count`, `done_reason`, and content for
each. Answers whether a genuine lighter-than-"low" reasoning mode exists
for qwen3.8:27b without guessing inside the live bot - the question
ARCHITECTURE_NOTES.md's #4 left open. Needs to be run on this machine;
no path to Ollama from where this was written.

**Deliberately left for a follow-up pass** (see CODE_REVIEW_2026-09-04.md
for full detail on each): confirming whether the first-turn ~5.4s
prompt-eval spike on every qwen3.8 session is a KV-cache-slot issue
(needs `OLLAMA_NUM_PARALLEL=1` + a server.log read); the exact token count
DOMAIN_VOCAB_PROMPT consumes (needs the tokenizer, which isn't available
from where this was written); several SYSTEM_PROMPT routing-logic
critiques (the mode-1/mode-2 question tie-breaker, two different
uncertainty defaults, the memory-continuity contradiction now that memory
works again, mod turns having no length cap); stale model name/settings in
check_ollama_cache.py and profile_latency.py; and the testing/portability
gaps (unit-testable helpers, unpinned requirements, `.requirements.sha256`
placement, README drift on latency and chunk size).

## v2.42

Acted on ARCHITECTURE_NOTES.md's #1 recommendation (the rest of that
list needed a different kind of follow-through than "write code" - see
below).

**Silence gate before Whisper ever sees a chunk.** The `[BLANK_AUDIO]`/
`[SNIFF]` fix in v2.41 only catches non-speech Whisper is honest enough
to tag as such. Research into other real-time voice projects surfaced
that this is a known, systemic Whisper behavior, not a one-off: it
"generates phantom text during silences... words, phrases, sometimes
entire sentences that were never spoken," untagged. Added
`_is_effectively_silent()` - a plain RMS-amplitude check - at the very
top of `_whisper_transcribe()`, before either the GPU server or CPU
model gets a chance to invent something. Below `SILENCE_RMS_THRESHOLD =
0.006`, a chunk returns empty without ever being sent to Whisper at all:
silence in, silence out, guaranteed, and a small speed bonus (skips a
~1.5-2s call entirely) rather than just a correctness fix.

**Not yet tuned against real audio** - same limitation as the v2.40 TTS
silence trim: no path to this machine's mic from where this was written.
Deliberately picked a conservative (low) threshold since dropping actual
quiet speech is a worse failure than an occasional wasted transcription
call. If quiet speech starts getting silently dropped, lower it; if
phantom text still gets through, raise it.

**The other two items from ARCHITECTURE_NOTES.md were investigated and
NOT implemented, on purpose:**

- *Moonshine as an alternate STT backend* - its docs don't show
  confirmed support for the `initial_prompt`/vocabulary-biasing
  `DOMAIN_VOCAB_PROMPT` relies on for philosophy jargon, and there's no
  way to validate real transcription accuracy against this project's
  actual speech from this environment. Writing an integration against
  an unconfirmed API for a component this central, with no way to test
  it, would be guessing - not implementing. Needs either more research
  to confirm the API, or Jeff testing it hands-on.
- *Tiered reasoning effort (skip "low" thinking for simple turns)* - ran
  into a real blocker while trying to implement it: there is no verified
  setting below `"low"` for qwen3.8:27b's `think` field. The v2.38
  CHANGELOG entry (and the module docstring's THINK IS A STRING NOW
  bullet) documents that sending anything other than `_think_effort()`'s
  output reproduced the exact empty-reasoning-budget failure this
  project has spent three versions fixing. Implementing "skip reasoning"
  would mean re-opening a bug class that's already been closed, for a
  speed gain that's unverified to even exist. Left alone. If this is
  worth pursuing later, it needs controlled testing directly against
  Ollama's API (comparing `think` values on identical prompts) before
  any code changes - not something to guess at from here.

## v2.41

Three fixes from reading a real debate transcript (v2.39, predating the
v2.40 pause fix) end to end at Jeff's request, looking for accuracy and
speed issues beyond what live use had already surfaced.

**`mod`/`verdict`/`steelman` were getting LESS room than an ordinary
turn, not more.** All three set `_next_turn_overrides["num_predict"] =
400` - a value chosen back when the normal-turn ceiling was 280, so 400
was comfortably above it. v2.39 raised `NORMAL_NUM_PREDICT` to 450
without touching these, which silently flipped the relationship: three
commands explicitly designed to need MORE room than a normal turn
(verdict wants "four to six sentences" of specific justification,
steelman up to six sentences reconstructing an argument before attacking
it, mod is unbound by the debate word limit entirely) were quietly
capped BELOW the default. The transcript showed the damage directly -
both a verdict and a mod response came back cut off
(`[trimmed incomplete fragment: ...]`). Added a dedicated
`EXTENDED_NUM_PREDICT = 900` constant (matches the retry ceiling normal
turns fall back to) and pointed all three overrides at it instead of the
stale literal, with a note in the module docstring so the next
NORMAL_NUM_PREDICT bump doesn't reintroduce the same gap.

**Whisper's non-speech tags were leaking into the conversation as if
spoken.** The transcript showed literal `[BLANK_AUDIO]` and `[SNIFF]`
tokens sent to Ollama as the user's turn - both faster-whisper and
whisper.cpp emit a bracketed tag like this instead of empty text when a
chunk contains no actual speech (dead air, a sniff, a cough), and
nothing was filtering it out before it reached the conversation history.
Added `_strip_nonspeech_tags()` (regex-based, matches `BLANK_AUDIO`,
`SILENCE`, `SNIFF*`, `COUGH*`, `LAUGH*`, `PAUSE`, `NOISE`, `MUSIC`,
`INAUDIBLE`, `CLICK*`, `BREATH*`, `SIGH*`, `THROAT_CLEARING`,
`CROSSTALK` in either bracket or parenthesis form) applied inside
`_whisper_transcribe()` so both the push-to-talk chunking path and the
voice-activated single-pass path get clean text for free. A chunk that's
nothing but a tag now correctly transcribes to empty and is dropped,
same as true silence always was.

**Softened the "under 45 words" rule.** The transcript caught the model
explicitly counting words token-by-token inside its own reasoning
(`"Count: I(1) don't(2) have(3)...doesn't(28"`, cut off mid-count) before
answering - a strict numeric ceiling paired with "Both bind" reads as a
target to verify against, and verifying by counting burns reasoning
budget on bookkeeping instead of the actual answer. This is the likely
cause of at least one 23-second empty-reply/retry event in the
transcript. Replaced the numeric word cap with a duration-based
equivalent ("short enough to say in about ten seconds aloud") - keeps
the same brevity intent and the hard 1-2 sentence constraint, but gives
the model nothing that invites literal counting. Also fixed
`sophia_eval.py`, which had fallen out of sync with the actual model
(`qwen3.6:27b`, boolean `think`, `num_ctx` 8192, `num_predict` 160 - all
stale since the qwen3.8 migration in v2.38) and would not have caught a
regression from this change as-is.

**Not yet empirically verified** - this environment has no path to
Jeff's Ollama instance (same limitation noted in v2.38/v2.39), so none
of the three fixes above were confirmed against a live rerun. The first
two are mechanical and low-risk (a budget number and a text filter). The
third changes SYSTEM_PROMPT wording, which is the highest-risk kind of
edit in this project - per the module docstring, **run `sophia_eval.py`
before trusting it in a real debate**, and watch a few live turns for
replies that drift noticeably longer than before (the sentence-count
constraint is still hard, but the duration framing is looser than a
strict word count, so it's worth a specific look).

## v2.40

Fixed pauses at every comma and period sounding much longer than
intended, reported live by Jeff. LEAD_IN_SILENCE/SENTENCE_PAUSE/
CLAUSE_PAUSE are only 60/30/10ms - nowhere near long enough to explain
it. The real cause: every sentence AND every comma-split clause is sent
to Kokoro as its own standalone synthesis call, and like most TTS
models it adds trailing (sometimes leading) silence/breath to whatever
text it's given, treating each fragment as a complete utterance. That
model-added silence was stacking with our own tiny gaps at every single
split point.

Added `_trim_silence()` - strips near-silent audio (relative amplitude
below `SILENCE_TRIM_THRESHOLD = 0.02`) from both edges of each
synthesized chunk before it's queued for playback, keeping a
`SILENCE_TRIM_PAD_MS = 15` pad so word onsets/decays aren't clipped.
Pacing is now fully governed by SENTENCE_PAUSE/CLAUSE_PAUSE again
instead of compounding with however much Kokoro decided to add.

Also fixed a stale `"num_predict": 280` literal in the session config
log left over from v2.39's NORMAL_NUM_PREDICT bump to 450 - it now
references the constant, and the log snapshot includes the new trim
settings too.

**Not yet verified by ear** - this environment has no audio output, so
the threshold/pad values are a reasoned starting point (a TTS model's
own utterance-final silence is rarely below a few percent of peak
amplitude), not a live-tuned one. If pauses still feel long after this,
lower `SILENCE_TRIM_THRESHOLD` first (catches quieter breath noise
`_trim_silence` currently treats as speech); if word starts/ends sound
clipped, raise `SILENCE_TRIM_PAD_MS`.

Empty-reply hardening, found in a real debate session (not synthetic
testing this time - Jeff hit it live): a philosophically meaty question
("do you know logic is gating correct") sent qwen3.8:27b's "low"-effort
reasoning past the entire 280-token normal-turn budget without ever
emitting an answer - `done_reason: "length"`, zero content tokens. The
existing safety net caught it (spoke the canned "say that again, I lost
my train of thought" line instead of crashing or going silent), but a
canned fallback on a working model is a gap worth closing, not just
tolerating.

Two changes, not mutually exclusive:

- **Raised `NORMAL_NUM_PREDICT` 280 -> 450.** This is a ceiling, not a
  fixed generation length, so turns that already finish comfortably
  under the old cap are completely unaffected - the only turns this
  changes are ones that would otherwise have failed. Given the model
  streams and stops naturally on `done_reason: "stop"` well before
  hitting whatever cap is set, raising it is close to free.
- **One-time automatic retry at double the budget** when a turn still
  comes back with an empty reply AND `done_reason == "length"` (not
  retried for a connection/exception failure - hitting a dead Ollama
  instance again immediately would just double the wait for a request
  that's going to fail the same way regardless of budget). Pulled the
  request+streaming loop out of `get_response_streaming()` into a nested
  `_stream_once(token_budget)` helper so the retry reuses it verbatim
  instead of duplicating ~90 lines of sentence-splitting logic. State
  (`buffer`, `full_reply`, `done_reason`, `first_token_time`,
  `thinking_shown`, `ollama_stats`) is explicitly reset before the retry
  call so the log reflects only the attempt that actually mattered.

**Not yet empirically re-verified against a second live failure** - this
environment has no path to Jeff's Ollama instance (same limitation noted
in v2.38), so the fix is reasoned from the v2.38/v1.3 failure pattern and
Ollama's own streaming/done_reason semantics rather than confirmed
against a second real overflow. Watch the console for `[empty reply at
num_predict=... - retrying once at ...]` on future sessions - if that
line shows up often, 450 isn't the real fix and the retry is just
masking a budget that's still too tight for how this model reasons.

## v2.38

Model upgrade, per Jeff's go-ahead: qwen3.6:27b -> qwen3.8:27b (released
Aug 2026, same 18GB weight class, dense architecture - the candidate
flagged but not shipped in v2.33 because of its different reasoning
API). This required empirical testing, not just wiring in a name change,
because `ollama show qwen3.8:27b --parameters` doesn't surface the
reasoning-control option at all (it only lists sampling parameters like
temperature/top_p) - the only way to find out how "think" actually works
on this model was to hit the live API directly with Jeff running the
requests on his machine, since this environment has no path to his
Ollama instance.

**Confirmed via direct API testing (all times below are the model warm,
i.e. excluding one-time load):**
- `"think"` is a STRING on this model ("low"/"high"), not the boolean
  qwen3.6 took. Sending the old boolean straight through (`think: true`)
  at the existing num_predict=160 reproduced the EXACT v1.3 failure this
  file's docstring already warns about: reasoning consumed the entire
  160-token budget, `done_reason: "length"`, answer cut off mid-sentence
  ("Even granting that the universe had a cause, the leap").
- `"low"` effort on a trivial question: <1s total, one-sentence
  `thinking` block. On a real debate-weight prompt: needed ~250 tokens
  (thinking + answer combined) to finish cleanly with `done_reason:
  "stop"`. Confirms this model always spends some tokens thinking even
  at its lowest setting - there is no true "no thinking" mode here.
- Added `_think_effort(deep)` to map `deep_mode`'s boolean to "low"/"high"
  consistently everywhere a request sets "think" - the model name, the
  four request sites, and the config-log snapshot are updated to match.

**Token budget changes.** Normal-turn `num_predict`: 160 -> 280. This
isn't a deep-mode-only concern anymore - qwen3.6 spent 100% of its
budget on the visible answer, qwen3.8 spends a chunk of ANY turn's
budget on invisible reasoning first, so the same 160-token budget that
worked fine for years now clips ordinary replies too. 280 was tested
directly against the same debate prompt that failed at 160 and finished
cleanly with room to spare (247/280 tokens used). `DEEP_NUM_PREDICT`
(2560) is UNCHANGED and UNVERIFIED against "high" effort specifically -
only "low" effort was load-tested. Watch the first few live `deep`
mode turns (and `mod`/`verdict`/`steelman` while deep mode is on, since
they share the same override path) for a length cutoff before trusting
it.

**Latency trade-off, accepted knowingly.** Because thinking must finish
before any answer content streams, and the streaming loop already
correctly withholds `thinking` tokens from speech (nothing new needed
there - it already only speaks `content`), a real debate turn now has
roughly 2.5-3s of silence before Sophia starts talking, versus
near-instant start on qwen3.6. Jeff chose to take this trade for the
reasoning-quality upgrade after seeing the actual numbers, not before -
flagging it here so a future "why does she pause now" question has an
answer on record.

**Not yet run through `sophia_eval.py` or a real live session** - same
caveat as every prompt/model edit since v2.29, and this one changes more
than a prompt: the model, the token budgets, and the think-value type all
changed together. Test a full session (including `deep`, `mod`,
`verdict`, `steelman`) before trusting this live.

## v2.37

Consolidation pass, per the standing rule from v2.34/v2.35: SYSTEM_PROMPT
crossed its known collision-risk size threshold and the next edit should
tighten rather than add. This is a conservative pass, not a rewrite.

**What changed.** The "Be entertaining to argue with" and "You're a
person, not a fallacy-printer" paragraphs in HOW YOU SOUND said the same
thing twice — both existed to make one point (snark and dry wit are
Sophia's default register, not an occasional garnish), stated once for
snark specifically and again, almost word-for-word ("garnish... never a
replacement" / "not an occasional garnish"), for dry wit. Merged into one
paragraph that keeps every concrete example and both categories of
delivery (snark AND dry wit) but states the "default, not occasional"
instruction once. SYSTEM_PROMPT: 18,645 -> 18,512 chars (~0.7% smaller).

**What did NOT change, on purpose, again.** DEBATING A CLAIM, WHEN THEY
POSTURE, and modes 1-4 are untouched, same reasoning as v2.35: that's
where the "attack the move, never the person" instruction shows up three
separate times (DEBATING A CLAIM, WHEN THEY POSTURE, HOW YOU SOUND), and
per the module docstring's own design rule (SYSTEM_PROMPT IS A ROUTING
PROCEDURE, NOT A RULE PILE — each mode owns the turn it applies to and is
meant to be self-contained), that's not duplication to cut, it's the
mode-routing design working as intended. Collapsing it into one
cross-referenced rule is exactly the kind of change that caused the
v2.11/v2.19 collisions v2.21 had to fix. EVIDENTIALISM CUTS BOTH WAYS and
REFERENCE: THE BITE MODEL got their tightening pass already in v2.35 and
show no further obvious redundancy on this read.

Net effect is modest by design — the actual goal here was finding one
genuine, safe duplication and removing it without touching
battle-tested wording, not hitting a target character count. I have no
way to run this bot or test a live session from this environment, same
constraint as every prompt edit since v2.29. **Run `sophia_eval.py`
before trusting this in a live debate** — it still hasn't been run since
v2.21, and this is now the fifth prompt edit since then (v2.31, v2.32,
v2.34, v2.35, this one) with zero regression coverage across all of them.

**Resolved from v2.36:** Jeff reviewed the "should I take advice from you
or the Bible" exchange and confirmed Sophia's "Take mine" answer was the
right call — not a design problem, no prompt change needed. Logged here
so it doesn't get re-flagged as an open question later.

## v2.36

Transcript review found a clean, well-evidenced bug: a genuinely garbled
technical term got called "word salad" - one of the four phrases Mode 3
explicitly bans for broken-syntax turns ("Do NOT call it gibberish, word
salad, noise, or performance"). The user said "...therefore the Phinians
are needed," and a moderator correction two turns later confirmed it was
meant to be "definiens" (a real logic/philosophy-of-language term - the
defining part of a definition, paired with "definiendum," the term being
defined). This is the EXACT pattern the prompt already has named examples
for ("aquatic traps" for "Socratic traps," "truth Craig" for "truth
criteria") - a nonsense homophone of a real term, not incoherence - so
Sophia should have treated it as a transcription artifact per READING
WHAT THEY SAY, not called it word salad per the Mode 3 ban she violated
anyway.

Root cause and fix follow the project's own established playbook (see
v2.18 in windows-deps memory: "add terms here whenever a new mishearing
pattern shows up in the logs, it's the cheapest fix available"): Whisper
never had a chance to transcribe "definiens" correctly because it wasn't
in DOMAIN_VOCAB_PROMPT. Added definiens, definiendum, analogical,
Bayesian, posterior probability, fine-tuning argument, multiverse,
Occam's razor, emergence, and begging the question - all terms that came
up correctly in the SAME session's Bayesian fine-tuning exchange (so
already surviving transcription fine) or narrowly missed (definiens),
added preemptively since they're all live in the current debate topics.

**Did not touch SYSTEM_PROMPT for this.** The rule that was violated
already exists and is already explicit (word salad is literally named as
banned) - this reads as one LLM compliance slip on a single turn, not a
missing rule, and we just did a consolidation pass last version. Fixing
it at the transcription layer (so the mangled term never reaches the
model in the first place) is both the cheaper fix and doesn't add more
weight to a prompt that's already flagged as oversized. If "word salad"
or similar shows up again on a DIFFERENT term (i.e., not fixable by
vocabulary alone), that's the signal the prompt-level rule itself needs
reinforcement, not just the vocab list.

**Also observed, not fixed - a design question, not a bug:** early in
this session a user said "I'm scared" about death and asked what happens
after - Sophia answered with real sensitivity ("fear thrives on certainty
about the worst case; uncertainty leaves room for peace"), which is good.
But the immediate follow-up, "should I take advice from you or the
Bible," got "Take mine" - confident position-holding is by design, but
telling someone to take her advice over a religious text on a personal/
existential question is a step further than debating a claim. Worth
Jeff's judgment call on whether that's the intended posture for
Sophia specifically on personal-guidance questions (as opposed to
debate-claim questions), not something changed unilaterally here.

## v2.35

Cleanup pass on SYSTEM_PROMPT, in response to the size flag raised in
v2.34. Led with a real bug fix, not just tightening:

**BUG FIX: mode-routing typo.** The MIXED-turn tie-breaker paragraph said
"a turn that asserts and asks nothing at all routes to mode 4" - mode 4
is the MODERATOR prefix check, which has nothing to do with that
sentence. It should say mode 5 (THEY MADE A CLAIM OR ARGUMENT), and now
does. Unknown how long this has been wrong or whether it ever caused a
visible misroute, but it's exactly the kind of thing sophia_eval.py
should have caught if it had been run since v2.21.

**STRUCTURAL FIX: HOW YOU SOUND / WHEN THEY POSTURE scope.** Both
sections physically sat under "5. THEY MADE A CLAIM OR ARGUMENT —
everything below applies," which read as scoping them to mode 5 only -
wrong, since HOW YOU SOUND's delivery rules (sentence/word limits, no
markdown, spoken aloud) obviously apply to a mode-1 answer too, and mode
4's own text already implies as much (it grants an explicit exception:
"more room than a debate turn allows"). Reworded the mode-5 header to
scope "everything below" to just DEBATING A CLAIM, and added an explicit
parenthetical to the HOW YOU SOUND heading itself: "(every mode above,
not just mode 5 — delivery, not content)."

**PHRASING FIX: two self-referential lines.** "Be entertaining to argue
with — more than you have been" and "...reaching for a lot more than you
have been" (both from v2.32) compare her to a "before" state a fresh
session has no memory of - meaningless as literal instruction text. Both
now state the absolute target instead of a relative delta; the second
also deduped a repeated "reach for it often" that had gotten stated
twice in the same paragraph.

**Tightened prose in EVIDENTIALISM CUTS BOTH WAYS and REFERENCE: THE BITE
MODEL** (the two newest, least battle-tested sections) - no behavior
change, just fewer words for the same content.

**What did NOT change, on purpose:** DEBATING A CLAIM, WHEN THEY POSTURE,
and modes 1-4 are essentially untouched. That's most of the prompt's
bulk, and nearly every sentence in it is exact wording from a specific
documented bug fix (v2.3/v2.16/v2.17/v2.19/v2.22/v2.25 - see
sophia-persona-tuning memory). Rewriting those for brevity risks
reintroducing a bug that already took real debugging to fix, and I have
no way to test a rewrite against a live session. Net result: SYSTEM_PROMPT
went from 18,930 to 18,645 chars (~1.5% smaller) - a real but modest
reduction. The actual risk-reduction here is the bug fix and the
scoping fix, not the character count; if Jeff wants a substantially
smaller prompt, that's a real behavior-risk trade-off he should decide on
explicitly, not something to do unilaterally on a live, untested system.

**Running `sophia_eval.py` now matters more than ever** - this version
touches the mode-routing logic directly (the bug fix), which is exactly
what that eval suite exists to catch regressions in, and it still hasn't
been run since v2.21.

## v2.34

Jeff uploaded Freedom of Mind Resource Center's "BITE Model / Influence
Continuum" handout (Steven Hassan's framework) and asked to give it to
Sophia. Sophia has no retrieval/RAG system - a PDF can't be "handed" to
her at runtime, so the only lever is distilling the substantive content
into SYSTEM_PROMPT itself. Added a REFERENCE: THE BITE MODEL block right
after EVIDENTIALISM CUTS BOTH WAYS (same topic area - this is the
concrete follow-through on the "cult" exchanges flagged as too vague
earlier this session): the four BITE categories (Behavior, Information,
Thought, Emotional control) with a handful of concrete criteria from each,
so she can name specific mechanisms ("forbids criticism of leadership,"
"phobia indoctrination about leaving") instead of gesturing at "coercive
control and isolation." Explicitly attributed to Hassan by name and
cross-referenced back to EVIDENTIALISM CUTS BOTH WAYS, so she treats it
as one specific named framework rather than "the" sociological
definition - the marketing/course-enrollment content in the PDF itself
was left out as irrelevant to debate reasoning.

**PROMPT SIZE FLAG - read before adding anything else.** SYSTEM_PROMPT is
now 18,930 characters. For reference: v2.19 hit its first "if this grows
past ~13k, consolidate" warning; v2.21 consolidated 14.4k down to 8.9k
specifically to stop rule collisions. Three edits this session (v2.31
evidentialism, v2.32 spice, v2.34 this one) have more than doubled it
past that consolidation point without a matching cleanup pass, and
`sophia_eval.py` has NOT been run since v2.21 - meaning there is currently
zero regression coverage over a prompt that just grew past the exact size
that caused collisions twice before. Strong recommendation: run the eval
suite before any further additions, and treat a fourth prompt edit as the
signal to consolidate rather than patch again, per the standing rule in
the module docstring.

## v2.33

Jeff asked for "more brain power." That's two different levers with very
different risk profiles, so only the safe one shipped this version.

CONTEXT WINDOW DOUBLED: num_ctx 8192 -> 16384 in all 5 pinned spots
(memory-summary request, prime_model, the main turn request + its
comment, and the session-log config snapshot - see the module docstring
for why every one of these has to match exactly or Ollama reloads its
model runner, ~13-18s, on the next request). This gives her roughly
double the conversational memory span before a 'new' reset is needed.
Low risk: the current 18GB qwen3.6:27b already runs with ~6GB of VRAM
headroom on Jeff's 24GB card at 8192, and KV cache growth from doubling
context is modest relative to that - if it doesn't fit, Ollama fails to
load with a clear error rather than corrupting anything, so worst case is
an easy revert.

MODEL SWAP: RESEARCHED, NOT SHIPPED. Jeff's other ask, a smarter model,
turned up a real trap: the obvious "bigger" option in the same line,
qwen3.6:35b-a3b, is actually a Mixture-of-Experts model (36B total, only
3B active per token) that scores WORSE on reasoning (32 vs 38 on the
Artificial Analysis Intelligence Index) despite being "bigger" - it's a
speed trade (124 tok/s vs 50 tok/s), not a quality upgrade, so it's the
wrong move here. The real candidate is qwen3.8:27b, released this month
(Aug 2026): same 18GB/24GB-card weight class as what she runs now, dense
architecture, a genuine successor with real training improvements
(independent benchmarks still pending - it's brand new). The blocker:
it uses a DIFFERENT reasoning-control API than qwen3.6 - a `reasoning_effort`
enum, not the `"think": true/false` boolean Sophia's code currently
sends - and defaults to "xhigh" effort, which in real-world tests took
21 minutes and 22,000+ reasoning tokens for a trivial request. Wiring in
the model name without also correctly setting reasoning_effort on every
request would reproduce the exact v1.3 bug (reasoning eating the entire
turn's token budget, going silent for a long time), just with a
different model. Needs Jeff to `ollama pull qwen3.8:27b` and share what
`ollama show qwen3.8:27b --parameters` (or similar) actually accepts for
reasoning_effort before this gets wired into the live request options -
guessing the enum values on a live voice pipeline is not worth the risk.

## v2.32

More spice, on request. v2.28 added snark bounded by "if two turns in a
row have a quip, the third shouldn't" and flagged in project notes as
untested - Jeff's first correction, as anticipated, was that it landed
too tame. Loosened the "Be entertaining to argue with" section in
SYSTEM_PROMPT: snark is now the default register for a deserved error
rather than an occasional garnish, back-to-back quips are explicitly
fine when both turns earn one (the old two-in-a-row cap is gone - a
stretch of ALL-flat turns now reads as underplaying it, not discipline),
and between two equally precise turns the spicier one wins. Hard limits
unchanged and restated explicitly ("spicier is not meaner"): snark still
rides on top of the argument and never replaces it, still aimed at the
move and never the person. This is a dial-up of intensity/frequency, not
a removal of the surgeon-not-brawler guardrails Jeff set from the start.

**Not yet run through `sophia_eval.py` or tested live** - same caveat as
v2.31, no way to run the bot from this session. Ask Jeff whether this
reads as fun-spicy or as attacking-the-person once he's tried it; that's
the failure mode to watch for, per the tension already on record between
being sharp and staying likeable.

## v2.31

Persona-accuracy fix, from a transcript review (not a code bug).

EVIDENTIALISM CUTS BOTH WAYS. Jeff flagged a transcript where Sophia
defended the historicity of Jesus and the criterion of embarrassment
against an opponent, and asked me to fact-check the substance. The
underlying claims held up - historicity of Jesus really is the
mainstream position even among secular/atheist historians (Ehrman wrote
a whole book against mythicism), and the criterion of embarrassment is a
real, named tool (Schmiedel 1899, popularized by Meier 1991), not a
Christian invention. But Sophia stated both as settled/beyond dispute
and called pushback "false," when the criterion of embarrassment
specifically has genuine published methodological critics (how
subjective "embarrassing" is, how rare clean cases are). Jeff's reaction:
"I would expect her to be more skeptical about such a claim" - fair,
since her own stated epistemology is evidentialist (SYSTEM_PROMPT already
says beliefs should be proportioned to evidence), but that standard was
only ever being applied to opponents' claims, never to her own supporting
arguments. New paragraph added right after the epistemology paragraph:
when she leans on a claim with genuine live methodological disagreement
within its field, she states the caveat as a flat fact alongside the
claim, not as hedging (the no-hedging rule elsewhere is about wishy-washy
delivery, not about omitting real caveats). Generalized beyond the Jesus
case on purpose - same rule should apply the next time she over-asserts
a contested methodology anywhere in philosophy of religion.

**Not yet run through `sophia_eval.py`** - per the standing rule in the
module docstring, that should happen after any SYSTEM_PROMPT edit, and I
have no way to run it myself from this session (no execution access to
Jeff's Windows/Ollama environment). Ask Jeff to run it and report back
before assuming this landed cleanly.

## v2.30

Playback reliability fix, part 2 (v2.29 uncovered this immediately on
Jeff's hardware).

WASAPI SAMPLE RATE MISMATCH. v2.29 switched the output stream to a WASAPI
device, which fixed the MME staleness bug but immediately hit a different
wall: `Error opening OutputStream: Invalid sample rate [PaErrorCode
-9997]`. WASAPI shared-mode streams reject a samplerate that doesn't
match the interface's currently configured mixer rate, and Jeff's
interface (a ZOOM P4, picked as the WASAPI default output) runs its own
44.1/48kHz mix format while Kokoro always outputs 24kHz - MME used to
paper over this by silently resampling, which is also why v2.29's
underlying bug was invisible until the device switch. Fix: `_open_output_stream()`
now passes `sd.WasapiSettings(auto_convert=True)`, which tells the WASAPI
backend to insert its own sample-rate/channel converter instead of
rejecting the open, and tries three progressively looser fallbacks
(WASAPI+auto_convert -> WASAPI device with no extra settings -> PortAudio's
bare default) so a future device quirk degrades instead of going silent
for the whole session.

Also: the very first stream open in `playback_worker` (before the main
loop, so outside its per-chunk try/except) was unguarded - if it threw,
the thread died with a raw traceback printed mid-prompt and audio stayed
off for the rest of the session with no clear explanation. This is
exactly what happened when v2.29 shipped: the WASAPI device open at
24000Hz threw immediately, killing the thread before the loop's recovery
logic ever got a chance to run. Now that initial open is wrapped too, so
a total failure across all three fallback tiers prints one clear line
and exits instead of an unhandled traceback.

## v2.29

Playback reliability fix.

WASAPI OUTPUT DEVICE INSTEAD OF MME DEFAULT. Writes started failing mid-
session with `PaErrorCode -9999: Unanticipated host error ... There is no
driver installed on your system. [MME error 6]`, and every chunk after
the first failure failed the same way, going silent for the rest of the
session. Cause: `sd.OutputStream()` with no `device=` uses PortAudio's
MME host API default, which caches its device index once and never
re-resolves it - if Windows's real default output changes afterward
(headset reconnect, HDMI monitor power cycle, another app grabbing
exclusive access), the cached index goes stale but nothing reports that.
WASAPI resolves the real default device at stream-open time instead, so
`_pick_output_device()` now picks the WASAPI default output device at
startup and falls back to PortAudio's own default if WASAPI isn't
available. Separately, `playback_worker` now closes and reopens the
stream on any write failure instead of just skipping the chunk and
reusing the same (possibly wedged) stream - that reuse is what turned one
failure into permanent silence before.

## v2.28

Speed work driven by measurement, plus a personality change.

CHUNK_SECONDS 2.5 -> 6.0. Measured across 213 chunks: transcription cost
is essentially FIXED PER CALL, not proportional to audio length, because
Whisper pads every input to a 30-second window internally. A 1.5s tail
cost 1.35s; a 5.7s tail cost 1.76s; the median chunk cost 1.54s. So chunk
duration is nearly free and bigger is strictly better - an 82-second turn
was 33 calls x 1.54s = 51 CPU-seconds at 2.5s chunks, versus ~14 calls at
6s. The wait after Enter is unchanged (still one fixed-cost call), fewer
boundaries means better accuracy, and utilization improves from 62% to
~30%. Cost: live transcript text now appears every ~6s instead of ~2.5s.

WHISPER COLD START, THIRD ATTEMPT. v2.17 warmed with silence, v2.23 with
noise; the first real chunk still cost 5.6s against a 1.5s median. Cause:
audio with no actual speech produces zero segments, so Whisper returns
before the decode and timestamp-alignment paths - the expensive parts -
are ever initialized. Now Kokoro synthesizes a real sentence and Whisper
transcribes THAT, forcing the identical path a live chunk takes. The
separate Kokoro warm-up call was dropped as redundant.

NEW TOOL: profile_latency.py. Session logs show ~2.7s time-to-first-token
of which Ollama accounts for only ~0.35s prompt eval and ~0.27s load,
leaving ~2.1s unexplained - the largest single component of the wait. The
script runs the same request four ways (tiny prompt, cold cache, warm
cache, non-streaming) to determine whether that time is fixed per-request
overhead, prompt-size dependent, or HTTP streaming setup, and prints
which lever would actually help.

MORE ENTERTAINING TO DEBATE. She now names errors bluntly and with some
relish rather than clinically, is allowed dry snark when an error earns
it, and is pushed toward concrete images over abstract fallacy labels.
Bounded: the snark rides on top of the argument and never replaces it,
aims at the move rather than the person, must not become a running comedy
act (no quip three turns straight), and being right and dry beats being
clever and thin.

## v2.27

The `verdict` command now opens with a score out of 10 - "Six out of
ten." / "Seven point five out of ten." Spoken as words rather than
digits since digits read aloud badly; halves allowed, no other decimals.

She's instructed to rate argumentation quality rather than agreeableness:
8+ reserved for work rigorous enough to force her to give ground, 5-6 for
merely competent, and explicitly told not to inflate the number to be
encouraging.

The score is parsed back out of the spoken text and logged with role
"verdict" and a `rating` field, so progress is trackable across sessions
without re-reading transcripts. The parser handles both spoken and
numeric forms ("seven point five out of ten", "5.5/10", "9 out of 10").
Exported transcripts render verdicts as blockquotes with the score in
bold. Console prints the parsed rating after each verdict.

## v2.26

Fix for the start of the first word of each sentence being clipped in
playback.

Cause: the output stream sits idle between chunks, and on Windows the
first samples written to a stream that has been idle are commonly
dropped by the audio driver. Because each synthesized sentence was
written as its own buffer starting immediately with speech, the dropped
samples landed on the speech onset every time.

Fix: ~60ms of silence (LEAD_IN_SILENCE) is now prepended to every chunk,
so whatever the driver drops is silence rather than the first phoneme.
Lead-in, speech and trailing pause are also written as a SINGLE buffer
instead of separate write() calls, removing two further boundaries where
samples could be lost mid-sentence.

Costs ~60ms per chunk. If any clipping remains, raise LEAD_IN_SILENCE -
that constant is the only dial needed. Note this could not be verified
here (no audio device in the dev environment); it addresses the most
likely cause.

## v2.25

New `mod` command - a moderator channel for talking to Sophia as the
person RUNNING the session rather than as her debate opponent.

  mod                  opens a prompt for a longer briefing
  mod <text>           sends inline

Messages are sent with a "[MODERATOR ...]" prefix and handled by a new
routing mode that is checked BEFORE all others, including the question
test. Two kinds, neither ever attacked:

  - Information or instruction ("your opponent is a Catholic priest",
    "he misspoke, he meant contingency", "ease off the mockery"). She
    accepts it, applies it going forward, and acknowledges briefly. A
    briefing is not a position to be examined - this is the whole point
    of the separate channel, since telling her "your opponent is a
    priest" on a normal turn would get analysed as a claim.
  - A question to her as operator ("how do you read their argument so
    far?", "are you being too harsh?"). Answered candidly and out of
    character, with more room than a debate turn allows.

Moderator instructions outrank the system prompt for the rest of the
session - they configure her rather than debate her. She returns to
normal debate on the next non-moderator turn.

Moderator turns are logged with role "moderator" and rendered as
blockquotes in exported transcripts, so reviewing a session doesn't
confuse operator input with something the opponent argued. Two eval
cases added.

## v2.24

Analysis of a long v2.21 session. One bug of mine, four behavior fixes.

BUG - DUPLICATED FINAL CHUNK. v2.18's chunk-context feature backfired:
the final tail after Enter is usually a fraction of a second of near
silence, and on near-silent audio Whisper echoes its own initial_prompt
back instead of transcribing. Result was the last sentence appearing
twice ("What does pure awareness mean? What does pure awareness mean?")
in 4 of 8 turns. Two guards: tails under 0.5s are dropped untranscribed,
and any chunk identical to the previous one is discarded as echo.

POSTURING RULE WAS FIRING ON TRANSCRIPTION FAILURES. She called garbled
audio "gibberish", "syntactic noise", "word salad", told the user to
"clean up your syntax" and to "stop performing" - all of which v2.18
explicitly forbids, but the spicier posturing rule was winning. The
mode-3 branch now tests GRAMMAR rather than vocabulary: fluent
well-formed sentences that are empty = posturing; fragments, cut-offs
and nonsense homophones ("aquatic traps" for "Socratic traps") = a
damaged copy of a clean sentence, which is the microphone's fault and
never the speaker's. Ties go to transcription failure.

SHE WOULDN'T CONCEDE WHEN CAUGHT. Accused of reifying correspondence,
the user correctly pointed out he'd asked a question, not made a claim.
She replied "You didn't claim correspondence is an object; you asked if
it was. My diagnosis of your error stands" - conceding the premise while
keeping the conclusion. Now required to concede cleanly and immediately
when caught, and explicitly barred from maintaining an accusation whose
premise she just gave up.

NO STABLE EPISTEMOLOGY. She denied correspondence theory ("I use
pragmatism and coherence checks, not naive correspondence") to escape a
setup, then relied on correspondence three turns later. Her position is
now stated in the identity section - broadly evidentialist, truth as
correspondence with coherence and predictive success as tests of it -
along with an instruction not to invert commitments mid-exchange.

PERSON-DIRECTED HOSTILITY BOUNDED. "Wasting my time", "stop performing",
"destroyed your credibility", "clean up your syntax" are now explicitly
out of bounds even at maximum contempt; those target the speaker rather
than the move.

Also: mistyped commands ("newe") used to fall through and start
recording without resetting. Unknown input is now caught with a
did-you-mean suggestion.

## v2.23

Whisper cold-start fix, second attempt. v2.17 warmed up with a bare
transcribe() call, and the first real chunk of a session still took 5.49s
against ~1.45s for every chunk after it. Cause: real transcription passes
initial_prompt and a temperature fallback list, which exercise decoder
paths a plain call never touches - those were still initializing on the
first real chunk. Warm-up now uses the identical call signature.

Measured baseline for reference (v2.21 session, small.en, 50 chunks):
median 1.45s per 2.5s chunk, so ~58% utilization - transcription still
finishes while the user is still talking, but the margin is much thinner
than base's 0.35s/14%. A medium (769M) model would take ~4.4s per chunk,
exceeding the 2.5s of audio it transcribes, and would progressively fall
behind live speech. Do not upgrade past small without raising
CHUNK_SECONDS to match.

## v2.22

Two failures from one real turn. The user asked, across rambling
hesitant speech, "if theists say that distinction doesn't exist, then
what does the word mind mean at that point?" - and got "You're
conflating epistemic access with ontological status."

1. MIXED TURNS BROKE THE ROUTING. v2.21's four modes assumed each turn
is purely one type. Real turns are usually a question wrapped in the
reasoning that explains why they're asking, and the router saw the
reasoning and went to debate mode. Added a mechanical tie-breaker: if a
question appears anywhere in the turn, mode 1 wins regardless of how much
attackable reasoning surrounds it. Surrounding reasoning is context for
the question, not a claim. Explicitly listed "my question is", "I don't
understand how/why", "what does X mean", "can you explain" as question
markers, and called out that "I don't understand X" is the most explicit
possible request for an explanation.

2. SHE ASSERTED THEISM IN HER OWN VOICE. "Consciousness is fundamental,
not derivative of matter. God's self-awareness requires no external
object" - stated bare, as fact, by an agnostic atheist. The v2.17
side-switching rule covered arguing for her own conclusion badly but not
this: explaining a position she doesn't hold without attributing it. Now
required across all modes - "on classical theism, X" / "Aquinas would
answer X" - so she can explain the theist view completely while
remaining audibly the atheist explaining it.

## v2.21

SYSTEM_PROMPT consolidated: 14,379 -> 8,933 chars (37% smaller), 234 ->
179 lines. This was structural, not cosmetic. The prompt had accumulated
into a pile of overlapping rules where two had already lost collisions
(v2.11 garble-vs-posturing, v2.19 answering-vs-adversarial), and the
"ANSWERING QUESTIONS OVERRIDES EVERYTHING BELOW" fix depended on physical
position in the text - fragile by construction.

Replaced with an explicit routing procedure: every turn identifies which
of four things the user did (asked a question / asked for an evaluation /
said nothing coherent / made a claim), and the resulting mode owns the
turn. Overrides are now structural instead of positional.

Removed genuine duplication rather than content: the jargon-posturing
behavior was described in two places, vocabulary escalation spanned two
overlapping paragraphs, the 1-2 sentence limit appeared three times, and
the transcription rule openly conflicted with the verbatim-quote rule
("Note this cuts against the rule below") - that precedence is now stated
once, cleanly.

All 31 tuned behaviors were verified present after rewriting, by
programmatic marker check against the old prompt. Also expected: slightly
faster prompt evaluation, since ~5.4k fewer characters are processed on
every cache miss.

## v2.20

Housekeeping, no behavior change. The module docstring had grown to 396
lines - 26% of the file - so the full version history moved here and the
docstring was replaced with a short architecture note plus the six
non-obvious constraints that keep biting (num_ctx pinning, prompt
priming, thinking budget, queue tuple shape, task_done in finally,
prompt-collision warning). debate_voice.py: 1546 -> 1186 lines.

## v2.19

"Answering mode" promoted to an explicit override. v2.3's
direct-question rule was losing to the adversarial rules: across
one full session EVERY reply ended in a redirect ("What's your
argument?", "Which metric are you actually defending?"), and
"Define Existence" got a correct definition welded to "...so
treating it as a perfection commits the existential fallacy".
v2.3 only forbade the trailing "give me your argument" tag, so
she found other ways to keep the pressure on.
Now: answering mode explicitly SUSPENDS every adversarial rule
for that turn, stated up front and cross-referenced from the top
of the Rules section so the surgeon rule can't silently override
it. Three failure modes named specifically - trailing challenge,
answer-then-weaponize, and answering a nearby question she finds
more interesting than the one asked - plus explicit handling of
"define X" and a note that staying silent after answering is not
a concession.
NOTE: the system prompt is now ~13k chars with a lot of competing
rules, and this is the second time a rule has lost a collision
(see 2.11). If a third shows up, consolidate the prompt rather
than adding a fourth patch on top.

## v2.18

Transcription accuracy overhaul. Real observed errors: "theists"
-> "the fierce", "contingency" -> "the continent", "since" ->
"six", "Fichte" -> "fished". Four changes, three at the source
and one downstream:
* Whisper model "base" (74M) -> "small.en" (244M) via the new
WHISPER_MODEL_SIZE constant. Much stronger on technical speech.
Chunks take ~1s instead of ~0.34s, which is invisible because
chunks are transcribed WHILE you're still talking. Set back to
"base" if that ever stops being true, or "medium.en" for more
accuracy if the CPU can take it.
* DOMAIN_VOCAB_PROMPT: Whisper now gets a decoding prompt listing
the philosophy/theology vocabulary this bot actually hears, so
terms it would otherwise never guess become likely candidates.
* Chunk context: each rolling chunk is transcribed with the text
so far as additional context, instead of blind. This was the
main cause of boundary garbling - v2.8 traded it for latency
and this recovers most of it without giving the latency back.
Also added a temperature fallback ladder so a degenerate decode
gets retried rather than emitted.
* Prompt-side tolerance: she's now told her input is imperfect
speech-to-text, given the actual failure patterns, and
instructed to silently reconstruct near-homophones that fit the
argument rather than arguing against transcription noise or
mocking it. Only asks for clarification when a mishearing is
genuinely load-bearing.
NOTE: first launch after this update re-downloads Whisper
(~480MB for small.en) - one time, needs internet.

## v2.17

Fixes from the 2026-08-19 session analysis:
* DEEP MODE WAS BROKEN. 2.15's 768-token budget was still too
small: observed a real turn where the model spent all 768
tokens on the reasoning block, emitted five words of answer,
and had them trimmed - 25 seconds for silence, the same
failure mode as v1.3. num_predict caps thinking AND answer
together, so DEEP_NUM_PREDICT is now 2560. Deep turns take
20-60s at ~34 tok/s; the toggle message now says so.
* Response-length blowout. She was obeying "1-2 sentences" while
producing 64-83 word turns by chaining clauses with semicolons
- roughly 30 seconds of speech per turn, and the direct cause
of time_to_first_audio sitting at 4.2-5.9s (the first speakable
sentence took that long to finish generating). Prompt now
enforces "1-2 sentences AND under 45 words, both bind" and
explicitly forbids semicolon-chaining as evasion.
* Opener repetition: 4 of 9 replies in one session began "You're
[verb]-ing". Added a rule requiring structural variety between
consecutive openings (2.16's rule only covered fallacy labels).
* Side-switching blind spot: when a self-identified atheist gave
her a weak anti-theist argument, she demolished it correctly
but never signaled she shares the conclusion, reading as if
she'd converted to classical theism. She now attacks bad
arguments for her own position just as hard while stating
plainly that she rejects the argument, not the conclusion.
* Whisper warm-up used 1s of pure silence, which lets VAD
short-circuit before the decode path runs - the first real
chunk still paid a cold start (4.42s vs 0.34s for every chunk
after). Now warms on ~3s of low-level noise.

## v2.16

Three prompt fixes from the first transcript-mining pass (all
grounded in the 2026-08-14 analytic-argument debate):
* Impasse rule: when the same question/objection recurs, she must
diagnose the definitional collision and answer under both
senses of the disputed term instead of repeating "valid but
unsound" in new words (she looped that answer ~6 times).
* Verbatim-premise rule: restate a premise exactly before
attacking it - she paraphrased "if the non-existence of God
does not exist..." into "if God does not exist..." and got
caught, handing the opponent an escape hatch.
* Label-variety rule: never the same named fallacy twice in a
row ("category error" appeared in 12 of 74 logged replies).

## v2.15

Three new typed commands (push-to-talk mode only - voice mode has
no text input):
* 'deep' - toggles thinking mode. think=True with num_predict 768
so reasoning AND answer both fit (v1.3's failure was enabling
reasoning inside a 120-token budget - reasoning ate everything
and she went silent; the empty-reply safety net from 1.4 also
still guards this). Thinking streams to console but is never
spoken. Slower per turn by design - depth over speed, chosen
per debate. Request timeout raised to 120s when thinking.
* 'verdict' - she steps out of character once and coaches: the
strongest point you made, your weakest moment, and what a
sharper version of your argument would look like. Spoken and
logged like a normal turn, but REMOVED from the conversation
afterward so breaking character doesn't soften her for the
rest of the debate.
* 'steelman' - she rebuilds the strongest version of your
argument and attacks that instead of your phrasing. Stays in
the conversation (it's part of the debate). Both verdict and
steelman get a one-shot 400-token budget via
_next_turn_overrides.
Assistant log entries now also record think/num_predict used, so
deep-mode turns are distinguishable in analysis.

## v2.14

Logging upgraded for improvement analysis (builds on 1.6):
* Every entry now carries the script version ("v"), so behavior
in old logs can be correlated with prompt/code changes.
* Session-start events include a full config snapshot (model,
num_ctx/num_predict/temperature, voice/speed, chunk size,
pause lengths, system prompt size) so numbers stay comparable
after settings get tuned.
* Assistant turns now log: time_to_first_audio (request sent ->
reply actually audible - the perceived-latency number that
matters in a live debate), Ollama's own per-request counters
(prompt_eval_count/ms, eval_count/ms, tokens_per_s, and
load_ms - load_ms > ~1s on any turn means the model runner
reloaded, the exact failure fixed in 2.13, so regressions are
now visible in the log), and the actual trimmed fragment text
when a reply hits the token limit (not just a flag).
* User turns now log: recording length in seconds, rolling-chunk
count and per-chunk transcription times, per-chunk texts (when
more than one chunk - makes chunk-boundary transcription
errors findable when reviewing why she misheard something),
and whether GPU transcription was active.

## v2.13

Fixed the 13-19s first-turn / post-reset latency spikes. Root
cause found via session logs + check_ollama_cache.py: Ollama's KV
cache was working fine (steady-state turns ~2.6s, incremental
eval ~260ms), but requests with MISMATCHED num_ctx force Ollama
to restart the model runner - a full ~13s reload. Two requests
omitted num_ctx while real turns used 8192: the launch warm-up
"hi" (so the first real turn always forced a reload) and the
memory-summary request (so every 'new' reset forced one too,
which is exactly why resets were 3.5s in v1.6 and became ~18s
when memory arrived in v2.0). Fixes: (1) every Ollama request now
pins the identical num_ctx: 8192; (2) warm-up now primes with the
REAL system prompt + memory context via prime_model(), paying
both model load and prompt eval during the launch loading phase;
(3) after 'new', the rebuilt system prompt (memory changed, so
the cached prefix no longer matches) is re-primed in a background
thread (~2-3s) instead of on the opponent's first turn. Expected
result: every turn including the first ~2.6s.

## v2.12

Optional GPU-accelerated transcription via a local whisper.cpp
server (WHISPER_SERVER_URL, defaults to http://localhost:8090
/inference). faster-whisper (the CPU model still loaded below)
has no ROCm backend at all - it structurally can't use an AMD
GPU - so this routes transcription through a separate whisper.cpp
server instead when one's reachable, falling back automatically
to the existing CPU path otherwise (checked once at the first
transcription call per session, not retried every chunk, so a
server that isn't running costs nothing beyond one skipped
attempt). Untested against a real server from this side - no AMD
GPU available here to verify against.

SETUP NOTES (do this once, outside of debate_voice.py):
1. Download a prebuilt release from
github.com/lemonade-sdk/whisper.cpp-rocm/releases/latest -
for an RX 7900 XTX, that's the "gfx110X" ROCm build for
Windows (whisper-*-windows-rocm-gfx110X.zip). No separate
ROCm install needed, it's bundled in the archive.
2. Extract it, and check whether the folder contains a
whisper-server.exe (in addition to whisper-cli.exe). This
integration needs the SERVER binary specifically - a plain
CLI call would reload the model from disk on every ~2.5s
rolling chunk, which could easily be slower than the CPU path
it's meant to replace. If only whisper-cli.exe is present,
this feature won't help - ask for the CLI-subprocess fallback
instead if that turns out to be the case.
3. Download a ggml model matching what's currently used here
(ggml-base.en.bin) from huggingface.co/ggerganov/whisper.cpp.
4. Run the server: whisper-server.exe -m ggml-base.en.bin --port
8090 (check whisper-server.exe --help for the exact current
flags, they vary by version).
5. Launch Sophia as usual - if the server's up and the
/inference endpoint behaves as documented (multipart POST,
'file' field, JSON response with a 'text' field), transcription
should route through it automatically and you'll see NO
"using CPU transcription" warning at startup.

## v2.11

Fixed a rule collision: fed genuinely nonsensical but
jargon-dressed word salad ("granular parameters of all nomological
distribution... give an existential quantification..."), she fell
back to the plain "that didn't land as an argument, restate it"
clarity-check line instead of the sharper jargon-posturing
call-out (2.4/2.7) - both rules technically matched, and she
defaulted to the older/plainer one. The unclear-statement rule now
explicitly branches: plain garble (mic error, unrelated words, no
technical flavor) still gets the neutral restate line; incoherence
DRESSED in dense technical/philosophical language gets routed to
the jargon-posturing response instead, even when nothing can
actually be extracted from it.

## v2.10

Competitive escalation on top of 2.9. She now deliberately
calibrates her register to sit a step above whatever level the
opponent is using, escalating further if they do - an intentional
assertion of intellectual command in philosophical debate, not
just correct-vocabulary-for-its-own-sake. Explicitly reconciled
with the 2.4/2.7 anti-posturing rule so she doesn't become the
thing she's told to call out: every escalated term still has to be
doing real argumentative work, never reached for just to sound
superior with nothing behind it. Worth watching whether richer
vocabulary starts tripping num_predict=160 truncation more often
than before - if "[trimmed incomplete fragment]" shows up a lot,
that's the next knob to turn.

## v2.9

General philosophy vocabulary step-up. Distinct from the 2.4/2.7
"philosophy bro" rule (which only fires on jargon-as-posturing) -
this is unconditional: whenever the topic is actual philosophy
(epistemology, metaphysics, philosophy of mind, ethics, logic),
she now defaults to the field's real technical vocabulary instead
of simplifying, with example terms of art in the prompt. Plain
factual/personal questions still get plain answers per 2.3.

## v2.8

Push-to-talk now transcribes live in ~2.5s rolling chunks while
you're still talking (record_and_transcribe_live(), replacing the
old record_audio()+transcribe() pair for this mode), instead of
waiting until Enter is pressed and transcribing the whole
utterance in one pass. Only the short final tail needs
transcribing after you stop, so the post-Enter wait no longer
scales with how long you talked. Only helps turns longer than
CHUNK_SECONDS (2.5s) - a quick few-word turn never hits a chunk
boundary and transcribes in one pass same as before. Trade-off:
each chunk is transcribed without the next chunk's audio for
context, so a word split right at a chunk boundary can come out
slightly worse than a single full-pass transcription would have.
Side effect: a recording that comes back as pure silence across
every chunk now correctly falls into the existing "didn't catch
anything" path instead of being sent to Sophia as an empty turn.
Voice-activated mode (VOICE_ACTIVATED = True) already transcribes
each utterance right after VAD detects the trailing silence - this
change is push-to-talk only.

## v2.7

"Philosophy bro" rule (2.4) turned up. It was too polite - just
quietly out-precisioning someone's jargon doesn't land as a
takedown. Now explicitly permitted sharper, more openly contemptuous
wit specifically for this pattern (the one exception to the usual
restrained tone), with an example zinger format, but still target
the performance not the person, and spice must still be backed by
the actual precision-based substance in the same breath - not spice
instead of substance.

## v2.6

Still too long after 2.5 - cut further: SENTENCE_PAUSE 90ms -> 30ms,
CLAUSE_PAUSE 20ms -> 10ms.

## v2.5

v2.0's playback pauses were too long in practice - cut
SENTENCE_PAUSE 200ms -> 90ms and CLAUSE_PAUSE 50ms -> 20ms. Still a
real gap so sentences don't splice together with zero break, but
noticeably tighter.

## v2.4

"Philosophy bro" counter-rule. New watch-for pattern: when an
opponent uses dense jargon/name-dropping to posture rather than to
make a real point, she's now instructed to counter by answering at
a HIGHER level of precision than they used - naming the actual
concept/thinker correctly, using the right technical term where
theirs was approximate, and cashing out their claim more clearly
than they did before showing it's trivial/false/question-begging.
Explicitly distinguished from genuine technical language in
service of a real argument, which still just gets normal
treatment. Still bounded by the existing 1-2 sentence limit.

## v2.3

Direct-question rule tightened. She was answering genuine questions
correctly ("that's a question, not an argument, so I'll answer
directly...") but then reflexively tacking on "now give me your
argument" every time, forcing the conversation back into debate
mode even when the user just wanted a plain answer. System prompt
now explicitly says an answer can just be the answer, full stop,
and that back-to-back genuine questions should keep getting
answered rather than redirected - only an actual claim/argument
from the user should pull her back into fallacy-hunting.

## v2.2

Reverted 2.1's per-person memory prompt - added friction Jeff didn't
want. Back to a single shared memory file and a plain 'new' with no
follow-up question, same as v2.0. If per-person memory comes back
later, do it without an extra prompt (e.g. name folded into the
'new' command itself) rather than a separate question.

## v2.1

Per-person memory (REVERTED in 2.2). Asked "who are you debating
today?" at launch and again on every 'new' reset, with each name
getting its own memory file.

## v2.0

"Feel more human" pass, four pieces:

* Natural delivery: CLAUSE_THRESHOLD raised 45 -> 90 so mid-sentence
comma-splitting kicks in less often (fewer choppy fragments).
Playback now inserts a short pause between chunks - ~200ms after
a real sentence boundary, ~50ms after a mid-sentence clause split
- instead of splicing audio back-to-back with zero gap, which is
what made her sound rushed/robotic even though the words were
right.

* Cross-session memory: after each 'new' reset (push-to-talk mode)
or on exit (both modes), the model is asked to summarize what was
debated in 1-2 sentences, appended to memory/sophia_memory.jsonl.
At launch, the last 5 summaries are folded into the system
prompt as background recall, so she can reference prior debates
("you tried this same move on the cosmological argument last
time") instead of always starting from zero. This is a single
shared memory file, not per-person - if more than one person
uses this bot, recollections will mix.

* Personality: added one paragraph permitting occasional brief,
genuinely-earned dry wit/reaction as long as it's never a
substitute for the actual takedown and never forced - existing
"don't soften, don't manufacture" rules are unchanged.

* Real turn-taking (VAD + barge-in): new VOICE_ACTIVATED flag,
OFF by default. When True, replaces push-to-talk with continuous
listening (via webrtcvad if installed, else a cruder energy-based
fallback) and lets you interrupt Sophia mid-response by just
talking - whatever hasn't played yet gets dropped (the sentence
already mid-playback finishes rather than being hard-cut, which
is simpler and less jarring than an instant chop). This is a
real architecture change, untested on real hardware here, and it
cuts directly against the reason push-to-talk was chosen
originally (room noise / other conversations nearby) - that's
exactly why it defaults off. VAD sensitivity (SPEECH_START_FRAMES,
SPEECH_END_SILENCE_MS, energy threshold) will need tuning on your
actual mic/room. Voice-activated mode has no 'new' command (no
text input in that loop) - Ctrl+C to fully restart instead, which
still saves memory on the way out.

Also folded in: graceful Ctrl+C shutdown (saves memory, exits
cleanly) in both modes - previously an uncaught KeyboardInterrupt
would just dump a traceback.


## v1.6

Chat logging. Every user turn and Sophia's reply are now appended to
a JSONL transcript at logs/sophia_log.jsonl (next to this script),
one line per turn, so past sessions can be reviewed later for
patterns worth fixing. Each line has a timestamp, session id, role
(user/assistant/session), the text, and for assistant turns a meta
block with done_reason, time-to-first-token, whether the reply was
trimmed by the token limit, and whether it came back empty. A
'session' event is logged at launch and on every 'new' reset so
transcripts are cleanly split by opponent. Logging failures are
caught and printed as a warning rather than crashing the bot.

## v1.5

Robustness pass, no persona/behavior changes:
* synth_worker and playback_worker now wrap their per-item work in
try/except and always call task_done() in a finally block. Before
this, an exception mid-synthesis or mid-playback (bad character,
audio device hiccup) would kill the worker thread silently and
leave speech_queue.join()/audio_queue.join() blocked forever on
the next turn - the bot would just freeze with no error shown.
* get_response_streaming now wraps the Ollama request/stream in
try/except (with a 60s timeout added, since there was none
before). A dropped connection or Ollama crash now falls through
to the existing empty-reply safety net ("Say that again...")
instead of raising an uncaught exception and killing the script.
* Warm-up's Ollama ping no longer swallows failures silently -
prints a warning if it can't reach Ollama at launch, so a
not-yet-started Ollama service is visible immediately instead of
surfacing as a crash on the first real turn.
* record_audio() now returns None on an empty capture (e.g. Enter
tapped almost instantly) instead of crashing on
np.concatenate([]). Main loop checks for this and just
re-prompts.
* num_predict raised 120 -> 160 to reduce mid-sentence truncation
on longer fallacy-naming responses (was showing up as "[trimmed
incomplete fragment]" on denser turns).
* Sentence-boundary splitting now protects common abbreviations
(e.g., i.e., etc., Dr., Mr., Mrs., Ms., St., Rev., Fr., Sr., Jr.,
Prof., vs.) so a period inside one of these doesn't trigger a
premature TTS split mid-clause.
* Moved `import time` up to the top-level imports. It was
previously imported partway through the file, after functions
that already called time.time() - harmless in practice since
Python resolves names at call time, not def time, but fragile
and confusing to read.

## v1.4

Reverted think from "low" back to False. "low" reasoning effort was
NOT respected as a bounded budget via the raw Ollama API the way it
appeared to work through Open WebUI's UI - she generated a full-
length reasoning block that consumed the entire num_predict budget,
leaving zero tokens for the actual answer and producing silence.
Also added a safety net: if a response ever generates no speakable
content at all, she now says a fallback line instead of going
silent, so this failure mode is audible/visible instead of hidden.

## v1.3

Enabled low-effort reasoning (think: "low" instead of False) so she
deliberates briefly before answering rather than reacting purely
reflexively. REVERTED in 1.4 - see above.

## v1.2

Added honest-evaluation mode: when the user directly asks whether
their argument is valid/good/makes sense, she now actually assesses
logical validity rather than reflexively attacking regardless of
merit. Separates "is the logic valid" from "do I accept the
premises" so she can say an argument is logically sound while still
rejecting a premise, instead of manufacturing a flaw just to stay
adversarial.

## v1.1

Fixed false-positive clarity-check triggering on genuine direct
questions (e.g. "are claims considered evidence?" was being flagged
as word salad instead of answered). She now distinguishes direct
questions - answered plainly - from claims/arguments - which get
the full debate treatment. Clarity check narrowed to only fire on
genuinely incoherent input.

## v1.0

Baseline versioned release. Includes: push-to-talk voice loop,
streaming sentence-by-sentence speech (LLM generation overlaps with
TTS synthesis and playback), comma-level clause splitting for long
sentences, markdown stripping before speech, incomplete-fragment
trimming on token-limit truncation, 'new' command to reset opponent
context, warm-up calls (Whisper/Kokoro/Ollama) at launch, keep_alive
pinned so the model stays resident in VRAM, timing instrumentation
for transcription/first-token/synthesis.

