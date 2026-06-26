import argparse
import json
import re
from pathlib import Path

from ontology_bootstrap import (
    collect_class_signals,
    collect_property_signals,
    normalize_text,
    page_number,
    read_json,
)


DATE_PATTERN = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}\b|\b(?:18|19|20)\d{2}\b",
    re.I,
)


def slug(value):
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", value.strip()).strip("_")
    return cleaned or "unknown"


def write_jsonl(path, rows):
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def schema_sets(schema):
    return (
        {item["id"] for item in schema.get("classes", [])},
        {item["id"] for item in schema.get("properties", [])},
    )


def add_entity(entities_by_id, entity_type, label, page, evidence, confidence="medium"):
    entity_id = f"{entity_type}_{slug(label)}"
    entities_by_id.setdefault(
        entity_id,
        {
            "id": entity_id,
            "type": entity_type,
            "label": label,
            "first_seen_page": page,
            "evidence": evidence,
            "extraction_method": "rule_based_relation_pattern",
            "confidence": confidence,
        },
    )
    return entity_id


def add_triple(triples, subject, predicate, obj, page, evidence, method, confidence):
    triples.append(
        {
            "subject": subject,
            "predicate": predicate,
            "object": obj,
            "page": page,
            "evidence": evidence,
            "extraction_method": method,
            "confidence": confidence,
        }
    )


def evidence_around(text, pattern, window=90):
    match = re.search(pattern, text, re.I)
    if not match:
        return ""
    start = max(0, match.start() - window)
    end = min(len(text), match.end() + window)
    return normalize_text(text[start:end])


def is_document_title_page(text):
    return (
        len(text.strip()) < 400
        and re.search(r"\bVO\s+NGUYEN\s+GIAP\b", text, re.I)
        and re.search(r"\bDIEN\s+BIEN\s+PHU\b", text, re.I)
        and re.search(r"\bFOREIGN LANGUAGES PUBLISHING HOUSE\b", text, re.I)
    )


def is_ho_chi_minh_letter(text):
    header = normalize_text(text[:350])
    return re.search(r"^PRESIDENT\s+HO\s+CHI\s+MINH", header, re.I) and re.search(
        r"\bLETTER\b", header, re.I
    )


def first_date(text):
    match = DATE_PATTERN.search(text)
    return normalize_text(match.group(0)) if match else ""


def add_document_relations(text, page, entities_by_id, triples, property_ids, class_ids):
    if not is_document_title_page(text):
        return

    document_id = add_entity(
        entities_by_id,
        "Document",
        "Dien Bien Phu",
        page,
        evidence_around(text, r"\bDIEN\s+BIEN\s+PHU\b") or normalize_text(text),
        confidence="high",
    )

    if "Person" in class_ids and "authoredBy" in property_ids:
        author_id = add_entity(
            entities_by_id,
            "Person",
            "VO NGUYEN GIAP",
            page,
            evidence_around(text, r"\bVO\s+NGUYEN\s+GIAP\b"),
            confidence="high",
        )
        add_triple(
            triples,
            document_id,
            "authoredBy",
            author_id,
            page,
            evidence_around(text, r"\bVO\s+NGUYEN\s+GIAP\b"),
            "rule_based_document_metadata",
            "high",
        )

    if "Organization" in class_ids and "publishedBy" in property_ids:
        publisher_id = add_entity(
            entities_by_id,
            "Organization",
            "FOREIGN LANGUAGES PUBLISHING HOUSE",
            page,
            evidence_around(text, r"\bFOREIGN LANGUAGES PUBLISHING HOUSE\b"),
            confidence="high",
        )
        add_triple(
            triples,
            document_id,
            "publishedBy",
            publisher_id,
            page,
            evidence_around(text, r"\bFOREIGN LANGUAGES PUBLISHING HOUSE\b"),
            "rule_based_document_metadata",
            "high",
        )

    date_value = first_date(text)
    if date_value and "Date" in class_ids and "hasDate" in property_ids:
        date_id = add_entity(
            entities_by_id,
            "Date",
            date_value,
            page,
            evidence_around(text, re.escape(date_value)),
            confidence="high",
        )
        add_triple(
            triples,
            document_id,
            "hasDate",
            date_id,
            page,
            evidence_around(text, re.escape(date_value)),
            "rule_based_document_metadata",
            "high",
        )


