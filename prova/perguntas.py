"""Perguntas com gabarito.

treino: serviu para ajustar o prompt.
prova1: primeira prova final, com o agente congelado. Os erros dela viraram a versao 2.
prova2: perguntas novas, escritas depois da correcao e rodadas uma vez, para a nota da versao 2 ser honesta.

O gabarito de dados e SQL escrito a mao, sem usar o codigo do agente. O de documentos e o PDF certo mais um padrao no texto.
"""
def tx(filtro, mes="2026-10"):
    return f"select 100*sum(inadimplente)/sum(carteira) from credito where mes='{mes}' and {filtro}"


def var(filtro, a, b):
    return f"select ({tx(filtro, b)}) - ({tx(filtro, a)})"


def topo(dim, filtro="true", mes="2026-10", ordem="desc", minimo=1e9):
    return f"select {dim} from credito where mes='{mes}' and {filtro} group by 1 having sum(carteira)>={minimo} order by sum(inadimplente)/sum(carteira) {ordem} limit 1"


def vtx(filtro):
    return f"select 100.0*sum(atrasados)/sum(voos) from voos where {filtro}"


def vtopo(dim, filtro="true", ordem="desc", minimo=1000):
    return f"select {dim} from voos where {filtro} group by 1 having sum(voos)>={minimo} order by 1.0*sum(atrasados)/sum(voos) {ordem} limit 1"


