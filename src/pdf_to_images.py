"""
Convert PDF statements to PNG images.

Usage:
    python src/pdf_to_images.py eStatement_202603.pdf
    python src/pdf_to_images.py                       # convert all PDFs in project root
"""

import argparse
import os
import sys
from pathlib import Path

from pdf2image import convert_from_path


ROOT = Path(__file__).parent.parent
ASSETS_DIR = ROOT / "assets"


def pdf_to_images(pdf_path: Path, dpi: int = 200, password: str = None, max_pages: int = None) -> list[Path]:
    pdf_path = pdf_path.resolve()
    stem = pdf_path.stem  # e.g. "eStatement_202603"

    out_dir = ASSETS_DIR / stem
    out_dir.mkdir(parents=True, exist_ok=True)

    kwargs = {"dpi": dpi}
    if password:
        kwargs["userpw"] = password
    if max_pages:
        kwargs["last_page"] = max_pages
    pages = convert_from_path(pdf_path, **kwargs)
    saved = []
    for i, page in enumerate(pages, start=1):
        out_file = out_dir / f"page_{i:02d}.png"
        page.save(out_file, "PNG")
        saved.append(out_file)
        print(f"  Saved: {out_file.relative_to(ROOT)}")

    return saved


def main():
    parser = argparse.ArgumentParser(description="Convert PDF statements to PNG images")
    parser.add_argument("pdfs", nargs="*", help="PDF files to convert (default: all in project root)")
    parser.add_argument("--dpi", type=int, default=200, help="Resolution (default: 200)")
    parser.add_argument("--password", default=None, help="PDF password if encrypted")
    parser.add_argument("--pages", type=int, default=2, help="Max pages to convert (default: 2)")
    args = parser.parse_args()

    if args.pdfs:
        pdf_files = [Path(p) for p in args.pdfs]
    else:
        pdf_files = sorted((ROOT / "assets").glob("**/*.pdf"))
        if not pdf_files:
            print("No PDF files found in assets/.")
            sys.exit(1)

    for pdf in pdf_files:
        if not pdf.exists():
            print(f"File not found: {pdf}")
            continue
        print(f"\nConverting: {pdf.name}")
        pages = pdf_to_images(pdf, dpi=args.dpi, password=args.password, max_pages=args.pages)
        print(f"  → {len(pages)} page(s)")


if __name__ == "__main__":
    main()
