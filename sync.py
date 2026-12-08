import json
import os
import re
import urllib.request
import zipfile

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHANNEL_ID = -1005617406256

if not TOKEN:
    raise SystemExit("ERROR: TELEGRAM_BOT_TOKEN secret is missing!")

os.makedirs("books", exist_ok=True)
os.makedirs("covers", exist_ok=True)

books = json.load(open("books.json", encoding="utf-8")) if os.path.exists("books.json") else []
existing_ids = {b["id"] for b in books}
offset = int(open(".tg_offset").read().strip()) if os.path.exists(".tg_offset") else 0


def slugify(text):
    slug = re.sub(r'[^a-zA-Z0-9\u0980-\u09FF]+', '-', text.lower()).strip('-')
    return slug[:60] or "book"


def extract_cover(epub_path, book_id):
    try:
        with zipfile.ZipFile(epub_path, "r") as z:
            imgs = [
                n for n in z.namelist()
                if n.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
                and not n.startswith("__MACOSX")
            ]
            imgs.sort(key=lambda x: (0 if "cover" in x.lower() else 1, len(x)))
            if imgs:
                ext = os.path.splitext(imgs[0])[1].lower()
                cover_path = f"covers/{book_id}{ext}"
                with open(cover_path, "wb") as f:
                    f.write(z.read(imgs[0]))
                return cover_path
    except Exception as e:
        print(f"Cover extract skipped for {book_id}: {e}")
    return ""


def parse_title_author(fname, caption):
    raw_name = re.sub(r'\.epub$', '', fname, flags=re.I).replace("_", " ").strip()
    title = raw_name
    author = "Bangla Classic"

    if caption:
        lines = [ln.strip() for ln in caption.splitlines() if ln.strip()]
        if len(lines) >= 2:
            title = lines[0][:80]
            author = lines[1][:60]
        elif len(lines) == 1:
            author = lines[0][:60]
    elif " - " in raw_name:
        parts = [p.strip() for p in raw_name.split(" - ", 1)]
        title, author = parts[0][:80], parts[1][:60]

    return title, author


new_count = 0
while True:
    url = (
        f"https://api.telegram.org/bot{TOKEN}/getUpdates"
        f"?offset={offset}&limit=100&allowed_updates=%5B%22channel_post%22%5D"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Boipori-Sync/2.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        updates = json.loads(resp.read().decode("utf-8")).get("result", [])

    if not updates:
        break

    for u in updates:
        offset = max(offset, u["update_id"] + 1)
        post = u.get("channel_post")
        if not post or "document" not in post:
            continue

        # Only accept posts from the configured Telegram Channel
        chat_id = post.get("chat", {}).get("id")
        if chat_id != CHANNEL_ID:
            continue

        doc = post["document"]
        fname = doc.get("file_name", "")
        if not fname.lower().endswith(".epub"):
            continue

        # Telegram Bot API supports downloads up to 20 MB
        file_size = doc.get("file_size", 0)
        if file_size and file_size > 20 * 1024 * 1024:
            print(f"Skipped (>20MB Bot API limit): {fname}")
            continue

        title, author = parse_title_author(fname, post.get("caption", ""))
        book_id = slugify(title)
        if book_id in existing_ids:
            continue

        try:
            fmeta_url = f"https://api.telegram.org/bot{TOKEN}/getFile?file_id={doc['file_id']}"
            with urllib.request.urlopen(fmeta_url, timeout=30) as fresp:
                fmeta = json.loads(fresp.read().decode("utf-8"))

            if not fmeta.get("ok") or not fmeta.get("result", {}).get("file_path"):
                continue

            epub_url = f"https://api.telegram.org/file/bot{TOKEN}/{fmeta['result']['file_path']}"
            epub_path = f"books/{book_id}.epub"
            urllib.request.urlretrieve(epub_url, epub_path)

            size_kb = round(os.path.getsize(epub_path) / 1024, 1)
            cover_path = extract_cover(epub_path, book_id)
            lang = "bn" if re.search(r'[\u0980-\u09FF]', title + " " + author) else "en"

            books.insert(0, {
                "id": book_id,
                "title": title,
                "author": author,
                "lang": lang,
                "epub": epub_path,
                "cover": cover_path,
                "sizeKB": size_kb
            })
            existing_ids.add(book_id)
            new_count += 1
            print(f"Synced: {title} ({size_kb} KB)")
        except Exception as e:
            print(f"Failed to sync {fname}: {e}")

with open("books.json", "w", encoding="utf-8") as f:
    json.dump(books, f, ensure_ascii=False, indent=2)

with open(".tg_offset", "w", encoding="utf-8") as f:
    f.write(str(offset))

print(f"Sync complete for channel {CHANNEL_ID}. New books added: {new_count}. Total books: {len(books)}")