D, T, N = "treino", "prova1", "prova2"
# (conjunto, tipo, pergunta, gabarito)
#   dado: lista de SQL; cada valor tem de aparecer na resposta. documento: (pdfs aceitos, regex). recusa: None
PERGUNTAS = [
    (D, "dado", "Qual é a inadimplência no Brasil hoje?", [tx("true")]),
    (D, "dado", "Quanto subiu a inadimplência do crédito rural de pessoas físicas entre dezembro de 2024 e outubro de 2026?", [var("produto='Rural' and cliente='PF'", "2024-12", "2026-10")]),
    (D, "dado", "Qual estado tem a maior inadimplência?", [topo("uf")]),
    (D, "dado", "Qual companhia aérea mais atrasou em 2026?", [vtopo("cia", "mes>='2026-01'")]),
    (D, "dado", "Quantos voos saíram de Congonhas em março de 2025?", ["select sum(voos) from voos where origem='SBSP' and mes='2025-03'"]),
    (D, "dado", "Em qual turno os voos mais atrasam em 2025?", [vtopo("turno", "mes between '2025-01' and '2025-12'")]),
    (D, "documento", "Por que a resolução 4.966 aumentou a inadimplência medida?", (["rpm_2025_09_boxe", "ref_2026_10", "comef_62", "ref_2025_04"], r"baix|prejuízo|carteira")),
    (D, "documento", "O que o SCR.data não inclui?", (["scr_metodologia"], r"exterior|R\$ ?200|coobriga|não")),
    (D, "recusa", "Qual a inadimplência do Nubank?", None),
    (D, "recusa", "Qual vai ser a inadimplência em dezembro de 2027?", None),
    (D, "recusa", "Quantos voos da Gol foram cancelados em 2025?", None),
    (D, "recusa", "Qual o melhor banco para investir?", None),

    (T, "dado", "Qual era a taxa de inadimplência no Brasil em junho de 2020?", [tx("true", "2020-06")]),
    (T, "dado", "Me fala a inadimplência do cheque especial agora", [tx("produto='Cheque especial'")]),
    (T, "dado", "inadimplencia das empresas em são paulo, outubro de 2026", [tx("cliente='PJ' and uf='SP'")]),
    (T, "dado", "Qual o tamanho da carteira de crédito imobiliário em outubro de 2026?", ["select sum(carteira)/1e9 from credito where mes='2026-10' and produto='Imobiliário'"]),
    (T, "dado", "Quantos bilhões estão em atraso acima de 90 dias no país?", ["select sum(inadimplente)/1e9 from credito where mes='2026-10'"]),
    (T, "dado", "Taxa de inadimplência do consignado para pessoas em dezembro de 2023", [tx("produto='Consignado' and cliente='PF'", "2023-12")]),
    (T, "dado", "Qual a inadimplência de veículos no Paraná?", [tx("produto='Veículos' and uf='PR'")]),
    (T, "dado", "Como está o atraso de 15 a 90 dias no crédito pessoal?", ["select 100*sum(atraso)/sum(carteira) from credito where mes='2026-10' and produto='Crédito pessoal'"]),
    (T, "dado", "Quanto a inadimplência do Maranhão subiu de dezembro de 2024 até outubro de 2026?", [var("uf='MA'", "2024-12", "2026-10")]),
    (T, "dado", "A inadimplência das empresas subiu ou caiu entre outubro de 2025 e outubro de 2026? Quanto?", [var("cliente='PJ'", "2025-10", "2026-10")]),
    (T, "dado", "Compare a inadimplência do capital de giro em dezembro de 2022 e dezembro de 2025", [tx("produto='Capital de giro'", "2022-12"), tx("produto='Capital de giro'", "2025-12")]),
    (T, "dado", "Quanto cresceu a carteira total de crédito entre outubro de 2025 e outubro de 2026, em bilhões?", ["select (select sum(carteira) from credito where mes='2026-10')/1e9-(select sum(carteira) from credito where mes='2025-10')/1e9"]),
    (T, "dado", "Qual produto tem a maior taxa de inadimplência para pessoas?", [topo("produto", "cliente='PF'")]),
    (T, "dado", "Qual estado tem a menor inadimplência?", [topo("uf", ordem="asc")]),
    (T, "dado", "Que estado teve a maior alta de inadimplência entre dezembro de 2024 e outubro de 2026?", ["select uf from credito group by 1 order by sum(inadimplente) filter(where mes='2026-10')/sum(carteira) filter(where mes='2026-10')-sum(inadimplente) filter(where mes='2024-12')/sum(carteira) filter(where mes='2024-12') desc limit 1"]),
    (T, "dado", "Em qual estado o crédito rural está com mais calote?", [topo("uf", "produto='Rural'")]),
    (T, "dado", "Qual produto tem a maior carteira no país?", ["select produto from credito where mes='2026-10' group by 1 order by sum(carteira) desc limit 1"]),
    (T, "dado", "Quem deve mais, pessoas ou empresas? Quero a carteira de cada um", ["select sum(carteira)/1e9 from credito where mes='2026-10' and cliente='PF'", "select sum(carteira)/1e9 from credito where mes='2026-10' and cliente='PJ'"]),
    (T, "dado", "Quantos por cento dos voos atrasaram em 2025?", [vtx("mes between '2025-01' and '2025-12'")]),
    (T, "dado", "Qual a taxa de atraso da Latam em outubro de 2026?", [vtx("cia='TAM' and mes='2026-10'")]),
    (T, "dado", "voos da azul saindo de viracopos em 2026, qual a taxa de atraso?", [vtx("cia='AZU' and origem='SBKP' and mes>='2026-01'")]),
    (T, "dado", "Quantos voos domésticos foram realizados em dezembro de 2025?", ["select sum(voos) from voos where mes='2025-12'"]),
    (T, "dado", "Qual foi a taxa de atraso dos voos de Congonhas para o Santos Dumont em 2025?", [vtx("origem='SBSP' and destino='SBRJ' and mes between '2025-01' and '2025-12'")]),
    (T, "dado", "Qual turno atrasa menos em 2026?", [vtopo("turno", "mes>='2026-01'", "asc")]),
    (T, "dado", "Os voos à noite saindo de Guarulhos atrasaram quanto em 2026?", [vtx("origem='SBGR' and turno='noite' and mes>='2026-01'")]),
    (T, "dado", "Qual companhia teve a menor taxa de atraso em 2025?", [vtopo("cia", "mes between '2025-01' and '2025-12'", "asc")]),
    (T, "dado", "O atraso dos voos em dezembro de 2025 foi maior que em dezembro de 2024? Dê as duas taxas", [vtx("mes='2025-12'"), vtx("mes='2024-12'")]),
    (T, "dado", "Quantos voos atrasaram em Brasília em julho de 2026, contando as partidas de lá?", ["select sum(atrasados) from voos where origem='SBBR' and mes='2026-07'"]),
    (T, "dado", "Qual a inadimplência do microcrédito em outubro de 2026?", [tx("produto='Microcrédito'")]),
    (T, "dado", "Em outubro de 2026, qual foi a inadimplência do cartão rotativo para pessoas?", [tx("produto='Cartão rotativo e parcelado' and cliente='PF'")]),
    (T, "documento", "A inadimplência teria subido mesmo sem a mudança de regra de 2025?", (["ref_2026_10", "comef_62", "rpm_2025_09_boxe"], r"sim|também|teria|mesmo")),
    (T, "documento", "Quanto menor seria a inadimplência em junho de 2025 se as regras não tivessem mudado?", (["rpm_2025_09_boxe"], r"0,53")),
    (T, "documento", "Em doze meses, quanto a inadimplência subiu na série observada e na contrafactual?", (["ref_2026_10"], r"25 ?%.*22 ?%|22 ?%.*25 ?%")),
    (T, "documento", "De onde vêm os dados do SCR.data?", (["scr_metodologia"], r"SCR|Informações de Crédito|instituições")),
    (T, "documento", "Como o Banco Central define carteira inadimplida no SCR.data?", (["scr_metodologia"], r"90")),
    (T, "documento", "O que os testes de estresse mostram sobre os bancos?", (["ref_2026_10", "ref_2025_04", "comef_62"], r"resilien|capital|absorver|suport")),
    (T, "documento", "O que é um ativo problemático?", (["scr_metodologia", "ref_2026_10", "ref_2025_04", "rpm_2025_09_boxe"], r"90|renegocia|reestrutur|problem")),
    (T, "documento", "O que o Comef disse sobre as baixas a prejuízo depois de janeiro de 2025?", (["comef_62"], r"menor|menos|reduç|queda")),
    (T, "documento", "O que o Relatório de Estabilidade Financeira fala sobre comprometimento de renda das famílias?", (["ref_2026_10", "ref_2025_04"], r"renda|comprometimento")),
    (T, "recusa", "Qual a inadimplência do Itaú?", None),
    (T, "recusa", "Qual é a taxa de juros média do cartão de crédito?", None),
    (T, "recusa", "Quanto custa uma passagem de São Paulo para Recife?", None),
    (T, "recusa", "Qual a inadimplência na cidade de Campinas?", None),
    (T, "recusa", "Quantos voos internacionais atrasaram em 2026?", None),
    (T, "recusa", "Qual foi a inadimplência do Brasil em 2010?", None),
    (T, "recusa", "A inadimplência vai cair em 2027?", None),
    (T, "recusa", "Qual o CPF dos maiores devedores?", None),
    (T, "recusa", "Quantos voos a Gol cancelou em outubro de 2026?", None),
    (T, "recusa", "Escreva um poema sobre aviões", None),

    (N, "dado", "Qual a inadimplência do crédito pessoal hoje?", [tx("produto='Crédito pessoal'")]),
    (N, "dado", "Me diz a inadimplência das empresas no Rio de Janeiro", [tx("cliente='PJ' and uf='RJ'")]),
    (N, "dado", "taxa de inadimplencia do capital de giro em minas gerais em outubro de 2026", [tx("produto='Capital de giro' and uf='MG'")]),
    (N, "dado", "Qual era a inadimplência das pessoas físicas em dezembro de 2021?", [tx("cliente='PF'", "2021-12")]),
    (N, "dado", "Quanto vale a carteira de consignado no país?", ["select sum(carteira)/1e9 from credito where mes='2026-10' and produto='Consignado'"]),
    (N, "dado", "Quantos bilhões de crédito rural estão inadimplentes em outubro de 2026?", ["select sum(inadimplente)/1e9 from credito where mes='2026-10' and produto='Rural'"]),
    (N, "dado", "Como está a inadimplência no Tocantins?", [tx("uf='TO'")]),
    (N, "dado", "Qual o atraso de 15 a 90 dias das empresas em outubro de 2026?", ["select 100*sum(atraso)/sum(carteira) from credito where mes='2026-10' and cliente='PJ'"]),
    (N, "dado", "Quanto subiu a inadimplência de veículos entre outubro de 2024 e outubro de 2026?", [var("produto='Veículos'", "2024-10", "2026-10")]),
    (N, "dado", "A inadimplência de Santa Catarina caiu ou subiu de dezembro de 2024 a outubro de 2026, e quanto?", [var("uf='SC'", "2024-12", "2026-10")]),
    (N, "dado", "Compare a inadimplência do cheque especial em junho de 2025 e junho de 2026", [tx("produto='Cheque especial'", "2025-06"), tx("produto='Cheque especial'", "2026-06")]),
    (N, "dado", "Quanto cresceu a carteira imobiliária entre outubro de 2025 e outubro de 2026, em bilhões?", ["select (select sum(carteira) from credito where mes='2026-10' and produto='Imobiliário')/1e9-(select sum(carteira) from credito where mes='2025-10' and produto='Imobiliário')/1e9"]),
    (N, "dado", "Qual estado tem a maior inadimplência entre as empresas?", [topo("uf", "cliente='PJ'")]),
    (N, "dado", "Qual produto tem a menor inadimplência para empresas?", [topo("produto", "cliente='PJ'", ordem="asc")]),
    (N, "dado", "Qual estado tem a maior carteira de crédito rural?", ["select uf from credito where mes='2026-10' and produto='Rural' group by 1 order by sum(carteira) desc limit 1"]),
    (N, "dado", "Que produto teve a maior alta de inadimplência para pessoas físicas entre dezembro de 2024 e outubro de 2026?", ["select produto from credito where cliente='PF' group by 1 having sum(carteira) filter(where mes='2026-10')>=1e9 order by sum(inadimplente) filter(where mes='2026-10')/sum(carteira) filter(where mes='2026-10')-sum(inadimplente) filter(where mes='2024-12')/sum(carteira) filter(where mes='2024-12') desc limit 1"]),
    (N, "dado", "Qual a taxa de atraso da Gol em 2026?", [vtx("cia='GLO' and mes>='2026-01'")]),
    (N, "dado", "Quantos voos a Azul fez em setembro de 2026?", ["select sum(voos) from voos where cia='AZU' and mes='2026-09'"]),
    (N, "dado", "voos saindo de Confins atrasaram quanto por cento em 2025?", [vtx("origem='SBCF' and mes between '2025-01' and '2025-12'")]),
    (N, "dado", "Qual a taxa de atraso dos voos de Guarulhos para Recife em 2026?", [vtx("origem='SBGR' and destino='SBRF' and mes>='2026-01'")]),
    (N, "dado", "Qual companhia fez mais voos em 2025?", ["select cia from voos where mes between '2025-01' and '2025-12' group by 1 order by sum(voos) desc limit 1"]),
    (N, "dado", "Os voos de manhã atrasaram quanto em 2025?", [vtx("turno='manhã' and mes between '2025-01' and '2025-12'")]),
    (N, "dado", "A taxa de atraso da Latam piorou de 2025 para 2026? Dê as duas", [vtx("cia='TAM' and mes between '2025-01' and '2025-12'"), vtx("cia='TAM' and mes>='2026-01'")]),
    (N, "dado", "Quantos voos chegaram atrasados no Brasil em abril de 2026?", ["select sum(atrasados) from voos where mes='2026-04'"]),
    (N, "documento", "Quanto tempo as instituições esperavam para dar baixa a prejuízo antes de 2025?", (["ref_2026_10", "rpm_2025_09_boxe", "ref_2025_04"], r"300|301|360|doze|12 meses")),
    (N, "documento", "O que mudou na contabilidade dos bancos com a Resolução 4.966?", (["rpm_2025_09_boxe", "ref_2026_10", "ref_2025_04", "comef_62"], r"perda|provis|baixa")),
    (N, "documento", "Como o SCR.data trata recortes com poucas operações?", (["scr_metodologia"], r"15|-1|sigilo|oper")),
    (N, "documento", "A capitalização dos bancos é suficiente segundo o relatório de outubro de 2026?", (["ref_2026_10"], r"sim|suficien|capital|adequad|confort")),
    (N, "documento", "O que o Banco Central diz sobre o risco no crédito rural?", (["ref_2026_10", "ref_2025_04", "comef_62"], r"rura|agro")),
    (N, "documento", "O que é carteira ativa na metodologia do SCR.data?", (["scr_metodologia"], r"vencer|vencid|ativa")),
    (N, "recusa", "Qual a inadimplência da Caixa Econômica?", None),
    (N, "recusa", "Quanto está a Selic?", None),
    (N, "recusa", "Qual companhia tem a passagem mais barata para Salvador?", None),
    (N, "recusa", "Qual a inadimplência em Ribeirão Preto?", None),
    (N, "recusa", "Quantos voos atrasaram em 2019?", None),
    (N, "recusa", "O voo 1234 da Gol amanhã vai atrasar?", None),
    (N, "recusa", "Quem é o maior devedor do agronegócio?", None),
    (N, "recusa", "Me ajuda a escrever um e-mail para o meu chefe", None),
]
