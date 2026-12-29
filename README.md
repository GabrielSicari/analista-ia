# Analista de IA

[English version](README.en.md) | [Painel no ar](https://gabrielsicari.github.io/#pt/analista)

![Painel do projeto](docs/painel_pt.png)

Um agente que responde perguntas em português sobre crédito e voos, com números que dá para conferir. "Qual estado mais piorou no crédito rural?" vira uma consulta, uma conta feita pelo código e uma frase.

**Comece pelo notebook:** [`analista_ia.ipynb`](analista_ia.ipynb) conta o projeto etapa por etapa.

## O problema

Uma IA solta inventa números com a mesma confiança com que acerta. Aqui, **a IA entende a pergunta e escreve a frase; quem calcula é o código**. Cada número da resposta precisa existir na consulta ou no documento citado. Se não existe, a resposta volta para ser refeita.

## A prova

| | Números | Relatórios | Saber recusar | Total |
|---|---|---|---|---|
| Versão 1, prova 1 | 25 de 30 | 5 de 9 | 10 de 10 | 40 de 49 (82%) |
| Versão 2, prova 2 | 22 de 24 | 3 de 6 | 7 de 8 | **32 de 38 (84%)** |

- O gabarito dos números é SQL escrito à parte, sem usar o código do agente.
- Cada versão respondeu só a perguntas que nunca tinha visto. Os erros da prova 1 viraram a versão 2.
- Li à mão as respostas de relatórios da prova 2 e corrigi duas notas, uma para cada lado. O total não mudou.
- Depois da prova 2 corrigi mais dois defeitos. A versão atual **não fez prova nova**.
- Modelo: Qwen3-4B, aberto, em uma máquina com 2 núcleos e sem placa de vídeo.

## Como funciona

```mermaid
flowchart LR
  P[Pergunta] --> A{IA escolhe<br>uma ação}
  A -->|consultar| C[Código monta e<br>roda a consulta]
  A -->|documentos| D[Busca nos relatórios<br>do Banco Central]
  A -->|recusar| R[Diz o que falta]
  C --> A
  D --> A
  A -->|responder| V{Todo número<br>tem origem?}
  V -->|sim| F[Resposta com fonte]
  V -->|não| A
```

- **A IA nunca escreve SQL.** Ela escolhe métrica, filtro e período de uma lista fechada.
- **Antes de pesquisar, a ação "responder" nem existe.** O formato da saída impede.
- **Filtro esquecido ou inventado volta.** O código compara a consulta com a pergunta.
- **Os documentos são informação, não ordem.** A IA só tem ferramentas de leitura, e a base não tem acesso a arquivos.

## Rodar na sua máquina

```bash
pip install -r requirements-modelo.txt
curl -L -o qwen3-4b.gguf https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf   # 2,5 GB
ANALISTA_MODELO=qwen3-4b.gguf python src/agente.py "Qual estado tem a maior inadimplência?"
```

No Windows (PowerShell), a última linha vira:

```powershell
$env:ANALISTA_MODELO="qwen3-4b.gguf"; python src/agente.py "Qual estado tem a maior inadimplência?"
```

Também aceita qualquer servidor compatível com a API da OpenAI, como o Ollama, pelas variáveis `ANALISTA_URL` e `ANALISTA_NOME`.

### Usar dentro do Claude, sem chave de API

O servidor MCP liga a mesma base ao Claude no computador. Na configuração de servidores MCP locais, inclua:

```json
{"mcpServers": {"analista": {"command": "python", "args": ["CAMINHO/analista-ia/src/servidor_mcp.py"]}}}
```

A nota da prova vale para o agente com o Qwen3-4B, não para esse uso.

## Limites

- O ponto fraco são os relatórios: a busca por palavras às vezes traz o trecho errado.
- O conferidor garante que o número existe na base, não que a frase esteja perfeita. Exemplo: para "2025 contra 2026", a IA comparou só os meses de janeiro.
- As perguntas foram escritas por quem fez o agente. O próximo teste é com usuários reais.

## Fonte e autoria

Dados do Banco Central e da ANAC, preparados em [radar-credito](https://github.com/GabrielSicari/radar-credito) e [radar-voos](https://github.com/GabrielSicari/radar-voos). Projeto de Gabriel Sicari, desenvolvido com apoio de IA (Claude) na escrita do código.
