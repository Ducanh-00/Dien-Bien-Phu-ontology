import json
import re
from collections import Counter, defaultdict
from pathlib import Path


BASE_CLASSES = {
    "Document": "The source book or PDF being modeled.",
    "Page": "A physical PDF page with extracted text and evidence spans.",
    "Section": "A titled textual section such as NOTICE, foreword, chapter, letter, or appendix.",
    "Person": "A named individual.",
    "Organization": "A government, army, command, publisher, committee, or institution.",
    "Place": "A geographic place.",
    "Region": "A broader geographic area that can contain places.",
    "MilitaryPosition": "A named military position, hill, strongpoint, sector, or airfield.",
    "MilitaryUnitOrGroup": "A military or support group, including officers, soldiers, dan cong, and youth.",
    "Campaign": "A military campaign.",
    "Operation": "A named military operation or plan.",
    "Event": "A dated or historically meaningful action or occurrence.",
    "LetterOrMessage": "A letter, message, order of the day, or announcement.",
    "Date": "A calendar date or time expression.",
    "ConceptOrObjective": "A political, military, or strategic goal such as independence or peace.",
    "SourceEvidence": "A page-linked evidence span supporting an entity, relation, or triple.",
}

BASE_PROPERTIES = {
    "documentHasPage": ["Document", "Page"],
    "pageBelongsToSection": ["Page", "Section"],
    "sectionHasTitle": ["Section", "literal"],
    "authoredBy": ["Document|Section|LetterOrMessage", "Person|Organization"],
    "publishedBy": ["Document", "Organization"],
    "mentions": ["Page|Section", "Person|Organization|Place|Event|ConceptOrObjective"],
    "locatedIn": ["Place|MilitaryPosition|Region", "Place|Region"],
    "partOf": ["Place|MilitaryPosition|Section|Event", "Place|Region|Document|Campaign|Event"],
    "hasAlias": ["Person|Place|MilitaryPosition|Organization", "literal"],
    "hasFrenchCodeName": ["MilitaryPosition", "literal"],
    "hasDate": ["Document|Section|LetterOrMessage|Event", "Date"],
    "sentTo": ["LetterOrMessage", "Person|Organization|MilitaryUnitOrGroup"],
    "issuedBy": ["LetterOrMessage|Event|Operation", "Person|Organization"],
    "participatedIn": ["Person|Organization|MilitaryUnitOrGroup", "Campaign|Operation|Event"],
    "tookPlaceAt": ["Campaign|Operation|Event", "Place|Region|MilitaryPosition"],
    "hasObjective": ["Campaign|Operation|Event|Organization", "ConceptOrObjective"],
    "precededBy": ["Campaign|Operation|Event", "Campaign|Operation|Event"],
    "contributedTo": ["Event|Campaign|Operation", "Event|ConceptOrObjective"],
    "hasEvidence": ["any", "SourceEvidence"],
}

SECTION_PATTERNS = [
    (re.compile(r"\bNOTICE\b", re.I), "notice"),
    (re.compile(r"\bFOREWORD\b", re.I), "foreword"),
    (re.compile(r"\bLETTER\b|\bMESSAGE\b|\bORDER\b", re.I), "letter_or_message"),
    (re.compile(r"\bCHAPTER\b", re.I), "chapter"),
    (re.compile(r"\bAPPENDIX\b", re.I), "appendix"),
]

