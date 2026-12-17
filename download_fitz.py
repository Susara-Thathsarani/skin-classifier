import csv, os, time, json, urllib.request, urllib.error, urllib.parse
from collections import Counter

CSV_PATH = "data/fitzpatrick17k.csv"
OUT_DIR = "data/raw/acne"
os.makedirs(OUT_DIR, exist_ok=True)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def get_with_retry(url):
    """Try up to 4 times. If the archive is busy, wait 30s, 60s, 120s..."""
    wait = 30
    for attempt in range(4):
        try:
            return get(url)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504):
                raise  # real error like 404 -> don't retry
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            pass  # network hiccup -> retry
        print(f"  archive busy / network problem, waiting {wait}s...")
        time.sleep(wait)
        wait *= 2
    raise RuntimeError("gave up after 4 tries")


def find_snapshot(url):
    """Ask the archive: do you have ANY saved copy of this image? Return its link."""
    query = "https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode({
        "url": url,
        "output": "json",
        "filter": "statuscode:200",
        "fl": "timestamp,original",
        "limit": "1",
    })
    rows = json.loads(get_with_retry(query).strip() or b"[]")
    if len(rows) < 2:
        return None  # never archived
    timestamp, original = rows[1]
    return f"https://web.archive.org/web/{timestamp}id_/{original}"


def is_image(data):
    return data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n" or data[:4] == b"GIF8"


stats = Counter()
with open(CSV_PATH, newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        if "acne" not in row["label"].lower():
            continue
        url = row["url"].strip()
        if not url:
            continue
        path = os.path.join(OUT_DIR, row["md5hash"] + ".jpg")
        if os.path.exists(path):
            stats["already had"] += 1
            continue
        try:
            snap = find_snapshot(url)
            if snap is None:
                stats["never archived"] += 1
                print("NEVER ARCHIVED:", url)
                continue
            data = get_with_retry(snap)
            if not is_image(data):
                stats["not an image"] += 1
                print("NOT AN IMAGE:", url)
                continue
            with open(path, "wb") as out:
                out.write(data)
            stats["downloaded"] += 1
            print(f"OK {stats['downloaded']}: {url}")
        except Exception as e:
            stats["error"] += 1
            print("ERROR:", url, "->", e)
        finally:
            time.sleep(4)  # be polite so the archive doesn't block us

print("\n===== SUMMARY =====")
for k, v in stats.items():
    print(f"{k:15} {v}")