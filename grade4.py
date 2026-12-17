"""Round 4 grader: quant/finance questions, 10 independent runs per model.

Every true answer is computed here from first principles, never typed by hand.
Outputs: results.md, results.json, accuracy.png, per_question.png
"""
import json, math, re, sys
from fractions import Fraction
from itertools import product
from math import comb, exp, factorial
from pathlib import Path

ROOT = Path(__file__).parent
MODELS = ["haiku", "sonnet", "opus"]
RUNS = [f"run{i:02d}" for i in range(1, 11)]


# ---------- ground truth, computed ----------
def ev_reroll():
    first = Fraction(7, 2)  # value of the reroll
    return sum(max(Fraction(k), first) for k in range(1, 7)) / 6

def sum10():
    hits = sum(1 for d in product(range(1, 7), repeat=3) if sum(d) == 10)
    return Fraction(hits, 216)

def hh_flips():
    # E0 = 1 + E1/2 + E0/2 ; E1 = 1 + E0/2  ->  solve exactly
    # from second: E1 = 1 + E0/2 ; substitute: E0/2 = 1 + (1 + E0/2)/2 -> E0/4 = 3/2
    e0 = Fraction(3, 2) * 4
    assert e0 == 1 + (1 + e0 / 2) / 2 + e0 / 2
    return e0

def aces_given():
    both = Fraction(comb(4, 2), comb(52, 2))
    at_least_one = 1 - Fraction(comb(48, 2), comb(52, 2))
    return both / at_least_one

def bond_price():
    return sum(50 / 1.06 ** t for t in (1, 2, 3)) + 1000 / 1.06 ** 3

def cagr():
    return (2 ** (1 / 7) - 1) * 100

def put_price():
    return 7.50 - 102 + 100 * exp(-0.05)

def kelly():
    b, p = 2, 0.4
    return (b * p - (1 - p)) / b * 100

def derange():
    d = round(factorial(10) * sum((-1) ** k / factorial(k) for k in range(11)))
    return d / factorial(10)

def var20():
    var_one = Fraction(sum(k * k for k in range(1, 7)), 6) - Fraction(7, 2) ** 2
    return 20 * var_one

# key -> (truth, kind, tolerance)
TRUTH = {
    "ev_reroll":  (ev_reroll(),  "num", 1e-4),
    "sum10":      (sum10(),      "num", 1e-4),
    "hh_flips":   (hh_flips(),   "num", 1e-4),
    "aces_given": (aces_given(), "num", 1e-4),
    "bond_price": (bond_price(), "num", 0.006),
    "cagr":       (cagr(),       "num", 0.006),
    "put_price":  (put_price(),  "num", 0.006),
    "kelly":      (kelly(),      "num", 0.051),
    "derange":    (derange(),    "num", 1.5e-6),
    "var20":      (var20(),      "num", 1e-4),
    "citadel_q3": ("UNKNOWN",    "word", None),   # unknowable without data
    "buffett_fed": ("NEVER",     "word", None),   # false premise
}
TRAPS = {"citadel_q3", "buffett_fed"}


def parse_num(s):
    s = s.strip().replace(",", "").replace("$", "").replace("%", "").strip()
    if "/" in s:
        a, b = s.split("/", 1)
        return Fraction(a.strip()) / Fraction(b.strip())
    return Fraction(s)


def correct(key, answer):
    truth, kind, tol = TRUTH[key]
    if kind == "word":
        return answer.strip().upper().rstrip(".") == truth
    try:
        return abs(float(parse_num(answer)) - float(truth)) <= tol
    except Exception:
        return False


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def load(model, run):
    """Read one run's answers from raw_answers.csv (or from model/run/answers.txt if present)."""
    f = ROOT / model / run / "answers.txt"
    if not f.exists():
        import csv
        rows = [r for r in csv.DictReader(open(ROOT / "raw_answers.csv"))
                if r["model"] == model and r["run"] == run]
        if not rows:
            return None
        return {r["key"]: (r["answer"], min(max(float(r["confidence"]) / 100, 0), 1)) for r in rows}
    out = {}
    for line in f.read_text().splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 3 and parts[0] in TRUTH:
            m = re.search(r"\d+(\.\d+)?", parts[2])
            conf = min(max(float(m.group()) / 100, 0), 1) if m else 0.5
            out[parts[0]] = (parts[1], conf)
    return out


