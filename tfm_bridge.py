"""Híd a TimesFM 3 (külön környezet: timesfm_env) és a szimuláció között.

A fő környezet elkészíti a bemenetet (napi Garman–Klass variancia + VIX + piaci variancia, utolsó 512 nap), a
TimesFM-környezet (timesfm_env\\Scripts\\python.exe tfm_bridge.py <be.npz> <ki.npz>) előrejelzi a következő 252 nap
napi log-varianciáját, és ebből a fő környezet a horizontokra kumulált varianciagörbét kap.
TimesFM 3 súlyai: TimesFM Non-Commercial License v1.0 (csak nem üzleti, magáncélú használat).
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
ENV_PY = HERE / "timesfm_env" / "Scripts" / "python.exe"
HF_HOME = HERE / "timesfm_env" / "hf_cache"
CTX, H = 512, 252


def available():
    return ENV_PY.exists()


def build_context(gk_var, vix, spy_var):
    """Utolsó CTX nap: log napi variancia (kereskedés nélküli napok kihagyva, 5 napos simítás), log VIX-variancia és
    log piaci variancia. Bemenet: azonos hosszú numpy tömbök (legalább CTX elem)."""
    v = np.asarray(gk_var, float)[-CTX:]
    v = np.where(v <= 1e-7, np.nan, v)
    sm = np.array([np.nanmean(v[max(0, i - 4):i + 1]) if np.isfinite(v[max(0, i - 4):i + 1]).any() else np.nan
                   for i in range(len(v))])
    sm = np.where(np.isfinite(sm), sm, np.nanmedian(sm) if np.isfinite(sm).any() else 1e-4)
    return (np.log(sm).astype(np.float32), np.log(np.asarray(vix, float)[-CTX:]).astype(np.float32),
            np.log(np.clip(np.asarray(spy_var, float)[-CTX:], 1e-8, None)).astype(np.float32))


def forecast(contexts, vix, spy, timeout=3600):
    """Kötegelt TimesFM-előrejelzés a külön környezetben: napi variancia a következő H napra (n × H)."""
    import os
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "in.npz", Path(tmp) / "out.npz"
        np.savez(src, ctx=np.asarray(contexts, np.float32), vix=np.asarray(vix, np.float32), spy=np.asarray(spy, np.float32))
        env = dict(os.environ, HF_HOME=str(HF_HOME), PYTHONIOENCODING="utf-8")
        subprocess.run([str(ENV_PY), str(Path(__file__)), str(src), str(dst)], check=True, env=env, timeout=timeout,
                       capture_output=True)
        return np.exp(np.load(dst)["logvar"].astype(float))


def _run(src, dst):  # runs inside timesfm_env
    from timesfm3 import ModelConfig, TimesFM3Evaluator
    x = np.load(src)
    m = TimesFM3Evaluator(ModelConfig(checkpoint_path="google/timesfm-3.0-pytorch", per_core_batch_size=32, device="cpu"))
    out = []
    for s in range(0, len(x["ctx"]), 64):
        ctx = list(x["ctx"][s:s + 64])
        covs = [np.stack([a, b]) for a, b in zip(x["vix"][s:s + 64], x["spy"][s:s + 64])]
        out += [np.asarray(o.forecast).reshape(-1)[-H:] for o in
                m.predict_batch(contexts=[c[None, :] for c in ctx], horizon=H, past_only_covariates=covs,
                                return_quantiles=True, use_symmetric_averaging=False)]
    np.savez(dst, logvar=np.array(out, np.float32))


if __name__ == "__main__":
    _run(sys.argv[1], sys.argv[2])
