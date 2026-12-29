"""Acesso ao modelo de linguagem. Dois jeitos: arquivo aberto rodando na maquina ou servidor compativel com a API da OpenAI.

    ANALISTA_MODELO=caminho/do/modelo.gguf
    ANALISTA_URL=http://localhost:11434/v1  ANALISTA_NOME=qwen3:4b  ANALISTA_CHAVE=...
"""
import json
import os
import urllib.request


class Local:
    def __init__(self, arquivo: str, contexto: int = 8192):
        from llama_cpp import Llama
        self.nome = os.path.basename(arquivo)
        self.llm = Llama(arquivo, n_ctx=contexto, n_threads=os.cpu_count(), seed=7, verbose=False)

    def __call__(self, mensagens: list[dict], esquema: dict) -> str:
        r = self.llm.create_chat_completion(mensagens, temperature=0, max_tokens=400,
                                            response_format={"type": "json_object", "schema": esquema})
        return r["choices"][0]["message"]["content"]


class Servidor:
    def __init__(self, url: str, nome: str, chave: str = ""):
        self.url, self.nome, self.chave = url.rstrip("/"), nome, chave

    def __call__(self, mensagens: list[dict], esquema: dict) -> str:
        corpo = {"model": self.nome, "messages": mensagens, "temperature": 0, "max_tokens": 400, "seed": 7,
                 "response_format": {"type": "json_schema", "json_schema": {"name": "acao", "schema": esquema}}}
        p = urllib.request.Request(self.url + "/chat/completions", json.dumps(corpo).encode(),
                                   {"Content-Type": "application/json", **({"Authorization": f"Bearer {self.chave}"} if self.chave else {})})
        with urllib.request.urlopen(p, timeout=300) as r:
            return json.load(r)["choices"][0]["message"]["content"]


def do_ambiente():
    if url := os.environ.get("ANALISTA_URL"):
        return Servidor(url, os.environ["ANALISTA_NOME"], os.environ.get("ANALISTA_CHAVE", ""))
    if arq := os.environ.get("ANALISTA_MODELO"):
        return Local(arq)
    raise SystemExit("defina ANALISTA_MODELO (arquivo .gguf) ou ANALISTA_URL e ANALISTA_NOME")
