# bahafloor

Scrape a Bahamut (forum.gamer.com.tw) thread and store every floor as JSONL,
one JSON object per line.

Written for the annual wired headphone and source gear survey threads on the
audio board, where each participant replies with their gear list on their own
floor, but the scraper itself is thread agnostic. Post bodies are stored as
raw HTML, so a survey that changes its answer format from year to year needs
no change here.

## Setup

Install [uv](https://docs.astral.sh/uv/), a Python package manager that also
manages the Python interpreter itself.

macOS and Linux:

```
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows (PowerShell):

```
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then, from this directory, create the environment and install the one
dependency:

```
uv venv
uv pip install beautifulsoup4
```

`uv venv` creates a `.venv` directory here, downloading a suitable Python if
the machine does not have one. `uv run` below picks it up automatically, so
there is nothing to activate.

## Usage

```
uv run parse.py "https://forum.gamer.com.tw/C.php?bsn=60535&snA=28366" > posts.jsonl
```

Works the same on Windows, macOS and Linux. On Windows use PowerShell rather
than `cmd.exe`, because `cmd.exe` redirection mangles UTF-8 output.

The URL only needs the `bsn` and `snA` query parameters; a `page` parameter is
ignored because every page of the thread is fetched. Omitting the argument
falls back to the 2026 survey thread.

Progress goes to stderr, data goes to stdout, so redirecting stdout gives a
clean JSONL file.

## Caching

Raw HTML is written to `cache/{bsn}_{snA}_p{page}.html` and reused on later
runs, so re-running does not hit the server again. Delete a cached file to
refetch that page. New pages are fetched one second apart.

## Output

| Field | Description |
| --- | --- |
| `floor` | Floor number within the thread |
| `username` | Display name |
| `userid` | Bahamut account id |
| `html` | Inner HTML of the post body, stored verbatim |

`html` is deliberately left unparsed. Survey posts are hand written and carry
meaning in the markup itself, for example `<strike>` around gear that has been
sold, so any interpretation is left to a separate step.

Deleted floors are absent from the output; floor numbers are therefore not
contiguous.

## Tests

```
uv run test_parse.py
```

Checks URL parsing and the parsed fields of a known floor against the cached
first page.
