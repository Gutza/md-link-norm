# md-link-norm: A Markdown Link Normalizer

This is a Python script that normalizes markdown links. When you collate multiple markdown files, you may end up with multiple links with the same ID. This script will normalize the links by restoring link ID uniqueness across the document.

## Script Usage

### Installation

This project uses `uv` for dependency management. To set up the project:

```bash
# Install dependencies (including dev dependencies for testing)
uv sync
```

### Command-Line Interface

The main script `md-link-norm.py` provides a simple command-line interface for normalizing markdown files.

#### Basic Usage

```bash
uv run md-link-norm.py <input_file>
```

**Example:**
```bash
uv run md-link-norm.py document.md
```

This will:
1. Read `document.md`
2. Renormalize all links according to the algorithm
3. Write the output to `document.normalized.md`

#### Verbose Mode

For detailed progress information during normalization, use the `--verbose` or `-v` flag:

```bash
uv run md-link-norm.py document.md --verbose
```

This will display:
- Document length and processing stages
- Each chunk being processed (chunk ID, SOC position)
- Links and definitions found with their positions
- Replacement operations being performed
- URL sanitization progress
- Final output file size

**Example output:**
```
Reading input file: document.md
Starting normalization...
Document length: 12345 characters

--- Chunk 'a' (SOC=0, starting with lid=1) ---
  Found link [1] at position 191
  Found definition [1] at position 7966
  Replacing link IDs 1 -> a1 in range [0, 7966)
  Replaced definition [1] -> [a1]
  ...

Sanitizing URLs...
Loaded 1 sanitization key(s) from: url-sanitization-keys.txt
Keys to remove: utm-source
Sanitized 5 URL(s)
```

#### URL Sanitization

By default, the script sanitizes URLs by removing tracking query parameters. This feature is **enabled by default** and uses the `url-sanitization-keys.txt` file to determine which query parameters to remove.

**Default behavior:**
```bash
uv run md-link-norm.py document.md
# URLs are sanitized using url-sanitization-keys.txt
```

**Disable sanitization:**
```bash
uv run md-link-norm.py document.md --no-sanitization
```

**Use a custom sanitization keys file:**
```bash
uv run md-link-norm.py document.md -s custom-keys.txt
```

**Sanitize all link types (not just definitions):**
```bash
uv run md-link-norm.py document.md -a
# or
uv run md-link-norm.py document.md --all-links
```

By default, only reference-style link definitions (`[id]: url`) are sanitized. With `-a` or `--all-links`, inline links (`[text](url)`) and autolinks (`<url>`) are also sanitized.

**Sanitization Keys File Format:**

The sanitization keys file should contain one query parameter name per line. Empty lines and lines starting with `#` are ignored.

Example `url-sanitization-keys.txt`:
```
# Tracking parameters to remove
utm-source
utm-medium
utm-campaign
fbclid
gclid
```

**Example:**

Before sanitization:
```markdown
[1]: https://example.com/article?id=123&utm-source=newsletter&utm-campaign=spring2024
```

After sanitization:
```markdown
[1]: https://example.com/article?id=123
```

#### Getting Help

```bash
uv run md-link-norm.py --help
```

### Input/Output

**Input File Requirements:**
- Must be a valid markdown file
- Must be readable by the script
- Should contain links in the form `[text][id]` where `id` is an integer
- Should contain corresponding definitions in the form `[id]: url`

**Output File:**
- Automatically named as `{input_basename}.normalized.md`
- For example: `notes.md` → `notes.normalized.md`
- If the output file exists, it will be **overwritten without warning**

**Chunk ID Format:**
- Chunk IDs follow Excel-style column naming: `a`, `b`, `c`, ..., `z`, `aa`, `ab`, `ac`, etc.
- Links are normalized as `{chunk_id}{link_id}`: `a1`, `a2`, `b1`, `b2`, etc.

### Error Handling

The script performs strict validation:

