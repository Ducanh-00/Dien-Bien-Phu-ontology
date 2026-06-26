import argparse
import sys

from ontology_bootstrap import read_json


REQUIRED_TRIPLE_FIELDS = {
    "subject",
    "predicate",
    "object",
    "page",
    "evidence",
    "extraction_method",
    "confidence",
}


def main():
    parser = argparse.ArgumentParser(description="Validate the ontology schema draft shape.")
    parser.add_argument("--schema", default="ontology/schema.v1.json", help="Schema JSON path.")
    args = parser.parse_args()

    schema = read_json(args.schema)
    errors = []
    for key in ["name", "version", "classes", "properties", "provenance_required_for_triples"]:
        if key not in schema:
            errors.append(f"Missing top-level key: {key}")

    class_ids = [item.get("id") for item in schema.get("classes", [])]
    property_ids = [item.get("id") for item in schema.get("properties", [])]
    if len(class_ids) != len(set(class_ids)):
        errors.append("Duplicate class ids")
    if len(property_ids) != len(set(property_ids)):
        errors.append("Duplicate property ids")

    provenance = set(schema.get("provenance_required_for_triples", []))
    missing = REQUIRED_TRIPLE_FIELDS - provenance
    if missing:
        errors.append(f"Missing required provenance fields: {sorted(missing)}")

    for item in schema.get("properties", []):
        if not item.get("domain") or not item.get("range"):
            errors.append(f"Property missing domain/range: {item.get('id')}")

    if errors:
        print("Schema validation failed:")
        for error in errors:
            print(f"- {error}")
        sys.exit(1)

    print(f"Schema validation passed: {args.schema}")
    print(f"Classes: {len(class_ids)}")
    print(f"Properties: {len(property_ids)}")


if __name__ == "__main__":
    main()
