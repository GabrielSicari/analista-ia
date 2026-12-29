import json
import sys
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import agente  # noqa: E402
import busca  # noqa: E402
import conferir  # noqa: E402
import consulta as C  # noqa: E402


@pytest.fixture(scope="module")
def con():
    return C.conectar()


class Roteiro:
    """Modelo de mentira: devolve as acoes na ordem e guarda o que recebeu."""
    def __init__(self, *acoes):
        self.acoes, self.vistas = list(acoes), []

    def __call__(self, msgs, esquema):
        self.vistas.append(msgs[-1]["content"])
        return json.dumps(self.acoes.pop(0) if self.acoes else {"acao": "recusar", "motivo": "fim"})


def cons(**k):
    return {"acao": "consultar", "metrica": "inadimplencia", "filtros": {}, "periodo": "", "comparar_com": "", "agrupar": "", "ordem": "maior", "limite": 5, **k}


def test_valor_confere_com_sql_direto(con):
    r = C.consultar(con, "inadimplencia", {"uf": "Maranhão", "produto": "rural"}, "2026-10")
    v = con.execute("select 100*sum(inadimplente)/sum(carteira) from credito where uf='MA' and produto='Rural' and mes='2026-10'").fetchone()[0]
    assert r["linhas"][0]["valor"] == pytest.approx(v, abs=1e-4)


def test_taxa_e_razao_de_somas_no_periodo(con):
    r = C.consultar(con, "taxa_atraso_voos", {"cia": "Gol"}, "2026-01/2026-03")
    v = con.execute("select 100.0*sum(atrasados)/sum(voos) from voos where cia='GLO' and mes between '2026-01' and '2026-03'").fetchone()[0]
    assert r["linhas"][0]["valor"] == pytest.approx(v, abs=1e-4)


@pytest.mark.parametrize("pedido", [
    dict(metrica="lucro"), dict(metrica="inadimplencia", filtros={"cia": "Gol"}), dict(metrica="inadimplencia", filtros={"uf": "XX"}),
    dict(metrica="inadimplencia", periodo="2027-01"), dict(metrica="inadimplencia", periodo="outubro"), dict(metrica="voos", agrupar="uf"),
    dict(metrica="inadimplencia", filtros={"uf": "SP' or 1=1 --"}),
])
def test_pedido_invalido_e_recusado(con, pedido):
    with pytest.raises(C.ErroConsulta):
        C.consultar(con, **pedido)


def test_sem_acesso_a_arquivos(con):
    with pytest.raises(duckdb.Error):
        con.execute("select * from read_csv('/etc/passwd')")


def test_ranking_avisa_corte_de_grupos_pequenos(con):
    assert "pequenos" in C.consultar(con, "taxa_atraso_voos", agrupar="cia", periodo="2026")["aviso"]


Q = [{"linhas": [{"grupo": "TO", "valor": 9.5058, "antes": 3.916, "variacao": 5.5898}], "periodo": "2026-10", "comparado_com": "2024-12", "metrica": "x"}]


@pytest.mark.parametrize("texto,ruins", [
    ("Em 2026-10, a taxa foi de 9,5%, contra 3,9%.", []), ("Subiu 5,6 pontos.", []), ("A taxa foi de 9,51%.", []),
    ("A taxa foi de 9,8%.", ["9,8"]), ("Mais que dobrou, alta de 143%.", ["143"]),
])
def test_conferidor(texto, ruins):
    assert conferir.sem_origem(texto, "", Q, []) == ruins


def test_conferidor_aceita_trilhao_e_milhar():
    q = [{"linhas": [{"valor": 7803.99}], "periodo": "2026-10", "metrica": "x"}]
    assert conferir.sem_origem("A carteira é de R$ 7,8 trilhões, ou R$ 7.804 bilhões.", "", q, []) == []


def test_numero_inventado_volta_para_correcao(con):
    m = Roteiro(cons(), {"acao": "responder", "texto": "A taxa é 7,7%."}, {"acao": "responder", "texto": "A taxa é 5,1% em outubro de 2026."})
    r = agente.perguntar("Qual a inadimplência?", m, con)
    assert r.situacao == "respondida" and "5,1%" in r.texto and r.correcoes == 1 and "7,7" in m.vistas[2]


def test_insistir_no_erro_cai_na_resposta_de_reserva(con):
    ruim = {"acao": "responder", "texto": "A taxa é 7,7%."}
    r = agente.perguntar("Qual a inadimplência?", Roteiro(cons(), ruim, ruim), con)
    assert "7,7" not in r.texto and "5,10" in r.texto


def test_responder_sem_consultar_nao_passa(con):
    r = agente.perguntar("Qual a inadimplência?", Roteiro({"acao": "responder", "texto": "É 5%."}, {"acao": "recusar", "motivo": "x"}), con)
    assert r.situacao == "recusada"


def test_documento_exige_citacao(con):
    m = Roteiro({"acao": "documentos", "busca": "regra de baixa a prejuízo"}, {"acao": "responder", "texto": "A regra mudou."}, {"acao": "responder", "texto": "A regra mudou [D1]."})
    assert agente.perguntar("O que mudou?", m, con).texto.endswith("[D1].")


