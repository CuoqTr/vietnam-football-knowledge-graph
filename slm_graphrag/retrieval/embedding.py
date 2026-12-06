"""Pinned E5 embeddings for the local GraphRAG index."""

from pathlib import Path

import numpy as np
import onnxruntime as ort

from slm_graphrag.corpus.build import ROOT, checksum, load_tokenizer


MODEL_ID = "intfloat/multilingual-e5-base"
MODEL_SHA256 = "2523551878658b305550d8759443822dbfda9ed9c8012ef2c354ba2c5b9de503"
DIMENSIONS = 768
DEFAULT_MODEL_DIR = ROOT / "runtime" / "phase1" / "e5"


class E5Embedder:
    def __init__(self, directory):
        directory = Path(directory)
        model = directory / "model_qint8_avx512_vnni.onnx"
        if checksum(model) != MODEL_SHA256:
            raise ValueError("E5 ONNX model checksum mismatch")
        self.tokenizer = load_tokenizer(directory / "tokenizer.json")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        self.session = ort.InferenceSession(str(model), options, providers=["CPUExecutionProvider"])
        self.inputs = tuple(item.name for item in self.session.get_inputs())

    def encode(self, text):
        encoding = self.tokenizer.encode(text)
        if not 1 <= len(encoding.ids) <= 512:
            raise ValueError("E5 input must fit the 512-token limit")
        values = {
            "input_ids": encoding.ids, "attention_mask": encoding.attention_mask,
            "token_type_ids": encoding.type_ids,
        }
        feeds = {name: np.asarray([values[name]], dtype=np.int64) for name in self.inputs}
        hidden = self.session.run(["last_hidden_state"], feeds)[0][0]
        vector = np.average(hidden, axis=0, weights=encoding.attention_mask)
        norm = np.linalg.norm(vector)
        if vector.shape != (DIMENSIONS,) or not np.isfinite(norm) or norm <= 0:
            raise ValueError("Invalid E5 embedding")
        return (vector / norm).tolist()
