import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mcp import Client  # noqa: E402

import servidor_mcp  # noqa: E402


def chamar(nome, args):
    async def ir():
        async with Client(servidor_mcp.servidor) as c:
            return await c.call_tool(nome, args)
    return asyncio.run(ir())


def test_consulta_pelo_protocolo():
    r = chamar("consultar", {"metrica": "inadimplencia", "periodo": "2026-10"})
    assert "5.10" in str(r.content) and "sql" not in str(r.content)


def test_erro_volta_como_mensagem():
    assert "só há dados" in str(chamar("consultar", {"metrica": "inadimplencia", "periodo": "2030-01"}).content)


def test_documento_traz_pagina_e_link():
    t = str(chamar("documentos", {"pergunta": "efeito das novas regras na inadimplência"}).content)
    assert "pagina" in t and "bcb.gov.br" in t
