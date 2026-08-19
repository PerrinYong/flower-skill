#!/usr/bin/env python3
"""Build the runtime SQLite database from the canonical JSONL records."""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "flower_meanings.jsonl"
DEFAULT_OUTPUT = ROOT / "data" / "flower_meanings.sqlite"


SCHEMA = """
PRAGMA foreign_keys=ON;

CREATE TABLE sources (
  source_id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  publisher TEXT,
  url TEXT NOT NULL,
  source_type TEXT,
  authority_grade TEXT,
  accessed_at TEXT,
  notes TEXT
);

CREATE TABLE colors (
  color_id TEXT PRIMARY KEY,
  name_zh TEXT NOT NULL,
  name_en TEXT,
  hex_hint TEXT,
  notes TEXT
);

CREATE TABLE flowers (
  flower_id TEXT PRIMARY KEY,
  name_zh TEXT NOT NULL,
  name_en TEXT,
  scientific_scope TEXT,
  aliases_zh TEXT,
  notes TEXT
);

CREATE TABLE meaning_claims (
  claim_id TEXT PRIMARY KEY,
  flower_id TEXT NULL REFERENCES flowers(flower_id),
  color_id TEXT NOT NULL REFERENCES colors(color_id),
  culture_region TEXT NOT NULL,
  tradition_type TEXT NOT NULL,
  meaning_zh TEXT NOT NULL,
  sentiment TEXT,
  romantic_fit TEXT,
  expression_pressure INTEGER CHECK(expression_pressure BETWEEN 0 AND 4),
  suitable_occasions TEXT,
  avoid_occasions TEXT,
  caveat_zh TEXT,
  consensus_level TEXT,
  evidence_grade TEXT,
  use_for_recommendation INTEGER NOT NULL DEFAULT 1 CHECK(use_for_recommendation IN (0,1)),
  source_ids TEXT
);

CREATE TABLE risk_rules (
  rule_id TEXT PRIMARY KEY,
  region TEXT,
  trigger_json TEXT NOT NULL,
  severity TEXT NOT NULL,
  action TEXT NOT NULL,
  explanation_zh TEXT NOT NULL,
  source_ids TEXT,
  enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1))
);

CREATE TABLE combination_meanings (
  combo_id TEXT PRIMARY KEY,
  components_json TEXT NOT NULL,
  region TEXT,
  meaning_zh TEXT NOT NULL,
  mechanism TEXT,
  suitable_uses TEXT,
  caveat_zh TEXT,
  source_ids TEXT
);

CREATE INDEX idx_claim_flower ON meaning_claims(flower_id);
CREATE INDEX idx_claim_color ON meaning_claims(color_id);
CREATE INDEX idx_claim_region ON meaning_claims(culture_region);
CREATE INDEX idx_claim_recommend ON meaning_claims(use_for_recommendation, romantic_fit);

CREATE VIEW v_recommendation_claims AS
SELECT c.claim_id,
       f.name_zh AS flower_zh,
       f.name_en AS flower_en,
       co.name_zh AS color_zh,
       c.culture_region,
       c.tradition_type,
       c.meaning_zh,
       c.sentiment,
       c.romantic_fit,
       c.expression_pressure,
       c.suitable_occasions,
       c.avoid_occasions,
       c.caveat_zh,
       c.consensus_level,
       c.evidence_grade,
       c.source_ids
FROM meaning_claims c
LEFT JOIN flowers f ON c.flower_id=f.flower_id
JOIN colors co ON c.color_id=co.color_id
WHERE c.use_for_recommendation=1;
"""


def compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def load_records(path: Path) -> tuple[dict[str, list[dict[str, Any]]], Counter[str]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    counts: Counter[str] = Counter()
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            try:
                record = json.loads(line)
                record_type = record.pop("record_type")
            except (json.JSONDecodeError, KeyError) as exc:
                raise ValueError(f"Invalid record at line {line_number}: {exc}") from exc
            groups.setdefault(record_type, []).append(record)
            counts[record_type] += 1
    return groups, counts


def build(input_path: Path, output_path: Path, *, force: bool = False) -> dict[str, Any]:
    input_path = input_path.resolve()
    output_path = output_path.resolve()
    if not input_path.is_file():
        raise FileNotFoundError(f"JSONL input not found: {input_path}")
    if output_path.exists() and not force:
        raise FileExistsError(f"Output exists; pass --force to replace it: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    records, counts = load_records(input_path)

    known_types = {
        "source",
        "color",
        "flower",
        "meaning_claim",
        "risk_rule",
        "combination_meaning",
    }
    unknown = sorted(set(records) - known_types)
    if unknown:
        raise ValueError(f"Unknown record types: {unknown}")

    fd, temporary_name = tempfile.mkstemp(prefix=f".{output_path.name}.", suffix=".tmp", dir=output_path.parent)
    os.close(fd)
    temporary_path = Path(temporary_name)
    fts5_available = True
    try:
        connection = sqlite3.connect(temporary_path)
        try:
            connection.executescript(SCHEMA)
            connection.executemany(
                "INSERT INTO sources VALUES (?,?,?,?,?,?,?,?)",
                [
                    (
                        r["source_id"], r["title"], r.get("publisher"), r["url"],
                        r.get("source_type"), r.get("authority_grade"), r.get("accessed_at"), r.get("notes"),
                    )
                    for r in records.get("source", [])
                ],
            )
            connection.executemany(
                "INSERT INTO colors VALUES (?,?,?,?,?)",
                [
                    (r["color_id"], r["name_zh"], r.get("name_en"), r.get("hex_hint"), r.get("notes"))
                    for r in records.get("color", [])
                ],
            )
            connection.executemany(
                "INSERT INTO flowers VALUES (?,?,?,?,?,?)",
                [
                    (
                        r["flower_id"], r["name_zh"], r.get("name_en"), r.get("scientific_scope"),
                        compact(r.get("aliases_zh", [])), r.get("notes"),
                    )
                    for r in records.get("flower", [])
                ],
            )
            connection.executemany(
                "INSERT INTO meaning_claims VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                [
                    (
                        r["claim_id"], r.get("flower_id"), r["color_id"], r["culture_region"],
                        r["tradition_type"], r["meaning_zh"], r.get("sentiment"), r.get("romantic_fit"),
                        r.get("expression_pressure"), compact(r.get("suitable_occasions", [])),
                        compact(r.get("avoid_occasions", [])), r.get("caveat_zh"), r.get("consensus_level"),
                        r.get("evidence_grade"), int(r.get("use_for_recommendation", True)),
                        compact(r.get("source_ids", [])),
                    )
                    for r in records.get("meaning_claim", [])
                ],
            )
            connection.executemany(
                "INSERT INTO risk_rules VALUES (?,?,?,?,?,?,?,?)",
                [
                    (
                        r["rule_id"], r.get("region"), compact(r["trigger"]), r["severity"], r["action"],
                        r["explanation_zh"], compact(r.get("source_ids", [])), int(r.get("enabled", True)),
                    )
                    for r in records.get("risk_rule", [])
                ],
            )
            connection.executemany(
                "INSERT INTO combination_meanings VALUES (?,?,?,?,?,?,?,?)",
                [
                    (
                        r["combo_id"], compact(r["components"]), r.get("region"), r["meaning_zh"],
                        r.get("mechanism"), compact(r.get("suitable_uses", [])), r.get("caveat_zh"),
                        compact(r.get("source_ids", [])),
                    )
                    for r in records.get("combination_meaning", [])
                ],
            )
            try:
                connection.execute(
                    "CREATE VIRTUAL TABLE meaning_fts USING fts5("
                    "claim_id UNINDEXED,flower_zh,flower_en,color_zh,culture_region,meaning_zh,caveat_zh)"
                )
                connection.execute(
                    "INSERT INTO meaning_fts "
                    "SELECT claim_id,flower_zh,flower_en,color_zh,culture_region,meaning_zh,caveat_zh "
                    "FROM v_recommendation_claims"
                )
            except sqlite3.OperationalError:
                fts5_available = False
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            foreign_keys = connection.execute("PRAGMA foreign_key_check").fetchall()
            if integrity != "ok" or foreign_keys:
                raise sqlite3.IntegrityError(
                    f"Built database failed validation: integrity={integrity}, foreign_keys={len(foreign_keys)}"
                )
            connection.commit()
        finally:
            connection.close()
        os.replace(temporary_path, output_path)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    return {
        "ok": True,
        "input": str(input_path),
        "output": str(output_path),
        "counts": dict(sorted(counts.items())),
        "fts5_available": fts5_available,
    }


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Build flower_meanings.sqlite from JSONL")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--force", action="store_true", help="Atomically replace an existing output database")
    args = parser.parse_args(argv)
    try:
        payload = build(args.input, args.output, force=args.force)
    except (FileNotFoundError, FileExistsError, ValueError, sqlite3.Error) as exc:
        payload = {"ok": False, "error": str(exc)}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
