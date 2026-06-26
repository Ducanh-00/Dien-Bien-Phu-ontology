import argparse
import json
import re
from pathlib import Path

from ontology_bootstrap import read_json


BASE_IRI = "http://example.org/dien-bien-phu/"


def read_jsonl(path):
    rows = []
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def local_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    if not cleaned:
        return "unknown"
    if cleaned[0].isdigit():
        return f"N_{cleaned}"
    return cleaned


def iri(value):
    return f"ex:{local_name(value)}"


def literal(value):
    text = str(value)
    text = text.replace("\\", "\\\\").replace('"', '\\"')
    text = text.replace("\n", "\\n").replace("\r", "\\r")
    return f'"{text}"'


def typed_int(value):
    return f'"{int(value)}"^^xsd:integer'


def write_prefixes(handle):
    handle.write(f"@prefix ex: <{BASE_IRI}> .\n")
    handle.write("@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .\n")
    handle.write("@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n")
    handle.write("@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .\n\n")


def write_schema(handle, schema):
    handle.write("# Schema classes\n")
    for item in schema.get("classes", []):
        class_id = item["id"]
        handle.write(f"{iri(class_id)} a rdfs:Class")
        if item.get("description"):
            handle.write(f" ;\n    rdfs:comment {literal(item['description'])}")
        handle.write(" .\n")

    handle.write("\n# Schema properties\n")
    for item in schema.get("properties", []):
        property_id = item["id"]
        handle.write(f"{iri(property_id)} a rdf:Property")
        if item.get("domain"):
            handle.write(f" ;\n    ex:domainText {literal(item['domain'])}")
        if item.get("range"):
            handle.write(f" ;\n    ex:rangeText {literal(item['range'])}")
        handle.write(" .\n")


def write_entities(handle, entities):
    handle.write("\n# Entities\n")
    for entity in entities:
        entity_id = entity["id"]
        entity_type = entity.get("type", "Entity")
        handle.write(f"{iri(entity_id)} a {iri(entity_type)}")
        if entity.get("label"):
            handle.write(f" ;\n    rdfs:label {literal(entity['label'])}")
        if entity.get("first_seen_page") is not None:
            handle.write(f" ;\n    ex:firstSeenPage {typed_int(entity['first_seen_page'])}")
        elif entity.get("page") is not None:
            handle.write(f" ;\n    ex:firstSeenPage {typed_int(entity['page'])}")
        if entity.get("confidence"):
            handle.write(f" ;\n    ex:confidence {literal(entity['confidence'])}")
        if entity.get("evidence"):
            handle.write(f" ;\n    ex:evidence {literal(entity['evidence'])}")
        handle.write(" .\n")


def object_term(value, entity_ids):
    if value in entity_ids:
        return iri(value)
    return literal(value)


def write_triples(handle, triples, entity_ids):
    handle.write("\n# Direct triples\n")
    seen = set()
    for triple in triples:
        subject = triple["subject"]
        predicate = triple["predicate"]
        obj = triple["object"]
        line = f"{iri(subject)} {iri(predicate)} {object_term(obj, entity_ids)} ."
        if line in seen:
            continue
        seen.add(line)
        handle.write(line + "\n")

    handle.write("\n# Evidence-backed assertions\n")
    for index, triple in enumerate(triples, start=1):
        assertion_id = f"Assertion_{index:05}"
        obj = triple["object"]
        handle.write(f"{iri(assertion_id)} a ex:SourceEvidence ;\n")
        handle.write(f"    ex:subject {iri(triple['subject'])} ;\n")
        handle.write(f"    ex:predicate {iri(triple['predicate'])} ;\n")
        handle.write(f"    ex:object {object_term(obj, entity_ids)} ;\n")
        handle.write(f"    ex:page {typed_int(triple['page'])} ;\n")
        handle.write(f"    ex:evidence {literal(triple.get('evidence', ''))} ;\n")
        handle.write(f"    ex:extractionMethod {literal(triple.get('extraction_method', ''))} ;\n")
        handle.write(f"    ex:confidence {literal(triple.get('confidence', ''))} .\n")


def main():
    parser = argparse.ArgumentParser(description="Export schema, entities, and triples to RDF/Turtle.")
    parser.add_argument("--schema", default="ontology/schema.v1.json", help="Schema JSON path.")
    parser.add_argument("--entities", default="output/extraction/entities.jsonl", help="Entities JSONL path.")
    parser.add_argument("--triples", default="output/extraction/triples.jsonl", help="Triples JSONL path.")
    parser.add_argument("--out", default="ontology/dien_bien_phu.ttl", help="Output Turtle path.")
    args = parser.parse_args()

    schema = read_json(args.schema)
    entities = read_jsonl(args.entities)
    triples = read_jsonl(args.triples)
    entity_ids = {entity["id"] for entity in entities}

    output_path = Path(args.out)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        write_prefixes(handle)
        write_schema(handle, schema)
        write_entities(handle, entities)
        write_triples(handle, triples, entity_ids)

    print(f"Wrote {args.out}")
    print(f"Classes: {len(schema.get('classes', []))}")
    print(f"Properties: {len(schema.get('properties', []))}")
    print(f"Entities: {len(entities)}")
    print(f"Triples: {len(triples)}")


if __name__ == "__main__":
    main()
