"""Download free photos from Pixabay for the bakery website.

Run:  python download_images_pixabay.py
It is safe to run again: photos already saved are skipped.
Photos are saved in static/images and static/images/products
using the exact file names the website expects.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from getpass import getpass

BASE = os.path.dirname(os.path.abspath(__file__))
PAGE_DIR = os.path.join(BASE, "static", "images")
PRODUCT_DIR = os.path.join(PAGE_DIR, "products")

PAUSE = 3          # seconds to wait between photos
RETRY_WAIT = 65    # seconds to wait when Pixabay says "rate limit"

# file name (without .jpg) -> search words
PRODUCTS = {
    "veg-puff": "puff pastry",
    "egg-puff": "egg puff pastry",
    "samosa": "samosa",
    "sandwich": "sandwich",
    "burger": "burger",
    "tea": "tea cup",
    "coffee": "coffee cup",
    "fresh-juice": "fresh juice glass",
    "orange-juice": "orange juice",
    "watermelon-juice": "watermelon juice",
    "mosambi-juice": "sweet lime juice",
    "pineapple-juice": "pineapple juice",
    "mango-juice": "mango juice",
    "grape-juice": "grape juice",
    "pomegranate-juice": "pomegranate juice",
    "lemon-juice": "lemonade",
}

# file name -> search words
PAGES = {
    "hero": "coffee croissant breakfast",
    "coffee": "latte art coffee",
    "bakery": "bakery pastries",
    "juice": "fruit juices",
    "shop": "cafe exterior",
    "pour": "pouring milk coffee",
    "seating": "cafe interior",
}

HEADERS = {"User-Agent": "Mozilla/5.0 (bakery-pos-image-script)"}


def with_retry(action):
    """Run action(); if the site says 'too many requests', wait and try again."""
    for attempt in range(4):
        try:
            return action()
        except urllib.error.HTTPError as err:
            if err.code == 429 and attempt < 3:
                print(f"  rate limit reached, waiting {RETRY_WAIT} seconds...")
                time.sleep(RETRY_WAIT)
                continue
            raise


def search(key, query):
    url = "https://pixabay.com/api/?" + urllib.parse.urlencode(
        {
            "key": key,
            "q": query,
            "image_type": "photo",
            "orientation": "horizontal",
            "per_page": 3,
            "safesearch": "true",
        }
    )
    req = urllib.request.Request(url, headers=HEADERS)

    def run():
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)

    data = with_retry(run)
    hits = data.get("hits") or []
    return hits[0] if hits else None


def download(url, path):
    req = urllib.request.Request(url, headers=HEADERS)

    def run():
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read()

    data = with_retry(run)
    with open(path, "wb") as f:  # only created after the download worked
        f.write(data)


def main():
    force = "--force" in sys.argv
    key = input("Paste your Pixabay API key and press Enter: ").strip()
    if not key:
        print("No key entered.")
        return

    os.makedirs(PRODUCT_DIR, exist_ok=True)
    jobs = [(os.path.join(PRODUCT_DIR, n + ".jpg"), q) for n, q in PRODUCTS.items()]
    jobs += [(os.path.join(PAGE_DIR, n + ".jpg"), q) for n, q in PAGES.items()]

    credits = []
    done = 0
    for path, query in jobs:
        name = os.path.relpath(path, BASE)
        if os.path.exists(path) and os.path.getsize(path) > 0 and not force:
            print("skip (already there):", name)
            continue
        try:
            hit = search(key, query)
            if not hit:
                print("no result for:", query)
                continue
            download(hit["largeImageURL"], path)
            credits.append(f'{name}: photo by {hit.get("user", "unknown")} on Pixabay - {hit.get("pageURL", "")}')
            done += 1
            print("saved:", name)
        except Exception as err:
            print("failed:", name, "-", err)
        time.sleep(PAUSE)

    if credits:
        with open(os.path.join(PAGE_DIR, "CREDITS.txt"), "a", encoding="utf-8") as f:
            f.write("\n".join(credits) + "\n")
    print(f"\nDone. {done} new photos saved. If some failed, wait a minute and run it again.")


if __name__ == "__main__":
    main()