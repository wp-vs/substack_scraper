# Substack Text Extractor

Scrape all posts from a Substack publication and save the text locally as `.txt` files.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python scraper.py https://example.substack.com
```

Posts are saved to `./output/` by default, one `.txt` file per post.

### Options

| Flag | Description |
|------|-------------|
| `--output-dir`, `-o` | Output directory (default: `./output`) |

### Example

```bash
python scraper.py https://example.substack.com -o ./my_posts
```

## Output

Each post is saved as `{date}_{title}.txt` with a header containing the title, date, and subtitle, followed by the extracted text.

## Notes

- Only publicly visible content is extracted. Paywalled content is saved up to the free preview cutoff.
- A 1-second delay is added between requests to be polite to the server.
- Posts with no text content (e.g., podcast-only posts) are skipped.
