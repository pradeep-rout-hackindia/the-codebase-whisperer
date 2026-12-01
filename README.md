# Codebase Whisperer

A repository-aware AI agent that helps new developers understand a codebase and start contributing to it. It answers questions with file and line citations, creates onboarding guides, and drafts GitHub issues and pull requests that run only after human approval.

Built for HackIndia, topic: *The Codebase Whisperer*.

## Features

- **Code-aware retrieval:** Python and Java are split by classes and functions or methods, Markdown by headings, and other readable text into line blocks.
- **Parser registry:** each language has its own parser. If a parser raises an error on a file, that file is indexed as line blocks and ingestion continues.
- **Secret redaction:** likely keys, tokens and passwords in indexed files and history are replaced before storage and AI calls. Line numbers stay the same.
- **Safe index updates:** a failed or interrupted update leaves the last saved index usable.
- **Hybrid search:** embeddings and BM25 keyword search, combined with reciprocal rank fusion. It also follows function calls within a Python file.
- **Cited answers:** the model must quote its source. The code checks the quote and takes line numbers from the file.
- **Verified or assumption:** claims without a matching quote are labelled as assumptions. The agent reports what it could not determine.
- **History:** recent commits, issues and pull requests are searchable.
- **Sync:** updates indexed repositories, embeds only changed chunks and summarises new commits.
- **Onboarding guides:** tailored to experience and goal, with key modules and open issues.
- **GitHub actions through MCP:** new issues and draft pull requests, with explicit approval.
- **Multiple repositories and answer languages:** English, Hindi, Tamil, Telugu and Bengali can be selected.
- **Bring your own repository:** connect a local project folder or a public/private GitHub repository from the sidebar. Each source gets its own index.
- **Local folder safety:** local access is disabled unless explicitly enabled. When enabled, paths are read only by the machine running Streamlit; a hosted app cannot access a visitor's computer.
- **Repository settings:** the gear-marked sidebar menu contains repository health, refresh controls and answer-language selection; repository-specific chat sessions remain visible.
- **Suggested questions and exports:** expandable suggestions use the regular answer flow; each answer's options menu downloads Markdown with claim labels, citations, and missing information.
- **Compact source references:** citations display as short source labels; hover to inspect the full link or local path and line range.

## How it works

```mermaid
flowchart TD
    R[GitHub repository] --> I[Ingest and chunk]
    H[Commits and issues] --> I
    I --> X[(Local index)]
    Q[Question] --> S[Hybrid search]
    X --> S
    S --> M[Model writes claims with quotes]
    M --> C[Code checks each quote]
    C --> A[Answer with citations]
    S --> D[Draft issue or pull request]
    D --> P{Human approves?}
    P -- Yes --> G[GitHub MCP server]
    P -- No --> N[Nothing is sent]
```

## Setup

You need Python 3.10 or newer, Git and an OpenAI API key.

```bash
git clone https://github.com/pradeep-rout-hackindia/the-codebase-whisperer
cd the-codebase-whisperer
python -m venv .venv
```

Activate the environment:

| System | Command |
|---|---|
| Windows PowerShell | `.venv\Scripts\Activate.ps1` |
| Git Bash on Windows | `source .venv/Scripts/activate` |
| macOS or Linux | `source .venv/bin/activate` |

Install the packages:

```bash
python -m pip install -r requirements.txt
```

Create a `.env` file in the project folder. **Never commit it.**

| Setting | Needed for | Description |
|---|---|---|
| `OPENAI_API_KEY` | Everything that uses AI | Your OpenAI API key |
| `GITHUB_TARGET_REPO` | GitHub actions | `owner/repository` that may be changed, such as your fork |
| `GITHUB_MCP_TOKEN` | Optional | Fine-grained GitHub token for non-interactive actions; the Actions page prompts for one when needed |
| `GITHUB_TOKEN` | Optional | Raises the rate limit when fetching issues |
| `ANSWER_MODEL` | Optional | Default: `gpt-6.1-terra` |
| `SUMMARY_MODEL` | Optional | Default: `gpt-6-luna` |
| `CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS` | Local development / deployment | Set to `0` only for a trusted local run; unset or set to `1` to disable local filesystem access |
| `CODEBASE_WHISPERER_ALLOW_LOCAL_FOLDER_TOGGLE` | Optional | Set to `1` only on a trusted local instance to unlock the session-scoped Local folders toggle |

