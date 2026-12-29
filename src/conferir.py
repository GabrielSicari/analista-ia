"""Confere a resposta antes de ela sair: todo numero precisa vir da consulta, do documento ou da pergunta."""
import re

NUM = re.compile(r"(?<![\w.,])[-−+]?\d{1,3}(?:\.\d{3})+(?:,\d+)?|(?<![\w.,])[-−+]?\d+(?:[.,]\d+)?")


def numero(s: str) -> tuple[float, int]:
    s = s.replace("−", "-").lstrip("+")
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", s):
        s = s.replace(".", "")
    s = s.replace(",", ".")
    return float(s), len(s.split(".")[1]) if "." in s else 0


def achar(texto: str) -> list[tuple[str, float, int]]:
    texto = re.sub(r"\[D\d+\]", " ", texto)
    return [(m, *numero(m)) for m in NUM.findall(texto)]


def permitidos(pergunta: str, consultas: list[dict], trechos: list[dict]) -> list[float]:
    v = [n for _, n, _ in achar(pergunta)]
    for c in consultas:
        for l in c["linhas"]:
            v += [l[k] for k in ("valor", "antes", "variacao") if k in l]
            v += [n for _, n, _ in achar(str(l.get("grupo", "")))]
        for campo in ("periodo", "comparado_com", "metrica", "aviso"):
            v += [float(x) for x in re.findall(r"\d+", str(c.get(campo, "")))]
        v += list(range(1, len(c["linhas"]) + 1))  # "os 3 estados", "2º lugar"
    for t in trechos:
        v += [n for _, n, _ in achar(t["texto"] + " " + t["titulo"])]
        v += [float(x) for x in re.findall(r"\d+", t["texto"] + t["titulo"])]
    return v


def sem_origem(texto: str, pergunta: str, consultas: list[dict], trechos: list[dict]) -> list[str]:
    """Numeros da resposta que nao batem com nenhuma origem, respeitando o arredondamento usado."""
    ok = permitidos(pergunta, consultas, trechos)
    ruins = []
    for bruto, n, casas in achar(texto):
        # 'trilhões' e 'mil' mudam a escala em relacao ao dado da consulta.
        depois = texto[texto.find(bruto) + len(bruto):][:12].lower()
        escala = 1000 if "trilh" in depois else 0.001 if re.match(r"\s*mil(?!h)", depois) and n < 1000 else 1
        tol = 0.5 * 10 ** -casas * 1.001
        if not any(abs(abs(v) / (escala if escala == 1000 else 1) * (0.001 if escala == 0.001 else 1) - abs(n)) <= tol for v in ok):
            ruins.append(bruto)
    return ruins
