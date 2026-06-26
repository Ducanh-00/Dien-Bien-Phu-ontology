# Ontology Schema Discovery Pipeline

This project is set up so the PDF drives schema discovery. You do not need to
read every page manually.

## One-command run

Run the pipeline with the workspace virtual environment:

```bash
.venv/bin/python scripts/run_bootstrap_pipeline.py --pages 276 --sample-target 80
```

For a longer PDF, increase `--pages` or omit it in `scripts/extract_pages.py` to
extract all pages.

## Pipeline stages

1. `scripts/extract_pages.py`
   Extracts page-level text into `output/pages/page_XXX.txt`.

2. `scripts/index_pages.py`
   Creates `output/page_index.json` with page type, text quality, date counts,
   entity signal counts, and a discovery score.

3. `scripts/sample_pages.py`
   Selects representative pages into
   `output/samples/schema_discovery_pages.json`.

4. `scripts/propose_schema.py`
   Writes schema candidates to `output/candidates/schema_candidates.json` and a
   machine draft schema to `ontology/schema.v1.json`.

5. `scripts/validate_schema.py`
   Checks that the schema has required classes, properties, and provenance
   fields.

6. `scripts/extract_triples.py`
   Writes evidence-backed extraction outputs:
   - `output/extraction/entities.jsonl`
   - `output/extraction/triples.jsonl`
   - `output/extraction/rejected_triples.jsonl`
   - `output/candidates/relation_candidates.jsonl`

7. `scripts/export_ttl.py`
   Exports the draft ontology artifact to `ontology/dien_bien_phu.ttl`.

## Human review target

Review these files, not the PDF pages:

- `output/candidates/schema_candidates.json`
- `ontology/schema.v1.json`
- `output/candidates/relation_candidates.jsonl`

Approve, reject, rename, or merge schema candidates. Do not accept triples that
lack `page`, `evidence`, `extraction_method`, and `confidence`.
