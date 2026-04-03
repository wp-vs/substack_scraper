#!/usr/bin/env python3
"""Scrape all posts from a Substack publication and save the text locally."""

import argparse
import os
import re
import sys
import time

import requests
from bs4 import BeautifulSoup


def get_all_posts(base_url):
    """Paginate through the Substack archive API to collect all post metadata."""
    posts = []
    offset = 0
    limit = 12

    while True:
        url = f"{base_url}/api/v1/archive?sort=new&offset={offset}&limit={limit}"
        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
        except requests.RequestException as e:
            if offset == 0:
                print(f"Error: Could not fetch archive from {base_url}. Is this a valid Substack URL?")
                print(f"  {e}")
                sys.exit(1)
            print(f"Warning: Failed to fetch archive page at offset {offset}: {e}")
            break

        batch = resp.json()
        if not batch:
            break

        for item in batch:
            posts.append({
                "title": item.get("title", "Untitled"),
                "slug": item.get("slug", ""),
                "canonical_url": item.get("canonical_url", ""),
                "post_date": item.get("post_date", ""),
                "subtitle": item.get("subtitle", ""),
                "type": item.get("type", ""),
            })

        offset += limit
        time.sleep(1)

    return posts


def extract_text(html):
    """Extract the article body text from a Substack post page."""
    soup = BeautifulSoup(html, "html.parser")

    # Try multiple selectors in order of specificity
    content = None
    for selector in ["div.available-content", "div.body.markup", "article", "div.post-content"]:
        content = soup.select_one(selector)
        if content:
            break

    if not content:
        return ""

    # Remove script/style tags
    for tag in content.find_all(["script", "style"]):
        tag.decompose()

    return content.get_text(separator="\n\n", strip=True)


def sanitize_filename(title):
    """Convert a post title into a safe filename."""
    name = re.sub(r'[\\/*?:"<>|]', "", title)
    name = name.strip().replace(" ", "_")
    return name[:100]


def save_post(title, date_str, subtitle, text, output_dir):
    """Write extracted text to a file."""
    os.makedirs(output_dir, exist_ok=True)

    date_prefix = date_str[:10] if date_str else "undated"
    safe_title = sanitize_filename(title)
    filename = f"{date_prefix}_{safe_title}.txt"
    filepath = os.path.join(output_dir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"Title: {title}\n")
        f.write(f"Date: {date_prefix}\n")
        if subtitle:
            f.write(f"Subtitle: {subtitle}\n")
        f.write("\n" + "=" * 60 + "\n\n")
        f.write(text)
        f.write("\n")

    return filepath


def scrape_substack(url, output_dir):
    """Scrape all posts from a Substack and save them as text files."""
    # Normalize URL
    url = url.rstrip("/")
    if not url.startswith("http"):
        url = "https://" + url

    print(f"Fetching post list from {url} ...")
    posts = get_all_posts(url)

    if not posts:
        print("No posts found.")
        return

    print(f"Found {len(posts)} posts. Downloading...\n")

    saved = 0
    skipped = 0

    for i, post in enumerate(posts, 1):
        title = post["title"]
        post_url = post["canonical_url"]

        if not post_url:
            print(f"  [{i}/{len(posts)}] Skipping '{title}' — no URL")
            skipped += 1
            continue

        try:
            resp = requests.get(post_url, timeout=30)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"  [{i}/{len(posts)}] Failed to fetch '{title}': {e}")
            skipped += 1
            time.sleep(1)
            continue

        text = extract_text(resp.text)

        if not text.strip():
            print(f"  [{i}/{len(posts)}] Skipping '{title}' — no text content")
            skipped += 1
            time.sleep(1)
            continue

        filepath = save_post(title, post["post_date"], post["subtitle"], text, output_dir)
        saved += 1
        print(f"  [{i}/{len(posts)}] Saved: {os.path.basename(filepath)}")

        time.sleep(1)

    print(f"\nDone. Saved {saved} posts to {output_dir}/")
    if skipped:
        print(f"Skipped {skipped} posts (no content or errors).")


def main():
    parser = argparse.ArgumentParser(
        description="Scrape all posts from a Substack publication and save the text locally."
    )
    parser.add_argument(
        "url",
        help="Substack URL (e.g., https://example.substack.com)",
    )
    parser.add_argument(
        "--output-dir", "-o",
        default="./output",
        help="Directory to save text files (default: ./output)",
    )
    args = parser.parse_args()

    scrape_substack(args.url, args.output_dir)


if __name__ == "__main__":
    main()
