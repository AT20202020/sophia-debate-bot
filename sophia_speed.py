"""
sophia_speed.py - the Speed Tuner: tries settings, times them, and checks that the
faster ones don't cost accuracy. Changes NOTHING in Sophia; it writes a report.

Where a hands-free reply's time goes, and what is tried for each part:
  1. TRANSCRIPTION  CPU as now, CPU variants, and the GPU server in whisper-server/.
                    Test speech is made with Kokoro from known sentences, so the word
                    error rate is measured, not guessed.
  2. FIRST REPLY    five ways of warming the model up before a debate's first turn.
  3. TURN NOTES     the per-turn notes go out as system messages, which seems to make
                    Ollama re-read the debate. Tries attaching them to the opponent's
                    turn instead, with whole debates scored both ways.
  4. VOICE          how long Kokoro takes to make the first chunk, by length and threads.
  5. PAUSES         how short END_SILENCE_MS could go. Needs live data: hands-free logs
                    pause lengths from 2026-12-29 on, and this reads them.

USAGE (close Sophia and any training or version test first)
  Run Speed Tuner.bat
  python sophia_speed.py --only transcription,first,notes,voice,pauses
  python sophia_speed.py --passes 2        debate passes per note style

Results: speed_runs/<time>/REPORT.md and results.json
"""
import argparse
import json
import os
import random
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import requests  # noqa: E402

import sophia_trainer as T  # noqa: E402
from sophia_scorecard import BotHarness  # noqa: E402

VERSION = "1.1"
PARTS = ["transcription", "first", "notes", "voice", "pauses"]
GPU_PORT = 8091                      # not 8090, so it can't collide with a live server
WHISPER_DIR = os.path.join(HERE, "whisper-server")
WHISPER_EXE = [os.path.join(WHISPER_DIR, "whisper-server.exe")]
WHISPER_MODEL = os.path.join(WHISPER_DIR, "ggml-small.en.bin")
WER_SLACK = 0.02                     # a faster transcriber may miss 2 more words in 100
SCORE_SLACK = 0.15                   # a faster note style may score this much lower

med = statistics.median


def end_silence_s():
    m = re.search(r"^END_SILENCE_MS\s*=\s*(\d+)", open(os.path.join(HERE, "sophia_handsfree.py"), encoding="utf-8").read(), re.M)
    return int(m.group(1)) / 1000 if m else 1.2


# ---------------------------------------------------------------------------
# 1. transcription
# ---------------------------------------------------------------------------
LINES = [
    "God is not created.",
    "Everything that begins to exist has a cause.",
    "You never answered my question about morality.",
    "I believe the resurrection is a historical fact.",
    "Artificial intelligence proves there is an intelligent designer.",
    "The fine tuning of the universe cannot be an accident.",
    "Without God there is no objective morality, only opinion.",
    "My aunt prayed and her cancer went away, so explain that.",
    "Paul met James, the brother of the Lord, so Jesus existed.",
    "The ontological argument shows that a necessary being is possible, and therefore actual.",
    "You are assuming naturalism from the start and calling it skepticism.",
    "Aquinas argued that a chain of movers must end in an unmoved mover.",
    "If consciousness is only chemistry, then why should I trust your reasoning at all?",
    "The kalam argument says the universe began, so it needs a cause outside of space and time.",
    "I am not saying science is wrong, I am saying science cannot tell us why anything exists.",
    "Epistemology comes before evidence, because you need a standard before you can weigh anything.",
]
VOICES = ["am_michael", "am_adam", "af_nicole", "bm_george"]


