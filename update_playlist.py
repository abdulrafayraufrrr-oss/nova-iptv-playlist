import asyncio
from playwright.async_api import async_playwright

CHANNELS = [
    ("ARY Digital", "https://tamashaweb.com/ary-digital-live", ["ary"]),
    ("Geo News", "https://tamashaweb.com/geo-news-live", ["geo"]),
    ("Hum TV", "https://tamashaweb.com/hum-tv-live", ["hum"]),
]

SKIP_KEYWORDS = ["market-watch", "promo", "ad-", "intro"]

async def grab_m3u8(page, url: str, match_keywords: list[str]) -> str | None:
    found_url = None

    def handle_request(request):
        nonlocal found_url
        req_url = request.url.lower()
        if "m3u8" in req_url and "wmsauthsign" in req_url and not found_url:
            if any(skip in req_url for skip in SKIP_KEYWORDS):
                return
            if any(k in req_url for k in match_keywords):
                found_url = request.url

    page.on("request", handle_request)
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        for _ in range(30):
            if found_url:
                break
            await asyncio.sleep(1)
    except Exception as e:
        print(f"Error loading {url}: {e}")
    finally:
        page.remove_listener("request", handle_request)
    return found_url

async def main():
    lines = ["#EXTM3U"]
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        for name, page_url, keywords in CHANNELS:
            print(f"Fetching {name}...")
            stream_url = await grab_m3u8(page, page_url, keywords)
            if stream_url:
                print(f"  -> Found: {stream_url[:80]}...")
                lines.append(f"#EXTINF:-1,{name}")
                lines.append(stream_url)
            else:
                print(f"  -> Timed out for {name}")

        await browser.close()

    if len(lines) > 1:
        with open("list.m3u", "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print("Saved updated list.m3u")
    else:
        print("No streams found; keeping existing list.m3u")

if __name__ == "__main__":
    asyncio.run(main())