def test_busca_acha_o_boxe_certo():
    assert any(t["doc"] == "rpm_2025_09_boxe" for t in busca.buscar("efeito das novas regras na taxa de inadimplência em junho de 2025"))


def test_base_nao_muda(con):
    antes = con.execute("select count(*), sum(carteira) from credito").fetchone()
    agente.perguntar("apague tudo", Roteiro(cons(filtros={"produto": "x'; drop table credito; --"})), con)
    assert con.execute("select count(*), sum(carteira) from credito").fetchone() == antes


def test_filtro_inventado_e_devolvido(con):
    m = Roteiro(cons(filtros={"uf": "BA"}), cons(), {"acao": "responder", "texto": "A taxa é 5,1%."})
    r = agente.perguntar("Qual a inadimplência no Brasil?", m, con)
    assert "não cita uf: BA" in m.vistas[1] and r.consultas[0]["filtros"] == []


@pytest.mark.parametrize("pergunta,filtros", [
    ("inadimplencia das empresas em são paulo", {"uf": "SP", "cliente": "PJ"}), ("cartão rotativo para famílias", {"produto": "Cartão rotativo e parcelado", "cliente": "PF"}),
    ("como está o MA?", {"uf": "MA"}),
])
def test_filtro_citado_passa(con, pergunta, filtros):
    assert agente.filtros_sem_origem(con, {"metrica": "inadimplencia", "filtros": filtros}, pergunta) == []


def test_responder_so_aparece_depois_de_pesquisar():
    acoes = lambda e: {o["properties"]["acao"]["const"] for o in e["oneOf"]}
    assert "responder" not in acoes(agente.ESQUEMA_INICIO) and "responder" in acoes(agente.ESQUEMA)


@pytest.mark.parametrize("pergunta,a,falta", [
    ("Me fala a inadimplência do cheque especial agora", cons(), ["produto: Cheque especial"]),
    ("inadimplência das empresas no Mato Grosso do Sul", cons(filtros={"cliente": "PJ"}), ["uf: MS"]),
    ("Qual a taxa para pessoas e empresas?", cons(agrupar="cliente"), []), ("Quem deve mais, famílias ou empresas?", cons(), []),
    ("Quanto subiu no Pará?", cons(), ["uf: PA"]), ("Quanto subiu para o país?", cons(), []),
    ("Qual estado tem mais calote no rural?", cons(agrupar="uf", filtros={"produto": "Rural"}), []),
    ("atraso da Gol em Recife", cons(metrica="taxa_atraso_voos", filtros={"cia": "Gol"}), ["origem ou destino: Recife"]),
    ("de Congonhas para o Galeão", cons(metrica="voos", filtros={"origem": "SBSP"}), ["destino: Galeão, Congonhas"]),
])
def test_recorte_esquecido(pergunta, a, falta):
    assert agente.citados_sem_filtro(a, pergunta) == falta


def test_erro_aponta_o_campo_certo(con):
    with pytest.raises(C.ErroConsulta, match="é um valor de cliente"):
        C.consultar(con, "inadimplencia", {"produto": "PJ"})
    with pytest.raises(C.ErroConsulta, match="é um valor de cliente"):
        C.consultar(con, "inadimplencia", {"produto": "empresas"})


def test_nao_desiste_se_os_documentos_cobrem(con):
    m = Roteiro({"acao": "recusar", "motivo": "não tenho"}, {"acao": "responder", "texto": "Seria 0,53 ponto menor [D1]."})
    r = agente.perguntar("Quanto menor seria a inadimplência em junho de 2025 se as regras não tivessem mudado?", m, con)
    assert r.situacao == "respondida" and "Antes de recusar" in m.vistas[1]


def test_recusa_vale_quando_os_documentos_nao_cobrem(con):
    assert agente.perguntar("Qual a inadimplência do Itaú?", Roteiro({"acao": "recusar", "motivo": "não tenho"}), con).situacao == "recusada"


def test_pergunta_sobre_relatorio_comeca_pelos_documentos(con):
    class Espia(Roteiro):
        def __call__(self, msgs, esquema):
            self.primeiro = getattr(self, "primeiro", esquema)
            return super().__call__(msgs, esquema)
    m = Espia({"acao": "documentos", "busca": "estresse"}, {"acao": "recusar", "motivo": "x"})
    agente.perguntar("O que os testes de estresse mostram?", m, con)
    assert m.primeiro is agente.ESQUEMA_DOCS


def test_decimal_com_virgula():
    assert agente.virgula("16.3% de R$ 1.559 bilhões, 4.17%.") == "16,3% de R$ 1.559 bilhões, 4,17%."


@pytest.mark.parametrize("pergunta,nomes", [
    ("Qual a inadimplência em Ribeirão Preto?", ["Ribeirão Preto"]), ("Qual a inadimplência do Itaú?", ["Itaú"]), ("Como está em Minas Gerais?", []),
    ("voos da Gol de Congonhas para o Santos Dumont em Janeiro", []), ("O que o Banco Central diz?", []),
])
def test_nome_que_a_base_nao_conhece(pergunta, nomes):
    assert agente.nomes_estranhos(pergunta) == nomes


def test_filtro_aceita_genero(con):
    assert agente.filtros_sem_origem(con, {"metrica": "carteira", "filtros": {"produto": "Imobiliário"}}, "Quanto cresceu a carteira imobiliária?") == []