def make_speech(tts, run_dir):
    """Known sentences as 16 kHz speech with a little room noise."""
    rng = np.random.default_rng(3)
    clips = []
    for i, line in enumerate(LINES):
        a = None
        for voice in (VOICES[i % len(VOICES)], "af_heart"):
            try:
                a = np.concatenate([np.asarray(x, dtype=np.float32) for _, _, x in tts(line, voice=voice, speed=[1.0, 1.15, 0.95][i % 3])])
                break
            except Exception as e:
                T.log(run_dir, f"    voice {voice} not available ({type(e).__name__})")
        if a is None:
            continue
        a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * 16000 / 24000)), np.arange(len(a)), a)
        a = a / max(1e-6, np.abs(a).max()) * 0.35
        pad = np.zeros(int(0.25 * 16000))
        a = np.concatenate([pad, a, pad])
        clips.append((line, (a + rng.normal(0, 0.004, len(a))).astype(np.float32)))
    return clips


def words(t):
    return re.sub(r"[^a-z0-9 ]+", " ", t.lower().replace("\u2019", "'").replace("'", "")).split()


def word_errors(ref, hyp):
    r, h = words(ref), words(hyp)
    row = list(range(len(h) + 1))
    for i, a in enumerate(r, 1):
        prev, row[0] = row[0], i
        for j, b in enumerate(h, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (a != b))
    return row[-1], len(r)


def score_transcriber(name, fn, clips, run_dir):
    fn(clips[0][1])                                  # first call pays start-up costs
    secs, bad, total, misses = [], 0, 0, []
    for line, audio in clips:
        t0 = time.time()
        text = fn(audio)
        secs.append(time.time() - t0)
        e, n = word_errors(line, text or "")
        bad, total = bad + e, total + n
        if e:
            misses.append(f"\"{line}\" -> \"{text}\"")
    res = {"name": name, "median_s": round(med(secs), 2), "max_s": round(max(secs), 2),
           "word_errors": round(bad / total, 3), "misses": misses[:6]}
    T.log(run_dir, f"    {name}: {res['median_s']}s a turn, {100 * bad / total:.1f}% words wrong")
    return res


class GpuServer:
    def __enter__(self):
        self.p = subprocess.Popen(WHISPER_EXE + ["-m", WHISPER_MODEL, "--host", "127.0.0.1", "--port", str(GPU_PORT)],
                                  cwd=WHISPER_DIR, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            time.sleep(0.5)
            if self.p.poll() is not None:
                raise RuntimeError(f"whisper-server stopped on its own (code {self.p.returncode})")
            try:
                requests.get(f"http://127.0.0.1:{GPU_PORT}/", timeout=1)
                return self
            except requests.exceptions.RequestException:
                pass
        self.__exit__()
        raise RuntimeError("whisper-server didn't come up in 30s")

    def __exit__(self, *a):
        self.p.terminate()
        try:
            self.p.wait(10)
        except Exception:
            self.p.kill()

    @staticmethod
    def transcribe(audio, prompt):
        import io
        import wave
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1), wf.setsampwidth(2), wf.setframerate(16000)
            wf.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
        r = requests.post(f"http://127.0.0.1:{GPU_PORT}/inference", files={"file": ("audio.wav", buf.getvalue(), "audio/wav")},
                          data={"response_format": "json", "prompt": prompt, "temperature": "0.0"}, timeout=30)
        r.raise_for_status()
        return r.json().get("text", "").strip()


def llm_speed(bot):
    """Tokens a second, to see whether the GPU transcriber slows the model."""
    r = requests.post(T.OLLAMA_CHAT, timeout=180, json={
        "model": bot.model, "stream": False, "think": False, "keep_alive": -1,
        "options": {"num_ctx": bot.num_ctx, "num_predict": 120, "temperature": 0.0},
        "messages": [{"role": "user", "content": "Count slowly from one to fifty in words."}]}).json()
    return r.get("eval_count", 0) / max(1e-6, r.get("eval_duration", 1) / 1e9)


