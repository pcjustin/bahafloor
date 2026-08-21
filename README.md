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

## Extracting gear

Survey threads change their answer format every year, so the interpretation
lives in a config file under `formats/`, one per thread, rather than in code.

```
uv run extract.py formats/28366.json posts.jsonl > gear.jsonl
```

This emits one record per gear item:

```
{"floor": 2, "userid": "HaHa7km", "username": "流動廁所",
 "category": "耳罩", "brand": "FOSTEX", "model": "TH900mkII"}
```

### Adding a thread

1. Copy `formats/TEMPLATE.json` to `formats/<snA>.json`.
2. Read the first floor of the thread and set `fields` to the columns it asks
   for, in order.
3. Scrape the thread, then list the headings people actually wrote and fold
   the spellings you see into `categories`:

   ```
   uv run extract.py formats/<snA>.json posts.jsonl 2>/dev/null \
     | python3 -c "import json,sys,collections; print(collections.Counter(json.loads(l)['category'] for l in sys.stdin))"
   ```

   A large `null` count means a heading spelling is still missing.
4. Add the opening post and any closing announcement to `exclude_floors`.

### Config fields

| Key | Description |
| --- | --- |
| `fields` | Column names, in the order the thread asks for them |
| `categories` | Canonical category name to the heading spellings people use |
| `default_category` | Category for threads that survey only one kind of gear |
| `exclude_floors` | Floors that are announcements or discussion, not answers |

`,`, `，` and `、` are all accepted as column separators. A line with more
separators than `fields` keeps the surplus in the last column, so a model name
containing a comma survives. A line that yields no separator at all is treated
as prose and skipped, which is how chit-chat between gear lines is dropped.

Text inside `<strike>` is kept and flagged with `"struck": true` rather than
discarded, since people strike out gear they have sold and threads sometimes
strike out superseded rules. What that means is left to the caller.

`category` is `null` when someone listed gear without writing a heading first.

## Tests

```
uv run tests.py
```

Checks URL parsing and the parsed fields of a known floor against the cached
first page, plus config loading, column splitting and category tracking.
