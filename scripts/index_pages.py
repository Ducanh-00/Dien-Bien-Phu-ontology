import argparse
import re
from pathlib import Path

from ontology_bootstrap import (
    classify_page,
    collect_class_signals,
    collect_property_signals,
    page_number,
    page_type_counts,
    score_page,
    write_json,
)


DATE_PATTERN = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}\b|\b(?:18|19|20)\d{2}\b",
    re.I,
)


def main():
    parser = argparse.ArgumentParser(description="Build page_index.json for schema discovery.")
    parser.add_argument("--pages-dir", default="output/pages", help="Directory containing page_XXX.txt files.")
    parser.add_argument("--out", default="output/page_index.json", help="Output index JSON path.")
    args = parser.parse_args()

    records = []
    for path in sorted(Path(args.pages_dir).glob("page_*.txt"), key=page_number):
        text = path.read_text(encoding="utf-8")
        page = page_number(path)
        class_signals = collect_class_signals(text, page)
        property_signals = collect_property_signals(text, page)
        class_counts = {}
        for signal in class_signals:
            class_counts[signal["class"]] = class_counts.get(signal["class"], 0) + 1
        record = {
            "page": page,
            "path": str(path),
            "chars": len(text),
            "text_quality": "ok" if len(text.strip()) >= 300 else "poor",
            "page_type": classify_page(text),
            "date_count": len(DATE_PATTERN.findall(text)),
            "class_signal_counts": class_counts,
            "property_signal_count": len(property_signals),
        }
        record["discovery_score"] = round(score_page(record), 3)
        records.append(record)

    output = {                    
        "pages_indexed": len(records),
        "page_type_counts": page_type_counts(records),
        "records": records,
    }
    write_json(args.out, output)
    print(f"Wrote {args.out}")
    print(f"Pages indexed: {len(records)}")
    print(f"Page types: {output['page_type_counts']}")


if __name__ == "__main__":
    main()
