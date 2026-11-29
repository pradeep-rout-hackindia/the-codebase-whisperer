# Codebase Whisperer

A repository-aware AI agent that helps new developers understand a codebase and start contributing to it. It answers questions with file and line citations, creates onboarding guides, and drafts GitHub issues and pull requests that run only after human approval.

Built for HackIndia, topic: *The Codebase Whisperer*.

## Features

- **Code-aware retrieval:** Python is split by classes and functions, Markdown by headings, and other readable text into line blocks.
- **Hybrid search:** embeddings and BM25 keyword search, combined with reciprocal rank fusion. It also follows function calls within a Python file.
- **Cited answers:** the model must quote its source. The code checks the quote and takes line numbers from the file.
- **Verified or assumption:** claims without a matching quote are labelled as assumptions. The agent reports what it could not determine.
- **History:** recent commits, issues and pull requests are searchable.
- **Sync:** updates indexed repositories, embeds only changed chunks and summarises new commits.
- **Onboarding guides:** tailored to experience and goal, with key modules and open issues.
- **GitHub actions through MCP:** new issues and draft pull requests, with explicit approval.
- **Multiple repositories and answer languages:** English, Hindi, Tamil, Telugu and Bengali can be selected.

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
| `GITHUB_MCP_TOKEN` | GitHub actions | Fine-grained GitHub token for that repository |
| `GITHUB_TOKEN` | Optional | Raises the rate limit when fetching issues |
| `ANSWER_MODEL` | Optional | Default: `gpt-6.1-terra` |
| `SUMMARY_MODEL` | Optional | Default: `gpt-6-luna` |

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

| Page | What you can do |
|---|---|
| **app** | Ask questions and open the cited lines |
| **Onboarding** | Create and download a personalised guide |
| **Actions** | Draft, review, approve and run a GitHub action |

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

For pull requests, the target should be a fork of the indexed repository.

| Protection | Behaviour |
|---|---|
| The model only drafts | It cannot call GitHub tools or choose the repository |
| Human approval | Approval is tied to the exact tool calls; editing clears it |
| Limited actions | New issues, new `whisperer/` branches and draft pull requests |
| One target | Writes go only to `GITHUB_TARGET_REPO` |
| Workflow files | Changes under `.github/` are blocked |
| Audit log | Tool results are written to `actions_log.jsonl` on your computer |

## Accuracy

Test set: [`eval_click.jsonl`](eval_click.jsonl), on [Click](https://github.com/pallets/click) at commit `08b803cf32`. It has 32 questions with an expected file and symbol, and 5 intended to be unanswerable.

### Search, before and after ranking changes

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

### Answers

| Check | Result |
|---|---|
| Answers citing an expected file | 9/10 |
| Claims with a verified quote | 64/65 (the other is labelled an assumption) |
| Intended-unanswerable questions refused | 4/5 |

The fifth "unanswerable" question was a flaw in the test. It asked which machine learning model Click uses to suggest commands. The agent correctly answered that Click uses none, and that suggestions come from `difflib.get_close_matches`.

### Reading these numbers

- A verified quote shows that the text exists at the cited lines, not that the explanation is correct.
- Only code counts as a correct search result, so giving documentation less weight is likely to help this score partly for that reason.
- The test set is small and covers one repository. It does not predict accuracy elsewhere.

Reproduce:

```bash
python evaluate.py pallets__click
python evaluate.py pallets__click --answers   # 15 model calls
python tune.py pallets__click
```

## Project files

| File | Purpose |
|---|---|
| `ingest.py` | Downloads, updates and indexes a repository |
| `chunker.py` | Splits files and records line numbers |
| `history.py` | Collects commits, issues and pull requests |
| `search.py` | Hybrid search and ranking |
| `answer.py` | Cited answers and quote checking |
| `onboard.py` | Onboarding guides |
| `actions.py` | MCP actions and approval checks |
| `sync.py` | Repository sync and change summaries |
| `app.py`, `pages/` | Web interface |
| `evaluate.py`, `tune.py` | Accuracy tests and ranking comparison |

## Limitations

- Function-aware chunking and the onboarding module table support Python only. Other languages are split into line blocks.
- Binary files, non-UTF-8 text, files over 500 KB, lock and minified files, and dependency or build folders are not indexed.
- Likely secret files are skipped **by name only**. Indexed text is sent to OpenAI, so use only repositories you are allowed to share.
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