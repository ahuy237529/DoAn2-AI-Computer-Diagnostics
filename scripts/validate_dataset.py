import json
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "symptoms_draft.jsonl"
LABELS = {
    "power",
    "display",
    "stop_error",
    "boot",
    "network",
    "audio",
    "performance",
    "update",
}
REQUIRED = {
    "sample_id",
    "scenario_id",
    "family_id",
    "text",
    "label",
    "origin",
    "review_status",
    "reviewer",
    "review_note",
    "reference_url",
}


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def validate(path):
    errors, warnings, rows = [], [], []
    seen = defaultdict(set)
    families = defaultdict(set)
    family_labels = defaultdict(set)
    scenario_families = defaultdict(set)
    with path.open(encoding="utf-8-sig") as file:
        for n, line in enumerate(file, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"Line {n}: invalid JSON: {exc.msg}")
                continue
            if not isinstance(row, dict) or not REQUIRED <= row.keys():
                errors.append(f"Line {n}: missing fields or invalid object")
                continue
            if any(not isinstance(row[k], str) for k in REQUIRED):
                errors.append(f"Line {n}: all required fields must be strings")
                continue
            if any(
                not row[k].strip()
                for k in REQUIRED - {"reviewer", "review_note", "reference_url"}
            ):
                errors.append(f"Line {n}: empty required value")
                continue
            rows.append(row)
            label = row["label"]
            if label not in LABELS:
                errors.append(f"Line {n}: invalid label {label}")
            if row["review_status"] not in {"pending", "approved", "rejected"}:
                errors.append(f"Line {n}: invalid review status")
            if row["review_status"] == "approved" and not row["reviewer"].strip():
                errors.append(f"Line {n}: approved without reviewer")
            for key, value in [
                ("sample_id", row["sample_id"]),
                ("text", normalize(row["text"])),
            ]:
                if value in seen[key]:
                    errors.append(f"Line {n}: duplicate {key}: {value}")
                seen[key].add(value)
            if row["review_status"] != "rejected":
                families[label].add(row["family_id"])
                family_labels[row["family_id"]].add(label)
                scenario_families[row["scenario_id"]].add(row["family_id"])
    for scenario, group in scenario_families.items():
        if len(group) > 1:
            errors.append(f"Scenario {scenario} spans multiple families")
    for family, labels in family_labels.items():
        if len(labels) > 1:
            warnings.append(f"Family {family} spans multiple labels: {sorted(labels)}")
    counts = Counter(r["label"] for r in rows)
    statuses = Counter(r["review_status"] for r in rows)
    print("TOTAL:", len(rows))
    print("LABEL           SAMPLES   FAMILIES (non-rejected)")
    for label in sorted(LABELS):
        print(f"{label:15} {counts[label]:7} {len(families[label]):10}")
        if len(families[label]) < 2:
            warnings.append(
                f"{label}: fewer than 2 families; grouped 2-fold impossible"
            )
    print("REVIEW:", dict(statuses))
    print("MISSING REFERENCE:", sum(not r["reference_url"].strip() for r in rows))
    for msg in errors:
        print("ERROR:", msg)
    for msg in warnings:
        print("WARNING:", msg)
    print(f"ERRORS: {len(errors)} | WARNINGS: {len(warnings)}")
    print("STRUCTURE:", "FAIL" if errors else "PASS")
    print(
        "NOTE: PASS does not establish correct labels or absence of semantic duplicates."
    )
    return not errors


if __name__ == "__main__":
    raise SystemExit(0 if validate(DATA_PATH) else 1)