Local-folder access is off when `CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS` is unset. The **Local folders** sidebar control is visible but locked by default. On a trusted local instance, set `CODEBASE_WHISPERER_ALLOW_LOCAL_FOLDER_TOGGLE=1` in the project-root `.env` file and restart the Streamlit process once. This is a local app restart, not a redeploy. After startup, enable or disable local-folder access for the current session from the checkbox in the **Local folders** control. Alternatively, set `CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS=0` for the existing always-on opt-in. Hosted deployments should leave both variables unset; never unlock local-folder access on an untrusted deployment.

On Windows PowerShell, you can set the gate for a single run without editing `.env`:

```powershell
$env:CODEBASE_WHISPERER_ALLOW_LOCAL_FOLDER_TOGGLE = "1"
python -m streamlit run app.py
```

Run this from the project folder. If Streamlit is already running, stop it with `Ctrl+C` and start it again after setting the variable.

Check your key:

```bash
python check_setup.py
```

## Use it

### 1. Index a repository

```bash
python ingest.py https://github.com/pallets/click --dry-run   # estimate only, no AI calls
python ingest.py https://github.com/pallets/click
```

Repeat with another URL to add more repositories.

### 2. Start the web app

```bash
python -m streamlit run app.py --server.address localhost
```

Open **Connect a repository** in the sidebar, then choose **Local Folder** to index a readable project directory on the machine running Streamlit or **GitHub Repository** to connect a repository URL. Git uses credentials already configured on that machine for private repositories. Local folder indexes can be refreshed in the app; the command-line `python sync.py` continues to require `CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS=0`. Their source paths are stored locally for syncing and are not printed in sync output.

### Connect a local folder

For the in-app control, set `CODEBASE_WHISPERER_ALLOW_LOCAL_FOLDER_TOGGLE=1` in the trusted local project-root `.env` and restart the Streamlit process once (no redeploy is needed for a local run). Open **Local folders** in the sidebar and enable access for the current session, then open **Connect a repository** and select **Local Folder**. Alternatively, set `CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS=0` for the existing always-on opt-in. In either case, enter a directory path readable by the machine running the app. Indexing skips configured dependency/build directories and likely secret files, and redacts likely secrets in indexed text.

### Connect a GitHub repository

Open **Connect a repository**, choose **GitHub Repository**, and enter a URL such as `https://github.com/spring-projects/spring-petclinic`. Public repositories need no GitHub login. For private repositories, configure Git credentials on the machine running Streamlit before connecting; do not put a token in the URL. The app checks access with Git before indexing.

### Health, refresh and answer history

The sidebar's gear-marked **Repository settings** menu shows indexed file and code-chunk counts, detected Python/Java code, the last successful index time, answer language and a refresh button. **Recent chats** appears in its own sidebar section. Select a chat to restore its full transcript; each chat can contain multiple questions and answers. Chats are isolated by repository and can be cleared there. The app checks local source modification times/deletions and changes in an existing GitHub checkout. It does not poll GitHub for upstream changes on every page interaction; use **Refresh index** to pull and index the latest repository state. Refresh failures leave the previous good index available and show a failed status.

Suggested questions appear in a compact expandable menu near the chat input. They are selected using simple repository-content hints and submitted through the normal question-answer workflow. Open an answer's **Answer options** menu to download its existing response without another model call, including verified claims, unsupported claims labelled as assumptions/inferences, citations, and information not determined.

**New chat** is the first sidebar action. It starts a separate chat while preserving prior chat transcripts under **Recent chats**. Chats use Streamlit session state, so they are available only for the current app session and are not retained after that session ends.

Answer citations appear as short **Source** links. Hover over a link to see its full GitHub URL; local source references show their path and line range on hover.

### Hosted deployment

The app does not infer whether it is hosted. Local-folder access is disabled when `CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS` is unset, which is the safe default for hosted deployments. Leave both local-folder variables unset in the host's environment settings. A hosted process cannot read a visitor's computer; use a GitHub repository instead. Never enable local-folder access or expose the in-app toggle on an untrusted or public deployment.

| Page | What you can do |
|---|---|
| **app** | Connect/switch repositories, ask questions and open the cited lines |
| **Onboarding** | Create and download a personalised guide for an indexed repository |
| **Actions** | Draft, review, approve and run a GitHub action for a GitHub-backed index |