- **Missing input file**: Exits with error if the file doesn't exist
- **Unreadable file**: Exits with error if file can't be read (permissions, encoding issues)
- **Unwritable output**: Exits with error if the output directory isn't writable
- **Malformed links**: Prints warning if a link has no corresponding definition (skips that link)
- **Missing sanitization keys file**: Exits with error if the specified keys file doesn't exist (unless `--no-sanitization` is used)
- **Malformed URLs**: Prints warning and leaves URL unchanged (only in verbose mode)

### Example Workflow

```bash
# Process a sample file
uv run md-link-norm.py data/denormalized-sample1.md

# Output:
# Successfully normalized: data/denormalized-sample1.md
# Output written to: data/denormalized-sample1.normalized.md

# Process with verbose output to see details
uv run md-link-norm.py data/denormalized-sample1.md -v

# View the results
cat data/denormalized-sample1.normalized.md
```

### What Gets Renormalized?

**Before:**
```markdown
[first article][1] and [second article][2]

[1]: https://example.com/first
[2]: https://example.com/second

[another article][1] and [more content][2]

[1]: https://example.org/another
[2]: https://example.org/more
```

**After:**
```markdown
[first article][a1] and [second article][a2]

[a1]: https://example.com/first
[a2]: https://example.com/second

[another article][b1] and [more content][b2]

[b1]: https://example.org/another
[b2]: https://example.org/more
```

Note how the duplicate IDs `[1]` and `[2]` are now unique across the document: `[a1]`, `[a2]` in the first chunk and `[b1]`, `[b2]` in the second chunk.

## Algorithm

### Definitions
For the purpose of denormalization, we define a markdown link strictly as a string of the form `[text][id]`, where `text` is a string of characters which does not contain square brackets and `id` is an integer. In the same context, we define a markdown definition strictly as a line of text starting with a string of the form `[id]: `, where `id` is an integer.

### Variables
We define two movable markers in the document: `SOC` (start of chunk) and `EOC` (end of chunk).
We define two variables: `lid` (link ID, integer, inherited from the markdown) and `cid` (chunk ID, integer, starting from 'a' and incrementing to 'z' and then wrapping around to 'aa' and so on).

### Logic
The logic of the algorithm is as follows:
1. Initialize all variables:
   - Set `SOC` to the start of the document.
   - Set `lid` to 1.
   - Set `cid` to 'a'.
2. Find the first *link* with ID `lid` between `SOC` and `EOC`.
   - if there is no link with ID `lid` then we finished the document, and we can stop execution altogether. Exit with success.
3. Find the first *definition* of ID `lid` in the text corpus. Remember the position in the file where the first definition is found as `EOC`.
4. Replace the IDs of all links with ID `lid` *between SOC and EOC* with ID `{cid}{lid}`, and also replace the ID of the first definition of `lid` with `{cid}{lid}`.
5. Set `lid` to `lid` + 1, search for the first link with the new `lid` in the text corpus, and check if its position is after `EOC`.
   - if it is before `EOC` then we continue to step 2.
   - if it is after `EOC` then we finished the current chunk, and we can start the next chunk:
     - increment `cid`;
     - reset `lid` to 1;
     - set `SOC` to `EOC` + 1;
     - go back to step 2.
   
The script will output the normalized text corpus to a new file. The output file will have the same name as the input file, but with the extension `.normalized.md`. A sample file can be found in `data/denormalized-sample1.md`.

## Library API

The `markdown_parser` module provides functions to identify and manipulate markdown links and definitions.

### Link Detection Functions

#### `find_link(text, link_id, start_pos=0, end_pos=None)`

Find the first link with the given ID in the specified range.

**Parameters:**
- `text` (str): The text to search in
- `link_id` (int): The link ID to search for
- `start_pos` (int, optional): Starting position (default: 0)
- `end_pos` (int, optional): Ending position (default: None, meaning end of text)

**Returns:**
- `dict` or `None`: Dictionary with keys `'id'`, `'text'`, `'start'`, `'end'`, `'full_match'`, or None if not found

