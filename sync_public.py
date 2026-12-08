import json
import re
import urllib.parse
import urllib.request

GITHUB_REPOS = [
    {"repo": "eedeidk/bongboi", "branches": ["master", "main"], "lang": "bn"},
    {"repo": "eboipotro/eboipotro.github.io", "branches": ["master", "main"], "lang": "bn"},
]


def slugify(text):
    slug = re.sub(r'[^a-zA-Z0-9\u0980-\u09FF]+', '-', text.lower()).strip('-')
    return slug[:64] or "book"


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Boipori-Catalog-Builder/4.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def flatten_jsdelivr(nodes, prefix=""):
    out = []
    for n in nodes or []:
        name = n.get("name", "")
        full = f"{prefix}/{name}" if prefix else name
        if n.get("type") == "directory":
            out.extend(flatten_jsdelivr(n.get("files", []), full))
        elif n.get("type") == "file" and full.lower().endswith(".epub"):
            out.append({"path": full, "size": n.get("size", 0)})
    return out


def make_book_entry(repo, br, path, size, default_lang):
    parts = path.split("/")
    fname = re.sub(r'\.epub$', '', parts[-1], flags=re.I).replace("_", " ").replace("-", " ").strip()
    author = parts[-2].replace("_", " ").replace("-", " ").strip() if len(parts) > 1 else "Bangla Classic"
    if author.lower() in ("books", "epub", "epubs", "files", "bangla", "bongboi"):
        author = "Bangla Classic"
    encoded_path = "/".join(urllib.parse.quote(seg) for seg in parts)
    return {
        "id": "gh-" + slugify(f"{author}-{fname}"),
        "title": fname,
        "author": author,
        "lang": "bn" if re.search(r'[\u0980-\u09FF]', fname + author) else default_lang,
        "type": "epub",
        "source": repo,
        "epub": f"https://cdn.jsdelivr.net/gh/{repo}@{br}/{encoded_path}",
        "fallbackEpub": f"https://raw.githubusercontent.com/{repo}/{br}/{encoded_path}",
        "sizeKB": round(size / 1024, 1) if size else 0,
        "cover": ""
    }


def scan_repo(repo, branches, lang):
    for br in branches:
        # Primary: jsDelivr Data API (no strict 60/hr limit)
        try:
            data = fetch_json(f"https://data.jsdelivr.com/v1/packages/gh/{repo}@{br}")
            files = flatten_jsdelivr(data.get("files", []))
            if files:
                items = [make_book_entry(repo, br, f["path"], f["size"], lang) for f in files]
                print(f"[jsDelivr] Scanned {repo}@{br}: {len(items)} EPUBs")
                return items
        except Exception as e:
            print(f"[jsDelivr] {repo}@{br} skipped: {e}")

        # Fallback: GitHub Trees API
        try:
            data = fetch_json(f"https://api.github.com/repos/{repo}/git/trees/{br}?recursive=1")
            items = []
            for node in data.get("tree", []):
                p = node.get("path", "")
                if node.get("type") == "blob" and p.lower().endswith(".epub"):
                    items.append(make_book_entry(repo, br, p, node.get("size", 0), lang))
            if items:
                print(f"[GitHub API] Scanned {repo}@{br}: {len(items)} EPUBs")
                return items
        except Exception as e:
            print(f"[GitHub API] {repo}@{br} skipped: {e}")
    return []


def main():
    catalog = []
    seen = set()

    for r in GITHUB_REPOS:
        for b in scan_repo(r["repo"], r["branches"], r["lang"]):
            if b["id"] not in seen:
                seen.add(b["id"])
                catalog.append(b)

    with open("books.json", "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    print(f"Saved {len(catalog)} public GitHub EPUBs to books.json")


if __name__ == "__main__":
    main()