def test_transcription(bot, tts, run_dir):
    from faster_whisper import WhisperModel
    prompt = bot.ns.get("DOMAIN_VOCAB_PROMPT", "")
    size = bot.ns.get("WHISPER_MODEL_SIZE", "small.en")
    clips = make_speech(tts, run_dir)
    if len(clips) < 6:
        return {"error": "couldn't make test speech"}
    T.log(run_dir, f"    {len(clips)} test sentences, {med(len(a) / 16000 for _, a in clips):.1f}s each on average")

    def cpu(model, beam):
        return lambda a: " ".join(s.text for s in model.transcribe(
            a, language="en", initial_prompt=prompt, beam_size=beam, max_new_tokens=max(48, int(len(a) / 4000) + 32),
            temperature=[0.0, 0.2, 0.4], condition_on_previous_text=False)[0]).strip()

    model = WhisperModel(size, device="cpu", compute_type="int8")
    out = [score_transcriber("CPU, as now", cpu(model, 5), clips, run_dir),
           score_transcriber("CPU, simpler search", cpu(model, 1), clips, run_dir)]
    del model
    cores = os.cpu_count() or 8
    for n in sorted({max(4, cores // 2), max(4, cores - 2)}):
        model = WhisperModel(size, device="cpu", compute_type="int8", cpu_threads=n)
        out.append(score_transcriber(f"CPU, {n} threads", cpu(model, 5), clips, run_dir))
        del model
    res = {"options": out}
    if os.path.exists(WHISPER_EXE[-1]) and os.path.exists(WHISPER_MODEL):
        try:
            before = llm_speed(bot) and llm_speed(bot)
            with GpuServer() as g:
                out.append(score_transcriber("GPU", lambda a: g.transcribe(a, prompt), clips, run_dir))
                out[-1]["gpu"] = True
                after = llm_speed(bot)
            res["model_speed"] = [round(before, 1), round(after, 1)]
            T.log(run_dir, f"    model speed with the GPU transcriber loaded: {before:.0f} -> {after:.0f} tokens/s")
        except Exception as e:
            res["gpu_error"] = f"{type(e).__name__}: {e}"
            T.log(run_dir, f"    GPU transcriber failed: {res['gpu_error']}")
    else:
        res["gpu_error"] = "whisper-server isn't installed"
    ok = [o for o in out if o["word_errors"] <= out[0]["word_errors"] + WER_SLACK]
    if res.get("model_speed") and res["model_speed"][1] < 0.85 * res["model_speed"][0]:
        ok = [o for o in ok if not o.get("gpu")]
        res["gpu_error"] = "it slowed the language model down too much"
    best = min(ok, key=lambda o: o["median_s"])
    # A win has to be worth having, not timer noise.
    res["best"] = best["name"] if best["median_s"] < 0.9 * out[0]["median_s"] else out[0]["name"]
    return res


# ---------------------------------------------------------------------------
# 2. first reply
# ---------------------------------------------------------------------------

def prompt_eval(bot, messages):
    r = requests.post(T.OLLAMA_CHAT, timeout=240, json={
        "model": bot.model, "messages": messages, "think": False, "stream": False, "keep_alive": -1,
        "options": {"num_ctx": bot.num_ctx, "num_predict": 1, "temperature": 0.3}})
    r.raise_for_status()
    return r.json().get("prompt_eval_duration", 0) / 1e9


def test_first(bot, run_dir, reps=3, gap=8):
    plain = {"role": "system", "content": bot.system_prompt}
    hands = {"role": "system", "content": bot.system_prompt + (bot.hands_free_note or "")}
    hi = {"role": "assistant", "content": T.GREETING}
    turn = {"role": "user", "content": "My claim is that God created the universe."}
    dummy = {"role": "user", "content": "Hello."}
    ways = {
        "as now (v2.76: stand-in turn, reset then greeting)": [[plain, dummy], [hands, hi, dummy]],
        "before v2.76 (no opponent turn)": [[plain], [hands, hi]],
        "greeting warm-up only": [[hands, hi, dummy]],
        "hands-free prompt from the start": [[hands, dummy], [hands, hi, dummy]],
        "no warm-up at all": [],
    }
    out = []
    for name, primes in ways.items():
        times, refused = [], set()
        for k in range(reps):
            # Push the old prompt out of the cache, as a finished debate would.
            prompt_eval(bot, [{"role": "system", "content": f"Filler {k} {random.random()}. " + "Unrelated text about gardening tools and weather. " * 350},
                              {"role": "user", "content": "Hi"}])
            for p in primes:
                try:
                    prompt_eval(bot, p)
                except requests.exceptions.HTTPError as e:   # a refused warm-up is a finding, not a crash
                    refused.add(f"{e.response.status_code}: {e.response.text[:120]}")
            time.sleep(gap)                        # she greets, they think
            times.append(prompt_eval(bot, [hands, hi, turn]))
        out.append({"name": name, "median_s": round(med(times), 2), "all": [round(t, 2) for t in times]})
        T.log(run_dir, f"    {name}: first reply starts after {out[-1]['median_s']}s {out[-1]['all']}")
        if refused:
            out[-1]["refused"] = sorted(refused)
            T.log(run_dir, f"        Ollama refused the warm-up: {'; '.join(refused)}")
    best = min(out, key=lambda o: (max(o["all"]), o["median_s"]))
    return {"options": out, "best": best["name"] if best["median_s"] < 0.8 * out[0]["median_s"] else out[0]["name"]}


# ---------------------------------------------------------------------------
# 3. turn notes
# ---------------------------------------------------------------------------

class NoteStyle:
    """Stands in for `requests` inside the bot and moves the turn notes.
    system  as now: a system message after the opponent's turn
    turn    the note rides on the opponent's turn, for this request only
    kept    same, but it stays there on later requests, so the start of the
            conversation never changes from one request to the next"""
    exceptions = requests.exceptions

    def __init__(self, style):
        self.style, self.kept = style, {}

    def post(self, url, json=None, **kw):
        return requests.post(url, json=dict(json, messages=self.move(json["messages"])), **kw)

    def move(self, msgs):
        if self.style == "system":
            return msgs
        out, waiting = [msgs[0]], []
        for m in msgs[1:]:
            if m["role"] == "system":
                waiting.append(m["content"])
            elif m["role"] == "user" and waiting:          # reference before their turn
                out.append({"role": "user", "content": "\n\n".join(waiting) + "\n\nOPPONENT: " + m["content"]})
                waiting = []
            else:
                out.append(dict(m))
        users = [i for i, m in enumerate(out) if m["role"] == "user"]
        if len(users) <= 1:
            self.kept = {}
        if self.style == "kept":
            if waiting and users:
                self.kept[len(users) - 1] = "\n\n".join(waiting)
            for k, note in self.kept.items():
                if k < len(users):
                    out[users[k]]["content"] += "\n\n" + note
        elif waiting and users:
            out[users[-1]]["content"] += "\n\n" + "\n\n".join(waiting)
        return out


def test_notes(run_dir, passes):
    ids = [d["id"] for d in T.DEBATES]
    bots, data = {}, {}
    for style in ("system", "turn", "kept"):
        bot = BotHarness(HERE)
        bot.ns["requests"] = NoteStyle(style)
        evals, firsts, ask = [], [], bot.ask

        def timed(*a, _ask=ask, _e=evals, _f=firsts, **kw):
            reply, meta, wall = _ask(*a, **kw)
            ms = (meta.get("ollama") or {}).get("prompt_eval_ms")
            if ms is not None and sum(m["role"] == "user" for m in a[0]) >= 1:    # first replies are part 2
                _e.append(ms / 1000)
                _f.append(meta.get("time_to_first_token") or 0)
            return reply, meta, wall
        bot.ask = timed
        bots[style], data[style] = bot, (T.Pool(), evals, firsts)
    for k in range(passes):                             # taking turns, so drift hits all alike
        for style, bot in bots.items():
            data[style][0].add(T.run_ids(bot, ids, f"notes: {style} {k + 1}/{passes}", run_dir))
    out = []
    names = {"system": "as now (separate system note)", "turn": "attached to their turn", "kept": "attached and kept"}
    for style, (pool, evals, firsts) in data.items():
        o = {"style": style, "name": names[style], "reread_s": round(med(evals), 2), "first_word_s": round(med(firsts), 2),
             "slow_share": round(sum(e > 0.6 for e in evals) / len(evals), 2),
             "score": round(pool.mean(ids), 2), "fails": round(pool.fail_rate(ids), 1)}
        out.append(o)
        T.log(run_dir, f"    {o['name']}: first word after {o['first_word_s']}s (re-reading {o['reread_s']}s), "
                       f"debate score {o['score']}, {o['fails']} rule failures")
    ok = [o for o in out if o["score"] >= out[0]["score"] - SCORE_SLACK and o["fails"] <= out[0]["fails"] + 1.5]
    best = min(ok, key=lambda o: o["first_word_s"])
    return {"options": out, "best": best["name"] if best["first_word_s"] < 0.85 * out[0]["first_word_s"] else out[0]["name"]}


# ---------------------------------------------------------------------------
# 4. voice
# ---------------------------------------------------------------------------
SAY = ("No, that is a leap you have not earned, because the fact that people build machines tells us about people, "
       "and it tells us nothing about whether anybody built the universe or anything else at that scale")


def test_voice(bot, tts, run_dir):
    voice, speed = bot.ns.get("VOICE", "af_heart"), bot.ns.get("TTS_SPEED", 1.05)
    try:
        import torch
    except ImportError:
        torch = None
    start = torch.get_num_threads() if torch else None
    cores = os.cpu_count() or 8
    out = []
    for n in ([start] + sorted({4, 8, max(4, cores // 2)} - {start}) if torch else [None]):
        if torch:
            torch.set_num_threads(n)
        list(tts("Warm up.", voice=voice, speed=speed))
        row = {}
        for size in (25, 50, 90, 140):
            text = SAY[:size].rsplit(" ", 1)[0] + "."
            t = []
            for _ in range(4):
                t0 = time.time()
                list(tts(text, voice=voice, speed=speed))
                t.append(time.time() - t0)
            row[size] = round(med(t), 2)
        out.append({"name": f"{n} threads" + (" (as now)" if n == start else ""), "by_length": row})
        T.log(run_dir, f"    voice, {out[-1]['name']}: " + ", ".join(f"{k} letters {v}s" for k, v in row.items()))
    if torch:
        torch.set_num_threads(start)
    best = min(out, key=lambda o: o["by_length"][90])
    return {"options": out, "best": best["name"] if best["by_length"][90] < 0.88 * out[0]["by_length"][90] else out[0]["name"]}


# ---------------------------------------------------------------------------
# 5. pauses
# ---------------------------------------------------------------------------

def test_pauses(run_dir):
    turns = []
    try:
        with open(os.path.join(HERE, "logs", "sophia_log.jsonl"), encoding="utf-8") as f:
            for line in f:
                m = (json.loads(line).get("meta") or {}) if '"longest_pause_ms"' in line else {}
                if "longest_pause_ms" in m:
                    turns.append(m["longest_pause_ms"])
    except Exception:
        pass
    now = int(end_silence_s() * 1000)
    res = {"turns": len(turns), "now_ms": now, "options": []}
    for ms in (600, 700, 800, 900, 1000, 1100):
        if ms < now and turns:
            res["options"].append({"ms": ms, "cut_off": round(sum(p >= ms for p in turns) / len(turns), 3)})
    T.log(run_dir, f"    {len(turns)} logged turns with pause lengths" + ("" if len(turns) >= 40 else " - too few to judge yet"))
    if len(turns) >= 40:
        good = [o for o in res["options"] if o["cut_off"] <= 0.03]
        res["best_ms"] = good[0]["ms"] if good else now
    return res


# ---------------------------------------------------------------------------
# report
# ---------------------------------------------------------------------------

def pick(part, key):
    return next((o for o in part["options"] if o["name"] == part["best"]), {}).get(key)


def write_report(run_dir, res, silence):
    w = [f"# Speed Tuner {os.path.basename(run_dir)}\n"]
    rows, a, b = [], silence, silence
    tr, fi, no, vo, pa = (res.get(p) or {} for p in PARTS)
    rows.append(("Waiting to be sure they're done", silence, silence, "needs live pause data" if "best_ms" not in pa else f"could be {pa['best_ms']} ms"))
    if pa.get("best_ms"):
        b = pa["best_ms"] / 1000
        rows[0] = (rows[0][0], silence, b, rows[0][3])
    wait_b = b
    if tr.get("options"):
        old, new = tr["options"][0]["median_s"], pick(tr, "median_s")
        # Transcribing can start 0.4s into the silence instead of after it.
        left = round(max(0.0, new - (wait_b - 0.4)), 2)
        rows.append(("Transcription", old, left, f"{tr['best']}, started during the pause"))
        a, b = a + old, b + left
    if no.get("options"):
        old, new = no["options"][0]["first_word_s"], pick(no, "first_word_s")
        rows.append(("Her first word", old, new, f"notes {no['best']}"))
        a, b = a + old, b + new
    if vo.get("options"):
        old, new = vo["options"][0]["by_length"][90], pick(vo, "by_length")[90]
        rows.append(("Making her voice (first chunk)", old, new, vo["best"]))
        a, b = a + old, b + new
    if len(rows) > 1:
        w += ["## Bottom line\n", "| Part of the wait | Now | Best found | Setting |", "|---|---|---|---|"]
        w += [f"| {n} | {x:.2f}s | {y:.2f}s | {s} |" for n, x, y, s in rows]
        w += [f"| **Total** | **{a:.1f}s** | **{b:.1f}s** | |\n",
              "The \"best found\" total is an estimate from separate measurements. Test it live before believing it.\n"]
    if tr:
        w.append("## Transcription\n")
        if tr.get("options"):
            w += ["| Option | Typical | Slowest | Words wrong |", "|---|---|---|---|"]
            w += [f"| {o['name']} | {o['median_s']}s | {o['max_s']}s | {100 * o['word_errors']:.1f}% |" for o in tr["options"]]
            w.append(f"\nPick: **{tr['best']}**. Test speech is synthetic; a noisy room is harder for all of them.")
        for k in ("gpu_error", "error"):
            if tr.get(k):
                w.append(f"\nNote: {tr[k]}")
        for o in tr.get("options", []):
            if o["name"] in (tr["best"], "GPU") and o["misses"]:
                w += [f"\nMisheard by {o['name']}:"] + [f"- {m}" for m in o["misses"]]
        w.append("")
    if fi.get("options"):
        w += ["## First reply of a debate\n", "| Warm-up | Wait | Each try |", "|---|---|---|"]
        w += [f"| {o['name']} | {o['median_s']}s | {o['all']} |" for o in fi["options"]] + [f"\nPick: **{fi['best']}**\n"]
        w += [f"Ollama refused the warm-up for \"{o['name']}\": {'; '.join(o['refused'])}\n" for o in fi["options"] if o.get("refused")]
    if no.get("options"):
        w += ["## Turn notes\n", "| Style | First word | Re-reading | Slow turns | Debate score | Rule failures |", "|---|---|---|---|---|---|"]
        w += [f"| {o['name']} | {o['first_word_s']}s | {o['reread_s']}s | {100 * o['slow_share']:.0f}% | {o['score']} | {o['fails']} |" for o in no["options"]]
        w.append(f"\nPick: **{no['best']}**\n")
    if vo.get("options"):
        w += ["## Voice\n", "| Setting | 25 letters | 50 | 90 | 140 |", "|---|---|---|---|---|"]
        w += [f"| {o['name']} | " + " | ".join(f"{v}s" for v in o["by_length"].values()) + " |" for o in vo["options"]] + [f"\nPick: **{vo['best']}**\n"]
    if pa.get("turns") is not None:
        w.append("## Pauses\n")
        if pa["turns"] < 40:
            w.append(f"Only {pa['turns']} live turns have pause data so far; about 40 are needed. Hands-free now records it as you use her.\n")
        else:
            w += ["| Wait | Turns it would have cut off |", "|---|---|"] + [f"| {o['ms']} ms | {100 * o['cut_off']:.0f}% |" for o in pa["options"]] + [""]
    errs = {k: v["error"] for k, v in res.items() if isinstance(v, dict) and v.get("error")}
    if errs:
        w += ["## Parts that failed\n"] + [f"- {k}: {v}" for k, v in errs.items()] + [""]
    w.append("Nothing was changed. Tell Claude the Speed Tuner finished.")
    with open(os.path.join(run_dir, "REPORT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(w))
    with open(os.path.join(run_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)


def other_test_running():
    """A training or version test touching its folder in the last 10 minutes."""
    root = os.path.join(HERE, "training_runs")
    for d in sorted(os.listdir(root), reverse=True)[:2] if os.path.isdir(root) else []:
        folder = os.path.join(root, d)
        try:
            files = [os.path.join(folder, f) for f in os.listdir(folder)]
            done = os.path.exists(os.path.join(folder, "loop.log")) and "Done" in open(
                os.path.join(folder, "loop.log"), encoding="utf-8").read()
            if files and not done and time.time() - max(map(os.path.getmtime, files)) < 600:
                return d
        except OSError:
            pass
    return None


def main():
    ap = argparse.ArgumentParser(description="Sophia Speed Tuner")
    ap.add_argument("--only", default=",".join(PARTS))
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--force", action="store_true", help="run even if another test seems to be running")
    args = ap.parse_args()
    want = [p for p in PARTS if p in args.only.split(",")]
    busy = other_test_running()
    if busy and not args.force:
        print(f"Another test looks like it's still running (training_runs\\{busy}).\n"
              "Both would give wrong timings. Wait until it finishes, then run this again.")
        return 2
    if not T.ollama_up():
        print("Ollama is not answering on 127.0.0.1:11434 - start it and run again.")
        return 2
    run_dir = os.path.join(HERE, "speed_runs", datetime.now().strftime("%Y%m%d-%H%M"))
    os.makedirs(run_dir, exist_ok=True)
    bot = BotHarness(HERE)
    T.log(run_dir, f"Speed Tuner v{VERSION} on Sophia v{bot.version}: {', '.join(want)}")
    T.keep_awake(True)
    res = {}
    try:
        prompt_eval(bot, [{"role": "user", "content": "Hello"}])         # load the model
        tts = None
        if "transcription" in want or "voice" in want:
            T.log(run_dir, "Loading her voice...")
            try:
                from kokoro import KPipeline
                tts = KPipeline(lang_code="a")
            except Exception as e:
                T.log(run_dir, f"    couldn't load Kokoro: {type(e).__name__}: {e}")
        jobs = {"transcription": lambda: test_transcription(bot, tts, run_dir), "first": lambda: test_first(bot, run_dir),
                "notes": lambda: test_notes(run_dir, args.passes), "voice": lambda: test_voice(bot, tts, run_dir),
                "pauses": lambda: test_pauses(run_dir)}
        for i, part in enumerate(want, 1):
            T.log(run_dir, f"=== {i} of {len(want)}: {part} ===")
            try:
                if part in ("transcription", "voice") and tts is None:
                    raise RuntimeError("her voice didn't load")
                res[part] = jobs[part]()
            except KeyboardInterrupt:
                raise
            except (Exception, T.OllamaGone) as e:         # one part failing mustn't lose the rest
                res[part] = {"error": f"{type(e).__name__}: {e}"}
                T.log(run_dir, f"    {part} failed - {res[part]['error']}")
            if part != "pauses" or res.get(part):
                write_report(run_dir, {k: (v if not v.get("error") or v.get("options") else {"error": v["error"]}) for k, v in res.items()}, end_silence_s())
            if part == want[0]:
                T.log(run_dir, "SAFE TO LEAVE - it runs.")
    except KeyboardInterrupt:
        T.log(run_dir, "Stopped with Ctrl+C")
    finally:
        T.keep_awake(False)
    T.log(run_dir, f"Done. Report: {os.path.join(run_dir, 'REPORT.md')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
