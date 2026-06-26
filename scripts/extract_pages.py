import argparse
from pathlib import Path

# pyrefly: ignore [missing-import]
from pypdf import PdfReader


def main():
    parser = argparse.ArgumentParser(description="Extract page-level text from a PDF.")
    parser.add_argument("--pdf", default="input/Dien Bien Phu.pdf", help="PDF path.")
    parser.add_argument("--pages", type=int, default=None, help="Number of pages to extract. Default: all pages.")
    parser.add_argument("--start-page", type=int, default=1, help="1-based first page to extract.")
    parser.add_argument("--out-dir", default="output/pages", help="Directory for page_XXX.txt files.")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    reader = PdfReader(args.pdf)
    total_pages = len(reader.pages)
    start_index = max(args.start_page - 1, 0)
    requested_end = total_pages if args.pages is None else start_index + args.pages
    end_index = min(requested_end, total_pages)

    for index in range(start_index, end_index):
        text = reader.pages[index].extract_text() or ""
        page = index + 1
        out_file = out_dir / f"page_{page:03}.txt"
        out_file.write_text(text, encoding="utf-8")
        print(f"Extracted page {page}, chars={len(text)}")

    print(f"Done. Extracted {end_index - start_index} of {total_pages} PDF pages.")


if __name__ == "__main__":
    main()