### Short demo workflow

1. Set `OPENAI_API_KEY` and, for the in-app local-folder toggle, `CODEBASE_WHISPERER_ALLOW_LOCAL_FOLDER_TOGGLE=1` on a trusted local run.
2. Connect `https://github.com/spring-projects/spring-petclinic` or a local checkout.
3. Open the gear-marked **Repository settings** to review health, then use a suggested question near chat. Ask how `OwnerController` loads an owner, inspect its cited source lines, then export through **Answer options**. In this Petclinic version the controller calls `OwnerRepository` directly; there is no intervening service class.
4. Ask a follow-up question in the same chat, start a new chat, then switch repositories and confirm each repository's chat list and transcript remain separate. Create an onboarding guide.

### 3. Keep it up to date

```bash
python sync.py --once    # check once
python sync.py           # check every 10 minutes while running
```

### Command line

```bash
python search.py pallets__click "How are command line options parsed?"
python answer.py pallets__click "How does Click parse command-line options?"
python onboard.py pallets__click
```

## GitHub actions and safety

Create a fine-grained token limited to the target repository, with **Contents**, **Issues** and **Pull requests** set to *Read and write*. Enable Issues on the repository, then check the connection:

```bash
python actions.py --check
```

When an approved GitHub action is ready to run, the Actions page asks for a password-masked GitHub API token if `GITHUB_MCP_TOKEN` is not configured. The entered token is used for that request and is not written to the action log. The non-interactive `python actions.py --check` command still needs `GITHUB_MCP_TOKEN` in the environment. For pull requests, the target should be a fork of the indexed repository.

| Protection | Behaviour |
|---|---|
| The model only drafts | It cannot call GitHub tools or choose the repository |
| Human approval | Approval is tied to the exact tool calls; editing clears it |
| Limited actions | New issues, new `whisperer/` branches and draft pull requests |
| One target | Writes go only to `GITHUB_TARGET_REPO` |
| Workflow files | Changes under `.github/` are blocked |
| Audit log | Tool results are written to `actions_log.jsonl` on your computer |

## Tests

```bash
python -m unittest discover -s tests -t .
```

The tests cover the parsers, redaction, index saving, quote checking, action approval, repository connection and UI helpers. They use stand-ins for OpenAI and GitHub, so they need no keys and cost nothing.

## Accuracy

### Click (Python)

