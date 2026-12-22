"""Generate the rule chapters of the book from config/.

The book reads the same files the pipeline applies, so a rule changed in
config/ shows up in the documentation on the next build.
"""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config"
OUT = Path(__file__).resolve().parent / "src" / "generated"


def load(name: str) -> dict:
    return yaml.safe_load((CONFIG / name).read_text(encoding="utf-8"))


def cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def domains() -> str:
    rows = []
    for name, d in load("domains.yml").items():
        rows += [f"### {name.title()}", "", cell(d["description"]), "",
                 "| | |", "|---|---|",
                 f"| Owner (accountable) | {d['owner']} |",
                 f"| Steward (day to day) | {d['steward']} |",
                 f"| System of record | {d['system_of_record']} |",
                 f"| Review queue target | {d['review_sla_days']} working days |",
                 f"| Critical attributes | {', '.join(d['critical_attributes'])} |", "",
                 "| Source | System | Source owner | Key |", "|---|---|---|---|"]
        for src, s in d["sources"].items():
            rows.append(f"| `{src}` | {cell(s['system'])} | {cell(s['source_owner'])} | `{s['key']}` |")
        rows.append("")
    return "\n".join(rows)


def match_rules() -> str:
    rows = []
    for name, r in load("match_rules.yml").items():
        t = r["thresholds"]
        rows += [f"### {name.title()}", "",
                 f"Blocking keys: {', '.join(f'`{b}`' for b in r['blocking'])}.", "",
                 "| Rule | Kind | What it means |", "|---|---|---|"]
        rows += [f"| `{d['name']}` | match on its own | {cell(d['description'])} |" for d in r["deterministic"]]
        rows += [f"| `conflict_{c['attribute']}` | never merge | {cell(c['description'])} |" for c in r["conflicts"]]
        rows += ["", "| Feature | Weight | Comparison | Counts as agreeing at |", "|---|---:|---|---:|"]
        for f, spec in r["features"].items():
            agree = r.get("agreement", {}).get(f, 1.0)
            rows.append(f"| {f} | {spec['weight']:.2f} | {spec['compare']} | {agree:.2f} |")
        ev = r["min_evidence_weight"]
        rows += ["", f"Merged automatically at a score of **{t['auto_match']}** or more, with at least "
                 f"{r['min_agreeing_features']} agreeing features and an evidence weight of {ev['auto_match']:.2f} or more. "
                 f"Sent to a steward from **{t['review']}**. Pairs with less than {ev['review']:.2f} of evidence are kept apart. "
                 + (f"An email or phone used by more than {r['max_names_per_contact']} differently named businesses is treated as shared and ignored."
                    if "max_names_per_contact" in r else ""), ""]
    return "\n".join(rows)


def survivorship() -> str:
    rows = []
    for name, attrs in load("survivorship.yml").items():
        rows += [f"### {name.title()}", "", "| Attribute | Strategy | Sources, in order | Notes |", "|---|---|---|---|"]
        for attr, s in attrs.items():
            notes = []
            if s.get("valid_only"):
                notes.append("valid values only")
            if s.get("group"):
                notes.append(f"taken with the rest of the {s['group']}")
            if s.get("prefer"):
                notes.append("prefers " + ", ".join(f"{k} {v}" for k, v in s["prefer"].items()))
            if s.get("format"):
                notes.append("case fixed")
            rows.append(f"| {attr} | {s['strategy'].replace('_', ' ')} | {', '.join(s.get('sources', []))} | "
                        f"{'; '.join(notes)} |")
        rows.append("")
    return "\n".join(rows)


def quality() -> str:
    rows = ["| Rule | Domain | Type | Target | Severity | Owner |", "|---|---|---|---:|---|---|"]
    for r in load("quality_rules.yml")["rules"]:
        target = f"{r['min']:.0%}" if "min" in r else "none allowed" if r["type"] in ("unique", "linked_once") else ""
        scope = f" ({r['where']})" if r.get("where") else ""
        what = f"{r['type'].replace('_', ' ')} of `{r.get('column', '')}`" if r.get("column") else r["type"].replace("_", " ")
        rows.append(f"| `{r['name']}` | {r['domain']} | {cell(what + scope)} | {target} | {r['severity']} | {r['owner']} |")
    return "\n".join(rows) + "\n"


def decisions() -> str:
    data = load("steward_decisions.yml") or {}
    items = data.get("decisions") or []
    if not items:
        return "No decisions recorded yet.\n"
    rows = ["| Records | Decision | Reason | By | On |", "|---|---|---|---|---|"]
    for d in items:
        rows.append(f"| `{d['left']}` and `{d['right']}` | {d['decision'].replace('_', ' ')} | {cell(d['reason'])} | "
                    f"{d['decided_by']} | {d['decided_on']} |")
    return "\n".join(rows) + "\n"


CHAPTERS = {"domains.md": domains, "match_rules.md": match_rules, "survivorship.md": survivorship,
            "quality.md": quality, "decisions.md": decisions}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, build in CHAPTERS.items():
        (OUT / name).write_text(build(), encoding="utf-8")
    print(f"Wrote rule chapters to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
