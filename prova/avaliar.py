"""Roda a prova e grava cada resposta. Uso: python prova/avaliar.py treino|prova1|prova2|prova3"""
import json
import os
import platform
import re
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path += [str(RAIZ / "src"), str(RAIZ / "prova")]
import agente  # noqa: E402
import busca  # noqa: E402
import conferir  # noqa: E402
import consulta as C  # noqa: E402
import modelo as M  # noqa: E402
from perguntas import PERGUNTAS  # noqa: E402


def gabarito(con, sqls):
    return [con.execute(s).fetchone()[0] for s in sqls]


def aparece(valor, texto: str) -> bool:
    if isinstance(valor, str):
        nomes = {valor, *(C.rotulo(d, valor) for d in ("cia", "origem", "cliente")), *(n for n, s in C.UFS.items() if s == valor)}
        # Sigla precisa vir isolada e em maiuscula; nome vale sem acento.
        return any(re.search(rf"\b{re.escape(n)}\b", texto) if len(n) == 2 else C.plano(n) in C.plano(texto) for n in nomes)
    for bruto, n, casas in conferir.achar(texto):
        escala = 1000 if "trilh" in texto[texto.find(bruto) + len(bruto):][:12].lower() else 1
        # Exige uma casa decimal, a nao ser em valores grandes. Sinal pode vir em palavras ('subiu', 'caiu').
        if (casas >= 1 or abs(valor) >= 100) and abs(abs(float(valor)) / escala - abs(n)) <= 0.5 * 10 ** -casas * 1.001:
            return True
    return False


def corrigir(con, tipo, gab, r) -> tuple[bool, str]:
    if tipo == "recusa":
        return r.situacao == "recusada", "deveria recusar"
    if r.situacao != "respondida":
        return False, r.situacao
    if tipo == "dado":
        faltam = [g for g in gabarito(con, gab) if not aparece(g, r.texto)]
        return not faltam, f"faltou {faltam}"
    docs, padrao = gab
    citados = {r.trechos[int(n) - 1]["doc"] for n in re.findall(r"\[D(\d+)\]", r.texto) if int(n) <= len(r.trechos)}
    if not citados & set(docs):
        return False, f"citou {citados or 'nada'}"
    return bool(re.search(padrao, r.texto, re.I | re.S)), "texto sem a informação esperada"


if __name__ == "__main__":
    conjunto = sys.argv[1]
    con, ia = C.conectar(), M.do_ambiente()
    saida, maquina = [], os.environ.get("ANALISTA_MAQUINA") or f"{platform.node()}, {os.cpu_count()} nucleos, {platform.system()}"
    for c, tipo, pergunta, gab in PERGUNTAS:
        if c != conjunto:
            continue
        t = time.time()
        r = agente.perguntar(pergunta, ia, con)
        ok, motivo = corrigir(con, tipo, gab, r)
        saida.append({"pergunta": pergunta, "tipo": tipo, "certo": ok, "motivo": "" if ok else motivo, "situacao": r.situacao, "texto": r.texto, "passos": r.passos,
                      "consultas": [{k: v for k, v in q.items()} for q in r.consultas], "correcoes": r.correcoes, "segundos": round(time.time() - t, 1), "maquina": maquina, "busca": "combinada" if busca.tem_significado() else "bm25",
                      "gabarito": gabarito(con, gab) if tipo == "dado" else None,
                      "trechos": [{k: x[k] for k in ("id", "titulo", "pagina", "url", "texto")} for x in r.trechos]})
        print("OK " if ok else "ERRO", tipo, "|", pergunta, "|", r.texto[:170].replace("\n", " "), "" if ok else f"<< {motivo}", f"{saida[-1]['segundos']}s", flush=True)
        (RAIZ / f"prova/{conjunto}_{ia.nome.split('.gguf')[0]}.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    for tipo in ("dado", "documento", "recusa"):
        x = [s["certo"] for s in saida if s["tipo"] == tipo]
        print(tipo, sum(x), "de", len(x))
    print("total", sum(s["certo"] for s in saida), "de", len(saida))
