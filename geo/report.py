"""Renders the audit result as a single self-contained HTML file."""
import html
from datetime import date


def _bar(pct):
    return f'<div class="bar"><span style="width:{pct}%"></span></div>'


def render(summary, results, recommendations):
    e = html.escape
    rows = "".join(
        f"<tr><td>{e(r['provider'])}</td><td>{e(r['prompt'])}</td>"
        f"<td class='c'>{'✅' if r['detect']['mentioned'] else '—'}</td>"
        f"<td class='c'>{e(str((r.get('analysis') or {}).get('our_brand_rank') or ''))}</td>"
        f"<td>{e(', '.join(((r.get('analysis') or {}).get('brands_mentioned') or [])[:5]))}</td></tr>"
        for r in results)
    prov = "".join(
        f"<tr><td>{e(p)}</td><td>{v['mentioned']}/{v['answers']}</td>"
        f"<td>{_bar(round(100 * v['mentioned'] / v['answers']) if v['answers'] else 0)}</td></tr>"
        for p, v in summary["by_provider"].items())
    comp = "".join(f"<li>{e(n)} <small>({c}×)</small></li>" for n, c in summary["top_competitors"])
    src = "".join(f"<li>{e(n)} <small>({c}×)</small></li>" for n, c in summary["top_sources"])
    reco = "<br>".join(e(line) for line in recommendations.splitlines())
    rank = summary["avg_rank_when_mentioned"] or "–"
    return f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">
<title>GEO-Audit – {e(summary['brand'])}</title><style>
body{{font-family:-apple-system,Helvetica,Arial,sans-serif;max-width:1000px;margin:30px auto;padding:0 20px;color:#1a1a1a}}
h1{{margin-bottom:0}} .sub{{color:#666;margin-top:4px}}
.kpis{{display:flex;gap:16px;margin:24px 0}} .kpi{{flex:1;border:1px solid #ddd;border-radius:10px;padding:14px}}
.kpi b{{font-size:28px;display:block}} table{{border-collapse:collapse;width:100%;font-size:14px}}
td,th{{border-bottom:1px solid #eee;padding:6px;text-align:left;vertical-align:top}} .c{{text-align:center}}
.bar{{background:#eee;height:10px;border-radius:5px;width:160px}} .bar span{{display:block;height:10px;background:#5b7f2a;border-radius:5px}}
.cols{{display:flex;gap:24px}} .cols>div{{flex:1}} .reco{{background:#f6f8f1;border-left:4px solid #5b7f2a;padding:12px 16px}}
</style></head><body>
<h1>GEO-Audit: {e(summary['brand'])}</h1>
<p class="sub">Sichtbarkeit in KI-Antworten · {date.today().strftime('%d.%m.%Y')} · {summary['answers']} Antworten</p>
<div class="kpis"><div class="kpi"><b>{summary['mention_rate_pct']} %</b>der Antworten nennen die Marke</div>
<div class="kpi"><b>{rank}</b>Ø Position, wenn genannt</div>
<div class="kpi"><b>{len(summary['by_provider'])}</b>KI-Assistenten geprüft</div></div>
<h2>Nach Assistent</h2><table>{prov}</table>
<div class="cols"><div><h2>Häufig genannte Wettbewerber</h2><ol>{comp}</ol></div>
<div><h2>Quellen &amp; Kriterien der KI</h2><ol>{src}</ol></div></div>
<h2>Empfehlungen</h2><div class="reco">{reco}</div>
<h2>Alle Antworten</h2><table><tr><th>KI</th><th>Frage</th><th>Genannt</th><th>Rang</th><th>Genannte Marken</th></tr>{rows}</table>
<p class="sub">Methode: identische Kaufberatungs-Fragen an mehrere KI-Assistenten, Markenerkennung per Regel, Auswertung durch einen Analyse-Agenten. Ergebnisse sind eine Momentaufnahme, KI-Antworten schwanken.</p>
</body></html>"""
