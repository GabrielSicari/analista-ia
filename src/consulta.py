"""Camada de consulta: a IA escolhe metrica, filtros e periodo; o SQL e montado aqui.

A IA nunca escreve SQL. Isso limita o que ela pode pedir ao que faz sentido, e deixa cada resposta conferivel.
"""
import difflib
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import duckdb

BASE = Path(__file__).resolve().parents[1] / "base"
MES = re.compile(r"^20\d\d-(0[1-9]|1[0-2])$")


class ErroConsulta(ValueError):
    """Pedido invalido. A mensagem volta para a IA, que pode corrigir."""


@dataclass(frozen=True)
class Metrica:
    tabela: str
    sql: str
    unidade: str
    nome: str
    estoque: bool  # estoque = retrato de um mes; fluxo = soma de um periodo


METRICAS = {
    "inadimplencia": Metrica("credito", "100 * sum(inadimplente) / nullif(sum(carteira), 0)", "%", "Taxa de inadimplência (parcela vencida há mais de 90 dias)", True),
    "atraso_curto": Metrica("credito", "100 * sum(atraso) / nullif(sum(carteira), 0)", "%", "Taxa de atraso curto (parcelas vencidas de 15 a 90 dias)", True),
    "carteira": Metrica("credito", "sum(carteira) / 1e9", "R$ bilhões", "Carteira de crédito", True),
    "valor_inadimplente": Metrica("credito", "sum(inadimplente) / 1e9", "R$ bilhões", "Valor em inadimplência", True),
    "taxa_atraso_voos": Metrica("voos", "100 * sum(atrasados) / nullif(sum(voos), 0)", "%", "Voos que chegaram com 30 minutos ou mais de atraso", False),
    "voos": Metrica("voos", "sum(voos)", "voos", "Voos domésticos realizados", False),
    "voos_atrasados": Metrica("voos", "sum(atrasados)", "voos", "Voos que chegaram com 30 minutos ou mais de atraso, em quantidade", False),
}
DIMENSOES = {"credito": ["uf", "cliente", "produto"], "voos": ["cia", "origem", "destino", "turno"]}
CIAS = {"AZU": "Azul", "GLO": "Gol", "TAM": "Latam", "ACN": "Azul Conecta", "PTB": "Voepass", "PAM": "MAP", "ABJ": "Abaeté", "SID": "Sideral"}
AEROPORTOS = {"SBGR": "Guarulhos", "SBSP": "Congonhas", "SBKP": "Campinas", "SBGL": "Galeão", "SBRJ": "Santos Dumont", "SBBR": "Brasília", "SBCF": "Confins",
              "SBRF": "Recife", "SBSV": "Salvador", "SBPA": "Porto Alegre", "SBCT": "Curitiba", "SBFZ": "Fortaleza", "SBFL": "Florianópolis", "SBGO": "Goiânia",
              "SBVT": "Vitória", "SBBE": "Belém", "SBEG": "Manaus", "SBCY": "Cuiabá", "SBCG": "Campo Grande", "SBNF": "Navegantes", "SBMO": "Maceió", "SBSG": "Natal"}
APELIDOS = {"viracopos": "SBKP", "belo horizonte": "SBCF", "gru": "SBGR", "cgh": "SBSP", "vcp": "SBKP", "gig": "SBGL", "sdu": "SBRJ", "bsb": "SBBR", "cnf": "SBCF",
            "pessoas": "PF", "pessoa fisica": "PF", "pessoas fisicas": "PF", "empresas": "PJ", "pessoa juridica": "PJ", "pessoas juridicas": "PJ", "tam": "TAM"}
UFS = {"acre": "AC", "alagoas": "AL", "amapa": "AP", "amazonas": "AM", "bahia": "BA", "ceara": "CE", "distrito federal": "DF", "espirito santo": "ES", "goias": "GO",
       "maranhao": "MA", "mato grosso": "MT", "mato grosso do sul": "MS", "minas gerais": "MG", "para": "PA", "paraiba": "PB", "parana": "PR", "pernambuco": "PE",
       "piaui": "PI", "rio de janeiro": "RJ", "rio grande do norte": "RN", "rio grande do sul": "RS", "rondonia": "RO", "roraima": "RR", "santa catarina": "SC",
       "sao paulo": "SP", "sergipe": "SE", "tocantins": "TO"}


