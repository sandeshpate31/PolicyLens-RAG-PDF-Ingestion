
"""Download verified PDF documents from official RBI pages."""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote

import fitz
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


ROOT = Path(__file__).resolve().parents[1]

PAGES = [
    "https://www.rbi.org.in/Scripts/BS_ViewMasterDirections.aspx",
    "https://www.rbi.org.in/Scripts/NotificationUser.aspx",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/pdf,*/*",
}


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.href = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data):
        if self.href is not None:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.href is not None:
            label = " ".join(" ".join(self.text).split())
            self.items.append((self.href, label))
            self.href = None
            self.text = []


def create_session():
    session = requests.Session()
    session.headers.update(HEADERS)

    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )

    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)

    return session


def is_rbi_url(url):
    host = (urlparse(url).hostname or "").lower()
    return host == "rbi.org.in" or host.endswith(".rbi.org.in")


def is_pdf_link(url):
    path = urlparse(url).path.lower()
    return path.endswith(".pdf")


def safe_filename(url, digest):
    name = Path(unquote(urlparse(url).path)).name
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)

    if not name.lower().endswith(".pdf"):
        name += ".pdf"

    stem = Path(name).stem[:75]
    return f"{stem}_{digest}.pdf"


def collect_links(session):
    found = {}

    for page_url in PAGES:
        try:
            response = session.get(page_url, timeout=40)
            response.raise_for_status()

            parser = Links()
            parser.feed(response.text)

            for href, label in parser.items:
                absolute = urljoin(page_url, href)

                if (
                    absolute.startswith("https://")
                    and is_rbi_url(absolute)
                    and is_pdf_link(absolute)
                ):
                    found.setdefault(
                        absolute,
                        {
                            "title": label or "RBI public document",
                            "referer": page_url,
                        },
                    )

            print(f"Read page: {page_url}")

        except requests.RequestException as exc:
            print(f"WARNING: Page fetch failed: {page_url}")
            print(f"Reason: {exc}")

    return found


def download_pdf(session, url, referer):
    headers = {"Referer": referer}

    response = session.get(
        url,
        headers=headers,
        timeout=90,
        allow_redirects=True,
    )
    response.raise_for_status()

    data = response.content

    # PDF signature can appear within the first 1024 bytes.
    if b"%PDF-" not in data[:1024]:
        content_type = response.headers.get("Content-Type", "")
        preview = data[:120].decode("utf-8", errors="replace")

        print("NOT A PDF RESPONSE")
        print("Status:", response.status_code)
        print("Content-Type:", content_type)
        print("Final URL:", response.url)
        print("Response preview:", repr(preview))

        return None

    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max_files", type=int, default=50)
    parser.add_argument("--min_files", type=int, default=30)
    parser.add_argument("--pause", type=float, default=0.5)
    args = parser.parse_args()

    output_dir = ROOT / "data" / "pdfs"
    output_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = ROOT / "data" / "manifest.csv"

    session = create_session()
    found = collect_links(session)

    print(f"\nFound {len(found)} direct RBI PDF links.")

    rows = []
    downloaded_hashes = set()

    for index, (url, info) in enumerate(
        list(found.items())[:args.max_files], start=1
    ):
        print(f"\n[{index}] Downloading: {url}")

        try:
            data = download_pdf(session, url, info["referer"])

            if data is None:
                continue

            digest = hashlib.sha256(data).hexdigest()
            if digest in downloaded_hashes:
                print("SKIP: Duplicate PDF content")
                continue

            downloaded_hashes.add(digest)

            filename = safe_filename(url, digest[:10])
            target = output_dir / filename

            if target.exists():
                print("Already exists:", filename)
            else:
                target.write_bytes(data)

            with fitz.open(stream=data, filetype="pdf") as doc:
                page_count = len(doc)
                metadata = doc.metadata or {}

                pdf_title = metadata.get("title", "").strip()
                title = info["title"]

                if not title or title == "RBI public document":
                    title = pdf_title or Path(filename).stem

                text_chars = sum(
                    len(page.get_text().strip())
                    for page in list(doc)[:min(5, page_count)]
                )

            doc_type = (
                "text_native_candidate"
                if text_chars > max(100, page_count * 40)
                else "scanned_candidate_review"
            )

            rows.append({
                "filename": filename,
                "title": title,
                "issuer": "Reserve Bank of India",
                "issue_date": "",
                "url": url,
                "page_count": page_count,
                "document_type": doc_type,
                "manual_review": (
                    "Verify title/date, OCR, tables, columns "
                    "and public-use terms"
                ),
            })

            print(
                f"DOWNLOADED: {filename} | "
                f"Pages: {page_count} | {doc_type}"
            )

            time.sleep(args.pause)

        except Exception as exc:
            print(f"FAILED: {url}")
            print("Reason:", exc)

    fields = [
        "filename",
        "title",
        "issuer",
        "issue_date",
        "url",
        "page_count",
        "document_type",
        "manual_review",
    ]

    with manifest_path.open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    total = len(list(output_dir.glob("*.pdf")))

    print("\n========== COLLECTION SUMMARY ==========")
    print("New valid PDFs downloaded:", len(rows))
    print("Total PDF files in folder:", total)
    print("Manifest:", manifest_path)

    if total < args.min_files:
        print(
            f"WARNING: Need at least {args.min_files} PDFs. "
            "Collect additional verified RBI PDFs."
        )
    else:
        print("Corpus count target reached. Verify document diversity.")

    print("Do not treat candidate document types as final classifications.")


if __name__ == "__main__":
    main()