**Example:**
```python
from markdown_parser import find_link

text = "Here is [a link][1] in text."
link = find_link(text, 1)
# Returns: {'id': 1, 'text': 'a link', 'start': 8, 'end': 19, 'full_match': '[a link][1]'}
```

#### `find_all_links_in_range(text, link_id, start_pos, end_pos)`

Find all links with the given ID in the specified range.

**Parameters:**
- `text` (str): The text to search in
- `link_id` (int): The link ID to search for
- `start_pos` (int): Starting position
- `end_pos` (int): Ending position

**Returns:**
- `list[dict]`: List of dictionaries, each with keys `'id'`, `'text'`, `'start'`, `'end'`, `'full_match'`

**Example:**
```python
text = "[first][1] and [second][1]"
links = find_all_links_in_range(text, 1, 0, len(text))
# Returns: [{'id': 1, 'text': 'first', ...}, {'id': 1, 'text': 'second', ...}]
```

#### `get_all_link_ids(text, start_pos=0, end_pos=None)`

Extract all unique link IDs in the specified range.

**Parameters:**
- `text` (str): The text to search in
- `start_pos` (int, optional): Starting position (default: 0)
- `end_pos` (int, optional): Ending position (default: None, meaning end of text)

**Returns:**
- `set[int]`: Set of integers representing all link IDs found

**Example:**
```python
text = "[link a][1] and [link b][2] and [link c][1]"
ids = get_all_link_ids(text)
# Returns: {1, 2}
```

### Definition Detection Functions

#### `find_definition(text, def_id, start_pos=0)`

Find the first definition of the given ID starting from the specified position.

**Parameters:**
- `text` (str): The text to search in
- `def_id` (int): The definition ID to search for
- `start_pos` (int, optional): Starting position (default: 0)

**Returns:**
- `dict` or `None`: Dictionary with keys `'id'`, `'start'`, `'end'`, `'line_start'`, `'line_end'`, `'full_match'`, or None if not found

**Example:**
```python
text = "[1]: https://example.com"
definition = find_definition(text, 1)
# Returns: {'id': 1, 'start': 0, 'end': 4, 'line_start': 0, 'line_end': 24, 'full_match': '[1]: '}
```

### Replacement Functions

#### `replace_link_ids(text, old_id, new_id, start_pos, end_pos)`

Replace all link IDs matching old_id with new_id in the specified range.

**Parameters:**
- `text` (str): The text to modify
- `old_id` (int): The link ID to replace
- `new_id` (str): The new ID (can be string like 'a1' or integer)
- `start_pos` (int): Starting position of the range
- `end_pos` (int): Ending position of the range

**Returns:**
- `str`: Modified text with replacements made

**Example:**
```python
text = "[link1][1] and [link2][1]"
result = replace_link_ids(text, 1, 'a1', 0, len(text))
# Returns: "[link1][a1] and [link2][a1]"
```

#### `replace_definition_id(text, old_id, new_id, def_position)`

Replace the definition ID at the specified position.

**Parameters:**
- `text` (str): The text to modify
- `old_id` (int): The definition ID to replace
- `new_id` (str): The new ID (can be string like 'a1' or integer)
- `def_position` (int): The starting position of the definition

**Returns:**
- `str`: Modified text with the replacement made

**Example:**
```python
text = "[1]: https://example.com"
result = replace_definition_id(text, 1, 'a1', 0)
# Returns: "[a1]: https://example.com"
```

### URL Sanitization Functions

#### `load_sanitization_keys(filepath)`

Load URL sanitization keys from a file.

**Parameters:**
- `filepath` (Path): Path to the sanitization keys file

**Returns:**
- `set[str]`: Set of query parameter keys to remove

**Raises:**
- `FileNotFoundError`: If the file doesn't exist
- `PermissionError`: If the file can't be read

**Example:**
```python
from pathlib import Path
from markdown_parser import load_sanitization_keys

keys = load_sanitization_keys(Path("url-sanitization-keys.txt"))
# Returns: {'utm-source', 'utm-medium', 'fbclid'}
```

