# Markdown Link Tools

A suite of Python scripts for managing markdown links when collating and aggregating markdown files. These tools help maintain link integrity when combining multiple markdown documents, whether manually or through LLM-based aggregation.

## Tools

### [md-link-norm.py](md-link-norm.md) - Markdown Link Normalizer

Normalizes markdown links in collated documents by ensuring link ID uniqueness. When you collate multiple markdown files, you often end up with duplicate link IDs (e.g., multiple `[1]`, `[2]`, etc.). This script assigns unique IDs to each chunk using Excel-style naming (`a1`, `a2`, `b1`, `b2`, etc.).

**Quick Start:**
```bash
uv run md-link-norm.py document.md
```

**Features:**
- Automatic link ID normalization with chunk-based naming
- URL sanitization to remove tracking parameters
- Verbose mode for detailed processing information
- Reference-style link preservation

See [detailed documentation](md-link-norm.md) for usage, algorithm details, and API reference.

### [md-link-recover.py](md-link-recover.md) - Markdown Link Recovery Tool

Recovers link definitions lost during document aggregation. When using LLMs or manual processes to aggregate markdown files, link definitions can sometimes be lost while references remain. This script compares the collated and aggregated documents to recover missing definitions.

**Quick Start:**
```bash
uv run md-link-recover.py -c original.md -a aggregated.md
```

**Features:**
- Automatic detection of missing link definitions
- Conflict detection for URL mismatches
- Validation of link integrity across documents
- In-place recovery by appending missing definitions

See [detailed documentation](md-link-recover.md) for usage, algorithm details, and API reference.

## Installation

This project uses `uv` for dependency management. To set up the project:

```bash
# Install dependencies (including dev dependencies for testing)
uv sync
```

**Requirements:**
- Python 3.8 or higher
- `uv` package manager

## Testing

Run the comprehensive test suite with pytest:

```bash
uv run pytest test_markdown_parser.py
```

**Options:**
- `-v` - Verbose output showing each test
- `-q` - Quiet output showing only summary
- `-k <pattern>` - Run tests matching the pattern

The test suite includes over 40 tests covering:
- Link and definition detection
- Range-based operations
- Replacement operations
- URL sanitization
- Real-world markdown samples
- Integration tests

## Project Structure

```
.
├── markdown_parser.py         # Core library with markdown parsing functions
├── md-link-norm.py            # Link normalization CLI script
├── md-link-recover.py         # Link recovery CLI script
├── test_markdown_parser.py    # Comprehensive test suite
├── url-sanitization-keys.txt  # Default URL sanitization keys
├── pyproject.toml             # Project dependencies
├── data/                      # Sample files
│   ├── denormalized-sample1.md
│   └── denormalized-sample1.normalized.md
├── README.md                  # This file
├── md-link-norm.md            # Normalizer documentation
└── md-link-recover.md         # Recovery tool documentation
```

## Typical Workflow

### Scenario: Collating Multiple Markdown Files

1. **Collate files** - Combine multiple markdown files into one:
   ```bash
   # On Unix/Linux/macOS:
   cat file1.md file2.md file3.md > collated.md
   
   # On Windows PowerShell:
   Get-Content file1.md, file2.md, file3.md | Set-Content collated.md
   ```

2. **Normalize links** - Ensure unique link IDs:
   ```bash
   uv run md-link-norm.py collated.md
   # Creates: collated.normalized.md
   ```

3. **Use LLM for aggregation** - Have an LLM clean up and reorganize the content:
   ```
   # In your LLM chat:
   "Please aggregate this markdown document into a cleaner structure..."
   ```

4. **Recover lost links** - If the LLM lost some link definitions:
   ```bash
   uv run md-link-recover.py -c collated.normalized.md -a llm-aggregated.md
   # Appends missing definitions to llm-aggregated.md
   ```

## Library API

Both scripts are built on the `markdown_parser` module, which provides a comprehensive API for working with markdown links. You can use these functions in your own Python code:

```python
from markdown_parser import (
    find_link,                    # Find a specific link by ID
    find_all_links_in_range,      # Find all links in a range
    find_definition,              # Find a link definition
    replace_link_ids,             # Replace link IDs in a range
    replace_definition_id,        # Replace a definition ID
    sanitize_markdown_urls,       # Remove tracking params from URLs
    find_all_links,               # Find all links (for recovery)
)
```

See the individual documentation files for detailed API references:
- [md-link-norm.md](md-link-norm.md#library-api) - Link detection and replacement API
- [md-link-recover.md](md-link-recover.md#library-api) - Link recovery API

## Contributing

When contributing, ensure:
1. All tests pass: `uv run pytest test_markdown_parser.py`
2. New features include tests
3. Documentation is updated accordingly

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.