from playwright.sync_api import sync_playwright
import pandas as pd

VIDEO_URL = "https://www.tiktok.com/@liputan6/video/7714607858003873044"
OUTPUT = "komentar_tiktok.csv"
SIMPAN_TIAP = 10

comments = {}

def parse(c, parent_cid=None):
    return {
        "cid": str(c.get("cid")),
        "username": c.get("user", {}).get("unique_id"),
        "text": " ".join((c.get("text") or "").split()),
        "likes": c.get("digg_count"),
        "replies": c.get("reply_comment_total"),
        "created_at": c.get("create_time"),
    }

def handle_response(response):
    url = response.url
    if "/api/comment/list" not in url:   # sudah mencakup /list/reply/
        return
    try:
        data = response.json()
    except Exception:
        return
    for c in data.get("comments") or []:
        comments[str(c["cid"])] = parse(c)

def simpan():
    if not comments:
        print("Belum ada komentar untuk disimpan.")
        return
    df = pd.DataFrame(list(comments.values()))
    df["created_at"] = pd.to_datetime(df["created_at"], unit="s")
    df.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    print(f"Tersimpan {len(df)} baris di {OUTPUT}")

def buka_balasan(page):
    """Klik semua tombol 'Lihat balasan' / 'View more replies' yang terlihat."""
    tombol = page.locator(
        '[data-e2e="view-more-reply"], '
        'p:has-text("Lihat"):has-text("balasan"), '
        'p:has-text("View"):has-text("repl")'
    )
    n = tombol.count()
    for k in range(n):
        try:
            tombol.nth(k).scroll_into_view_if_needed(timeout=1000)
            tombol.nth(k).click(timeout=1000)
            page.wait_for_timeout(700)
        except Exception:
            pass

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    page.on("response", handle_response)

    try:
        page.goto(VIDEO_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)

        print("Berjalan terus. Tekan Ctrl+C untuk berhenti dan menyimpan.")
        i = 0
        while True:
            page.mouse.wheel(0, 3000)
            page.wait_for_timeout(1500)
            buka_balasan(page)          # <-- tambahan penting
            i += 1
            print(f"Scroll ke-{i} | terkumpul: {len(comments)}")
            if i % SIMPAN_TIAP == 0:
                simpan()

    except KeyboardInterrupt:
        print("\nDihentikan manual, menyimpan data...")
    except Exception as e:
        print(f"Terjadi error: {e}")
    finally:
        simpan()
        try:
            browser.close()
        except Exception:
            pass