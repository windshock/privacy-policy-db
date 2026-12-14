import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data/db/policy.sqlite"
LEGACY_JSON = ROOT / "docs/flow-map/parsed_all_policies_v3.json"
POLICIES_DIR = ROOT / "data/domain-resolution/policies"
PROVENANCE = ROOT / "data/legacy/origin-provenance.json"
QUALITY_OVERRIDES = ROOT / "data/legacy/quality_overrides.jsonl"
REVIEWS = ROOT / "data/reviews/reviews.jsonl"
DISCOVERY = ROOT / "data/discovery/policy_sources.jsonl"
SEEDS = ROOT / "data/discovery/seeds.jsonl"
VERSION_LINKS = ROOT / "data/discovery/version_links.jsonl"
MIGRATIONS = ROOT / "database/migrations"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def stable_id(prefix: str, *parts) -> str:
    key = "\x1f".join("" if p is None else str(p) for p in parts)
    return f"{prefix}_{hashlib.sha1(key.encode('utf-8')).hexdigest()[:16]}"


def rel(path: Path, root: Path = ROOT) -> str:
    return Path(path).resolve().relative_to(root.resolve()).as_posix()


def dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)

