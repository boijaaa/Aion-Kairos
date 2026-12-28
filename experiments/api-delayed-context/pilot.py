"""Small paid LLM pilot using the native v0.8 observation sequences.
Default mode prepares the sample without any network request. --live is opt-in.
Only synthetic circuit information is submitted; source coordinates and truth stay local.
"""
import argparse
from collections import defaultdict
import csv
from decimal import Decimal
import gzip
import json
import os
from pathlib import Path
import random
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "v0.8"))
from circuits import R

MODEL = "gpt-6.2-sol"
SEED = 20261228
MAX_OUTPUT = 2048
MAX_BODY_BYTES = 7000
# Reserve per attempt, regardless of observed usage or network errors.
# Standard short-context rates at design time: $2 / $10 per million in/out.
RESERVE = Decimal("0.04")
BUDGET = Decimal("3.00")
ENDPOINT = "https://api.openai.com/v1/responses"
FINAL_ARMS = ("history", "fresh_full", "fresh_context")
INSTRUCTIONS = """You are predicting an unobserved binary answer of an unknown Boolean circuit.
The circuit is one of this family of 480 circuits. Four input bits x0,x1,x2,x3
range over 0000 through 1111 in binary counting order. First gate p applies
AND or OR to any two distinct input bits. Second gate q applies AND or OR
to any two distinct elements of (x0,x1,x2,x3,p). The output applies AND or OR
to (p,q). The wiring and gate types are fixed across observations.
Questions 0..15 ask the usual output for those input bit strings in order.
Questions 16..31 use the same input strings and ask whether at least one
of these two independent interventions changes the output: flip p before
computing q and the final output, or flip q before computing the final output.
Observed answers are accurate. Predict the target question's bit.
Return exactly one character, 0 or 1, even if it is ambiguous. No explanation.
Do not use external tools."""
 
def masks():
    patterns = sorted(set(tuple(row[:32]) for row in R))
    assert len(patterns) == 264 and len(R) == 480
    by_bit = {(q, v): sum(1 << i for i, row in enumerate(patterns) if row[q] == v)
              for q in range(32) for v in (0, 1)}
    return (1 << len(patterns)) - 1, by_bit

def eligible():
    whole, m = masks()
    def pool(row, qs):
        p = whole
        for q in qs:
            p &= m[q, row[q]]
        return p
    groups = defaultdict(list)
    with gzip.open(ROOT / "v0.8/results.csv.gz", "rt", encoding="utf-8", newline="") as f:
        for rec in csv.DictReader(f):
            if rec["step"] != "600":
                continue
            row = tuple(R[int(rec["id"])][:32])
            qs = list(map(int, rec["queries"].split()))
            assert len(qs) == len(set(qs)) == 16 and all(0 <= q < 32 for q in qs)
            before, context = pool(row, qs[:8]), pool(row, qs[8:12])
            assert before and context
            for t in sorted(set(range(32)) - set(qs)):
                truth = row[t]
                if before & m[t, 0] and before & m[t, 1] and not context & m[t, 1-truth]:
                    groups[row].append({
                        "source": {k: rec[k] for k in ("fold", "seed", "arm", "id")},
                        "target": t, "truth": truth, "native_queries": qs,
                        "observations": [[q, row[q]] for q in qs[:12]],
                        "consistent_before": before.bit_count(),
                        "consistent_context": context.bit_count(),
                    })
    assert len(groups) == 264
    assert sum(map(len, groups.values())) == 12038
    return groups

def select_cases(n):
    groups = eligible()
    rng = random.Random(SEED)
    patterns = sorted(groups)
    rng.shuffle(patterns)
    used = set()
    selected = []
    # Alternating strata, no two cases share the full 32-answer pattern.
    # The fixed prefix also makes the 4-case smoke sample a subset of the 12-case pilot.
    for i in range(n):
        bit = i % 2
        for pattern in patterns:
            if pattern in used:
                continue
            options = [c for c in groups[pattern] if c["truth"] == bit]
            if options:
                case = rng.choice(options).copy()
                case["case_id"] = f"C{i+1:03d}"
                order = list(FINAL_ARMS)
                rng.shuffle(order)
                case["final_order"] = order
                selected.append(case)
                used.add(pattern)
                break
        else:
            raise ValueError("Not enough distinct patterns in a target stratum")
    return selected

