"""Regression tests for SEC-17 model integrity verification and prototype guards."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from modules.blockchain_layer import BlockchainTraceability
from modules.model_integrity import (
    DEFAULT_MANIFEST_PATH,
    DEFAULT_MODELS_DIR,
    ModelIntegrityError,
    compute_sha256,
    load_manifest,
    safe_joblib_load,
    verify_model_file,
)


def _create_signed_artifact(tmp_path: Path, name: str = "sample_model.pkl", payload=None):
    """Dump a harmless synthetic object with joblib and write a matching manifest."""
    if payload is None:
        payload = {"weights": [0.1, 0.2, 0.3], "label_map": {0: "real", 1: "fake"}}
    model_path = tmp_path / name
    joblib.dump(payload, model_path)
    digest = compute_sha256(model_path)
    manifest_path = tmp_path / "sha256_manifest.json"
    manifest_path.write_text(json.dumps({name: digest}), encoding="utf-8")
    return model_path, manifest_path, payload


def test_repo_manifest_matches_all_tracked_models():
    """All .pkl files shipped in models/ must be listed and match sha256_manifest.json."""
    manifest = load_manifest(DEFAULT_MANIFEST_PATH)
    pkl_files = sorted(DEFAULT_MODELS_DIR.glob("*.pkl"))
    assert pkl_files, "Expected runtime .pkl models to remain present in models/"

    for pkl_path in pkl_files:
        assert pkl_path.name in manifest, f"Missing manifest entry for {pkl_path.name}"
        verified = verify_model_file(
            pkl_path,
            manifest_path=DEFAULT_MANIFEST_PATH,
            allowed_dir=DEFAULT_MODELS_DIR,
        )
        assert verified == pkl_path.resolve()


def test_valid_model_passes_integrity_and_loads(tmp_path: Path):
    model_path, manifest_path, expected = _create_signed_artifact(tmp_path)
    loaded = safe_joblib_load(
        model_path,
        manifest_path=manifest_path,
        allowed_dir=tmp_path,
    )
    assert loaded == expected


def test_tampered_model_fails_before_joblib_load(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    model_path, manifest_path, _ = _create_signed_artifact(tmp_path)

    # Flip one byte in the serialized model file
    raw = bytearray(model_path.read_bytes())
    raw[-1] ^= 0xFF
    model_path.write_bytes(raw)

    called = False

    def _fail_if_called(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("joblib.load must NOT be called for a tampered file")

    monkeypatch.setattr(joblib, "load", _fail_if_called)

    with pytest.raises(ModelIntegrityError, match="SHA-256 integrity check failed"):
        safe_joblib_load(
            model_path,
            manifest_path=manifest_path,
            allowed_dir=tmp_path,
        )
    assert not called


def test_unlisted_model_is_rejected(tmp_path: Path):
    model_path, _, _ = _create_signed_artifact(tmp_path, name="other.pkl")
    empty_manifest = tmp_path / "empty_manifest.json"
    empty_manifest.write_text("{}", encoding="utf-8")

    with pytest.raises(ModelIntegrityError, match="No SHA-256 entry found"):
        verify_model_file(
            model_path,
            manifest_path=empty_manifest,
            allowed_dir=tmp_path,
        )


def test_path_outside_allowed_dir_is_rejected(tmp_path: Path):
    allowed_dir = tmp_path / "models"
    allowed_dir.mkdir()
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()

    outside_model, manifest_path, _ = _create_signed_artifact(outside_dir)

    with pytest.raises(ModelIntegrityError, match="outside the approved directory"):
        verify_model_file(
            outside_model,
            manifest_path=manifest_path,
            allowed_dir=allowed_dir,
        )


def test_blockchain_prototype_rejects_production_mode():
    with pytest.raises(NotImplementedError):
        BlockchainTraceability(use_testnet=False)

    ledger = BlockchainTraceability(use_testnet=True)
    record = ledger.register_fingerprint({"fingerprint_id": "abc", "sha256": "0" * 64})
    assert record["blockchain_type"] == "mock_in_memory"
    assert ledger.get_chain_info()["blockchain_type"] == "mock_in_memory"
