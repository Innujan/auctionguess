import argparse
import json
import time
from pathlib import Path

import requests as pyrequests
from tqdm import tqdm

TOTAL_COUNT = 100
API_PATH   = "/api/auction-game/getItems"
GAME_URL   = "https://neal.fun/auction-game/"
IMAGE_BASE = "https://auction-game.neal.fun/{img_id}.jpg"


def parse_items(data) -> list[dict]:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("items", "artworks", "data", "results"):
            if key in data and isinstance(data[key], list):
                return data[key]
        return [data]
    return []


def load_seen(path: Path) -> int:
    seen = 0
    if path.exists():
        for line in path.read_text().splitlines():
            seen+=1
    return seen


def download_image(img_id: str, dest: Path, cookies: dict):
    if dest.exists():
        return
    try:
        r = pyrequests.get(IMAGE_BASE.format(img_id=img_id), cookies=cookies, timeout=20)
        r.raise_for_status()
        dest.write_bytes(r.content)
    except Exception as e:
        print(f"  Warning: image {img_id} failed: {e}")


def dismiss_consent(page):
    """Click 'Consent' or 'Accept all' on the Funding Choices popup if present."""
    for sel in (
        "button.fc-cta-consent",           # "Consent" primary button
        "button.fc-button.fc-primary-button",
        "button:has-text('Consent')",
        "button:has-text('Accept all')",
        "button:has-text('Accept')",
    ):
        try:
            btn = page.locator(sel).first
            if btn.is_visible(timeout=2_000):
                btn.click()
                print("  Dismissed consent popup.")
                time.sleep(1)
                return
        except Exception:
            pass


def run():
    from playwright.sync_api import sync_playwright

    images_dir=Path("data/images")
    images_dir.mkdir(parents=True, exist_ok=True)

    seen_ids = set()

    intercepted: list[list[dict]] = []
    pbar = tqdm(total=TOTAL_COUNT, initial=load_seen(Path("data/metadata.jsonl")), unit="item")

    with sync_playwright() as p:
        browser = p.firefox.launch(headless=True)
        context = browser.new_context()
        page    = context.new_page()

        def on_response(response):
            if API_PATH in response.url and response.status == 200:
                try:
                    items = parse_items(response.json())
                    if items:
                        intercepted.append(items)
                except Exception:
                    pass

        page.on("response", on_response)

        def get_cookies():
            return {c["name"]: c["value"] for c in context.cookies()}

        def load_game():
            print("Opening game page…")
            page.goto(GAME_URL, wait_until="domcontentloaded", timeout=30_000)
            time.sleep(3)
            dismiss_consent(page)
            time.sleep(2)

        def process_queue() -> int:
            new = 0
            while intercepted:
                for item in intercepted.pop(0):
                    img_id = item["img"]
                    if not img_id or img_id in seen_ids:
                        continue
                    with open("data/metadata.jsonl", "a") as f:
                        f.write(json.dumps(item) + "\n")
                    seen_ids.add(img_id)
                    new += 1
                    pbar.update(1)
                    download_image(img_id, images_dir / f"{img_id}.jpg", get_cookies())
            return new

        load_game()
        print("Collecting items…\n")

        try:
            while len(seen_ids) < 36:
                time.sleep(1.5)
                process_queue()

                if len(seen_ids) >= 36:
                    break
        except KeyboardInterrupt:
            print("\nInterrupted — progress saved.")
        finally:
            pbar.close()
            browser.close()

    total = len(seen_ids)
    print(f"\nDone. {total} unique items collected.")
    print(f"  Images   : {images_dir}  ({len(list(images_dir.glob('*.jpg')))} files)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--count",     type=int,  default=36)
    p.add_argument("--out",       type=str,  default="data")
    p.add_argument("--headed",    action="store_true")
    p.add_argument("--no-images", action="store_true")
    args = p.parse_args()
    fcount = 0
    with open("data/metadata.jsonl", "r") as f:
        fcount = sum(1 for line in f)
    while fcount < TOTAL_COUNT:
        run()
        with open(Path(args.out)/"metadata.jsonl", "r") as f:
            fcount = sum(1 for line in f)


if __name__ == "__main__":
    main()