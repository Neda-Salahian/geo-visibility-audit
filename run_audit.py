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
    ap.add_argument("--manual", metavar="DIR", help="no API key: read answers you copied from the free chat apps")
    ap.add_argument("--template", metavar="DIR", help="create empty answer files to fill in by hand")
    args = ap.parse_args()
    cfg = json.load(open(args.config, encoding="utf-8"))
    if args.template:
        return make_template(cfg, args.template)
    if args.manual:
        return run_manual(cfg, args.manual)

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


MANUAL_APPS = ["chatgpt", "claude", "gemini", "perplexity"]


def make_template(cfg, folder):
    """One text file per (app, question). Paste the app's answer below the line."""
    os.makedirs(folder, exist_ok=True)
    n = 0
    for app in MANUAL_APPS:
        for i, prompt in enumerate(cfg["prompts"], 1):
            path = os.path.join(folder, f"{app}__{i:02d}.txt")
            if not os.path.exists(path):
                open(path, "w", encoding="utf-8").write(f"{prompt}\n---\n")
                n += 1
    print(f"{n} files in {folder}/ – ask each question in the free app, paste the answer under '---'.")


def run_manual(cfg, folder):
    """Same report, from answers pasted by hand. Analysis is rule-based (no API needed)."""
    names = [b.lower() for b in cfg.get("competitors", [])]
    results = []
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith(".txt") or "__" not in fn:
            continue
        text = open(os.path.join(folder, fn), encoding="utf-8").read()
        prompt, _, answer = text.partition("\n---\n")
        if not answer.strip():
            continue
        low = answer.lower()
        found = sorted([c for c in cfg.get("competitors", []) if c.lower() in low], key=lambda c: low.find(c.lower()))
        det = analyze.detect(answer, cfg["brand_aliases"])
        brands = found + ([cfg["brand"]] if det["mentioned"] else [])
        brands.sort(key=lambda b: low.find(b.lower()) if b.lower() in low else
                    min(low.find(a.lower()) for a in cfg["brand_aliases"] if a.lower() in low))
        rank = brands.index(cfg["brand"]) + 1 if det["mentioned"] else None
        results.append({"provider": fn.split("__")[0], "prompt": prompt.strip(), "answer": answer,
                        "detect": det, "analysis": {"brands_mentioned": brands, "our_brand_rank": rank,
                                                    "sources_or_reasons": det["urls"]}})
    if not results:
        sys.exit(f"No filled answers in {folder}/")
    summary = analyze.summarize(cfg["brand"], results)
    recos = ("Automatische Empfehlungen brauchen einen API-Key. Manuelle Auswertung: "
             "siehe Wettbewerber und Quellen oben.")
    os.makedirs("reports", exist_ok=True)
    out = f"reports/audit_manual_{datetime.now().strftime('%Y-%m-%d_%H%M')}.html"
    open(out, "w", encoding="utf-8").write(report.render(summary, results, recos))
    print(f"{len(results)} answers | mention rate {summary['mention_rate_pct']}%  ->  {out}")


if __name__ == "__main__":
    main()
