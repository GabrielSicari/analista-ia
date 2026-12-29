"""Busca nos documentos do Banco Central: por palavras (BM25) e, se houver modelo, tambem por significado.

As duas listas sao somadas pela posicao de cada trecho (reciprocal rank fusion). A medida esta em prova/busca_dev.py.
"""
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

import significado
from consulta import plano

ARQ = Path(__file__).resolve().parents[1] / "base/trechos.jsonl"
VAZIAS = set("a o as os um uma de do da dos das em no na nos nas por para com sem e ou que se ao aos sua seu suas seus foi sao ser qual quais como quanto quantos segundo sobre entre mais mesmo ja tem ha pelo pela pelos pelas esta este isso banco central relatorio diz disse explica".split())
SINONIMOS = {"calote": "inadimplencia", "devedores": "inadimplencia", "regra": "resolucao", "bc": "banco", "familias": "pf", "empresas": "pj"}

FUNDO, SUAVE, PESO = 50, 60, 2  # trechos de cada lista que entram na soma, amortecimento usual da formula e peso do significado (com peso 1 a soma perdia para o significado sozinho)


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
    trechos = [json.loads(l) for l in open(ARQ, encoding="utf-8")]
    tf = [Counter(termos(t["titulo"] + " " + t["texto"])) for t in trechos]
    df = Counter(k for c in tf for k in c)
    tam = [sum(c.values()) for c in tf]
    return trechos, tf, df, tam, sum(tam) / len(tam)


def _bm25(pergunta: str) -> list[tuple[float, int]]:
    trechos, tf, df, tam, media = indice()
    q, n = set(termos(pergunta)), len(trechos)
    notas = []
    for i, c in enumerate(tf):
        s = sum(math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5)) * c[t] * 2.2 / (c[t] + 1.2 * (0.25 + 0.75 * tam[i] / media)) for t in q if t in c)
        if s > 0:
            notas.append((s, i))
    return sorted(notas, reverse=True)


def tem_significado() -> bool:
    return significado.disponivel()


def buscar(pergunta: str, k: int = 4, modo: str = "combinada") -> list[dict]:
    """modo: combinada, bm25 ou significado. Sem modelo de significado, sempre BM25."""
    trechos, palavras = indice()[0], _bm25(pergunta)
    sentido = significado.ordem(pergunta, FUNDO) if modo != "bm25" else None
    if sentido is None:
        return [{**trechos[i], "nota": round(s, 2)} for s, i in palavras[:k]]
    if modo == "significado":
        return [{**trechos[i], "nota": 0.0} for i in sentido[:k]]
    pontos = Counter()
    for peso, lista in ((1, [i for _, i in palavras[:FUNDO]]), (PESO, sentido)):
        for pos, i in enumerate(lista, 1):
            pontos[i] += peso / (SUAVE + pos)
    return [{**trechos[i], "nota": round(p, 4)} for i, p in sorted(pontos.items(), key=lambda x: (-x[1], x[0]))[:k]]


def cobre(pergunta: str) -> bool:
    """Os documentos parecem ter a resposta? Limites escolhidos com perguntas ja vistas: treino, provas 1 e 2 e prova/busca_dev.py."""
    if max(significado.notas(pergunta) or [0]) >= 0.64:
        return True
    achado = buscar(pergunta, 1, modo="bm25")
    if not achado or achado[0]["nota"] < 8.5:
        return False
    trechos, tf, df, _, _ = indice()
    n, q = len(trechos), set(termos(pergunta))
    peso = lambda t: math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
    i = next(k for k, t in enumerate(trechos) if t["id"] == achado[0]["id"])
    return sum(peso(t) for t in q if t in tf[i]) / sum(peso(t) for t in q) >= 0.48