def plano(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower().strip()) if unicodedata.category(c) != "Mn")


def conectar() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    for t in DIMENSOES:
        con.execute(f"create table {t} as select * from read_parquet('{BASE}/{t}.parquet')")
    con.execute("set enable_external_access = false")  # depois de carregar, nada mais entra nem sai
    return con


def _valores(con, tabela: str, dim: str) -> list[str]:
    return [v for (v,) in con.execute(f"select distinct {dim} from {tabela} order by 1").fetchall()]


def resolver(con, tabela: str, dim: str, valor: str) -> str:
    """Aceita 'Congonhas', 'Gol', 'Maranhão'. Recusa o que nao existe, em vez de filtrar por vazio."""
    validos = _valores(con, tabela, dim)
    if valor in validos:
        return valor
    p = plano(valor)
    nomes = {plano(v): v for v in validos}
    if dim in ("origem", "destino"):
        nomes |= {plano(n): c for c, n in AEROPORTOS.items()}
    if dim == "cia":
        nomes |= {plano(n): c for c, n in CIAS.items()}
    if dim == "uf":
        nomes |= UFS
    alvo = nomes.get(p) or APELIDOS.get(p)
    if alvo in validos:
        return alvo
    # Um termo curto e unico dentro de um nome: 'rotativo' -> 'Cartão rotativo e parcelado'.
    contem = {v for n, v in nomes.items() if len(p) >= 4 and p in n}
    if len(contem) == 1:
        return contem.pop()
    for outra in DIMENSOES[tabela]:
        if outra != dim:
            alt = {plano(v): v for v in _valores(con, tabela, outra)} | ({n: x for n, x in APELIDOS.items()} if outra == "cliente" else {})
            if p in alt and alt[p] in _valores(con, tabela, outra):
                raise ErroConsulta(f"'{valor}' é um valor de {outra}, não de {dim}. Use o filtro {outra}: {alt[p]}")
    perto = difflib.get_close_matches(p, nomes, 3, 0.6)
    dica = ", ".join(perto or [rotulo(dim, v) for v in validos[:20]])
    raise ErroConsulta(f"'{valor}' não existe em {dim}. Opções próximas: {dica}")


def rotulo(dim: str, v: str) -> str:
    return {"cia": CIAS, "origem": AEROPORTOS, "destino": AEROPORTOS, "cliente": {"PF": "Pessoas", "PJ": "Empresas"}}.get(dim, {}).get(v, v)


def _periodo(txt: str | None, limites: tuple[str, str], met: Metrica) -> tuple[str, str]:
    if not txt:
        return (limites[1], limites[1]) if met.estoque else (limites[1][:4] + "-01", limites[1])
    partes = [p.strip() for p in str(txt).split("/")]
    if len(partes) == 1 and re.fullmatch(r"20\d\d", partes[0]):
        # Ano inteiro. Para estoque vale o ultimo mes do ano; para fluxo, o ano todo ate onde ha dado.
        a = partes[0]
        fim = min(f"{a}-12", limites[1])
        partes = [fim] if met.estoque else [f"{a}-01", fim]
    if not all(MES.match(p) for p in partes) or len(partes) > 2:
        raise ErroConsulta(f"período '{txt}' inválido. Use AAAA-MM, AAAA ou AAAA-MM/AAAA-MM")
    ini, fim = partes[0], partes[-1]
    if ini > fim:
        raise ErroConsulta("o início do período vem depois do fim")
    if ini < limites[0] or fim > limites[1]:
        raise ErroConsulta(f"só há dados de {limites[0]} a {limites[1]}. Não responda sobre outro período")
    return ini, fim


