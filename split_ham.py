import csv, os
from collections import Counter
from sklearn.model_selection import train_test_split

ROOT = "data/ham10000"
FOLDERS = ["HAM10000_images_part_1", "HAM10000_images_part_2"]

with open(f"{ROOT}/HAM10000_metadata.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

# Find each image's location
paths = {}
for folder in FOLDERS:
    for name in os.listdir(f"{ROOT}/{folder}"):
        paths[os.path.splitext(name)[0]] = f"{ROOT}/{folder}/{name}"

# Split by lesion, so one lesion is never in two sets
lesions = {r["lesion_id"]: r["dx"] for r in rows}
ids = sorted(lesions)
train, rest = train_test_split(
    ids, test_size=0.30, stratify=[lesions[i] for i in ids], random_state=42)
val, test = train_test_split(
    rest, test_size=0.50, stratify=[lesions[i] for i in rest], random_state=42)

for split, members in [("train", train), ("val", val), ("test", test)]:
    members = set(members)
    chosen = [r for r in rows if r["lesion_id"] in members]
    with open(f"{ROOT}/{split}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "label", "lesion_id"])
        for r in chosen:
            w.writerow([paths[r["image_id"]], r["dx"], r["lesion_id"]])
    print(split, len(chosen), dict(Counter(r["dx"] for r in chosen)))