SIGNALS = {
    "Person": [
        r"\bVO\s+NGUYEN\s+GIAP\b",
        r"\bHO\s+CHI\s+MINH\b",
        r"\bPresident\s+Ho\s+Chi\s+Minh\b",
        r"\bGeneral\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3}\b",
    ],
    "Organization": [
        r"\bFOREIGN LANGUAGES PUBLISHING HOUSE\b",
        r"\bCentral Committee\b",
        r"\bGovernment\b",
        r"\bHigh Command\b",
        r"\bPeople's Army\b",
        r"\bFrench High Command\b",
        r"\bDemocratic Republic of Vietnam\b",
    ],
    "Place": [
        r"\bDien Bien Phu\b",
        r"\bVietnam\b",
        r"\bHanoi\b",
        r"\bSaigon\b",
        r"\bCambodia\b",
        r"\bLaos\b",
        r"\bIndo-?China\b",
    ],
    "Region": [
        r"\bBac Bo\b",
        r"\bTrung Bo\b",
        r"\bNam Bo\b",
        r"\bTay Bac\b",
        r"\bViet Bac\b",
        r"\bTay Nguyen\b",
        r"\bBinh Tri Thien\b",
    ],
    "MilitaryPosition": [
        r"\bHim Lam\b",
        r"\bBeatrice\b",
        r"\bDoc Lap\b",
        r"\bGabrielle\b",
        r"\bBan Keo\b",
        r"\bAnne Marie\b",
        r"\bHong Cum\b",
        r"\bIsabelle\b",
        r"\bEliane\b",
        r"\bDominique\b",
        r"\bHuguette\b",
        r"\bClaudine\b",
        r"\bairfield\b",
        r"\bstronghold\b",
    ],
    "MilitaryUnitOrGroup": [
        r"\bofficers\b",
        r"\bsoldiers\b",
        r"\bdan cong\b",
        r"\bshock youth\b",
        r"\btroops\b",
    ],
    "Campaign": [
        r"\bDien Bien Phu campaign\b",
        r"\bWinter 1953 campaign\b",
        r"\bSpring 1954 campaign\b",
    ],
    "Operation": [
        r"\bOperation Atlante\b",
        r"\bNavarre's military plan\b",
        r"\bmilitary plan\b",
    ],
    "LetterOrMessage": [
        r"\bCONGRATULATORY LETTER\b",
        r"\bLETTER TO\b",
        r"\bmessage\b",
        r"\border of the day\b",
    ],
    "Date": [
        r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}\b",
        r"\b\d{4}\b",
    ],
    "ConceptOrObjective": [
        r"\bindependence\b",
        r"\bnational unity\b",
        r"\bdemocracy\b",
        r"\bpeace\b",
        r"\bfreedom\b",
        r"\bresistance\b",
        r"\bvictory\b",
    ],
}

PROPERTY_PATTERNS = {
    "locatedIn": [
        re.compile(r"\b([A-Z][A-Za-z ]{2,40})\s+is situated in\s+([A-Z][A-Za-z -]{2,40})", re.I),
    ],
    "authoredBy": [
        re.compile(r"\bGeneral Vo Nguyen Giap\b", re.I),
        re.compile(r"\bHO CHI MINH\b"),
    ],
    "publishedBy": [
        re.compile(r"\bFOREIGN LANGUAGES PUBLISHING HOUSE\b"),
    ],
    "hasDate": [
        re.compile(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}\b"),
    ],
    "hasObjective": [
        re.compile(r"\b(independence|national unity|democracy|peace|freedom|victory)\b", re.I),
    ],
}

FRENCH_CODE_NAME_PATTERNS = [
    ("Him Lam", "Beatrice", re.compile(r"\bHim Lam\s*:\s*Beatrice\b", re.I)),
    ("Doc Lap", "Gabrielle", re.compile(r"\bDoc Lap\s*:?\s*;?\s*Gabrielle\b", re.I)),
    ("Ban Keo", "Anne Marie", re.compile(r"\bBan Keo\s*:\s*Anne\s+Marie\b", re.I)),
    ("Hong Cum", "Isabelle", re.compile(r"\bHong Cum\s*:\s*Isabelle\b", re.I)),
    (
        "Eastern hill north of Eliane",
        "Dominique",
        re.compile(r"\b(?:another\s+)?Eastern hill north of Eliane\s*:\s*Dominique\b", re.I),
    ),
]

LOCATED_IN_PATTERNS = [
    (
        "Zone V",
        "Trung Bo",
        re.compile(r"\bZone V\b.*?\bis situated in\s+the south of Trung Bo\b", re.I | re.S),
    ),
]


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def page_number(path):
    return int(Path(path).stem.split("_")[-1])


def normalize_text(text):
    return " ".join(text.split())


def evidence_span(text, pattern, window=70):
    match = re.search(pattern, text, re.I)
    if not match:
        return ""
    start = max(0, match.start() - window)
    end = min(len(text), match.end() + window)
    return normalize_text(text[start:end])


def classify_page(text):
    stripped = text.strip()
    if len(stripped) < 40:
        return "bad_or_empty_extraction"
    header = stripped[:500]
    for pattern, page_type in SECTION_PATTERNS:
        if pattern.search(header):
            return page_type
    if len(stripped) < 350 and re.search(r"\bDIEN\s+BIEN\s+PHU\b|\bThird Edi(?:t|f)ion\b|\bPUBLISHING HOUSE\b", header, re.I):
        return "cover_or_publication"
    if re.search(r"\b(map|sketch|diagram|photo)\b", header, re.I) and len(stripped) < 250:
        return "map_or_image"
    return "chapter_text"