def consultar(con, metrica: str, filtros: dict | None = None, periodo: str | None = None, comparar_com: str | None = None,
              agrupar: str | None = None, ordem: str = "maior", limite: int = 5) -> dict:
    if metrica not in METRICAS:
        raise ErroConsulta(f"métrica '{metrica}' não existe. Opções: {', '.join(METRICAS)}")
    met = METRICAS[metrica]
    dims = DIMENSOES[met.tabela]
    limites = con.execute(f"select min(mes), max(mes) from {met.tabela}").fetchone()
    onde, params, texto = [], [], []
    for dim, valor in (filtros or {}).items():
        # Modelos pequenos repetem o nome do campo ou escrevem 'todos' quando querem dizer 'sem filtro'.
        if valor in (None, "") or plano(valor) in (dim, "todos", "todas", "all", "brasil", "total", "geral"):
            continue
        if dim not in dims:
            raise ErroConsulta(f"'{dim}' não vale para {metrica}. Filtros possíveis: {', '.join(dims)}")
        v = resolver(con, met.tabela, dim, valor)
        onde.append(f"{dim} = ?")
        params.append(v)
        texto.append(f"{dim}: {rotulo(dim, v)}")
    if agrupar and agrupar not in dims + ["mes"]:
        raise ErroConsulta(f"não dá para agrupar por '{agrupar}'. Opções: {', '.join(dims + ['mes'])}")
    ini, fim = _periodo(periodo, limites, met)
    if met.estoque and agrupar != "mes" and ini != fim:
        if comparar_com:
            raise ErroConsulta("para esta métrica, use um mês em 'periodo' e outro em 'comparar_com'")
        ini, comparar_com = fim, ini  # 'de dez/2024 a out/2026' e uma comparacao entre as duas pontas

    def rodar(a, b, extra="", p_extra=()):
        w = " and ".join(["mes between ? and ?"] + onde)
        grupo = f"{agrupar} as grupo, " if agrupar else ""
        peso = "sum(carteira) / 1e9" if met.tabela == "credito" else "sum(voos)"
        sql = f"select {grupo}{met.sql} as valor, {peso} as peso from {met.tabela} where {w} {'group by 1' if agrupar else ''}"
        return sql, con.execute(sql, [a, b, *params]).fetchall()

    sql, linhas = rodar(ini, fim)
    antes = None
    if comparar_com and agrupar != "mes":
        ci, cf = _periodo(comparar_com, limites, met)
        antes = {(r[0] if agrupar else None): r[-2] for r in rodar(ci, cf)[1]}
    saida = []
    for r in linhas:
        g, valor, peso = (r if agrupar else (None, *r))
        if valor is None:
            continue
        item = {"valor": round(float(valor), 4)}
        if agrupar:
            item = {"grupo": rotulo(agrupar, g), **item, "_peso": float(peso)}
        if antes is not None and antes.get(g) is not None:
            item |= {"antes": round(float(antes[g]), 4), "variacao": round(float(valor) - float(antes[g]), 4)}
        saida.append(item)
    if not saida:
        raise ErroConsulta("a consulta não encontrou dados para esse recorte")
    cortados = 0
    if agrupar == "mes":
        saida.sort(key=lambda x: x["grupo"])
    elif agrupar:
        # Grupos minusculos lideram qualquer ranking de taxa por acaso. O corte e avisado na resposta.
        minimo = (1.0 if met.tabela == "credito" else 1000) if met.unidade == "%" else 0
        grandes = [x for x in saida if x["_peso"] >= minimo]
        if grandes:
            cortados, saida = len(saida) - len(grandes), grandes
        k = "variacao" if antes is not None else "valor"
        saida = [x for x in saida if k in x]
        saida.sort(key=lambda x: x[k], reverse=ordem != "menor")
        saida = saida[: max(1, min(int(limite or 5), 30))]
    for x in saida:
        x.pop("_peso", None)
    r = {"metrica": met.nome, "unidade": met.unidade, "periodo": ini if ini == fim else f"{ini} a {fim}", "filtros": texto, "linhas": saida, "sql": sql,
         "params": [ini, fim, *params]}
    if antes is not None:
        r["comparado_com"] = ci if ci == cf else f"{ci} a {cf}"
    if cortados:
        r["aviso"] = f"{cortados} grupos pequenos ficaram fora do ranking (menos de {'R$ 1 bilhão em carteira' if met.tabela == 'credito' else 'mil voos'})"
    return r
