from pathlib import Path

from ontology_bootstrap import (
    BASE_CLASSES,
    BASE_PROPERTIES,
    collect_class_signals,
    classify_page,
    page_number,
    summarize_candidates,
    write_json,
)


PAGES_DIR = Path("output/pages")
SCHEMA_PATH = Path("ontology/schema.json")


def main() -> None:
    page_types = {}
    class_signals = []

    for path in sorted(PAGES_DIR.glob("page_*.txt"), key=page_number):
        text = path.read_text(encoding="utf-8")
        page = page_number(path)
        page_types[f"page_{page:03}"] = {
            "type": classify_page(text),
            "chars": len(text),
        }
        class_signals.extend(collect_class_signals(text, page))

    candidate_classes, candidate_properties = summarize_candidates(class_signals, [])

    schema = {
        "name": "dien_bien_phu_ontology_schema",
        "version": "0.1.0",
        "status": "machine_bootstrapped_draft",
        "scope": "First extracted pages from input/Dien Bien Phu.pdf. Review classes and properties, not full pages.",
        "provenance_required_for_triples": [
            "subject",
            "predicate",
            "object",
            "page",
            "evidence",
            "extraction_method",
            "confidence",
        ],
        "page_type_summary": page_types,
        "classes": [
            {
                "id": item["id"],
                "description": BASE_CLASSES[item["id"]],
                "evidence": item["examples"][:5],
            }
            for item in candidate_classes
        ],
        "properties": [
            {
                "id": property_name,
                "domain": domain_range[0],
                "range": domain_range[1],
            }
            for property_name, domain_range in BASE_PROPERTIES.items()
        ],
        "schema_review_checklist": [
            "Delete classes with no useful evidence for your assignment scope.",
            "Rename classes/properties to the vocabulary required by your course.",
            "Do not add a property unless it will be reused across multiple triples.",
            "Reject extracted triples that have no page number and evidence span.",
        ],
    }

    write_json(SCHEMA_PATH, schema)
    print(f"Wrote {SCHEMA_PATH}")
    print(f"Pages analyzed: {len(page_types)}")
    print("Class signals:")
    for item in candidate_classes:
        print(f"- {item['id']}: {len(item['seen_pages'])}")


if __name__ == "__main__":
    main()
