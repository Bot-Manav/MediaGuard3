"""
Repickle deepfake model with the current scikit-learn version.

This script loads the existing model (default: ../models/deepfake_model.pkl),
and writes a new pickle file named `deepfake_model_sklearn_<version>.pkl`
in the same folder. It does NOT overwrite the original model.

Usage:
    python repickle_deepfake_model.py

Optional env var:
    DEEPFAKE_MODEL_PATH - path to existing model inside models/ (must match
                          models/sha256_manifest.json before loading)
"""

from __future__ import annotations

import os
import sys
import time
import traceback

REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from modules.model_integrity import (
    DEFAULT_MODELS_DIR,
    ModelIntegrityError,
    compute_sha256,
    safe_joblib_load,
)

try:
    import joblib
except Exception as e:
    print('joblib is required to run this script:', e)
    sys.exit(2)

try:
    import sklearn
except Exception:
    sklearn = None


DEFAULT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'models', 'deepfake_model.pkl'))


def main():
    src = os.getenv('DEEPFAKE_MODEL_PATH') or DEFAULT
    print('Source model:', src)
    if not os.path.exists(src):
        print('Model file not found:', src)
        return 3

    try:
        start = time.time()
        model = safe_joblib_load(src, allowed_dir=DEFAULT_MODELS_DIR)
        dur = (time.time() - start) * 1000.0
        print(f'Verified and loaded model in {dur:.0f} ms')
    except ModelIntegrityError as e:
        print('Model integrity verification failed:', e)
        return 4
    except Exception as e:
        print('Failed to load model:', e)
        print(traceback.format_exc())
        return 4

    skl_ver = sklearn.__version__ if sklearn is not None else 'unknown'
    dst_name = f'deepfake_model_sklearn_{skl_ver.replace(".", "_")}.pkl'
    dst = os.path.join(os.path.dirname(src), dst_name)

    try:
        joblib.dump(model, dst)
        new_sha256 = compute_sha256(dst)
        print('Repickled model to', dst)
        print(f'SHA-256 ({dst_name}): {new_sha256}')
        print('Update models/sha256_manifest.json after reviewing the repickled artifact.')
        return 0
    except Exception as e:
        print('Failed to dump model:', e)
        print(traceback.format_exc())
        return 5


if __name__ == '__main__':
    sys.exit(main())
