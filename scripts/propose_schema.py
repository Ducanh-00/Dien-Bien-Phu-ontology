import argparse
from pathlib import Path

from ontology_bootstrap import (
    BASE_CLASSES,
    BASE_PROPERTIES,
    collect_class_signals,
    collect_property_signals,
    page_number,
    read_json,
    summarize_candidates,
    write_json,
)


def selected_page_numbers(samples_path):
    if not samples_path:
        return None
    samples = read_json(samples_path)
    return {record["page"] for record in samples["pages"]}


def main():
    parser = argparse.ArgumentParser(description="Propose ontology schema candidates from sampled pages.")
    parser.add_argument("--pages-dir", default="output/pages", help="Directory containing page_XXX.txt files.")
    parser.add_argument("--samples", default="output/samples/schema_discovery_pages.json", help="Sample page JSON path.")
    parser.add_argument("--out", default="output/candidates/schema_candidates.json", help="Output candidate JSON path.")
    parser.add_argument("--schema-out", default="ontology/schema.v1.json", help="Machine-draft schema output path.")
    args = parser.parse_args()

    allowed_pages = selected_page_numbers(args.samples)
    class_signals = []
    property_signals = []

    for path in sorted(Path(args.pages_dir).glob("page_*.txt"), key=page_number):
        page = page_number(path)
        if allowed_pages is not None and page not in allowed_pages:
            continue
        text = path.read_text(encoding="utf-8")
        class_signals.extend(collect_class_signals(text, page))
        property_signals.extend(collect_property_signals(text, page))

    candidate_classes, candidate_properties = summarize_candidates(class_signals, property_signals)
    candidates = {
        "status": "machine_proposed_review_required",
        "source_samples": args.samples,
        "candidate_classes": candidate_classes,
        "candidate_properties": candidate_properties,
        "review_actions": ["approve", "reject", "merge", "rename"],
    }
    write_json(args.out, candidates)

    schema = {
        "name": "dien_bien_phu_ontology_schema",
        "version": "1.0.0-draft",
        "status": "machine_draft_needs_human_approval",
        "scope": "Schema draft generated from representative pages, not manual page reading.",
        "provenance_required_for_triples": [
            "subject",
            "predicate",
            "object",
            "page",
            "evidence",
            "extraction_method",
            "confidence",
        ],
        "classes": [
            {
                "id": item["id"],
                "description": BASE_CLASSES[item["id"]],
                "recommendation": item["recommendation"],
                "seen_pages": item["seen_pages"],
                "examples": item["examples"][:3],
            }
            for item in candidate_classes
        ],
        "properties": [
            {
                "id": item["id"],
                "domain": BASE_PROPERTIES[item["id"]][0],
                "range": BASE_PROPERTIES[item["id"]][1],
                "recommendation": item["recommendation"],
                "seen_pages": item["seen_pages"],
                "examples": item["examples"][:3],
            }
            for item in candidate_properties
        ],
    }
    write_json(args.schema_out, schema)
    print(f"Wrote {args.out}")
    print(f"Wrote {args.schema_out}")
    print(f"Class signals: {len(class_signals)}")
    print(f"Property signals: {len(property_signals)}")


if __name__ == "__main__":
    main()
