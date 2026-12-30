"""Local Sentence Transformers MiniLM using ONNX Runtime and exact FAISS search."""

from pathlib import Path
import hashlib
import tempfile
import requests
import numpy as np

ROOT = Path(__file__).parent / ".model"
BASE = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/"
REV = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
FILES = {
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "onnx/model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
}


def verified(path, digest):
    if not path.exists():
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == digest


def fetch(name):
    ROOT.mkdir(exist_ok=True)
    target = ROOT / Path(name).name
    digest = FILES[name]
    if verified(target, digest):
        return target
    for version in [REV, "main"]:
        with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as output:
            tmp = Path(output.name)
        try:
            with requests.get(
                BASE + version + "/" + name, stream=True, timeout=(10, 60)
            ) as r:
                r.raise_for_status()
                with tmp.open("wb") as out:
                    for part in r.iter_content(1024 * 256):
                        out.write(part)
            if not verified(tmp, digest):
                raise ValueError("Model checksum failed")
            tmp.replace(target)
            return target
        except (requests.RequestException, ValueError):
            if version == "main":
                raise RuntimeError(
                    "Unable to download verified MiniLM files. Check your Hugging Face connection."
                ) from None
        finally:
            tmp.unlink(missing_ok=True)


class Semantic:
    def __init__(self, docs):
        import faiss
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(fetch("tokenizer.json")))
        self.tokenizer.enable_padding()
        self.tokenizer.enable_truncation(max_length=256)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        self.model = ort.InferenceSession(
            str(fetch("onnx/model.onnx")), opts, providers=["CPUExecutionProvider"]
        )
        self.ids = list(docs)
        self.index = faiss.IndexFlatIP(384)
        for i in range(0, len(self.ids), 8):
            texts = [docs[fid] for fid in self.ids[i : i + 8]]
            self.index.add(self.encode(texts))

    def encode(self, texts):
        enc = self.tokenizer.encode_batch(texts)
        inputs = {
            name: np.asarray([getattr(t, attr) for t in enc], dtype=np.int64)
            for name, attr in [
                ("input_ids", "ids"),
                ("attention_mask", "attention_mask"),
                ("token_type_ids", "type_ids"),
            ]
        }
        hidden = self.model.run(
            None, {n.name: inputs[n.name] for n in self.model.get_inputs()}
        )[0]
        mask = inputs["attention_mask"][:, :, None].astype("float32")
        pooled = (hidden * mask).sum(1) / mask.sum(1)
        return np.ascontiguousarray(
            pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-9),
            dtype="float32",
        )

    def search(self, q, allowed, k):
        scores, positions = self.index.search(self.encode([q]), len(self.ids))
        hits = {}
        for score, pos in zip(scores[0], positions[0]):
            fid = self.ids[pos]
            if fid.split(".")[0] in allowed and score >= 0.20:
                hits[fid] = float(score)
                if len(hits) == k:
                    break
        return hits


if __name__ == "__main__":
    for name in FILES:
        print(fetch(name))