Test set: [`eval_click.jsonl`](eval_click.jsonl), on [Click](https://github.com/pallets/click) at commit `08b803cf32`. It has 32 questions with an expected file and symbol, and 5 intended to be unanswerable.

#### Search, before and after ranking changes

The change gives documentation slightly less weight (`docs_weight` 0.6).

| Hybrid search, 32 questions | Before | After |
|---|---|---|
| Hit@5 | 53% | **75%** |
| Hit@10 | 78% | **88%** |
| MRR@10 | 0.37 | **0.60** |

The setting was chosen on 16 questions and then checked on the other 16:

| 16 held-back questions | Before | After |
|---|---|---|
| Hit@5 | 44% | **62%** |
| Hit@10 | 69% | **81%** |
| MRR@10 | 0.29 | **0.47** |

With the final setting, embeddings alone scored higher than hybrid on Hit@5 (81% against 75%) and MRR@10 (0.64 against 0.60), and the same on Hit@10 (88%). Improving the hybrid combination is future work.

#### Answers

| Check | Result |
|---|---|
| Answers citing an expected file | 9/10 |
| Claims with a verified quote | 64/65 (the other is labelled an assumption) |
| Intended-unanswerable questions refused | 4/5 |

The fifth "unanswerable" question was a flaw in the test. It asked which machine learning model Click uses to suggest commands. The agent correctly answered that Click uses none, and that suggestions come from `difflib.get_close_matches`.

### Spring Petclinic (Java)

Test set: [`eval_petclinic.jsonl`](eval_petclinic.jsonl), on [Spring Petclinic](https://github.com/spring-projects/spring-petclinic) at commit `6b2ad3e46f`. It has 12 questions with an expected Java method, and 3 that the repository cannot answer.

| Search, 12 questions | Hit@5 | Hit@10 | MRR@10 |
|---|---|---|---|
| Keyword only | 58% | 75% | 0.39 |
| Embeddings only | 83% | 100% | 0.81 |
| Hybrid | **92%** | **100%** | 0.53 |

Hybrid search found the expected method in the top 5 for one more question than embeddings alone. Embeddings alone ranked it much higher on average (MRR@10 0.81 against 0.53). The ranking settings were not changed for this repository.

| Answer check | Result |
|---|---|
| Answers citing an expected file | 4/4 |
| Claims with a verified quote | 15/15 |
| Unanswerable questions refused | 3/3 |

Answers are tested on every third question, so only 4 of the 12. The questions were written after reading the target code, and one question changes a search score by about 8 points.

```bash
python ingest.py https://github.com/spring-projects/spring-petclinic
python evaluate.py spring-projects__spring-petclinic --tests eval_petclinic.jsonl
python evaluate.py spring-projects__spring-petclinic --tests eval_petclinic.jsonl --answers   # 7 model calls
```

### Reading these numbers

- A verified quote shows that the text exists at the cited lines, not that the explanation is correct.
- Only code counts as a correct search result, so giving documentation less weight is likely to help this score partly for that reason.
- The test sets are small and cover two repositories. They do not predict accuracy elsewhere.

Reproduce the Click results:

```bash
python evaluate.py pallets__click
python evaluate.py pallets__click --answers   # 15 model calls
python tune.py pallets__click
```

## Project files

| File | Purpose |
|---|---|
| `ingest.py` | Downloads, updates and indexes a repository |
| `parsers/` | Parser registry and the Python, Java, Markdown and plain text parsers |
| `chunker.py` | Entry point for splitting files |
| `redact.py` | Replaces likely secrets |
| `store.py` | Saves and loads the index safely |
| `history.py` | Collects commits, issues and pull requests |
| `search.py` | Hybrid search and ranking |
| `answer.py` | Cited answers and quote checking |
| `ui_helpers.py` | Repository health, suggestions, status and answer export formatting |
| `onboard.py` | Onboarding guides |
| `actions.py` | MCP actions and approval checks |
| `sync.py` | Repository sync and change summaries |
| `app.py`, `pages/` | Web interface |
| `evaluate.py`, `tune.py` | Accuracy tests and ranking comparison |
| `tests/` | Automated tests |

To add a language, write a `Parser` subclass in `parsers/` and add one line to `REGISTRY` in `parsers/__init__.py`.

## Limitations

- Function-aware chunking supports Python and Java. Markdown is split by headings; other code is split into line blocks.
- The onboarding module table is Python-focused. Java cross-file expansion matches type names found in indexed chunks; it is a heuristic, not a complete dependency graph, and may miss or over-include relationships.
- This Spring Petclinic version has no `OwnerService`: `OwnerController` uses `OwnerRepository` directly. Do not infer a service layer from similarly named test classes.
- Test files get less weight only under a top-level `tests/` folder, so Java tests under `src/test/` can rank above the source.
- A verified citation means the quoted text occurs in the indexed chunk at the reported lines. It does not independently prove that the explanation semantically follows from the quote or that a stale index still matches the latest upstream revision.
- Binary files, non-UTF-8 text, files over 500 KB, lock and minified files, and dependency or build folders are not indexed.
- Some secret files are skipped by name, and likely secrets in other text are redacted by pattern. This **cannot find every secret**: for example, short quoted values and unquoted values outside configuration files are kept. It can also hide harmless values. Your questions and action requests are sent as typed. Use only repositories you are allowed to share.
- An index made before redaction was added is unchanged until you run `ingest.py` again. The previous index version stays on your computer until a later update.
- Up to 300 non-merge commits and 300 recently updated issues and pull requests are indexed. Issue comments are not.
- Sync runs only while `sync.py` is running, or when you run ingestion again.
- Each chat question is answered on its own, without earlier conversation.
- A pull request edits one passage in one file and is not tested by the agent.
- The quality of non-English answers has not been measured.
- The app has no sign-in. Run it locally and do not expose it publicly.

## Troubleshooting

| Problem | Fix |
|---|---|
| `No index for ...` | Run `ingest.py` first and use the folder name under `data/` |
| `No module named ...` | Activate `.venv` and install the requirements |
| `Add GITHUB_TARGET_REPO ...` | Use the form `owner/repository` in `.env` |
| GitHub returns 403 or 404 | Check that the repository exists and the token can write to it |
| A file write reports a mismatch | Sync your fork, run `python sync.py --once` and create a new draft |