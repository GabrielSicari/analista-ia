# AI analyst

[Versão em português](README.md) | [Live dashboard](https://gabrielsicari.github.io/#en/analista)

![Project dashboard](docs/painel_en.png)

An agent that answers questions in Portuguese about credit and flights, with numbers you can check. "Which state got worse in rural credit?" becomes a query, a calculation done by the code and a sentence.

**Start with the notebook:** [`analista_ia.ipynb`](analista_ia.ipynb) tells the project step by step (in Portuguese).

## The problem

An unrestricted AI makes up numbers with the same confidence it has when it is right. Here, **the AI understands the question and writes the sentence; the code does the math**. Every number in the answer must exist in the query or in the cited document. If it does not, the answer goes back to be redone.

## The exam

| | Numbers | Reports | Knowing when to decline | Total |
|---|---|---|---|---|
| Version 1, exam 1 | 25 of 30 | 5 of 9 | 10 of 10 | 40 of 49 (82%) |
| Version 2, exam 2 | 22 of 24 | 3 of 6 | 7 of 8 | **32 of 38 (84%)** |

- The answer key for numbers is SQL written separately, without the agent's code.
- Each version answered only questions it had never seen. The errors in exam 1 led to version 2.
- I read the report answers in exam 2 by hand and corrected two grades, one in each direction. The total did not change.
- After exam 2 I fixed two more defects. The current version **has not taken a new exam**.
- Model: Qwen3-4B, open, on a machine with 2 cores and no graphics card.

## How it works

```mermaid
flowchart LR
  P[Question] --> A{AI picks<br>an action}
  A -->|query| C[Code builds and<br>runs the query]
  A -->|documents| D[Search in Central<br>Bank reports]
  A -->|decline| R[Says what is missing]
  C --> A
  D --> A
  A -->|answer| V{Does every number<br>have a source?}
  V -->|yes| F[Answer with source]
  V -->|no| A
```

- **The AI never writes SQL.** It picks metric, filter and period from a closed list.
- **Before it searches, the "answer" action does not exist.** The output format prevents it.
- **A forgotten or invented filter is sent back.** The code compares the query with the question.
- **Documents are information, not orders.** The AI only has read tools, and the database has no file access.

## Run it on your machine

```bash
pip install -r requirements-modelo.txt
curl -L -o qwen3-4b.gguf https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf   # 2.5 GB
ANALISTA_MODELO=qwen3-4b.gguf python src/agente.py "Qual estado tem a maior inadimplência?"
```

It also accepts any server compatible with the OpenAI API, such as Ollama, through `ANALISTA_URL` and `ANALISTA_NOME`. The MCP server (`src/servidor_mcp.py`) connects the same data to assistants such as Claude, with no API key. The exam grade applies to the agent with Qwen3-4B, not to that use.

## Limits

- Reports are the weak spot: word-based search sometimes brings the wrong passage.
- The checker ensures the number exists in the data, not that the sentence is perfect. For "2025 against 2026", for example, the AI compared only the two Januaries.
- The questions were written by the person who built the agent. The next test is with real users.

## Source and authorship

Data from the Central Bank of Brazil and ANAC, prepared in [radar-credito](https://github.com/GabrielSicari/radar-credito) and [radar-voos](https://github.com/GabrielSicari/radar-voos). Project by Gabriel Sicari, built with AI assistance (Claude) for writing code.
