#!/usr/bin/env python3
"""GEO visibility audit – agentic pipeline.

  1. Ask:      send the same buying-advice prompts to several AI assistants
  2. Detect:   rule-based check whether the brand appears (deterministic, testable)
  3. Analyse:  an LLM 'analyst agent' extracts competitors, rank, sentiment, sources as JSON
  4. Advise:   a second agent turns the aggregated KPIs into prioritised recommendations
  5. Report:   one self-contained HTML file in reports/

Usage:  python3 run_audit.py [--config config.json] [--runs 1]
"""
import argparse
import json
import os
import sys
from datetime import datetime

from geo import analyze, providers, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.json")
    ap.add_argument("--runs", type=int, default=1, help="repeat each prompt (AI answers vary)")
    args = ap.parse_args()
    cfg = json.load(open(args.config, encoding="utf-8"))

    active = providers.available(cfg["providers"])
    if not active:
        sys.exit("No API key found. Set at least one of: "
                 + ", ".join(providers.PROVIDERS[p][0] for p in cfg["providers"]))
    analyst = cfg.get("analyst_provider", "anthropic")
    if analyst not in active:
        analyst = active[0]
    ask_analyst = providers.PROVIDERS[analyst][1]
    print(f"Assistants: {', '.join(active)} | analyst agent: {analyst}")

    results = []
    for prov in active:
        ask = providers.PROVIDERS[prov][1]
        for prompt in cfg["prompts"]:
            for run in range(args.runs):
                try:
                    answer, citations = ask(prompt)
                except Exception as ex:  # keep going if one call fails
                    print(f"  ! {prov}: {ex}")
                    continue
                item = {"provider": prov, "prompt": prompt, "run": run, "answer": answer,
                        "citations": citations, "detect": analyze.detect(answer, cfg["brand_aliases"])}
                try:
                    raw, _ = ask_analyst(analyze.analyst_prompt(cfg["brand"], item), analyze.ANALYST_SYSTEM)
                    item["analysis"] = analyze.parse_json(raw)
                except Exception as ex:
                    print(f"  ! analyst: {ex}")
                    item["analysis"] = None
                mark = "✅" if item["detect"]["mentioned"] else "—"
                print(f"  {mark} [{prov}] {prompt[:60]}")
                results.append(item)

    summary = analyze.summarize(cfg["brand"], results)
    why = [r["analysis"]["why_not_mentioned"] for r in results
           if r.get("analysis") and r["analysis"].get("why_not_mentioned")]
    recos, _ = ask_analyst(analyze.reco_prompt(summary, why), analyze.RECO_SYSTEM)

    os.makedirs("reports", exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    json.dump({"summary": summary, "results": results, "recommendations": recos},
              open(f"reports/audit_{stamp}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    out = f"reports/audit_{stamp}.html"
    open(out, "w", encoding="utf-8").write(report.render(summary, results, recos))
    print(f"\nMention rate: {summary['mention_rate_pct']}%  ->  {out}")


if __name__ == "__main__":
    main()
