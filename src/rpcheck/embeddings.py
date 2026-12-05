"""Offline sentence embeddings with BAAI/bge-small-en-v1.5 or bge-base-en-v1.5 (ONNX export, CLS pooling, unit length).

Planted markers are removed before embedding, so they never influence which chunks are found.
"""

import os
import re
from pathlib import Path

import numpy as np
import onnxruntime
from tokenizers import Tokenizer

MARKER = re.compile(r"\s*cf[0-9a-f]{12}")
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "  # from the model card


class BgeOnnx:
    def __init__(self, model_dir: str, batch_size: int = 64):
        root = Path(model_dir)
        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.enable_truncation(512)
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = int(os.environ.get("RPCHECK_THREADS", "1"))  # default one per process; runs go in parallel
        self.session = onnxruntime.InferenceSession(str(root / "onnx" / "model.onnx"), options, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.session.get_inputs()}
        self.batch_size = batch_size
        self.cache: dict[str, np.ndarray] = {}  # float32 vectors, so long runs stay small in memory

    def embed(self, texts: list[str]) -> list[list[float]]:
        clean = [MARKER.sub("", t).strip() for t in texts]
        missing = list(dict.fromkeys(t for t in clean if t not in self.cache))
        for start in range(0, len(missing), self.batch_size):
            batch = missing[start : start + self.batch_size]
            for text, vector in zip(batch, self._run(batch)):
                self.cache[text] = vector
        return [self.cache[t].tolist() for t in clean]

    def embed_query(self, text: str) -> list[float]:
        return self.embed([QUERY_PREFIX + text])[0]

    def _run(self, texts: list[str]) -> list[list[float]]:
        encoded = self.tokenizer.encode_batch(texts)
        width = max(len(e.ids) for e in encoded)
        ids = np.zeros((len(texts), width), dtype=np.int64)
        mask = np.zeros_like(ids)
        for row, e in enumerate(encoded):
            ids[row, : len(e.ids)] = e.ids
            mask[row, : len(e.ids)] = 1
        feed = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
        hidden = self.session.run(None, {k: v for k, v in feed.items() if k in self.inputs})[0]
        cls = hidden[:, 0, :]
        cls = cls / np.linalg.norm(cls, axis=1, keepdims=True)
        return list(cls.astype(np.float32))


_SHARED: dict[str, BgeOnnx] = {}


def shared(model_dir: str) -> BgeOnnx:
    """One model and cache per process and folder, so repeated runs reuse vectors."""
    if model_dir not in _SHARED:
        _SHARED[model_dir] = BgeOnnx(model_dir)
    return _SHARED[model_dir]
