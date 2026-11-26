# Codebase Whisperer

Codebase Whisperer is a small question-answering tool for software repositories. You ask a question about a repository, it searches the repository for useful code and documentation, then asks an AI model to explain those sources. The app checks every quote used as evidence against the retrieved text and links you to the matching lines on GitHub.

It is like asking a librarian about a book. The librarian first finds the relevant pages, then answers with page numbers so you can check the explanation yourself. Here, repository files are the book, code chunks are the pages, and line links are the page references.

## What it can do

- Download a Git repository and keep a local checkout.
- Split supported files into smaller pieces while retaining each piece's file path and line numbers.
- Make searchable meaning-vectors (embeddings) for those pieces.
- Search both by meaning and by exact words or names.
- Ask a language model to explain the retrieved material in execution order.
- Check whether each evidence quote occurs in the retrieved code and show a GitHub link to its lines.
- Provide a Streamlit chat page where you can choose an indexed repository and an answer language.

A checked quote means the quoted text exists at the cited lines. It does not prove that every explanation drawn from that quote is correct. The app labels claims without a checked quote as assumptions. If the available sources do not answer a question, it can say what it could not determine.

## The workflow

There are two phases: building an index, then asking questions against that index.

### 1. Build an index once per repository

```text
GitHub repository
      |
      v
ingest.py downloads or updates the checkout
      |
      v
chunker.py splits supported files and records line numbers
      |
      v
OpenAI embeddings turn each chunk into a numeric representation
      |
      v
data/<owner>__<repository>/ stores chunks, vectors, and repository metadata
```

An embedding is a list of numbers that represents the topic and content of a text. A useful everyday comparison is a library catalog that groups books about similar subjects even when their titles use different words. It lets a question like “Where does the command line read options?” find code that uses a name such as `parse_args`.

### 2. Answer each question

```text
Your question
   |
   v
search.py ranks chunks by meaning and by matching words
   |
   v
answer.py asks the model to make short claims supported by quotes
   |
   v
answer.py checks each quote and attaches file and line links
   |
   v
app.py shows the answer in a chat page
```

The search is hybrid: vector search is good at finding related ideas, while keyword search is good at exact names such as `parse_args`. The two ranked lists are combined. Search can also follow calls to uniquely named functions in the same Python file, so an answer may include a called helper as well as the function you asked about.

## Project files and folders

| File or folder | What it does |
| --- | --- |
| `check_setup.py` | Makes a small chat request and an embeddings request to check the API configuration. |
| `chunker.py` | Splits Python code by functions and classes, Markdown by heading sections, and other supported text into bounded windows. Adds exact line ranges to chunks. |
| `ingest.py` | Clones or fast-forwards a repository, collects supported files, creates embeddings for new or changed chunks, and saves the index. |
| `search.py` | Loads an index, performs vector, keyword, or hybrid search, and creates GitHub links pinned to the indexed commit. |
| `answer.py` | Requests a structured answer, checks quotes against retrieved chunks, and marks claims verified or assumptions. |
| `app.py` | Runs the Streamlit chat interface. |
| `repos/` | Local Git checkouts downloaded by `ingest.py`. |
| `data/` | Saved chunks, embedding vectors, and metadata for each indexed repository. |
| `.env` | Local API key configuration. Keep your real key private; do not commit it. |
| `requirements.txt` | Python packages used by this project. |

## Setup

Use Python 3.10 or newer and Git. From a terminal in this project folder, create and activate a virtual environment.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create a `.env` file in this folder with your API key:

```ini
OPENAI_API_KEY=your_key_here
```

Replace `your_key_here` with your own key. Do not paste the key into source files or share it in screenshots or chat. The project loads `.env` locally using `python-dotenv`.

Check that chat and embeddings work:

```bash
python check_setup.py
```

The script prints a short chat reply and the number of dimensions in one embedding. This makes real API calls, so the key must be valid and API usage may incur a small charge.

## Index a repository

First, you can see what would be indexed and get a rough embedding-cost estimate without making embedding requests:

```bash
python ingest.py https://github.com/pallets/click --dry-run
```

Then build or update the index:

```bash
python ingest.py https://github.com/pallets/click
```

The example repository is Click, a Python package for creating command-line interfaces. Replace the URL with another Git repository you can access.

The index is stored under a folder derived from the repository owner and name. For the example above, that is `data/pallets__click/`. The local checkout is in `repos/pallets__click/`.