#### `sanitize_url(url, keys, verbose=False)`

Remove specified query parameters from a URL.

**Parameters:**
- `url` (str): The URL to sanitize
- `keys` (set[str]): Set of query parameter keys to remove
- `verbose` (bool, optional): Whether to print warnings for malformed URLs

**Returns:**
- `tuple[str, bool]`: (sanitized_url, was_sanitized)
  - `sanitized_url`: The URL with specified query parameters removed
  - `was_sanitized`: True if any parameters were removed, False otherwise

**Example:**
```python
from markdown_parser import sanitize_url

url = "https://example.com/page?id=123&utm-source=email"
keys = {"utm-source", "utm-campaign"}
sanitized, changed = sanitize_url(url, keys)
# Returns: ("https://example.com/page?id=123", True)
```

#### `find_all_definitions(text)`

Find all markdown definitions in the text.

**Parameters:**
- `text` (str): The text to search in

**Returns:**
- `list[dict]`: List of dictionaries with keys `'id'`, `'url'`, `'line_start'`, `'line_end'`, `'url_start'`, `'url_end'`

**Example:**
```python
text = "[a1]: https://example.com\n[a2]: https://example.org"
definitions = find_all_definitions(text)
# Returns list of definition info
```

#### `find_all_inline_links(text)`

Find all inline markdown links in the text.

**Parameters:**
- `text` (str): The text to search in

**Returns:**
- `list[dict]`: List of dictionaries with keys `'text'`, `'url'`, `'start'`, `'end'`, `'url_start'`, `'url_end'`

**Example:**
```python
text = "[click here](https://example.com)"
links = find_all_inline_links(text)
```

#### `find_all_autolinks(text)`

Find all autolinks in the text.

**Parameters:**
- `text` (str): The text to search in

**Returns:**
- `list[dict]`: List of dictionaries with keys `'url'`, `'start'`, `'end'`, `'url_start'`, `'url_end'`

**Example:**
```python
text = "Visit <https://example.com> for more info"
autolinks = find_all_autolinks(text)
```

#### `sanitize_markdown_urls(text, keys, all_links=False, verbose=False)`

Sanitize URLs in markdown text by removing specified query parameters.

**Parameters:**
- `text` (str): The markdown text to sanitize
- `keys` (set[str]): Set of query parameter keys to remove
- `all_links` (bool, optional): If True, sanitize all link types; if False, only definitions
- `verbose` (bool, optional): If True, print warnings for malformed URLs

**Returns:**
- `str`: Sanitized markdown text

**Example:**
```python
from markdown_parser import sanitize_markdown_urls

text = "[a1]: https://example.com?id=1&utm-source=email"
keys = {"utm-source"}
sanitized = sanitize_markdown_urls(text, keys)
# Returns: "[a1]: https://example.com?id=1"
```

## Usage Example

Here's a complete example demonstrating the algorithm flow:

```python
from markdown_parser import (
    find_link, find_definition, 
    replace_link_ids, replace_definition_id
)

text = """[first link][1] and [second link][1]

[1]: https://example.com
"""

# Step 1: Find first link with ID 1
soc = 0
link = find_link(text, 1, start_pos=soc)

# Step 2: Find first definition of ID 1
definition = find_definition(text, 1)
eoc = definition['start']

# Step 3: Replace all links with ID 1 between SOC and EOC
text = replace_link_ids(text, 1, 'a1', soc, eoc)

# Step 4: Replace the definition
text = replace_definition_id(text, 1, 'a1', definition['start'])

print(text)
# Output: [first link][a1] and [second link][a1]
#
# [a1]: https://example.com
```

## Testing

Run the comprehensive test suite with pytest:

```bash
uv run pytest test_markdown_parser.py -v
```

The test suite includes 43 tests covering:
- Link detection with various IDs and ranges
- Definition detection and line boundaries
- Range-based operations (SOC/EOC boundaries)
- Replacement operations
- Real-world markdown samples
- Integration tests simulating the complete algorithm flow