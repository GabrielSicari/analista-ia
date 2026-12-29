"""Mede so a busca, sem IA: em quantas perguntas o trecho certo aparece entre os 3 primeiros.

    ANALISTA_EMBED=caminho/do/modelo.gguf python prova/busca_dev.py

Os trechos certos foram anotados a mao, lendo os documentos. As perguntas 'vistas' ja sairam nas provas 1 e 2 e no treino.
As 'novas' foram escritas depois da prova 3 e nao repetem os fatos dela.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
import busca  # noqa: E402

VISTAS = [
    ("Por que a resolução 4.966 aumentou a inadimplência medida?", "rpm_2025_09_boxe:1:2 rpm_2025_09_boxe:2:1 comef_62:4:1 ref_2026_10:35:1 ref_2026_10:35:2"),
    ("O que o SCR.data não inclui?", "scr_metodologia:1:1"),
    ("A inadimplência teria subido mesmo sem a mudança de regra de 2025?", "rpm_2025_09_boxe:2:2 ref_2026_10:35:2 ref_2026_10:36:1 ref_2026_10:6:3 ref_2026_10:27:2 ref_2026_10:33:1 comef_62:4:1"),
    ("Quanto menor seria a inadimplência em junho de 2025 se as regras não tivessem mudado?", "rpm_2025_09_boxe:2:2"),
    ("Em doze meses, quanto a inadimplência subiu na série observada e na contrafactual?", "ref_2026_10:36:1"),
    ("De onde vêm os dados do SCR.data?", "scr_metodologia:1:1 scr_metodologia:1:2"),
    ("Como o Banco Central define carteira inadimplida no SCR.data?", "scr_metodologia:7:2 scr_metodologia:1:2"),
    ("O que os testes de estresse mostram sobre os bancos?", "ref_2026_10:7:2 ref_2026_10:47:3 ref_2026_10:5:2 ref_2025_04:42:1 comef_62:5:1"),
    ("O que é um ativo problemático?", "scr_metodologia:2:1 scr_metodologia:1:2"),
    ("O que o Comef disse sobre as baixas a prejuízo depois de janeiro de 2025?", "comef_62:4:1"),
    ("O que o Relatório de Estabilidade Financeira fala sobre comprometimento de renda das famílias?", "ref_2026_10:6:3 ref_2026_10:26:5 ref_2025_04:22:2 ref_2025_04:32:2 ref_2025_04:23:1 ref_2026_10:32:2"),
    ("Quanto tempo as instituições esperavam para dar baixa a prejuízo antes de 2025?", "rpm_2025_09_boxe:1:2 rpm_2025_09_boxe:2:1 ref_2026_10:35:2"),
    ("O que mudou na contabilidade dos bancos com a Resolução 4.966?", "rpm_2025_09_boxe:1:2 rpm_2025_09_boxe:2:1 ref_2026_10:35:1 ref_2025_04:38:5"),
    ("Como o SCR.data trata recortes com poucas operações?", "scr_metodologia:1:1 scr_metodologia:7:1"),
    ("A capitalização dos bancos é suficiente segundo o relatório de outubro de 2026?", "ref_2026_10:42:3 ref_2026_10:47:3 ref_2026_10:7:1 ref_2026_10:7:2 ref_2026_10:5:2"),
    ("O que o Banco Central diz sobre o risco no crédito rural?", "ref_2025_04:6:1 ref_2025_04:9:2 ref_2025_04:23:2 ref_2025_04:32:1 comef_62:5:1 ref_2026_10:7:1"),
    ("O que é carteira ativa na metodologia do SCR.data?", "scr_metodologia:1:2"),
]
NOVAS = [
    ("O que conta como reestruturação de dívida para o Banco Central?", "scr_metodologia:2:1"),
    ("Quando o setor da empresa aparece só pela seção do CNAE no SCR.data?", "scr_metodologia:6:2"),
    ("Que tamanho um banco precisa ter para ser do segmento S1?", "scr_metodologia:4:4"),
    ("As cooperativas de crédito ficam em qual tipo de consolidado bancário?", "scr_metodologia:4:3"),
    ("De onde o SCR.data tira a profissão das pessoas?", "scr_metodologia:3:2"),
    ("Em que situação um banco pode tirar uma dívida do balanço pelas regras novas?", "rpm_2025_09_boxe:2:1"),
    ("Qual é a maior ameaça externa para a economia no relatório de outubro de 2026?", "ref_2026_10:5:1"),
    ("Os juros do Crédito do Trabalhador são maiores que os do consignado privado antigo?", "ref_2026_10:68:1"),
    ("O mercado de plataformas de investimento é concentrado em quantas distribuidoras?", "ref_2026_10:20:1"),
    ("O banco pode aumentar meu limite de crédito sem eu autorizar?", "ref_2026_10:79:3"),
    ("Que falhas os criminosos exploram para invadir os bancos?", "ref_2026_10:90:1"),
    ("O que é risco de step-in nos fundos?", "ref_2026_10:54:1"),
    ("Por que os bancos digitais tiveram de guardar mais dinheiro para perdas?", "ref_2026_10:41:3"),
    ("Quanto foi movimentado em Pix iniciado pelo Open Finance no fim de 2024?", "ref_2025_04:80:3"),
    ("Por que as LCIs e LCAs ficaram mais atraentes para os investidores?", "ref_2025_04:17:1"),
    ("Por que os imóveis comerciais dos Estados Unidos preocupam?", "ref_2025_04:14:3 ref_2026_10:14:2"),
    ("Que ferramentas os bancos usam para avaliar o risco do clima?", "ref_2025_04:62:2"),
    ("Que fatia do lucro os bancos guardaram no segundo semestre de 2024?", "ref_2025_04:40:2"),
    ("Se um banco quebrar, quanto isso contamina os outros?", "ref_2026_10:52:1 ref_2026_10:114:2"),
]


def medir(ordenar, k: int = 3) -> dict:
    """ordenar(pergunta) devolve ids do melhor para o pior."""
    r = {}
    for nome, conj in (("vistas", VISTAS), ("novas", NOVAS)):
        r[nome] = [bool(set(ordenar(p)[:k]) & set(certos.split())) for p, certos in conj]
    return r


if __name__ == "__main__":
    modos = ["bm25"] + (["significado", "combinada"] if busca.tem_significado() else [])
    res = {m: medir(lambda p, m=m: [t["id"] for t in busca.buscar(p, 3, modo=m)]) for m in modos}
    for m, r in res.items():
        print(f"{m:12} vistas {sum(r['vistas'])}/{len(VISTAS)}  novas {sum(r['novas'])}/{len(NOVAS)}  total {sum(r['vistas']) + sum(r['novas'])}/{len(VISTAS) + len(NOVAS)}")
    for nome, conj in (("vistas", VISTAS), ("novas", NOVAS)):
        for i, (p, _) in enumerate(conj):
            print(" ".join("x" if res[m][nome][i] else "." for m in modos), "|", p)