On later runs, `ingest.py` runs `git pull --ff-only`. It hashes chunk content and reuses embeddings for unchanged chunks, so it only requests embeddings for new or changed content. This is manual sync: the repository does not update itself in the background. The index metadata records the commit used to create it, and search links point to that commit so line references stay tied to the indexed version.

Supported file types are Python, Markdown, reStructuredText, plain text, TOML, YAML, CFG, and INI. Python files are split around functions and classes; Markdown files are split at headings. Other supported files are split into size-bounded text windows. This is not a full language parser for every language, so non-Python code may be divided in the middle of a larger logical structure.

## Ask questions

### From the terminal

Search and print the top matching sources:

```bash
python search.py pallets__click "How does Click parse command-line options?"
```

Ask for an explanation with evidence:

```bash
python answer.py pallets__click "How does Click parse command-line options?"
```

The repository name is the folder name under `data/`, not the GitHub URL. Search and answering need the API key because they create an embedding for your question, and answering also calls the chat model.

### In the web app

```bash
streamlit run app.py
```

Open the local address Streamlit prints in the terminal. Pick an indexed repository from the sidebar, choose the answer language, and type a question. The repository selector is populated from indexes already present under `data/`; ingest a repository before expecting it to appear.

## A concrete example

Suppose you ask: **“How does Click parse command-line options?”**

1. The search code converts the question into an embedding and compares it with the saved chunk vectors. It also looks for useful words such as “parse” and “options” in file paths, symbols, and code.
2. It combines both result lists. If a useful Python function calls a uniquely named helper in the same file, it may add that helper too.
3. The answer code sends the question and numbered source chunks to the model. It asks for short claims, exact quotes, and a note about anything the sources do not establish.
4. For each claim, the program looks for the quote in the retrieved chunk. If it finds it, the claim is marked verified and gets a GitHub link to the actual line range. If it cannot find a quote, the claim is marked as an assumption.
5. You can open the link and inspect the code yourself.

Think of the quote check like checking a student's quotation against the assigned page. It catches invented or mistyped quotations. It does not check whether the student's interpretation of the page is sound, so use the link to review important explanations.

## Useful search modes

The `search()` function can run three modes, which can help when investigating search quality:

- `hybrid`: combines meaning and keyword results. This is the default.
- `vector`: searches by embedding similarity only.
- `keyword`: searches by BM25 term matching only.

For example, to compare modes from Python, call `search("pallets__click", question, mode="keyword")`. The command-line shortcut uses hybrid search.

## Current boundaries

- Python receives function and class aware chunking. Other supported file types use headings or text windows rather than language-specific syntax parsing.
- Repository updates happen when you run `ingest.py`; there is no automatic background sync.
- GitHub Actions, issue and commit history retrieval, and automated change summaries are not implemented in this workflow.
- Multiple repositories are supported by storing a separate index for each, but each repository and language combination should be tested for answer quality.
- There is no accuracy test set yet. Build one by writing questions whose answers you can verify in the source, then check whether search retrieves the right chunks and citations.
- Citation validation proves that a quote appears in a retrieved chunk. It does not independently prove the answer's interpretation, completeness, or correctness.
- The model names are configured in `ingest.py` and `answer.py`; availability can depend on your OpenAI account and API access.

## Common problems

**“No index for ...”** — Run `python ingest.py <GitHub URL>` first. Use the index folder name shown under `data/` as the repository argument to `search.py` or `answer.py`.

**“No repository indexed yet” in the app** — The app cannot see an index. Complete ingestion, then restart or refresh the Streamlit page.

**Authentication or API errors** — Check that `.env` is in the project folder, the variable is spelled `OPENAI_API_KEY`, and the key is valid. Restart the terminal after changing environment settings if needed.

**Git errors during ingestion** — Make sure Git is installed and the URL is accessible. Existing checkouts are updated with a fast-forward-only pull, so a local checkout with diverging changes may need attention.

**Unexpected or weak answer** — Inspect the retrieved sources. If search did not find the relevant function or documentation, the model cannot reliably explain it. Try a more specific question with an exact function, option, or file name.

## Quick reference

```bash
python check_setup.py
python ingest.py https://github.com/pallets/click --dry-run
python ingest.py https://github.com/pallets/click
python search.py pallets__click "How does Click parse command-line options?"
python answer.py pallets__click "How does Click parse command-line options?"
streamlit run app.py
```
