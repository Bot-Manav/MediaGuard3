"""
Module: Model Integrity Verification
Provides path-containment checks and SHA-256 verification before loading
pickle-based ML artifacts via joblib.

Security note:
    Pickle / joblib files can execute arbitrary code during deserialization.
    SHA-256 manifest verification protects against accidental corruption or
    tampering when the manifest itself is trusted (e.g., version-controlled).
    Long-term, migrating models to non-executable formats such as ONNX or
    skops is recommended.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
from typing import Any, Dict, Optional, Union

_REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODELS_DIR = _REPO_ROOT / "models"
DEFAULT_MANIFEST_PATH = DEFAULT_MODELS_DIR / "sha256_manifest.json"
_HASH_CHUNK_SIZE = 65536


class ModelIntegrityError(RuntimeError):
    """Raised when a model path or SHA-256 integrity check fails."""


def compute_sha256(file_path: Union[str, Path]) -> str:
    """Compute the lowercase SHA-256 hex digest of a file."""
    path = Path(file_path)
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(_HASH_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(manifest_path: Optional[Union[str, Path]] = None) -> Dict[str, str]:
    """Load the model SHA-256 manifest mapping filename -> hex digest."""
    path = Path(manifest_path) if manifest_path is not None else DEFAULT_MANIFEST_PATH
    if not path.is_file():
        raise ModelIntegrityError(f"Model integrity manifest not found: {path}")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ModelIntegrityError(f"Failed to parse model integrity manifest: {exc}") from exc

    if not isinstance(data, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in data.items()
    ):
        raise ModelIntegrityError("Model integrity manifest must map filenames to hex strings")

    return {k: v.strip().lower() for k, v in data.items()}


def resolve_and_validate_model_path(
    model_path: Union[str, Path],
    allowed_dir: Optional[Union[str, Path]] = None,
) -> Path:
    """Resolve symlinks/relative parts and verify the model stays inside allowed_dir."""
    base_dir = Path(allowed_dir).resolve() if allowed_dir is not None else DEFAULT_MODELS_DIR.resolve()
    resolved = Path(model_path).resolve()

    if not resolved.is_relative_to(base_dir):
        raise ModelIntegrityError(
            f"Model path '{resolved.name}' is outside the approved directory '{base_dir}'"
        )

    return resolved


def verify_model_file(
    model_path: Union[str, Path],
    *,
    manifest_path: Optional[Union[str, Path]] = None,
    allowed_dir: Optional[Union[str, Path]] = None,
    expected_sha256: Optional[str] = None,
) -> Path:
    """Verify that model_path is inside allowed_dir and matches its SHA-256 digest.

    Returns the resolved Path on success; raises ModelIntegrityError otherwise.
    """
    resolved = resolve_and_validate_model_path(model_path, allowed_dir=allowed_dir)

    if not resolved.is_file():
        raise ModelIntegrityError(f"Model file not found: {resolved}")

    if expected_sha256 is not None:
        expected = expected_sha256.strip().lower()
    else:
        manifest = load_manifest(manifest_path)
        expected = manifest.get(resolved.name)
        if not expected:
            raise ModelIntegrityError(
                f"No SHA-256 entry found for '{resolved.name}' in integrity manifest"
            )

    if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
        raise ModelIntegrityError(f"Invalid SHA-256 digest configured for '{resolved.name}'")

    actual = compute_sha256(resolved)
    if not hmac.compare_digest(actual, expected):
        raise ModelIntegrityError(
            f"SHA-256 integrity check failed for '{resolved.name}' "
            f"(expected {expected[:12]}..., got {actual[:12]}...)"
        )

    return resolved


def safe_joblib_load(
    model_path: Union[str, Path],
    *,
    manifest_path: Optional[Union[str, Path]] = None,
    allowed_dir: Optional[Union[str, Path]] = None,
    expected_sha256: Optional[str] = None,
) -> Any:
    """Verify path containment and SHA-256 digest before calling joblib.load()."""
    resolved = verify_model_file(
        model_path,
        manifest_path=manifest_path,
        allowed_dir=allowed_dir,
        expected_sha256=expected_sha256,
    )

    import joblib  # imported after verification so integrity errors fail early

    return joblib.load(resolved)
