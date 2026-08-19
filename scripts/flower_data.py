#!/usr/bin/env python3
"""Query and validate the flower meaning knowledge base.

The script is dependency-free and always opens the SQLite database read-only.
All commands emit UTF-8 JSON so an LLM agent can consume results reliably.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "flower_meanings.sqlite"
DEFAULT_JSONL = ROOT / "data" / "flower_meanings.jsonl"
DEFAULT_MANIFEST = ROOT / "data" / "manifest.json"

TABLE_BY_RECORD_TYPE = {
    "source": ("sources", "source_id"),
    "color": ("colors", "color_id"),
    "flower": ("flowers", "flower_id"),
    "meaning_claim": ("meaning_claims", "claim_id"),
    "risk_rule": ("risk_rules", "rule_id"),
    "combination_meaning": ("combination_meanings", "combo_id"),
}

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
ROMANTIC_FIT_ORDER = {"high": 4, "medium": 3, "contextual": 2, "low": 1, "avoid": 0}
EVIDENCE_ORDER = {"A": 3, "B": 2, "C": 1}
CONSENSUS_ORDER = {"high": 2, "medium": 1, "low": 0}

OCCASION_ALIASES = {
    "qixi": {"qixi", "七夕"},
    "valentines_day": {"valentines_day", "valentine", "情人节"},
    "confession": {"confession", "告白", "表白"},
    "birthday": {"birthday", "生日"},
    "anniversary": {"anniversary", "纪念日"},
    "wedding": {"wedding", "婚礼"},
    "proposal": {"proposal", "求婚"},
    "apology": {"apology", "道歉", "和好"},
    "hospital_visit": {"hospital_visit", "get_well", "探病", "康复"},
    "memorial": {"memorial", "funeral", "祭奠", "葬礼", "清明"},
}


def _configure_output() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def emit(payload: Any) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False))


def open_db(path: Path | str = DEFAULT_DB) -> sqlite3.Connection:
    db_path = Path(path).resolve()
    if not db_path.is_file():
        raise FileNotFoundError(f"Database not found: {db_path}")
    connection = sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def parse_json(value: str | None, fallback: Any) -> Any:
    if value is None or value == "":
        return fallback
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback


def split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [part.strip() for part in value.split(",") if part.strip()]


def normalize(value: Any) -> str:
    return str(value).strip().casefold()


def _term_matches(term: str, values: Iterable[Any]) -> bool:
    needle = normalize(term)
    normalized = [normalize(value) for value in values if value not in (None, "")]
    return needle in normalized or any(needle in value for value in normalized)


def resolve_flowers(connection: sqlite3.Connection, term: str) -> list[dict[str, Any]]:
    rows = connection.execute(
        "SELECT flower_id,name_zh,name_en,scientific_scope,aliases_zh FROM flowers ORDER BY flower_id"
    ).fetchall()
    exact: list[dict[str, Any]] = []
    partial: list[dict[str, Any]] = []
    needle = normalize(term)
    for row in rows:
        aliases = parse_json(row["aliases_zh"], [])
        values = [row["flower_id"], row["name_zh"], row["name_en"], *aliases]
        item = dict(row)
        item["aliases_zh"] = aliases
        if needle in {normalize(value) for value in values if value}:
            exact.append(item)
        elif _term_matches(term, values):
            partial.append(item)
    return exact or partial


def resolve_colors(connection: sqlite3.Connection, term: str) -> list[dict[str, Any]]:
    rows = connection.execute(
        "SELECT color_id,name_zh,name_en,hex_hint,notes FROM colors ORDER BY color_id"
    ).fetchall()
    exact: list[dict[str, Any]] = []
    partial: list[dict[str, Any]] = []
    needle = normalize(term)
    for row in rows:
        values = [row["color_id"], row["name_zh"], row["name_en"]]
        item = dict(row)
        if needle in {normalize(value) for value in values if value}:
            exact.append(item)
        elif _term_matches(term, values):
            partial.append(item)
    return exact or partial


def _occasion_terms(occasion: str | None) -> set[str]:
    if not occasion:
        return set()
    key = normalize(occasion)
    for canonical, aliases in OCCASION_ALIASES.items():
        normalized_aliases = {normalize(alias) for alias in aliases}
        if key == normalize(canonical) or key in normalized_aliases:
            return normalized_aliases | {normalize(canonical)}
    return {key}


def _occasion_fit(row: dict[str, Any], occasion: str | None) -> str:
    terms = _occasion_terms(occasion)
    if not terms:
        return "not_checked"
    suitable = {normalize(item) for item in row.get("suitable_occasions", [])}
    avoided = {normalize(item) for item in row.get("avoid_occasions", [])}
    if terms & avoided:
        return "avoid"
    if terms & suitable:
        return "suitable"
    return "unspecified"


def _sources(connection: sqlite3.Connection, ids: Iterable[str]) -> list[dict[str, Any]]:
    source_ids = list(dict.fromkeys(ids))
    if not source_ids:
        return []
    placeholders = ",".join("?" for _ in source_ids)
    rows = connection.execute(
        f"SELECT source_id,title,publisher,url,source_type,authority_grade,accessed_at "
        f"FROM sources WHERE source_id IN ({placeholders}) ORDER BY source_id",
        source_ids,
    ).fetchall()
    return [dict(row) for row in rows]


def query_claims(
    connection: sqlite3.Connection,
    *,
    flower: str | None = None,
    color: str | None = None,
    regions: Iterable[str] = (),
    romantic_fit: Iterable[str] = (),
    sentiment: str | None = None,
    occasion: str | None = None,
    pressure: int | None = None,
    max_pressure: int | None = None,
    include_non_recommendation: bool = False,
    include_avoid: bool = False,
    with_sources: bool = False,
    limit: int = 20,
) -> dict[str, Any]:
    flower_matches = resolve_flowers(connection, flower) if flower else []
    color_matches = resolve_colors(connection, color) if color else []
    if flower and not flower_matches:
        return {"ok": False, "error": f"Unknown flower: {flower}", "claims": []}
    if color and not color_matches:
        return {"ok": False, "error": f"Unknown color: {color}", "claims": []}

    sql = """
        SELECT c.claim_id,c.flower_id,f.name_zh AS flower_zh,f.name_en AS flower_en,
               f.scientific_scope,co.color_id,co.name_zh AS color_zh,
               c.culture_region,c.tradition_type,c.meaning_zh,c.sentiment,
               c.romantic_fit,c.expression_pressure,c.suitable_occasions,
               c.avoid_occasions,c.caveat_zh,c.consensus_level,c.evidence_grade,
               c.use_for_recommendation,c.source_ids
        FROM meaning_claims c
        LEFT JOIN flowers f ON c.flower_id=f.flower_id
        JOIN colors co ON c.color_id=co.color_id
        WHERE 1=1
    """
    params: list[Any] = []
    if not include_non_recommendation:
        sql += " AND c.use_for_recommendation=1"
    if flower_matches:
        ids = [item["flower_id"] for item in flower_matches]
        sql += f" AND c.flower_id IN ({','.join('?' for _ in ids)})"
        params.extend(ids)
    if color_matches:
        ids = [item["color_id"] for item in color_matches]
        sql += f" AND c.color_id IN ({','.join('?' for _ in ids)})"
        params.extend(ids)

    region_list = list(regions)
    if region_list:
        sql += f" AND c.culture_region IN ({','.join('?' for _ in region_list)})"
        params.extend(region_list)
    fit_list = list(romantic_fit)
    if fit_list:
        sql += f" AND c.romantic_fit IN ({','.join('?' for _ in fit_list)})"
        params.extend(fit_list)
    if sentiment:
        sql += " AND c.sentiment=?"
        params.append(sentiment)
    if max_pressure is not None:
        sql += " AND c.expression_pressure<=?"
        params.append(max_pressure)

    rows = connection.execute(sql, params).fetchall()
    results: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item["suitable_occasions"] = parse_json(item["suitable_occasions"], [])
        item["avoid_occasions"] = parse_json(item["avoid_occasions"], [])
        item["source_ids"] = parse_json(item["source_ids"], [])
        item["use_for_recommendation"] = bool(item["use_for_recommendation"])
        item["occasion_fit"] = _occasion_fit(item, occasion)
        if item["occasion_fit"] == "avoid" and not include_avoid:
            continue
        results.append(item)

    region_rank = {region: index for index, region in enumerate(region_list)}
    occasion_rank = {"suitable": 2, "unspecified": 1, "not_checked": 1, "avoid": 0}

    def sort_key(item: dict[str, Any]) -> tuple[Any, ...]:
        target_pressure = pressure if pressure is not None else item["expression_pressure"]
        return (
            region_rank.get(item["culture_region"], len(region_rank)),
            -occasion_rank.get(item["occasion_fit"], 0),
            -ROMANTIC_FIT_ORDER.get(item["romantic_fit"], -1),
            abs(item["expression_pressure"] - target_pressure),
            -CONSENSUS_ORDER.get(item["consensus_level"], -1),
            -EVIDENCE_ORDER.get(item["evidence_grade"], -1),
            item["claim_id"],
        )

    results.sort(key=sort_key)
    results = results[: max(1, min(limit, 100))]
    payload: dict[str, Any] = {
        "ok": True,
        "filters": {
            "flower": flower,
            "resolved_flowers": flower_matches,
            "color": color,
            "resolved_colors": color_matches,
            "regions": region_list,
            "romantic_fit": fit_list,
            "sentiment": sentiment,
            "occasion": occasion,
            "pressure": pressure,
            "max_pressure": max_pressure,
            "recommendation_only": not include_non_recommendation,
        },
        "count": len(results),
        "claims": results,
    }
    if with_sources:
        all_ids = [source_id for item in results for source_id in item["source_ids"]]
        payload["sources"] = _sources(connection, all_ids)
    return payload


def search_claims(connection: sqlite3.Connection, text: str, limit: int = 20) -> dict[str, Any]:
    safe_limit = max(1, min(limit, 100))
    rows: list[sqlite3.Row] = []
    mode = "fts5"
    try:
        phrase = '"' + text.replace('"', '""') + '"'
        rows = connection.execute(
            "SELECT claim_id,flower_zh,flower_en,color_zh,culture_region,meaning_zh,caveat_zh "
            "FROM meaning_fts WHERE meaning_fts MATCH ? LIMIT ?",
            (phrase, safe_limit),
        ).fetchall()
    except sqlite3.OperationalError:
        mode = "like"
    if not rows:
        mode = "like"
        pattern = f"%{text}%"
        rows = connection.execute(
            "SELECT claim_id,flower_zh,flower_en,color_zh,culture_region,meaning_zh,caveat_zh "
            "FROM v_recommendation_claims WHERE flower_zh LIKE ? OR flower_en LIKE ? "
            "OR color_zh LIKE ? OR meaning_zh LIKE ? OR caveat_zh LIKE ? LIMIT ?",
            (pattern, pattern, pattern, pattern, pattern, safe_limit),
        ).fetchall()
    return {"ok": True, "query": text, "search_mode": mode, "count": len(rows), "claims": [dict(r) for r in rows]}


def _context_with_defaults(context: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(context)
    pets = normalized.get("pets")
    pet = normalized.get("pet")
    if pet is not None and pets is None:
        pets = pet if isinstance(pet, list) else [pet]
        normalized["pets"] = pets
    if pets:
        normalized.setdefault("pet_present", True)
        normalized.setdefault("pet", pets)
    if normalized.get("pet_present") and "botanical_identity" not in normalized:
        normalized["botanical_identity"] = "known" if normalized.get("scientific_taxa") else "unknown"
    if "dominant_color" in normalized and "dominant_colors" not in normalized:
        value = normalized["dominant_color"]
        normalized["dominant_colors"] = value if isinstance(value, list) else [value]
    return normalized


def _value_matches(actual: Any, expected: Any, *, require_all: bool = False) -> bool:
    if isinstance(actual, list):
        actual_values = {normalize(value) for value in actual}
    else:
        actual_values = {normalize(actual)}
    if isinstance(expected, list):
        expected_values = {normalize(value) for value in expected}
        return expected_values <= actual_values if require_all else bool(expected_values & actual_values)
    return normalize(expected) in actual_values


def trigger_matches(trigger: dict[str, Any], context: dict[str, Any]) -> bool:
    context = _context_with_defaults(context)
    for key, expected in trigger.items():
        if key.endswith("_in"):
            base = key[:-3]
            actual = context.get(base)
            if actual is None and base == "flower_family":
                actual = context.get("flower_id")
            if actual is None or not _value_matches(actual, expected):
                return False
            continue
        actual = context.get(key)
        if actual is None:
            return False
        require_all = isinstance(expected, list) and isinstance(actual, list)
        if not _value_matches(actual, expected, require_all=require_all):
            return False
    return True


def query_risks(
    connection: sqlite3.Connection,
    *,
    context: dict[str, Any] | None = None,
    regions: Iterable[str] = (),
    severities: Iterable[str] = (),
    with_sources: bool = False,
) -> dict[str, Any]:
    region_list = list(regions)
    accepted_regions = {"global", *region_list}
    if {"CN", "JP", "KR"} & set(region_list):
        accepted_regions.add("East-Asia")
    severity_list = list(severities)
    rows = connection.execute(
        "SELECT rule_id,region,trigger_json,severity,action,explanation_zh,source_ids "
        "FROM risk_rules WHERE enabled=1"
    ).fetchall()
    results: list[dict[str, Any]] = []
    normalized_context = _context_with_defaults(context or {}) if context is not None else None
    for row in rows:
        item = dict(row)
        item["trigger"] = parse_json(item.pop("trigger_json"), {})
        item["source_ids"] = parse_json(item["source_ids"], [])
        if region_list and item["region"] not in accepted_regions:
            continue
        if severity_list and item["severity"] not in severity_list:
            continue
        if normalized_context is not None and not trigger_matches(item["trigger"], normalized_context):
            continue
        results.append(item)
    results.sort(key=lambda item: (SEVERITY_ORDER.get(item["severity"], 99), item["rule_id"]))
    payload: dict[str, Any] = {
        "ok": True,
        "regions": region_list,
        "context": normalized_context,
        "matched_only": context is not None,
        "count": len(results),
        "rules": results,
    }
    if with_sources:
        all_ids = [source_id for item in results for source_id in item["source_ids"]]
        payload["sources"] = _sources(connection, all_ids)
    return payload


def query_combinations(
    connection: sqlite3.Connection,
    *,
    region: str | None = None,
    component: str | None = None,
    occasion: str | None = None,
    with_sources: bool = False,
) -> dict[str, Any]:
    rows = connection.execute(
        "SELECT combo_id,components_json,region,meaning_zh,mechanism,suitable_uses,caveat_zh,source_ids "
        "FROM combination_meanings ORDER BY combo_id"
    ).fetchall()
    results: list[dict[str, Any]] = []
    flower_matches = resolve_flowers(connection, component) if component else []
    component_terms = {normalize(component)} if component else set()
    component_terms |= {normalize(item["flower_id"]) for item in flower_matches}
    occasion_terms = _occasion_terms(occasion)
    for row in rows:
        item = dict(row)
        item["components"] = parse_json(item.pop("components_json"), [])
        item["suitable_uses"] = parse_json(item["suitable_uses"], [])
        item["source_ids"] = parse_json(item["source_ids"], [])
        if region and item["region"] != region:
            continue
        if component_terms and not ({normalize(value) for value in item["components"]} & component_terms):
            continue
        if occasion_terms and not ({normalize(value) for value in item["suitable_uses"]} & occasion_terms):
            continue
        results.append(item)
    payload: dict[str, Any] = {"ok": True, "count": len(results), "combinations": results}
    if with_sources:
        all_ids = [source_id for item in results for source_id in item["source_ids"]]
        payload["sources"] = _sources(connection, all_ids)
    return payload


def database_summary(connection: sqlite3.Connection) -> dict[str, Any]:
    counts = {}
    for table, _ in TABLE_BY_RECORD_TYPE.values():
        counts[table] = connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    counts["v_recommendation_claims"] = connection.execute(
        "SELECT count(*) FROM v_recommendation_claims"
    ).fetchone()[0]
    cultures = [
        dict(row)
        for row in connection.execute(
            "SELECT culture_region,count(*) AS count FROM meaning_claims "
            "GROUP BY culture_region ORDER BY count DESC,culture_region"
        )
    ]
    return {"ok": True, "counts": counts, "culture_regions": cultures}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def validate_data(
    connection: sqlite3.Connection,
    *,
    jsonl_path: Path = DEFAULT_JSONL,
    manifest_path: Path = DEFAULT_MANIFEST,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    counts: dict[str, int] = {}

    integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity != "ok":
        errors.append(f"SQLite integrity_check: {integrity}")
    foreign_key_rows = connection.execute("PRAGMA foreign_key_check").fetchall()
    if foreign_key_rows:
        errors.append(f"SQLite foreign_key_check returned {len(foreign_key_rows)} row(s)")

    for record_type, (table, _) in TABLE_BY_RECORD_TYPE.items():
        count = connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        counts[record_type] = count
        if count == 0:
            errors.append(f"Table {table} is empty")

    jsonl_counts: Counter[str] = Counter()
    jsonl_ids: dict[str, set[str]] = {record_type: set() for record_type in TABLE_BY_RECORD_TYPE}
    if not jsonl_path.is_file():
        errors.append(f"Missing JSONL file: {jsonl_path}")
    else:
        with jsonl_path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, 1):
                try:
                    record = json.loads(line)
                    record_type = record["record_type"]
                except (json.JSONDecodeError, KeyError) as exc:
                    errors.append(f"Invalid JSONL record at line {line_number}: {exc}")
                    continue
                if record_type not in TABLE_BY_RECORD_TYPE:
                    errors.append(f"Unknown JSONL record_type at line {line_number}: {record_type}")
                    continue
                jsonl_counts[record_type] += 1
                id_field = TABLE_BY_RECORD_TYPE[record_type][1]
                record_id = record.get(id_field)
                if not record_id:
                    errors.append(f"Missing {id_field} at JSONL line {line_number}")
                elif record_id in jsonl_ids[record_type]:
                    errors.append(f"Duplicate {record_type} ID in JSONL: {record_id}")
                else:
                    jsonl_ids[record_type].add(record_id)

    for record_type, (table, id_field) in TABLE_BY_RECORD_TYPE.items():
        if jsonl_counts[record_type] != counts[record_type]:
            errors.append(
                f"Count mismatch for {record_type}: JSONL={jsonl_counts[record_type]}, SQLite={counts[record_type]}"
            )
        db_ids = {row[0] for row in connection.execute(f"SELECT {id_field} FROM {table}")}
        if jsonl_ids[record_type] and db_ids != jsonl_ids[record_type]:
            errors.append(f"ID set mismatch between JSONL and SQLite for {record_type}")

    source_ids = {row[0] for row in connection.execute("SELECT source_id FROM sources")}
    source_columns = [
        ("meaning_claims", "claim_id", "source_ids"),
        ("risk_rules", "rule_id", "source_ids"),
        ("combination_meanings", "combo_id", "source_ids"),
    ]
    unsourced = 0
    for table, id_column, source_column in source_columns:
        for row in connection.execute(f"SELECT {id_column},{source_column} FROM {table}"):
            ids = parse_json(row[source_column], [])
            if not ids:
                unsourced += 1
            missing = sorted(set(ids) - source_ids)
            if missing:
                errors.append(f"{table}.{row[id_column]} references missing sources: {missing}")
    if unsourced:
        warnings.append(f"{unsourced} record(s) are explicitly unsourced design or safety inferences")

    invalid_pressure = connection.execute(
        "SELECT count(*) FROM meaning_claims WHERE expression_pressure NOT BETWEEN 0 AND 4"
    ).fetchone()[0]
    if invalid_pressure:
        errors.append(f"{invalid_pressure} claim(s) have expression_pressure outside 0..4")
    view_count = connection.execute("SELECT count(*) FROM v_recommendation_claims").fetchone()[0]
    expected_view_count = connection.execute(
        "SELECT count(*) FROM meaning_claims WHERE use_for_recommendation=1"
    ).fetchone()[0]
    if view_count != expected_view_count:
        errors.append(f"Recommendation view count mismatch: view={view_count}, expected={expected_view_count}")

    fts_available = True
    try:
        fts_count = connection.execute("SELECT count(*) FROM meaning_fts").fetchone()[0]
        if fts_count != view_count:
            warnings.append(f"FTS row count differs from recommendation view: FTS={fts_count}, view={view_count}")
    except sqlite3.OperationalError:
        fts_available = False
        warnings.append("FTS5 is unavailable in this SQLite runtime; search will use LIKE fallback")

    if not manifest_path.is_file():
        errors.append(f"Missing manifest file: {manifest_path}")
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for item in manifest.get("files", []):
            path = manifest_path.parent / item["name"]
            if not path.is_file():
                errors.append(f"Manifest file missing: {item['name']}")
            elif _sha256(path) != item["sha256"].upper():
                errors.append(f"Checksum mismatch: {item['name']}")
        expected_counts = manifest.get("counts", {})
        for record_type, expected in expected_counts.items():
            if counts.get(record_type) != expected:
                errors.append(f"Manifest count mismatch for {record_type}: {counts.get(record_type)} != {expected}")

    return {
        "ok": not errors,
        "integrity_check": integrity,
        "fts5_available": fts_available,
        "counts": counts,
        "recommendation_claims": view_count,
        "errors": errors,
        "warnings": warnings,
    }


def _load_context(args: argparse.Namespace) -> dict[str, Any] | None:
    if getattr(args, "context_json", None):
        return json.loads(args.context_json)
    if getattr(args, "context_file", None):
        return json.loads(Path(args.context_file).read_text(encoding="utf-8"))
    return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Query the flower meaning knowledge base")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite database path")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("summary", help="Show dataset counts and covered culture regions")

    claims = subparsers.add_parser("claims", help="Query recommendation-eligible meaning claims")
    claims.add_argument("--flower", help="Flower ID, Chinese/English name, or Chinese alias")
    claims.add_argument("--color", help="Color ID or Chinese/English name")
    claims.add_argument("--regions", default="", help="Comma-separated culture regions in priority order")
    claims.add_argument("--romantic-fit", default="", help="Comma-separated fit values")
    claims.add_argument("--sentiment")
    claims.add_argument("--occasion", help="Occasion such as qixi, birthday, or 七夕")
    claims.add_argument("--pressure", type=int, choices=range(0, 5), help="Desired expression pressure")
    claims.add_argument("--max-pressure", type=int, choices=range(0, 5))
    claims.add_argument("--include-non-recommendation", action="store_true")
    claims.add_argument("--include-avoid", action="store_true")
    claims.add_argument("--with-sources", action="store_true")
    claims.add_argument("--limit", type=int, default=20)

    search = subparsers.add_parser("search", help="Search meanings and caveats with FTS5 or LIKE fallback")
    search.add_argument("text")
    search.add_argument("--limit", type=int, default=20)

    risks = subparsers.add_parser("risks", help="List or match enabled recommendation risk rules")
    context_group = risks.add_mutually_exclusive_group()
    context_group.add_argument("--context-json", help="Candidate context as a JSON object")
    context_group.add_argument("--context-file", help="Path to a UTF-8 JSON context file")
    risks.add_argument("--regions", default="", help="Comma-separated regions; global is included automatically")
    risks.add_argument("--severities", default="", help="Comma-separated severity values")
    risks.add_argument("--with-sources", action="store_true")

    combos = subparsers.add_parser("combinations", help="Query traditional or modern combination meanings")
    combos.add_argument("--region")
    combos.add_argument("--component", help="Flower name, alias, or ID")
    combos.add_argument("--occasion")
    combos.add_argument("--with-sources", action="store_true")

    validate = subparsers.add_parser("validate", help="Validate SQLite, JSONL, references, and checksums")
    validate.add_argument("--jsonl", type=Path, default=DEFAULT_JSONL)
    validate.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_output()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        with open_db(args.db) as connection:
            if args.command == "summary":
                payload = database_summary(connection)
            elif args.command == "claims":
                payload = query_claims(
                    connection,
                    flower=args.flower,
                    color=args.color,
                    regions=split_csv(args.regions),
                    romantic_fit=split_csv(args.romantic_fit),
                    sentiment=args.sentiment,
                    occasion=args.occasion,
                    pressure=args.pressure,
                    max_pressure=args.max_pressure,
                    include_non_recommendation=args.include_non_recommendation,
                    include_avoid=args.include_avoid,
                    with_sources=args.with_sources,
                    limit=args.limit,
                )
            elif args.command == "search":
                payload = search_claims(connection, args.text, args.limit)
            elif args.command == "risks":
                payload = query_risks(
                    connection,
                    context=_load_context(args),
                    regions=split_csv(args.regions),
                    severities=split_csv(args.severities),
                    with_sources=args.with_sources,
                )
            elif args.command == "combinations":
                payload = query_combinations(
                    connection,
                    region=args.region,
                    component=args.component,
                    occasion=args.occasion,
                    with_sources=args.with_sources,
                )
            elif args.command == "validate":
                payload = validate_data(connection, jsonl_path=args.jsonl, manifest_path=args.manifest)
            else:
                parser.error(f"Unsupported command: {args.command}")
                return 2
    except (FileNotFoundError, json.JSONDecodeError, sqlite3.Error) as exc:
        emit({"ok": False, "error": str(exc)})
        return 2
    emit(payload)
    return 0 if payload.get("ok", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())