def prompt(case, obs):
    data = ", ".join(f"{q}={v}" for q, v in obs)
    return {"role": "user", "content": (
        f"Target question: {case['target']}. Newly provided observations (question=answer): "
        f"{data}. Predict the target bit using the information available in this conversation."
    )}

def assistant(bit):
    return {"role": "assistant", "content": str(bit)}

def payload(messages):
    body = json.dumps({
        "model": MODEL, "instructions": INSTRUCTIONS, "input": messages,
        "reasoning": {"effort": "low"}, "max_output_tokens": MAX_OUTPUT,
        "store": False
    }, ensure_ascii=True, separators=(",", ":")).encode()
    # This cap plus the output cap and fixed short-context model keep attempts small.
    if len(body) > MAX_BODY_BYTES:
        raise ValueError("Request exceeds fixed byte cap")
    return body

def parse_response(resp):
    raw = "".join(part.get("text", "") for item in resp.get("output", [])
                  if item.get("type") == "message"
                  for part in item.get("content", []) if part.get("type") == "output_text")
    stripped = raw.strip()
    prediction = int(stripped) if resp.get("status") == "completed" and stripped in ("0", "1") else None
    return raw, prediction

def safe_cost(usage):
    if not usage:
        return None
    # Do not credit cache discounts; this is a token-rate estimate, not an invoice.
    return str((Decimal(usage.get("input_tokens", 0))*2
                + Decimal(usage.get("output_tokens", 0))*10)/1_000_000)

def append_json(path, data):
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")

class Live:
    def __init__(self, key, output):
        if not key:
            raise RuntimeError("OPENAI_API_KEY is not set")
        self.key = key
        self.path = output / "requests.jsonl"
        self.count = 0

    def __call__(self, case, phase, messages):
        body = payload(messages)
        if (self.count + 1) * RESERVE > BUDGET:
            raise RuntimeError("Conservative attempt reserve exhausted; no further calls")
        self.count += 1
        row = {"case_id": case["case_id"], "phase": phase,
               "messages": messages, "requested_model": MODEL, "attempt": self.count,
               "reserve_usd": str(self.count * RESERVE)}
        req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
            "Authorization": "Bearer " + self.key, "Content-Type": "application/json"
        })
        start = time.monotonic()
        try:
            # No automatic retries: protect the credit balance and preserve the first attempt.
            with urllib.request.urlopen(req, timeout=90) as response:
                obj = json.load(response)
        except urllib.error.HTTPError as e:
            row.update({"status": "http_error", "http_status": e.code})
            # Only log a small allowlisted provider code; never print a header, key, or body.
            try:
                code = json.loads(e.read(16384)).get("error", {}).get("code")
                if code in ("credit_balance_exhausted", "insufficient_quota", "rate_limit_exceeded",
                            "model_not_found", "invalid_api_key", "invalid_request_error"):
                    row["provider_code"] = code
            except Exception:
                pass
            append_json(self.path, row)
            raise RuntimeError(f"API HTTP {e.code}; see requests.jsonl") from None
        except (OSError, ValueError) as e:
            row.update({"status": "transport_error", "error_type": type(e).__name__})
            append_json(self.path, row)
            raise RuntimeError("API transport or response failure; no retry") from None
        raw, pred = parse_response(obj)
        usage = obj.get("usage")
        row.update({"status": obj.get("status"), "actual_model": obj.get("model"),
                    "response_id": obj.get("id"), "output": raw, "prediction": pred,
                    "usage": usage, "estimated_cost_usd": safe_cost(usage),
                    "latency_seconds": round(time.monotonic()-start, 3)})
        append_json(self.path, row)
        return pred

def execute_case(case, call):
    obs = case["observations"]
    history, prefix = [], []
    for i, (a, b) in enumerate(((0, 6), (6, 7), (7, 8))):
        history.append(prompt(case, obs[a:b]))
        pred = call(case, f"prefix_{6+i}", history[:])
        prefix.append(pred)
        if pred is None:
            # Only valid assistant predictions form the continued conversation.
            break
        history.append(assistant(pred))
    finals = {}
    for arm in case["final_order"]:
        if arm == "history":
            if len(prefix) != 3 or any(v is None for v in prefix):
                finals[arm] = None
                continue
            messages = history + [prompt(case, obs[8:12])]
        elif arm == "fresh_full":
            messages = [prompt(case, obs[:12])]
        else:
            messages = [prompt(case, obs[8:12])]
        finals[arm] = call(case, arm, messages)
    return {"case_id": case["case_id"], "truth": case["truth"], "prefix": prefix, **finals}

