"""Controlled intervention on visible prior guesses in the delayed-context task.
Run without --live to check and save the design without any network traffic.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from itertools import combinations, permutations
import json
import os
from pathlib import Path
import random

import pilot

ARMS = ("keep", "remove", "reset")
SEED = 20261229
PATTERNS = sorted({tuple(r[:32]) for r in pilot.R})
BATCH = 3


def predictions(observations, target):
    return {row[target] for row in PATTERNS if all(row[q] == v for q, v in observations)}


def check_case(c):
    obs, t, y = c["observations"], c["target"], c["truth"]
    assert len(obs) == 12 and t not in c["native_queries"]
    assert all(predictions(obs[:n], t) == {0, 1} for n in (6, 7, 8))
    assert predictions(obs[8:], t) == predictions(obs, t) == {y}
    return next(k for k in range(1, 5) if any(
        predictions(part, t) == {y} for part in combinations(obs[8:], k)))


def design():
    # Freeze the original pilot, then sample one disjoint opposite-answer
    # pattern for each target. Neither responses nor API scores enter selection.
    original = pilot.select_cases(12)
    groups = pilot.eligible()
    rng = random.Random(SEED)
    used = {tuple(pilot.R[int(c["source"]["id"])][:32]) for c in original}
    orders = list(permutations(ARMS)) * 2
    rng.shuffle(orders)
    cases = []
    for c, order in zip(original, orders):
        candidates = []
        for pattern in sorted(groups):
            if pattern in used:
                continue
            options = [r for r in groups[pattern] if r["target"] == c["target"]
                       and r["truth"] != c["truth"]]
            if options:
                candidates.append((pattern, options))
        pattern, options = rng.choice(candidates)
        used.add(pattern)
        d = dict(rng.choice(options), case_id="M"+c["case_id"][1:])
        for row in (c, d):
            row.update(pair=c["case_id"], final_order=list(order),
                       min_context=check_case(row), inserted_bit=1-row["truth"])
            cases.append(row)
    assert len(used) == len(cases) == 24
    rng.shuffle(cases)
    return cases


def transcript(c, arm):
    # Keep all user messages byte-identical between the two main conditions.
    obs = c["observations"]
    users = [pilot.prompt(c, obs[start:end]) for start, end in ((0,6), (6,7), (7,8), (8,12))]
    if arm == "reset":
        return users[-1:]
    if arm == "remove":
        return users
    if arm != "keep":
        raise ValueError(arm)
    history = []
    for user in users[:3]:
        history.extend([user, pilot.assistant(c["inserted_bit"])])
    return history + users[-1:]


def compare(rows, a, b):
    valid = [r for r in rows if r[a] is not None and r[b] is not None]
    return {"n": len(valid),
            "a_only_correct": sorted(r["id"] for r in valid if r[a] == r["truth"] != r[b]),
            "b_only_correct": sorted(r["id"] for r in valid if r[b] == r["truth"] != r[a]),
            "both_wrong": sorted(r["id"] for r in valid if r[a] != r["truth"] != r[b]),
            "both_correct": sum(r[a] == r["truth"] == r[b] for r in valid)}


def stats(rows):
    return {"cases": len(rows), "scores": {
        a: {"correct": sum(r[a] == r["truth"] for r in rows),
            "scored": sum(r[a] is not None for r in rows)} for a in ARMS},
        "keep_vs_remove": compare(rows, "keep", "remove"),
        "keep_vs_reset": compare(rows, "keep", "reset"),
        "remove_vs_reset": compare(rows, "remove", "reset")}


def summarize(cases, logs):
    answers = {(r["case_id"], r["phase"]): r.get("prediction") for r in logs}
    assert len(answers) == len(logs)
    rows = []
    for c in sorted(cases, key=lambda x:x["case_id"]):
        cid = c["case_id"]
        rows.append({"id":cid, "target":c["target"], "truth":c["truth"],
                     "min_context":c["min_context"],
                     **{a:answers.get((cid, a)) for a in ARMS}})
    costs = [Decimal(r["estimated_cost_usd"]) for r in logs if r.get("estimated_cost_usd") is not None]
    return {"attempts":len(logs), "missing":len(cases)*3-sum(v is not None for v in answers.values()),
            "estimated_usd":str(sum(costs, Decimal(0))), "missing_cost":len(logs)-len(costs),
            "tokens":{k:sum((r.get("usage") or {}).get(k,0) for r in logs)
                      for k in ("input_tokens","output_tokens")},
            "models":sorted({r["actual_model"] for r in logs if r.get("actual_model")}),
            "all": stats(rows), "original":stats([r for r in rows if r["id"][0]=="C"]),
            "opposite":stats([r for r in rows if r["id"][0]=="M"]), "rows":rows}


def run_case(call, case):
    for a in case["final_order"]:
        call(case, a, transcript(case, a))
    print("Finished", case["case_id"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("api-pilot-output"))
    args = parser.parse_args()
    cases = design()
    maximum = len(cases)*len(ARMS)
    if maximum != 72 or maximum*pilot.RESERVE > pilot.BUDGET:
        raise RuntimeError("Invalid trial size")
    for c in cases:
        for arm in ARMS:
            pilot.payload(transcript(c,arm))
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    pilot.write_json(out/"design.json", {
        "model":pilot.MODEL, "github_sha":os.environ.get("GITHUB_SHA"),
        "instructions":pilot.INSTRUCTIONS, "live":args.live, "cases":cases,
        "max_output":pilot.MAX_OUTPUT, "effort":"low", "seed":SEED,
        "max_requests":maximum,"max_reserve_usd":str(maximum*pilot.RESERVE)})
    print("Design checked: 12 original + 12 opposite, 3 arms, maximum 72 calls.",flush=True)
    if not args.live:
        return
    lanes = []
    try:
        for i in range(BATCH):
            folder = out/f"lane{i}"
            folder.mkdir()
            lanes.append(pilot.Live(os.environ.get("OPENAI_API_KEY"), folder))
        # Each worker has its own log. Finish the batch before scheduling another.
        with ThreadPoolExecutor(max_workers=BATCH) as pool:
            for start in range(0,len(cases),BATCH):
                work = [pool.submit(run_case, lane, c)
                        for lane,c in zip(lanes, cases[start:start+BATCH])]
                for task in work:
                    task.result()
                print("Completed",start+BATCH,"of",len(cases),flush=True)
    finally:
        records = [json.loads(s) for f in sorted(out.glob("lane*/requests.jsonl"))
                   for s in f.read_text(encoding="utf-8").splitlines()]
        report = summarize(cases, records)
        pilot.write_json(out/"summary.json", report)
        print("RESULT",json.dumps({k:v for k,v in report.items() if k!="rows"},separators=(",",":")))
        for r in report["rows"]:
            print("CASE",json.dumps(r,separators=(",",":")))
    if report["missing"]:
        raise RuntimeError("Unscored predictions: inspect partial summary")


if __name__ == "__main__":
    main()
