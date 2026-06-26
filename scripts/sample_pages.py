import argparse
from collections import defaultdict

from ontology_bootstrap import read_json, write_json


def add_unique(selected, record):
    page = record["page"]
    if page not in selected:
        selected[page] = record


def main():
    parser = argparse.ArgumentParser(description="Select representative pages for schema discovery.")
    parser.add_argument("--index", default="output/page_index.json", help="Input page_index.json path.")
    parser.add_argument("--target", type=int, default=80, help="Target sample size.")
    parser.add_argument("--out", default="output/samples/schema_discovery_pages.json", help="Output sample JSON path.")
    args = parser.parse_args()

    index = read_json(args.index)
    records = index["records"]
    selected = {}

    by_type = defaultdict(list)
    for record in records:
        by_type[record["page_type"]].append(record)

    for page_type_records in by_type.values():
        ranked = sorted(page_type_records, key=lambda item: item["discovery_score"], reverse=True)
        for record in ranked[:3]:
            add_unique(selected, record)

    ranked_all = sorted(records, key=lambda item: item["discovery_score"], reverse=True)
    for record in ranked_all:
        if len(selected) >= args.target:
            break
        if record["page_type"] != "bad_or_empty_extraction":
            add_unique(selected, record)

    poor_records = [record for record in records if record["text_quality"] == "poor"]
    for record in poor_records[: min(10, max(0, args.target - len(selected)))]:
        add_unique(selected, record)

    sampled = sorted(selected.values(), key=lambda item: item["page"])
    output = {
        "source_index": args.index,
        "target": args.target,
        "sampled_pages": len(sampled),
        "pages": sampled,
    }
    write_json(args.out, output)
    print(f"Wrote {args.out}")
    print(f"Sampled pages: {len(sampled)}")


if __name__ == "__main__":
    main()
