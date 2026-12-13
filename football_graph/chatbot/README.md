# Vietnam Football Graph Chatbot

Use the [integrated GraphRAG guide](../../docs/SLM_GRAPHRAG.md) to start the project on port 8000 and review all six phases. The standalone configuration below describes the base Neo4j chat flow.

A text-only question-answering app for the cleaned Neo4j dataset. It uses a small web chat interface, an OpenAI-compatible language model endpoint to interpret questions, and fixed read-only Cypher queries. Answers are rendered from graph records rather than generated freely, to avoid adding facts that are not in the database. It does not use images, vector indexes, uploaded documents, or arbitrary model-generated Cypher.

The app is scoped to dataset `vn_football_clean_20261109` and the `VNFootballClean` label in the existing Neo4j database.

The integrated interface also supports source-checked club timelines and 2–3-hop paths. See the [chatbot API and modes](../../docs/CHATBOT.md).

## Requirements

- Python 3.11+
- The cleaned football graph imported into Neo4j (`football_graph/cleaned_2026_11_09/`)
- A running Neo4j Bolt endpoint
- An OpenAI-compatible chat-completions endpoint. Ollama works locally; OpenAI-compatible hosted services can also be configured.

## Run locally with Ollama

From the repository root, install the app dependencies and pull a local model:

```powershell
python -m pip install -r football_graph/chatbot/requirements.txt
ollama pull qwen2.5:7b
```

Start Neo4j and Ollama, then set the connection settings in PowerShell. If Neo4j has authentication enabled:

```powershell
$env:NEO4J_URI = "bolt://127.0.0.1:7687"
$env:NEO4J_USER = "neo4j"
$env:NEO4J_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'Neo4j password' -AsSecureString)).Password
$env:NEO4J_DATABASE = "neo4j"
```

If Neo4j authentication is disabled, leave `NEO4J_PASSWORD` unset. Defaults target local Neo4j and Ollama:

```powershell
python -m uvicorn football_graph.chatbot.app:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/chat> to use the chatbot or <http://127.0.0.1:8000/> to explore the network. The chatbot health indicator checks the Neo4j connection. Set `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL` to use a different OpenAI-compatible endpoint.

```powershell
$env:LLM_BASE_URL = "https://api.openai.com/v1"
$env:LLM_API_KEY = "your-api-key"
$env:LLM_MODEL = "gpt-4o-mini"
```

Never commit API keys or database passwords. Requests to a hosted model send the user's question and the retrieved graph facts to that provider; use Ollama if you want to keep those prompts local.

## Retrieval behavior

- The model selects a supported query type and identifies entity names; it cannot send Cypher to Neo4j. Response text is assembled from the returned graph data.
- The backend resolves those names and executes parameterized, dataset-scoped Cypher in read transactions.
- Supported questions include entity summaries, graph connections, a person's club playing/loan history or broader career, players and coaches associated with a club, shared clubs, and shortest paths up to four edges.
- Answers include the graph facts and any available Wikipedia links/evidence statuses. Unsupported or absent facts should be reported as missing rather than inferred.
- Conversation history is held in the browser and sent with each request; it is not stored server-side.

The dataset includes records that are not fully fact-checked. Check the returned evidence status and source before relying on an answer.
