# Boipori (বইপড়ি) — GitHub Pages + Telegram Auto-Sync

Mobile-first Bangla & English EPUB Library and Real-Book Reader.
Configured for Telegram Channel ID: `-1005617406256`.

## Setup (Matro 2 Minute)

1. **GitHub Repo-te Upload Koro:**
   Ei ZIP file-er shob file (`.github/workflows/sync-books.yml`, `sync.py`, `index.html`, `books.json`, `books/`, `covers/`) tomar GitHub repo-r root-e upload/push koro.

2. **Telegram Bot Token Add Koro:**
   - Tomar GitHub Repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**
   - **Name:** `TELEGRAM_BOT_TOKEN`
   - **Secret:** `@BotFather` theke pawa tomar Bot Token → **Add secret**

3. **GitHub Pages On Koro:**
   - Repo → **Settings** → **Pages**
   - **Source:** `Deploy from a branch` → **Branch:** `main` (`/ (root)`) → **Save**

4. **First Sync Run Koro:**
   - Ensure tomar Bot `-1005617406256` channel-e **Admin** ache.
   - Channel-e `.epub` forward koro (Bot Admin bananor por).
   - GitHub Repo-r **Actions** tab → **Sync Telegram EPUBs to Boipori** → **Run workflow** click koro.
   - 10–15 second por `books/`, `covers/`, ar `books.json` auto update hoye jabe ebong tomar website live hobe!