def add_letter_relations(text, page, entities_by_id, triples, property_ids, class_ids):
    if not is_ho_chi_minh_letter(text):
        return

    title_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        title_lines.append(stripped)
        if len(title_lines) >= 4:
            break
    label = " ".join(title_lines) or f"Letter page {page}"
    letter_id = add_entity(
        entities_by_id,
        "LetterOrMessage",
        label,
        page,
        normalize_text(" ".join(title_lines)) or normalize_text(text[:200]),
        confidence="high",
    )

    if "Person" in class_ids and "authoredBy" in property_ids:
        author_id = add_entity(
            entities_by_id,
            "Person",
            "HO CHI MINH",
            page,
            evidence_around(text, r"\bHO\s+CHI\s+MINH\b"),
            confidence="high",
        )
        add_triple(
            triples,
            letter_id,
            "authoredBy",
            author_id,
            page,
            evidence_around(text, r"\bHO\s+CHI\s+MINH\b"),
            "rule_based_letter_metadata",
            "high",
        )

    date_value = first_date(text)
    if date_value and "Date" in class_ids and "hasDate" in property_ids:
        date_id = add_entity(
            entities_by_id,
            "Date",
            date_value,
            page,
            evidence_around(text, re.escape(date_value)),
            confidence="high",
        )
        add_triple(
            triples,
            letter_id,
            "hasDate",
            date_id,
            page,
            evidence_around(text, re.escape(date_value)),
            "rule_based_letter_metadata",
            "high",
        )


