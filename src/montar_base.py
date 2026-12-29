"""Monta a base enxuta do agente, a partir dos dois projetos de dados e dos PDFs do Banco Central.

So quem quer atualizar a base precisa rodar isto. O resultado (pasta base/) ja vem no repositorio.
Uso: python src/montar_base.py CAMINHO/radar.duckdb CAMINHO/voos.duckdb
"""
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[1]
DOCS = {
    "ref_2026_10": ("Relatório de Estabilidade Financeira, outubro de 2026", "https://www.bcb.gov.br/content/publicacoes/ref/202610/RELESTAB202610-refPub.pdf"),
    "ref_2025_04": ("Relatório de Estabilidade Financeira, abril de 2025", "https://www.bcb.gov.br/content/publicacoes/ref/202504/RELESTAB202504-refPub.pdf"),
    "comef_62": ("Ata da 62ª reunião do Comef, agosto de 2025", "https://www.bcb.gov.br/content/publicacoes/atascomef/202508/Ata_62_Comef_pt.pdf"),
    "rpm_2025_09_boxe": ("Relatório de Política Monetária, setembro de 2025, boxe sobre inadimplência", "https://www.bcb.gov.br/content/ri/relatorioinflacao/202509/rpm202509b6p.pdf"),
    "scr_metodologia": ("Metodologia do SCR.data", "https://www.bcb.gov.br/content/estabilidadefinanceira/scr/scr.data/scr_data_metodologia.pdf"),
}


def dados(radar: str, voos: str) -> None:
    c = duckdb.connect()
    c.execute(f"attach '{radar}' as r (read_only); attach '{voos}' as v (read_only)")
    c.execute(f"""copy (select strftime(mes, '%Y-%m') as mes, uf, cliente, produto, sum(carteira_ativa)::double as carteira,
                     sum(carteira_inadimplente)::double as inadimplente, sum(vencido_15_90)::double as atraso
              from r.fct_carteira group by all order by all) to '{RAIZ}/base/credito.parquet' (format parquet, compression zstd)""")
    c.execute(f"""copy (select strftime(partida_prevista, '%Y-%m') as mes, cia, origem, destino,
                     case when hour(partida_prevista) < 6 then 'madrugada' when hour(partida_prevista) < 12 then 'manhã'
                          when hour(partida_prevista) < 18 then 'tarde' else 'noite' end as turno,
                     count(*) as voos, sum(atrasou) as atrasados, sum(atraso_chegada) as minutos
              from v.voos where partida_prevista < '2026-11-01' group by all order by all) to '{RAIZ}/base/voos.parquet' (format parquet, compression zstd)""")


def limpar(pagina: str) -> list[str]:
    """Junta linhas quebradas e descarta rotulos de grafico, que viram ruido na busca."""
    blocos = []
    for b in re.split(r"\n\s*\n", pagina):
        b = re.sub(r"-\n(?=[a-zà-ú])", "", b.strip())
        b = re.sub(r"\s+", " ", b)
        letras = sum(x.isalpha() for x in b)
        if len(b) >= 60 and letras / len(b) > 0.7 and len(b.split()) >= 10:
            blocos.append(b)
    return blocos


def documentos() -> int:
    n = 0
    with open(RAIZ / "base/trechos.jsonl", "w") as f:
        for cod, (titulo, url) in DOCS.items():
            texto = subprocess.run(["pdftotext", str(RAIZ / f"data/pdf/{cod}.pdf"), "-"], capture_output=True, text=True, check=True).stdout
            for pag, pagina in enumerate(texto.split("\f"), 1):
                atual, i = "", 0
                for b in limpar(unicodedata.normalize("NFC", pagina)) + [None]:
                    # Trechos de ate ~900 caracteres, sem cortar paragrafo.
                    if atual and (b is None or len(atual) + len(b) > 900):
                        i += 1
                        n += 1
                        f.write(json.dumps({"id": f"{cod}:{pag}:{i}", "doc": cod, "titulo": titulo, "pagina": pag, "url": f"{url}#page={pag}", "texto": atual}, ensure_ascii=False) + "\n")
                        atual = ""
                    if b:
                        atual = (atual + " " + b).strip()
    return n


if __name__ == "__main__":
    (RAIZ / "base").mkdir(exist_ok=True)
    dados(*sys.argv[1:3])
    print("trechos:", documentos())
