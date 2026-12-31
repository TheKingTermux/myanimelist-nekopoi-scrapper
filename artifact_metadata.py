"""Canonical metadata contract shared by first-party artifacts.

Format-specific adapters may add native properties, but must not change the
meaning of canonical fields. Trust is deliberately separate from signature validity.
"""
from __future__ import annotations

from datetime import datetime, timezone
import getpass
import json
import uuid

SCHEMA = "org.thekingtermux.artifact-metadata"
SCHEMA_VERSION = 1
SIGNATURE_STATES = {"unsigned", "present", "present-unverified", "valid", "invalid", "unsupported"}
TRUST_STATES = {"trusted", "untrusted", "unknown", "not_applicable"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def canonical_metadata(*, title: str, subject: str = "", author: str | None = None,
                       owner: str | None = None, created: str | None = None,
                       modified: str | None = None, keywords=None,
                       copyright: str = "Copyright (c) TheKingTermux",
                       archive_id: str | None = None, signature=None, trust=None) -> dict:
    """Build a validated, deterministic-shape metadata object with safe defaults."""
    now = utc_now()
    account = getpass.getuser() or "unknown"
    signature = dict(signature or {})
    trust = dict(trust or {})
    result = {
        "schema": SCHEMA,
        "schema_version": SCHEMA_VERSION,
        "author": str(author or "TheKingTermux"),
        "owner": str(owner or account),
        "title": str(title),
        "subject": str(subject or title),
        "created": str(created or now),
        "modified": str(modified or now),
        "keywords": sorted({str(item).strip() for item in (keywords or []) if str(item).strip()}),
        "copyright": str(copyright),
        "archive_id": str(archive_id or uuid.uuid4()),
        "signature": {
            "status": str(signature.get("status", "unsigned")),
            "algorithm": signature.get("algorithm"),
            "signer": signature.get("signer"),
            "verified_at": signature.get("verified_at"),
        },
        "trust": {
            "status": str(trust.get("status", "unknown" if signature.get("status") in {"present", "present-unverified", "valid"} else "not_applicable")),
            "authority": trust.get("authority"),
            "reason": trust.get("reason"),
        },
    }
    validate_metadata(result)
    return result


def validate_metadata(value: dict) -> dict:
    if not isinstance(value, dict):
        raise ValueError("Artifact metadata must be a JSON object.")
    if value.get("schema") != SCHEMA or value.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("Unsupported artifact metadata schema.")
    required = ("author", "owner", "title", "subject", "created", "modified",
                "keywords", "copyright", "archive_id", "signature", "trust")
    missing = [key for key in required if key not in value]
    if missing:
        raise ValueError("Missing metadata fields: " + ", ".join(missing))
    for key in ("author", "owner", "title", "subject", "created", "modified",
                "copyright", "archive_id"):
        if not isinstance(value[key], str) or not value[key].strip():
            raise ValueError(f"Metadata field {key} must be a non-empty string.")
    if not isinstance(value["keywords"], list) or any(not isinstance(x, str) for x in value["keywords"]):
        raise ValueError("Metadata keywords must be an array of strings.")
    signature, trust = value["signature"], value["trust"]
    if not isinstance(signature, dict) or signature.get("status") not in SIGNATURE_STATES:
        raise ValueError("Invalid signature status.")
    if not isinstance(trust, dict) or trust.get("status") not in TRUST_STATES:
        raise ValueError("Invalid trust status.")
    if signature["status"] != "valid" and trust["status"] == "trusted":
        raise ValueError("An invalid, unsigned, or unsupported signature cannot be trusted.")
    return value


def to_json_bytes(value: dict) -> bytes:
    validate_metadata(value)
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def windows_version_strings(value: dict) -> dict[str, str]:
    """Map canonical values to PE VERSIONINFO keys plus descriptive custom strings."""
    validate_metadata(value)
    signature = value["signature"]
    trust = value["trust"]
    return {
        "CompanyName": value["owner"],
        "FileDescription": value["subject"] or value["title"],
        "InternalName": value["title"],
        "LegalCopyright": value["copyright"],
        "ProductName": value["title"],
        "Comments": value["subject"],
        "Author": value["author"],
        "Owner": value["owner"],
        "Title": value["title"],
        "Subject": value["subject"],
        "Created": value["created"],
        "Modified": value["modified"],
        "Keywords": "; ".join(value["keywords"]),
        "ArchiveID": value["archive_id"],
        "SignatureStatus": signature["status"],
        "TrustStatus": trust["status"],
    }