def main():
    parser = argparse.ArgumentParser(description="Extract simple evidence-backed entities and triples using schema v1.")
    parser.add_argument("--schema", default="ontology/schema.v1.json", help="Approved or draft schema JSON path.")
    parser.add_argument("--pages-dir", default="output/pages", help="Directory containing page_XXX.txt files.")
    parser.add_argument("--entities-out", default="output/extraction/entities.jsonl", help="Entity JSONL output path.")
    parser.add_argument("--triples-out", default="output/extraction/triples.jsonl", help="Triple JSONL output path.")
    parser.add_argument("--rejected-out", default="output/extraction/rejected_triples.jsonl", help="Rejected JSONL output path.")
    parser.add_argument("--candidates-out", default="output/candidates/relation_candidates.jsonl", help="Relation candidate JSONL path.")
    args = parser.parse_args()

    schema = read_json(args.schema)
    class_ids, property_ids = schema_sets(schema)
    entities_by_id = {}
    triples = []
    rejected = []
    relation_candidates = []

    for path in sorted(Path(args.pages_dir).glob("page_*.txt"), key=page_number):
        page = page_number(path)
        text = path.read_text(encoding="utf-8")

        page_entity = {
            "id": f"Page_{page:03}",
            "type": "Page",
            "label": f"Page {page}",
            "page": page,
            "evidence": f"Extracted text file: {path}",
        }
        entities_by_id[page_entity["id"]] = page_entity

        add_document_relations(text, page, entities_by_id, triples, property_ids, class_ids)
        add_letter_relations(text, page, entities_by_id, triples, property_ids, class_ids)

        for signal in collect_class_signals(text, page):
            if signal["class"] not in class_ids:
                rejected.append(
                    {
                        "reason": "class_not_in_schema",
                        "page": page,
                        "signal": signal,
                    }
                )
                continue

            value = signal.get("value") or signal["class"]
            entity_id = f"{signal['class']}_{slug(value)}"
            entities_by_id.setdefault(
                entity_id,
                {
                    "id": entity_id,
                    "type": signal["class"],
                    "label": value,
                    "first_seen_page": page,
                    "evidence": signal["evidence"],
                    "extraction_method": "rule_based_signal",
                    "confidence": "medium",
                },
            )

            triple = {
                "subject": page_entity["id"],
                "predicate": "mentions",
                "object": entity_id,
                "page": page,
                "evidence": signal["evidence"],
                "extraction_method": "rule_based_signal",
                "confidence": "medium",
            }
            if "mentions" in property_ids:
                add_triple(
                    triples,
                    triple["subject"],
                    triple["predicate"],
                    triple["object"],
                    triple["page"],
                    triple["evidence"],
                    triple["extraction_method"],
                    triple["confidence"],
                )
            else:
                rejected.append({"reason": "mentions_not_in_schema", "triple": triple})

        for signal in collect_property_signals(text, page):
            if (
                signal["property"] == "hasFrenchCodeName"
                and signal.get("auto_accept")
                and "hasFrenchCodeName" in property_ids
                and "MilitaryPosition" in class_ids
                and len(signal.get("values", [])) >= 2
            ):
                subject_value, object_value = signal["values"][0], signal["values"][1]
                subject_id = add_entity(
                    entities_by_id,
                    "MilitaryPosition",
                    subject_value,
                    page,
                    signal["evidence"],
                    confidence="high",
                )
                add_triple(
                    triples,
                    subject_id,
                    "hasFrenchCodeName",
                    object_value,
                    page,
                    signal["evidence"],
                    "rule_based_relation_pattern",
                    "high",
                )
            elif (
                signal["property"] == "locatedIn"
                and signal.get("auto_accept")
                and "locatedIn" in property_ids
                and "Region" in class_ids
                and len(signal.get("values", [])) >= 2
            ):
                subject_value, object_value = signal["values"][0], signal["values"][1]
                subject_id = add_entity(
                    entities_by_id,
                    "Region",
                    subject_value,
                    page,
                    signal["evidence"],
                    confidence="high",
                )
                object_id = add_entity(
                    entities_by_id,
                    "Region",
                    object_value,
                    page,
                    signal["evidence"],
                    confidence="high",
                )
                add_triple(
                    triples,
                    subject_id,
                    "locatedIn",
                    object_id,
                    page,
                    signal["evidence"],
                    "rule_based_relation_pattern",
                    "high",
                )
            elif signal["property"] in property_ids and len(signal.get("values", [])) >= 2:
                subject_value, object_value = signal["values"][0], signal["values"][1]
                if (
                    signal["property"] == "locatedIn"
                    and "Zone V" in subject_value
                    and "Trung Bo" in object_value
                ):
                    continue
                relation_candidates.append(
                    {
                        "status": "candidate_needs_entity_typing",
                        "subject_label": subject_value,
                        "predicate": signal["property"],
                        "object_label": object_value,
                        "page": page,
                        "evidence": signal["evidence"],
                        "extraction_method": "rule_based_relation_pattern",
                        "confidence": "medium",
                    }
                )
            elif signal["property"] in property_ids:
                relation_candidates.append(
                    {
                        "status": "candidate_missing_subject_or_object",
                        "predicate": signal["property"],
                        "page": page,
                        "evidence": signal["evidence"],
                        "extraction_method": "rule_based_relation_pattern",
                        "confidence": "low",
                    }
                )
            else:
                rejected.append(
                    {
                        "reason": "property_not_in_schema",
                        "page": page,
                        "signal": signal,
                    }
                )

    write_jsonl(args.entities_out, sorted(entities_by_id.values(), key=lambda item: item["id"]))
    write_jsonl(args.triples_out, triples)
    write_jsonl(args.rejected_out, rejected)
    write_jsonl(args.candidates_out, relation_candidates)

    print(f"Wrote {args.entities_out}: {len(entities_by_id)} entities")
    print(f"Wrote {args.triples_out}: {len(triples)} triples")
    print(f"Wrote {args.rejected_out}: {len(rejected)} rejected rows")
    print(f"Wrote {args.candidates_out}: {len(relation_candidates)} relation candidates")


if __name__ == "__main__":
    main()
