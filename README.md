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
| Versão 2, prova 2 | 22 de 24 | 3 de 6 | 7 de 8 | 32 de 38 (84%) |
| Versão 3, prova 3 | 11 de 16 | 16 de 16 | 8 de 8 | **35 de 40 (88%)** |

- O gabarito dos números é SQL escrito à parte, sem usar o código do agente.
- Cada versão respondeu só a perguntas que nunca tinha visto. Os erros de uma prova viram a versão seguinte.
- **Os relatórios foram de 3 em 6 para 16 em 16** com a busca por significado.
- **Os números caíram.** A versão 3 recusou 4 perguntas que a base responde, e em outra escreveu "subiu" e "caiu" na mesma frase. Corrigi depois da prova: refeitas, 4 das 5 saem certas. Como já eram conhecidas, isso não conta, e o código atual **ainda não tem nota própria**.
- Li à mão as respostas de relatórios das provas 2 e 3. Na prova 3, a correção automática deu 36; tirei um ponto pela frase contraditória.
- Modelo: Qwen3-4B, aberto. As provas 1 e 2 rodaram em 2 núcleos, sem placa de vídeo (45 segundos por pergunta). A prova 3 rodou em um PC com Radeon RX 6750 XT (3 segundos).

## Como funciona

```mermaid
flowchart LR
  P[Pergunta] --> A{IA escolhe<br>uma ação}
  A -->|consultar| C[Código monta e<br>roda a consulta]
  A -->|documentos| D[Busca nos relatórios<br>por palavra e significado]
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
- **A busca junta dois métodos.** Palavras (BM25) e significado (bge-m3). Em 36 perguntas usadas no ajuste, o trecho certo fica entre os 3 primeiros em 31, contra 22 só com palavras.
- **Recusar cedo também volta.** Se a pergunta cabe na base, a IA precisa tentar antes de desistir.
- **Os documentos são informação, não ordem.** A IA só tem ferramentas de leitura, e a base não tem acesso a arquivos.

## Rodar na sua máquina

**No Windows, com dois cliques:** baixe o repositório e abra `PERGUNTAR.bat` para conversar, ou `RODAR.bat` para repetir a prova 3. Precisa do Python 3.11 ou mais novo. Na primeira vez baixa uns 3,2 GB, tudo dentro da pasta, e usa a placa de vídeo se houver.

**Pelo terminal:**

```bash
pip install -r requirements-modelo.txt
curl -L -o qwen3-4b.gguf https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf   # 2,5 GB
ANALISTA_MODELO=qwen3-4b.gguf python src/agente.py "Qual estado tem a maior inadimplência?"
```

No Windows (PowerShell), a última linha vira:

```powershell
$env:ANALISTA_MODELO="qwen3-4b.gguf"; python src/agente.py "Qual estado tem a maior inadimplência?"
```

A busca por significado é opcional: sem o arquivo `bge-m3-q8_0.gguf` em `data/modelos/`, a busca usa só palavras.

Também aceita qualquer servidor compatível com a API da OpenAI, como o Ollama, pelas variáveis `ANALISTA_URL` e `ANALISTA_NOME`.

### Usar dentro do Claude, sem chave de API

O servidor MCP liga a mesma base ao Claude no computador. Na configuração de servidores MCP locais, inclua:

```json
{"mcpServers": {"analista": {"command": "python", "args": ["CAMINHO/analista-ia/src/servidor_mcp.py"]}}}
```

A nota da prova vale para o agente com o Qwen3-4B, não para esse uso.

## Limites

- O ponto fraco agora são perguntas sobre números feitas de um jeito que a IA não reconhece, como "aeroporto de partida" em vez de "origem".
- O conferidor garante que o número existe na base, não que a frase esteja perfeita.
- As perguntas foram escritas por quem fez o agente. O próximo teste é com usuários reais.

## Fonte e autoria

Dados do Banco Central e da ANAC, preparados em [radar-credito](https://github.com/GabrielSicari/radar-credito) e [radar-voos](https://github.com/GabrielSicari/radar-voos). Projeto de Gabriel Sicari, desenvolvido com apoio de IA (Claude) na escrita do código.
