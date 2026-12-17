"""Step 2 + 3 of the pipeline: rule-based detection, then an LLM 'analyst agent'."""
import json
import re
from collections import Counter

URL_RE = re.compile(r"https?://[^\s)\]>\"']+")
# Rough list of brand-like capitalised tokens is unreliable, so competitors come from the analyst agent.


def detect(answer, aliases):
    """Deterministic check: is the brand mentioned, and at which position in the text?"""
    low = answer.lower()
    hits = [low.find(a.lower()) for a in aliases if a.lower() in low]
    pos = min(hits) if hits else -1
    return {
        "mentioned": pos >= 0,
        "first_position_pct": round(100 * pos / max(len(answer), 1)) if pos >= 0 else None,
        "urls": URL_RE.findall(answer),
    }


ANALYST_SYSTEM = (
    "Du bist ein GEO-Analyst (Generative Engine Optimization). Du bekommst Antworten verschiedener "
    "KI-Assistenten auf Kaufberatungs-Fragen. Antworte ausschließlich mit gültigem JSON, ohne Text davor oder danach."
)


def analyst_prompt(brand, item):
    return (
        f"Marke, die wir beobachten: {brand}\n"
        f"Frage an den Assistenten: {item['prompt']}\n"
        f"Assistent: {item['provider']}\n"
        f"Antwort:\n\"\"\"\n{item['answer'][:6000]}\n\"\"\"\n\n"
        "Gib JSON mit diesen Feldern zurück:\n"
        '{"brands_mentioned": [Liste aller genannten Olivenöl-Marken in Reihenfolge],\n'
        ' "our_brand_rank": Zahl (1 = zuerst genannt) oder null,\n'
        ' "sentiment_our_brand": "positiv" | "neutral" | "negativ" | null,\n'
        ' "sources_or_reasons": [Quellen, Tests, Auszeichnungen oder Kriterien, auf die sich die Antwort stützt],\n'
        ' "why_not_mentioned": kurzer Satz oder null}'
    )


def parse_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def summarize(brand, results):
    """Aggregate per-answer analyses into KPIs (pure Python, testable offline)."""
    total = len(results)
    mentioned = [r for r in results if r["detect"]["mentioned"]]
    comp = Counter()
    sources = Counter()
    by_provider = {}
    for r in results:
        a = r.get("analysis") or {}
        for b in a.get("brands_mentioned") or []:
            if brand.lower().split()[0] not in b.lower():
                comp[b.strip()] += 1
        for s in a.get("sources_or_reasons") or []:
            sources[s.strip()] += 1
        p = by_provider.setdefault(r["provider"], {"answers": 0, "mentioned": 0})
        p["answers"] += 1
        p["mentioned"] += int(r["detect"]["mentioned"])
    ranks = [r["analysis"]["our_brand_rank"] for r in results
             if r.get("analysis") and isinstance(r["analysis"].get("our_brand_rank"), int)]
    return {
        "brand": brand,
        "answers": total,
        "mention_rate_pct": round(100 * len(mentioned) / total) if total else 0,
        "avg_rank_when_mentioned": round(sum(ranks) / len(ranks), 1) if ranks else None,
        "by_provider": by_provider,
        "top_competitors": comp.most_common(10),
        "top_sources": sources.most_common(10),
    }


RECO_SYSTEM = "Du bist ein erfahrener GEO- und Marketing-Berater. Schreibe auf Deutsch, konkret und knapp."


def reco_prompt(summary, examples):
    return (
        "Hier sind die aggregierten Ergebnisse eines GEO-Audits (wie oft eine Marke in KI-Antworten vorkommt):\n"
        f"{json.dumps(summary, ensure_ascii=False, indent=1)}\n\n"
        "Beispiele, warum die Marke nicht genannt wurde:\n- " + "\n- ".join(examples[:8]) + "\n\n"
        "Schreibe 5 bis 7 priorisierte, umsetzbare Empfehlungen, wie die Marke häufiger und besser in "
        "KI-Antworten erscheint (Inhalte, Quellen, Auszeichnungen, Marktplätze, strukturierte Daten, PR). "
        "Format: nummerierte Liste, jede Empfehlung mit einem Satz Begründung aus den Daten."
    )
