# md-link-recover: A Markdown Link Recovery Tool

`md-link-recover.py` recovers links lost during aggregation by collecting all the links in the collated document, and then filling in the missing links in the aggregated document.

## Script Usage

### Command-Line Interface

The main script `md-link-recover.py` provides a command-line interface for recovering lost link definitions.

#### Basic Usage

```bash
uv run md-link-recover.py -c <collated_document> -a <aggregated_document>
```

**Example:**
```bash
uv run md-link-recover.py -c source.md -a target.md
```

This will:
1. Read the collated document (`source.md`) to extract all link definitions
2. Read the aggregated document (`target.md`) to find missing link definitions
3. Append any missing link definitions to the aggregated document
4. Report any conflicts or errors that need manual intervention

#### Getting Help

```bash
uv run md-link-recover.py --help
```

### Input/Output

**Input File Requirements:**
- **Collated document** (`-c` or `--collated-document`): The original markdown file containing all link definitions
  - Must be a valid markdown file
  - Must be readable by the script
  - Should contain links in the form `[text][id]` where `id` is an integer
  - Should contain corresponding definitions in the form `[id]: url`

- **Aggregated document** (`-a` or `--aggregated_document`): The target markdown file that may be missing link definitions
  - Must be a valid markdown file
  - Must be readable and writable by the script
  - May contain links without corresponding definitions
  - Will be modified in place (definitions appended at the end)

**Output:**
- Missing link definitions are **appended** to the aggregated document
- The aggregated document is modified in place
- No backup is created automatically

### Error Handling

The script performs strict validation and reports various error conditions:

- **Missing input files**: Exits with error if either file doesn't exist
- **Non-file paths**: Exits with error if either path is not a regular file
- **Unreadable files**: Exits with error if files can't be read (permissions, encoding issues)
- **Links in aggregated but not in collated**: Reports as unfixable error and exits
  - These links reference IDs that don't exist in the source document
  - Must be fixed manually before recovery can proceed
- **URL conflicts**: Reports as unfixable error and exits
  - When the same link ID has different URLs in the two documents
  - Script will suggest if the aggregated URL exists under a different ID in the collated document
- **No links to recover**: Exits successfully if all links are already present

### Example Workflow

#### Scenario: LLM Aggregation Lost Some Definitions

You've used an LLM to aggregate multiple markdown files, but some link definitions were lost in the process.

```bash
# Original collated file has all definitions
# data/original.md contains: [1]: https://example.com, [2]: https://example.org, ...

# Aggregated file is missing some definitions
# data/aggregated.md has references [1], [2], [3] but only definition for [1]

# Recover the missing definitions
uv run md-link-recover.py -c data/original.md -a data/aggregated.md

# Output:
# Recovered 2 links into data/aggregated.md
```

#### Scenario: No Recovery Needed

```bash
uv run md-link-recover.py -c data/original.md -a data/complete.md

# Output:
# All links are already fine
```

#### Scenario: Unfixable Errors

```bash
uv run md-link-recover.py -c data/original.md -a data/conflicting.md

# Output (to stderr):
# Link #5 from the aggregated document was not found in the collated document
# ---
# Link #7 from the aggregated document has a different URL than the collated document
# Original URL:   https://example.com/article1
# Aggregated URL: https://example.com/article2
# The aggregated URL exists in the collated document as link #9
# ---
# The errors above are unfixable by this script. Please fix the errors manually and run the script again.
# Hint: if you still have access to the LLM aggregation context, you can typically just copy/paste the errors above in the chat.
```

### What Gets Recovered?

The script identifies three types of situations:

1. **Links to Recover** (✅ Recoverable)
   - Link ID exists in collated document
   - Link ID is referenced in aggregated document
   - No definition exists in aggregated document
   - → Definition will be appended to aggregated document

2. **Already Fine** (✅ No action needed)
   - Link ID exists in both documents
   - Same URL in both documents
   - → No changes made

3. **Unfixable Errors** (❌ Manual intervention required)
   - **Type A**: Link ID in aggregated document doesn't exist in collated document
   - **Type B**: Link ID exists in both but with different URLs
   - → Script exits with error, manual fix required

**Example - Before Recovery:**

*Collated document (`original.md`):*
```markdown
Here's [article 1][1] and [article 2][2].

[1]: https://example.com/article1
[2]: https://example.org/article2
```

