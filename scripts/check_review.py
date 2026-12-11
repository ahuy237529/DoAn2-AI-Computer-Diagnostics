import csv
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent

original_path = ROOT / "data" / "symptoms_draft.jsonl"
review_path = ROOT / "data" / "symptoms_review.csv"

with original_path.open("r", encoding="utf-8") as f:
    original = [json.loads(line) for line in f if line.strip()]

with review_path.open("r", encoding="utf-8-sig", newline="") as f:
    sample = f.read(8192)
    f.seek(0)

    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel

    reader = csv.DictReader(f, dialect=dialect)
    columns = reader.fieldnames or []
    reviewed = list(reader)

print("=" * 50)
print("KIEM TRA DU LIEU KIEM DUYET")
print("=" * 50)

print("Du lieu goc:", len(original))
print("Du lieu CSV:", len(reviewed))
print("Dau phan cach:", repr(dialect.delimiter))
print("Ten cot:", columns)

original_ids = {row["sample_id"] for row in original}

review_ids = [row.get("sample_id", "") for row in reviewed]

missing = original_ids - set(review_ids)
extra = set(review_ids) - original_ids

duplicates = [key for key, count in Counter(review_ids).items() if count > 1]

print("\nSo ID bi thieu:", len(missing))
print("ID bi thieu:", sorted(missing))

print("\nSo ID khong hop le:", len(extra))
print("ID khong hop le:", sorted(extra))

print("\nID bi trung:", duplicates)

print("\nTrang thai kiem duyet:")
print(Counter(row.get("review_status", "") for row in reviewed))

if (
    len(original) == len(reviewed)
    and not missing
    and not extra
    and not duplicates
    and dialect.delimiter == ","
):
    print("\nRESULT: PASS")
else:
    print("\nRESULT: FAIL")
