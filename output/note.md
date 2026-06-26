# Technical Notes: Ontology Construction for Dien Bien Phu PDF

## 1. PDF Processing

The PDF contains extractable text, so direct text extraction is used first.
OCR is not applied to the whole document. OCR is only needed if a page has no text or the extracted text is corrupted.

Pipeline:

PDF -> page-level text extraction -> section split -> entity extraction -> relation extraction -> ontology triples.

## 2. Rule-Based Extraction

Rule-based extraction is used for patterns that are explicit and stable.

Used for:

- Dates, e.g. "December 12, 1953", "May 8, 1954"
- Section titles, e.g. "NOTICE", "FOREWORD"
- Position aliases, e.g. "Him Lam : Beatrice"
- Letter metadata, e.g. "PRESIDENT HO CHI MINH'S LETTER TO..."
- Page-level evidence tracking

Reason:

Rule-based extraction is deterministic and less likely to hallucinate.

## 3. LLM-Based Extraction

LLM extraction is used for semantic relations that require understanding context.

Used for:

- Person roles, e.g. identifying Vo Nguyen Giap as commander of the Vietnam People's Army
- Military relationships
- Event-result relations
- Strategic plans and objectives
- Long paragraphs where relation patterns are not explicit

Reason:

LLMs are better at extracting meaning from natural language, but their outputs must be validated with evidence and page number.

## 4. Validation

Each extracted triple must include:

- subject
- predicate
- object
- page
- evidence
- extraction method
- confidence score

Triples without evidence should not be accepted.

## 5. Example

From page 9:

"Him Lam : Beatrice"

Extracted triple:

HimLam hasFrenchName Beatrice

Method: rule-based
Confidence: high