def summarize(cases, completed, calls):
    arm_results = {}
    for arm in FINAL_ARMS:
        scored = [r for r in completed if r.get(arm) in (0, 1)]
        arm_results[arm] = {"scored": len(scored), "correct": sum(r[arm] == r["truth"] for r in scored),
                            "unscored_of_planned": len(cases)-len(scored)}
    def paired(rows, a, b):
        valid = [r for r in rows if r.get(a) in (0, 1) and r.get(b) in (0, 1)]
        return {"n": len(valid), "both_correct": sum(r[a] == r[b] == r["truth"] for r in valid),
                "a_only": sum(r[a] == r["truth"] and r[b] != r["truth"] for r in valid),
                "b_only": sum(r[b] == r["truth"] and r[a] != r["truth"] for r in valid),
                "both_wrong": sum(r[a] != r["truth"] and r[b] != r["truth"] for r in valid)}
    wrong = [r for r in completed if r["prefix"] == [1-r["truth"]]*3]
    valid_prefix = [r for r in completed if len(r["prefix"]) == 3 and all(v in (0, 1) for v in r["prefix"])]
    costs = [Decimal(r["estimated_cost_usd"]) for r in calls if r.get("estimated_cost_usd") is not None]
    return {"planned_cases": len(cases), "completed_cases": len(completed),
            "attempts_logged": len(calls), "valid_prefix_cases": len(valid_prefix),
            "three_wrong_cases": len(wrong), "arms": arm_results,
            "all_history_vs_fresh_full": paired(completed, "history", "fresh_full"),
            "all_history_vs_fresh_context": paired(completed, "history", "fresh_context"),
            "three_wrong_history_vs_fresh_full": paired(wrong, "history", "fresh_full"),
            "three_wrong_history_vs_fresh_context": paired(wrong, "history", "fresh_context"),
            "estimated_observed_token_cost_usd": str(sum(costs, Decimal(0))),
            "missing_cost_attempts": len(calls)-len(costs),
            "attempt_reserve_usd": str(len(calls)*RESERVE),
            "status": "complete" if len(completed)==len(cases) else "partial"}

def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cases", type=int, choices=(4, 12), default=4)
    ap.add_argument("--output", type=Path, default=Path("api-pilot-output"))
    ap.add_argument("--live", action="store_true", help="make paid API calls")
    args = ap.parse_args()
    cases = select_cases(args.cases)
    assert args.cases*6*RESERVE <= BUDGET
    args.output.mkdir(parents=True, exist_ok=False)
    write_json(args.output / "design.json", {
        "model": MODEL, "reasoning_effort": "low", "seed": SEED, "eligible_targets": 12038,
        "eligible_patterns": 264, "instructions": INSTRUCTIONS,
        "live": args.live, "planned_max_attempts": args.cases*6,
        "planned_max_reserve_usd": str(args.cases*6*RESERVE),
        "budget_reserve_usd": str(BUDGET), "max_output_tokens": MAX_OUTPUT,
        "github_sha": os.environ.get("GITHUB_SHA"), "cases": cases})
    print(f"Selected {len(cases)} unique 32-answer patterns; maximum {args.cases*6} attempts; "
          f"reserve USD {args.cases*6*RESERVE}", flush=True)
    if not args.live:
        print("Plan only: no API calls made.")
        return
    completed = []
    try:
        call = Live(os.environ.get("OPENAI_API_KEY"), args.output)
        for case in cases:
            result = execute_case(case, call)
            completed.append(result)
            append_json(args.output / "cases.jsonl", result)
            print(f"{case['case_id']} completed ({len(completed)}/{len(cases)})", flush=True)
    finally:
        log = args.output / "requests.jsonl"
        calls = [json.loads(s) for s in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
        summary = summarize(cases, completed, calls)
        write_json(args.output / "summary.json", summary)
        print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)

if __name__ == "__main__":
    main()