*Aggregated document (`target.md`):*
```markdown
Check out [article 1][1] and [article 2][2] for more info.

[1]: https://example.com/article1
```

**After Running Recovery:**

*Aggregated document (`target.md`):*
```markdown
Check out [article 1][1] and [article 2][2] for more info.

[1]: https://example.com/article1
[2]: https://example.org/article2
```

## Algorithm

### Definition

For the purpose of link recovery, a markdown link is a string of the form `[text][id]` where `text` is a string of characters and `id` is an integer. A markdown definition is a line of text starting with `[id]: url` where `id` is an integer and `url` is the target URL.

### Logic

The recovery algorithm works as follows:

1. **Extract all links from collated document**
   - Build a dictionary mapping link IDs to their URLs
   - This serves as the authoritative source of link definitions

2. **Extract all links from aggregated document**
   - Build a dictionary of link IDs and their URLs (if definitions exist)

3. **Compare and categorize**
   - For each link ID in the aggregated document:
     - If ID doesn't exist in collated → **Unfixable error** (exit)
     - If ID has no definition in aggregated → **To recover** (add to recovery list)
     - If ID has same URL in both → **Already fine** (skip)
     - If ID has different URLs → **Unfixable error** (exit)

4. **Recover or exit**
   - If any unfixable errors found → Exit with error message
   - If no links to recover → Exit with success message
   - Otherwise → Append missing definitions to aggregated document

5. **Report results**
   - Number of links recovered
   - Or specific error messages for manual resolution

## Library API

The script uses functions from the `markdown_parser` module:

### `find_all_links(text)`

Find all reference-style markdown links and their definitions in the text.

**Parameters:**
- `text` (str): The markdown text to search in

**Returns:**
- `dict[int, dict]`: Dictionary mapping link IDs to link information
  - Keys are integer link IDs
  - Values contain `'url'` key if a definition exists, or no `'url'` key if only references exist

**Example:**
```python
from markdown_parser import find_all_links

text = """[article][1] and [blog][2]

[1]: https://example.com
"""

links = find_all_links(text)
# Returns: {
#   1: {'url': 'https://example.com'},
#   2: {}  # No definition found
# }
```

### `find_numeric_definition(text, def_id, start_pos=0)`

Find a numeric markdown definition (used internally by `find_all_links`).

**Parameters:**
- `text` (str): The text to search in
- `def_id` (int): The definition ID to find
- `start_pos` (int, optional): Starting position (default: 0)

**Returns:**
- `dict` or `None`: Definition information or None if not found

## Usage Example

Here's how the recovery process works programmatically:

```python
from pathlib import Path
from markdown_parser import find_all_links

# Read both documents
collated_path = Path("original.md")
aggregated_path = Path("target.md")

with open(collated_path, 'r') as f:
    collated_text = f.read()

with open(aggregated_path, 'r') as f:
    aggregated_text = f.read()

# Extract links
original_links = find_all_links(collated_text)
aggregated_links = find_all_links(aggregated_text)

# Find links to recover
links_to_recover = []
for link_id in aggregated_links:
    if link_id not in original_links:
        print(f"Error: Link #{link_id} not in original")
        exit(1)
    
    if 'url' not in aggregated_links[link_id]:
        # This link needs recovery
        links_to_recover.append(link_id)

# Append missing definitions
with open(aggregated_path, 'a') as f:
    for link_id in links_to_recover:
        url = original_links[link_id]['url']
        f.write(f"[{link_id}]: {url}\n")

print(f"Recovered {len(links_to_recover)} links")
```

## Common Use Cases

### Use Case 1: LLM-Based Aggregation

When using an LLM (like Claude, ChatGPT, etc.) to aggregate multiple markdown files:
1. The LLM may lose track of some link definitions
2. The aggregated document ends up with references but no definitions
3. Run this tool to recover the missing definitions from the original collated file

### Use Case 2: Manual Markdown Merging

When manually merging markdown files:
1. Copy content from multiple files
2. Forget to copy some link definitions
3. Run this tool to automatically recover the missing definitions

### Use Case 3: Validation

Use this tool to validate that an aggregated document has all the necessary link definitions:
- If it exits with "All links are already fine" → validation passed
- If it reports missing links → validation failed, links were recovered

## Testing

The recovery functionality relies on the `markdown_parser` module which has comprehensive tests:

```bash
uv run pytest test_markdown_parser.py -v
```

For testing the recovery script itself, create test documents with known missing definitions and verify the recovery behavior.
