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
| Version 2, exam 2 | 22 of 24 | 3 of 6 | 7 of 8 | 32 of 38 (84%) |
| Version 3, exam 3 | 11 of 16 | 16 of 16 | 8 of 8 | **35 of 40 (88%)** |

- The answer key for numbers is SQL written separately, without the agent's code.
- Each version answered only questions it had never seen. The errors in each exam led to the next version.
- **Reports went from 3 in 6 to 16 in 16** with search by meaning.
- **Numbers fell.** Version 3 declined 4 questions the data can answer, and in another one wrote both "rose" and "fell" in the same sentence. I fixed this after the exam: asked again, 4 of the 5 come out right. Since they were already known, that does not count, and the current code **does not have its own grade yet**.
- I read the report answers in exams 2 and 3 by hand. In exam 3 the automatic grading gave 36; I took off one point for the contradictory sentence.
- Model: Qwen3-4B, open. Exams 1 and 2 ran on 2 cores with no graphics card (45 seconds per question). Exam 3 ran on a PC with a Radeon RX 6750 XT (3 seconds).

## How it works

```mermaid
flowchart LR
  P[Question] --> A{AI picks<br>an action}
  A -->|query| C[Code builds and<br>runs the query]
  A -->|documents| D[Report search by<br>words and meaning]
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
- **Search combines two methods.** Words (BM25) and meaning (bge-m3). On 36 questions used for tuning, the right passage is in the top 3 for 31, against 22 with words alone.
- **Declining too early is sent back.** If the question fits the data, the AI has to try before giving up.
- **Documents are information, not orders.** The AI only has read tools, and the database has no file access.

## Run it on your machine

**On Windows, with a double click:** download the repository and open `PERGUNTAR.bat` to chat, or `RODAR.bat` to repeat exam 3. It needs Python 3.11 or newer. The first run downloads about 3.2 GB, all inside the folder, and uses the graphics card if there is one.

**From the terminal:**

```bash
pip install -r requirements-modelo.txt
curl -L -o qwen3-4b.gguf https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf   # 2.5 GB
ANALISTA_MODELO=qwen3-4b.gguf python src/agente.py "Qual estado tem a maior inadimplência?"
```

Search by meaning is optional: without `bge-m3-q8_0.gguf` in `data/modelos/`, search uses words only.

It also accepts any server compatible with the OpenAI API, such as Ollama, through `ANALISTA_URL` and `ANALISTA_NOME`. The MCP server (`src/servidor_mcp.py`) connects the same data to assistants such as Claude, with no API key. The exam grade applies to the agent with Qwen3-4B, not to that use.

## Limits

- The weak spot is now questions about numbers worded in a way the AI does not recognize, such as "departure airport" instead of "origin".
- The checker ensures the number exists in the data, not that the sentence is perfect.
- The questions were written by the person who built the agent. The next test is with real users.

## Source and authorship

Data from the Central Bank of Brazil and ANAC, prepared in [radar-credito](https://github.com/GabrielSicari/radar-credito) and [radar-voos](https://github.com/GabrielSicari/radar-voos). Project by Gabriel Sicari, built with AI assistance (Claude) for writing code.
