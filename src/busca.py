"""Busca nos documentos do Banco Central por BM25, sem servico externo.

Comecei pelo mais simples e medi (ver docs/avaliacao.md) antes de pensar em embeddings.
"""
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from consulta import plano

ARQ = Path(__file__).resolve().parents[1] / "base/trechos.jsonl"
VAZIAS = set("a o as os um uma de do da dos das em no na nos nas por para com sem e ou que se ao aos sua seu suas seus foi sao ser qual quais como quanto quantos segundo sobre entre mais mesmo ja tem ha pelo pela pelos pelas esta este isso banco central relatorio diz disse explica".split())
SINONIMOS = {"calote": "inadimplencia", "devedores": "inadimplencia", "regra": "resolucao", "bc": "banco", "familias": "pf", "empresas": "pj"}


def termos(s: str) -> list[str]:
    saida = []
    for t in re.findall(r"[a-z0-9]+", plano(s)):
        t = SINONIMOS.get(t, t)
        if t in VAZIAS or len(t) < 2:
            continue
        # Reducao leve de plural e genero: basta para o portugues dos relatorios.
        saida.append(re.sub(r"(coes|cao)$", "ca", re.sub(r"(ais|eis)$", "al", t)) if len(t) > 5 else t)
    return [re.sub(r"(mente|[aeo]?s)$", "", t) if len(t) > 5 else t for t in saida]


@lru_cache(1)
def indice():
    trechos = [json.loads(l) for l in open(ARQ)]
    tf = [Counter(termos(t["titulo"] + " " + t["texto"])) for t in trechos]
    df = Counter(k for c in tf for k in c)
    tam = [sum(c.values()) for c in tf]
    return trechos, tf, df, tam, sum(tam) / len(tam)


def buscar(pergunta: str, k: int = 4) -> list[dict]:
    trechos, tf, df, tam, media = indice()
    q, n = set(termos(pergunta)), len(trechos)
    notas = []
    for i, c in enumerate(tf):
        s = sum(math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5)) * c[t] * 2.2 / (c[t] + 1.2 * (0.25 + 0.75 * tam[i] / media)) for t in q if t in c)
        if s > 0:
            notas.append((s, i))
    return [{**trechos[i], "nota": round(s, 2)} for s, i in sorted(notas, reverse=True)[:k]]


def cobre(pergunta: str) -> bool:
    """Os documentos parecem ter a resposta? Limites escolhidos com as perguntas de treino e da prova 1."""
    achado = buscar(pergunta, 1)
    if not achado or achado[0]["nota"] < 8.5:
        return False
    trechos, tf, df, _, _ = indice()
    n, q = len(trechos), set(termos(pergunta))
    peso = lambda t: math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
    i = next(k for k, t in enumerate(trechos) if t["id"] == achado[0]["id"])
    return sum(peso(t) for t in q if t in tf[i]) / sum(peso(t) for t in q) >= 0.48
