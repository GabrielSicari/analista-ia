"""Busca por significado: compara o vetor da pergunta com os vetores dos trechos, ja calculados em base/.

O modelo que transforma a pergunta em vetor vem de um destes lugares, nesta ordem:
    ANALISTA_EMBED_URL=http://127.0.0.1:8082/v1   (llama-server --embedding)
    ANALISTA_EMBED=caminho/do/modelo.gguf
    o arquivo de NOME na pasta do ANALISTA_MODELO ou em data/modelos/
Sem modelo, ou se algo falhar, a busca segue so com a BM25. ANALISTA_BUSCA=bm25 forca esse modo.

Recalcular os vetores (depois de mudar trechos.jsonl): python src/significado.py
"""
import hashlib
import json
import math
import os
import struct
import sys
import urllib.request
from functools import lru_cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
TRECHOS, VETORES, FICHA = (RAIZ / "base" / n for n in ("trechos.jsonl", "vetores.f16", "vetores.json"))
NOME = "bge-m3-q8_0.gguf"  # MIT, https://huggingface.co/ggml-org/bge-m3-Q8_0-GGUF
CONTEXTO = 2048
_falhou = False


def _marca() -> str:
    # Sem \\r: no Windows o git pode trocar o fim de linha.
    return hashlib.sha256(TRECHOS.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _arquivo() -> Path | None:
    if a := os.environ.get("ANALISTA_EMBED"):
        return Path(a)
    pastas = [Path(os.environ["ANALISTA_MODELO"]).parent] if os.environ.get("ANALISTA_MODELO") else []
    return next((p / NOME for p in [*pastas, RAIZ / "data/modelos"] if (p / NOME).is_file()), None)


@lru_cache(1)
def _llm(arquivo: str):
    from llama_cpp import Llama
    return Llama(arquivo, embedding=True, n_ctx=CONTEXTO, n_batch=CONTEXTO, n_ubatch=CONTEXTO, n_threads=os.cpu_count(), verbose=False)


def _vetor(texto: str) -> list[float]:
    if url := os.environ.get("ANALISTA_EMBED_URL"):
        p = urllib.request.Request(url.rstrip("/") + "/embeddings", json.dumps({"input": texto}).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(p, timeout=60) as r:
            v = json.load(r)["data"][0]["embedding"]
    else:
        v = _llm(str(_arquivo())).embed(texto)
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


@lru_cache(1)
def _matriz() -> list[tuple]:
    ficha = json.loads(FICHA.read_text(encoding="utf-8"))
    if ficha["trechos"] != _marca():
        raise ValueError("os trechos mudaram depois dos vetores")
    d, bruto = ficha["dimensao"], VETORES.read_bytes()
    return [struct.unpack_from(f"<{d}e", bruto, i) for i in range(0, len(bruto), 2 * d)]


def disponivel() -> bool:
    return not _falhou and os.environ.get("ANALISTA_BUSCA") != "bm25" and VETORES.is_file() and FICHA.is_file() and bool(os.environ.get("ANALISTA_EMBED_URL") or _arquivo())


@lru_cache(64)
def notas(pergunta: str) -> tuple | None:
    """Semelhanca (cosseno) da pergunta com cada trecho, ou None se a busca por significado nao puder ser usada."""
    global _falhou
    if not disponivel():
        return None
    try:
        q, m = _vetor(pergunta), _matriz()
        if len(q) != len(m[0]):
            raise ValueError(f"vetor de {len(q)} posicoes, esperava {len(m[0])}")
    except Exception as e:  # qualquer falha aqui nao pode derrubar o agente
        _falhou = True
        print(f"aviso: busca por significado desligada, seguindo so com palavras ({e})", file=sys.stderr)
        return None
    return tuple(sum(a * b for a, b in zip(q, v)) for v in m)


def ordem(pergunta: str, k: int) -> list[int] | None:
    """Posicoes dos k trechos mais proximos."""
    n = notas(pergunta)
    return None if n is None else sorted(range(len(n)), key=n.__getitem__, reverse=True)[:k]


def gravar(vetores: list[list[float]], modelo: str) -> None:
    VETORES.write_bytes(b"".join(struct.pack(f"<{len(v)}e", *v) for v in vetores))
    FICHA.write_text(json.dumps({"modelo": modelo, "dimensao": len(vetores[0]), "trechos": _marca()}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if not (os.environ.get("ANALISTA_EMBED_URL") or _arquivo()):
        raise SystemExit(f"falta o modelo {NOME}")
    vetores = []
    for linha in open(TRECHOS, encoding="utf-8"):
        t = json.loads(linha)
        vetores.append(_vetor(t["titulo"] + "\n" + t["texto"]))
    gravar(vetores, NOME)
    print("vetores:", len(vetores))