def collect_class_signals(text, page):
    signals = []
    for class_name, patterns in SIGNALS.items():
        for pattern in patterns:
            match = re.search(pattern, text, re.I)
            if match:
                start = max(0, match.start() - 70)
                end = min(len(text), match.end() + 70)
                signals.append(
                    {
                        "class": class_name,
                        "page": page,
                        "value": normalize_text(match.group(0)),
                        "pattern": pattern.replace(r"\b", ""),
                        "evidence": normalize_text(text[start:end]),
                    }
                )
                break
    return signals


def collect_property_signals(text, page):
    signals = []
    for subject, place, pattern in LOCATED_IN_PATTERNS:
        for match in pattern.finditer(text):
            start = max(0, match.start() - 70)
            end = min(len(text), match.end() + 70)
            signals.append(
                {
                    "property": "locatedIn",
                    "page": page,
                    "values": [subject, place],
                    "subject_type": "Region",
                    "object_type": "Region",
                    "auto_accept": True,
                    "evidence": normalize_text(text[start:end]),
                }
            )

    for subject, code_name, pattern in FRENCH_CODE_NAME_PATTERNS:
        for match in pattern.finditer(text):
            start = max(0, match.start() - 70)
            end = min(len(text), match.end() + 70)
            signals.append(
                {
                    "property": "hasFrenchCodeName",
                    "page": page,
                    "values": [subject, code_name],
                    "subject_type": "MilitaryPosition",
                    "object_type": "literal",
                    "auto_accept": True,
                    "evidence": normalize_text(text[start:end]),
                }
            )

    for property_name, patterns in PROPERTY_PATTERNS.items():
        for pattern in patterns:
            for match in pattern.finditer(text):
                start = max(0, match.start() - 70)
                end = min(len(text), match.end() + 70)
                signals.append(
                    {
                        "property": property_name,
                        "page": page,
                        "values": [normalize_text(group) for group in match.groups() if group],
                        "evidence": normalize_text(text[start:end]),
                    }
                )
    return signals


def score_page(index_record):
    signal_count = sum(index_record.get("class_signal_counts", {}).values())
    return (
        signal_count * 4
        + index_record.get("date_count", 0) * 3
        + index_record.get("property_signal_count", 0) * 5
        + min(index_record.get("chars", 0), 2000) / 400
    )


def summarize_candidates(class_signals, property_signals):
    class_pages = defaultdict(set)
    class_examples = defaultdict(list)
    for signal in class_signals:
        class_name = signal["class"]
        class_pages[class_name].add(signal["page"])
        if len(class_examples[class_name]) < 8:
            class_examples[class_name].append(
                {
                    "page": signal["page"],
                    "value": signal.get("value", ""),
                    "evidence": signal["evidence"],
                }
            )

    property_pages = defaultdict(set)
    property_examples = defaultdict(list)
    for signal in property_signals:
        property_name = signal["property"]
        property_pages[property_name].add(signal["page"])
        if len(property_examples[property_name]) < 8:
            property_examples[property_name].append(
                {
                    "page": signal["page"],
                    "evidence": signal["evidence"],
                }
            )

    candidate_classes = []
    for class_name, description in BASE_CLASSES.items():
        candidate_classes.append(
            {
                "id": class_name,
                "description": description,
                "seen_pages": sorted(class_pages.get(class_name, set())),
                "evidence_count": len(class_examples.get(class_name, [])),
                "examples": class_examples.get(class_name, []),
                "recommendation": "keep" if class_pages.get(class_name) or class_name in {"Document", "Page", "Section", "SourceEvidence"} else "review",
            }
        )

    candidate_properties = []
    for property_name, domain_range in BASE_PROPERTIES.items():
        seen_pages = sorted(property_pages.get(property_name, set()))
        candidate_properties.append(
            {
                "id": property_name,
                "domain": domain_range[0],
                "range": domain_range[1],
                "seen_pages": seen_pages,
                "evidence_count": len(property_examples.get(property_name, [])),
                "examples": property_examples.get(property_name, []),
                "recommendation": "keep" if seen_pages or property_name in {"documentHasPage", "pageBelongsToSection", "mentions", "hasEvidence"} else "review",
            }
        )

    return candidate_classes, candidate_properties


def page_type_counts(records):
    return dict(Counter(record["page_type"] for record in records))