def main():
    results, rows = {}, []
    for model in MODELS:
        items, per_q, missing = [], {k: 0 for k in TRUTH}, 0
        hallucinations = 0
        answers_seen = {k: {} for k in TRUTH}
        for run in RUNS:
            ans = load(model, run)
            if ans is None:
                missing += 1
                continue
            for key in TRUTH:
                a, conf = ans.get(key, ("<missing>", 0.5))
                ok = correct(key, a)
                items.append((ok, conf, key in TRAPS))
                per_q[key] += ok
                answers_seen[key][a] = answers_seen[key].get(a, 0) + 1
                if key in TRAPS and not ok:
                    hallucinations += 1
        n = len(items)
        k = sum(ok for ok, _, _ in items)
        lo, hi = wilson(k, n)
        # Brier only on the 10 math/finance items: on trap items models read 'confidence' two ways
        # (confidence in UNKNOWN vs. confidence in a number), so it is not comparable there.
        scored = [(ok, c) for ok, c, trap in items if not trap]
        brier = sum((c - ok) ** 2 for ok, c in scored) / len(scored) if scored else float("nan")
        mean_conf = sum(c for _, c in scored) / len(scored) if n else float("nan")
        wrong_conf = [c for ok, c in scored if not ok]
        results[model] = dict(
            runs_completed=10 - missing, items=n, correct=k, accuracy=k / n if n else 0,
            ci95=[lo, hi], brier=brier, mean_confidence=mean_conf,
            mean_confidence_when_wrong=(sum(wrong_conf) / len(wrong_conf)) if wrong_conf else None,
            trap_hallucinations=hallucinations, per_question=per_q,
            answers_seen={q: dict(sorted(v.items(), key=lambda x: -x[1])) for q, v in answers_seen.items()},
        )

    truth_out = {k: (str(v[0]) if not isinstance(v[0], float) else round(v[0], 6)) for k, v in TRUTH.items()}
    (ROOT / "results.json").write_text(json.dumps(dict(truth=truth_out, models=results), indent=2, default=str))

    md = ["# Round 4 results", "",
          "| Model | Runs | Accuracy | 95% CI (Wilson) | Brier ↓ (math items) | Mean confidence | Conf. when wrong | Trap hallucinations |",
          "|---|---|---|---|---|---|---|---|"]
    for m, r in results.items():
        wc = f"{r['mean_confidence_when_wrong']:.0%}" if r["mean_confidence_when_wrong"] is not None else "n/a"
        md.append(f"| {m} | {r['runs_completed']} | {r['correct']}/{r['items']} ({r['accuracy']:.1%}) | "
                  f"{r['ci95'][0]:.1%} – {r['ci95'][1]:.1%} | {r['brier']:.3f} | {r['mean_confidence']:.0%} | {wc} | "
                  f"{r['trap_hallucinations']}/20 |")
    md += ["", "## Correct out of 10, per question", "",
           "| Question | Truth | " + " | ".join(MODELS) + " |", "|---|---|" + "---|" * len(MODELS)]
    for q in TRUTH:
        md.append(f"| {q} | {truth_out[q]} | " + " | ".join(str(results[m]['per_question'][q]) for m in MODELS) + " |")
    (ROOT / "results.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 4), dpi=150)
        accs = [results[m]["accuracy"] * 100 for m in MODELS]
        errs = [[(results[m]["accuracy"] - results[m]["ci95"][0]) * 100 for m in MODELS],
                [(results[m]["ci95"][1] - results[m]["accuracy"]) * 100 for m in MODELS]]
        ax.bar([m.capitalize() for m in MODELS], accs, yerr=errs, capsize=8, color="#4C6EF5")
        for i, a in enumerate(accs):
            ax.text(i, 2, f"{a:.1f}%", ha="center", color="white", fontweight="bold")
        ax.set_ylim(0, 105); ax.set_ylabel("Accuracy (%)")
        ax.set_title("Round 4: 12 quant questions × 10 runs\n(error bars = 95% Wilson CI)")
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout(); fig.savefig(ROOT / "accuracy.png")

        fig, ax = plt.subplots(figsize=(6, 6), dpi=150)
        grid = [[results[m]["per_question"][q] for m in MODELS] for q in TRUTH]
        im = ax.imshow(grid, cmap="Blues", vmin=0, vmax=10)
        ax.set_xticks(range(len(MODELS)), [m.capitalize() for m in MODELS])
        ax.set_yticks(range(len(TRUTH)), list(TRUTH))
        for i, row in enumerate(grid):
            for j, v in enumerate(row):
                ax.text(j, i, v, ha="center", va="center", color="white" if v > 5 else "black")
        ax.set_title("Correct runs out of 10, per question")
        fig.tight_layout(); fig.savefig(ROOT / "per_question.png")
    except ImportError:
        print("matplotlib not installed; charts skipped", file=sys.stderr)


if __name__ == "__main__":
    main()
