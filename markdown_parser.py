"""
Markdown link and definition parser for normalization.

This module provides functions to identify and manipulate markdown links
of the form [text][id] and definitions of the form [id]: url.
"""

import re
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse


def find_link(
    text: str, link_id: int, start_pos: int = 0, end_pos: Optional[int] = None
) -> Optional[dict]:
    """
    Find the first link with the given ID in the specified range.

    A link is defined as [text][id] where:
    - text: string without square brackets
    - id: integer

    Args:
        text: The text to search in
        link_id: The link ID to search for
        start_pos: Starting position (default: 0)
        end_pos: Ending position (default: None, meaning end of text)

    Returns:
        Dictionary with keys: 'id', 'text', 'start', 'end', 'full_match'
        Returns None if no link found
    """
    if end_pos is None:
        end_pos = len(text)

    # Pattern: [text][id] where text has no square brackets and id is digits
    pattern = r'\[([^\[\]]+)\]\[(\d+)\]'

    # Search within the specified range
    for match in re.finditer(pattern, text):
        match_start = match.start()
        match_end = match.end()

        # Check if match is within our range
        if match_start < start_pos:
            continue
        if match_start >= end_pos:
            break

        # Check if the ID matches
        matched_id = int(match.group(2))
        if matched_id == link_id:
            return {
                'id': matched_id,
                'text': match.group(1),
                'start': match_start,
                'end': match_end,
                'full_match': match.group(0)
            }

    return None


def find_all_links(markdown_text: str) -> dict[str, dict[str, str]]:
    """
    Find all unique links in the text. Not limited to numbered links.
    
    Supports both reference links [text][id] and simple links [id].
    Returns only the first occurrence of each unique link ID.

    Args:
        markdown_text: The markdown text to search in

    Returns:
        Dictionary where:
        - Keys are link IDs (strings)
        - Values are dictionaries:
          - Reference links [text][id]: {'text': 'text value'}
          - Simple links [id]: {} (empty dict)
        Returns an empty dictionary if no links are found
    """
    results = []
    excluded_positions = set()
    
    # First pass: Find all reference links [text][id]
    ref_pattern = r'\[([^\[\]]+)\]\[([^\[\]]+)\]'
    
    for match in re.finditer(ref_pattern, markdown_text):
        results.append({
            'pos': match.start(),
            'id': match.group(2),
            'data': {'text': match.group(1)}
        })
        # Mark all positions in this match as excluded
        for pos in range(match.start(), match.end()):
            excluded_positions.add(pos)
    
    # Second pass: Find simple links [id], excluding already-processed positions
    simple_pattern = r'\[([^\[\]]+)\]'
    
    for match in re.finditer(simple_pattern, markdown_text):
        start = match.start()
        end = match.end()
        
        # Skip if this position was part of a reference link
        if start in excluded_positions:
            continue
        
        # Skip if preceded by '[' or ']' (nested brackets or part of invalid reference)
        # Valid reference links [text][id] would have been caught in first pass
        prev_char = markdown_text[start - 1] if start > 0 else None
        if prev_char in ('[', ']'):
            continue
        
        # Skip if followed by '(' (inline link) or ':' (definition)
        next_char = markdown_text[end] if end < len(markdown_text) else None
        if next_char in ('(', ':'):
            continue
        
        results.append({
            'pos': start,
            'id': match.group(1),
            'data': {}
        })
    
    # Sort by position and build dictionary with first occurrence only
    results.sort(key=lambda x: x['pos'])
    
    link_dict = {}
    for item in results:
        link_id = item['id']
        # Only add if we haven't seen this ID before (first occurrence)
        if link_id not in link_dict:
            link_dict[link_id] = item['data']
    
    # Add URL field when definitions are available
    for link_id in link_dict:
        url = retrieve_link_url(markdown_text, link_id)
        if url is not None:
            link_dict[link_id]['url'] = url
    
    return link_dict

def find_all_links_in_range(
    text: str, link_id: int, start_pos: int, end_pos: int
) -> list[dict]:
    """
    Find all links with the given ID in the specified range.

    Args:
        text: The text to search in
        link_id: The link ID to search for
        start_pos: Starting position
        end_pos: Ending position

    Returns:
        List of dictionaries, each with keys: 'id', 'text', 'start', 'end', 'full_match'
    """
    results = []
    pattern = r'\[([^\[\]]+)\]\[(\d+)\]'

    for match in re.finditer(pattern, text):
        match_start = match.start()
        match_end = match.end()

        # Check if match is within our range
        if match_start < start_pos:
            continue
        if match_start >= end_pos:
            break

        # Check if the ID matches
        matched_id = int(match.group(2))
        if matched_id == link_id:
            results.append({
                'id': matched_id,
                'text': match.group(1),
                'start': match_start,
                'end': match_end,
                'full_match': match.group(0)
            })

    return results


def get_all_link_ids(
    text: str, start_pos: int = 0, end_pos: Optional[int] = None
) -> set[int]:
    """
    Extract all unique link IDs in the specified range.

    Args:
        text: The text to search in
        start_pos: Starting position (default: 0)
        end_pos: Ending position (default: None, meaning end of text)

    Returns:
        Set of integers representing all link IDs found
    """
    if end_pos is None:
        end_pos = len(text)

    link_ids = set()
    pattern = r'\[([^\[\]]+)\]\[(\d+)\]'

    for match in re.finditer(pattern, text):
        match_start = match.start()

        # Check if match is within our range
        if match_start < start_pos:
            continue
        if match_start >= end_pos:
            break

        link_ids.add(int(match.group(2)))

    return link_ids

def retrieve_link_url(
    text: str, link_id: str
) -> Optional[str]:
    """
    Retrieve the URL of the link with the given ID.

    Args:
        text: The text to search in
        link_id: The link ID to search for (not necessarily an integer)

    Returns:
        The URL of the link, or None if no link found
    """
    pattern = r'^\[([^\]]+)\]:\s?(.+)$'
    for match in re.finditer(pattern, text, re.MULTILINE):
        if match.group(1) == link_id:
            return match.group(2)
    return None

def find_numeric_definition(
    text: str, def_id: int, start_pos: int = 0
) -> Optional[dict]:
    """
    Find the first definition of the given ID starting from the specified position.

    A definition is defined as a line starting with [id]: 
    where id is an integer.

    Args:
        text: The text to search in
        def_id: The definition ID to search for
        start_pos: Starting position (default: 0)

    Returns:
        Dictionary with keys: 'id', 'start', 'end', 'line_start', 'line_end', 'full_match'
        Returns None if no definition found
    """
    # Pattern: line starting with [id]: 
    pattern = r'^\[(\d+)\]: '

    # Search from start_pos onwards
    for match in re.finditer(pattern, text[start_pos:], re.MULTILINE):
        matched_id = int(match.group(1))
        if matched_id == def_id:
            # Adjust positions to account for start_pos offset
            match_start = start_pos + match.start()
            match_end = start_pos + match.end()

            # Find the line boundaries
            line_start = text.rfind('\n', 0, match_start) + 1
            line_end = text.find('\n', match_end)
            if line_end == -1:
                line_end = len(text)

            return {
                'id': matched_id,
                'start': match_start,
                'end': match_end,
                'line_start': line_start,
                'line_end': line_end,
                'full_match': match.group(0)
            }

    return None


def replace_link_ids(
    text: str, old_id: int, new_id: str, start_pos: int, end_pos: int
) -> str:
    """
    Replace all link IDs matching old_id with new_id in the specified range.

    Args:
        text: The text to modify
        old_id: The link ID to replace
        new_id: The new ID (can be string like 'a1' or integer)
        start_pos: Starting position of the range
        end_pos: Ending position of the range

    Returns:
        Modified text with replacements made
    """
    # Find all links with old_id in the range
    links = find_all_links_in_range(text, old_id, start_pos, end_pos)

    # Replace from end to start to maintain correct positions
    links.reverse()

    result = text
    for link in links:
        # Replace [text][old_id] with [text][new_id]
        new_link = f"[{link['text']}][{new_id}]"
        result = result[:link['start']] + new_link + result[link['end']:]

    return result


def replace_definition_id(
    text: str, old_id: int, new_id: str, def_position: int
) -> str:
    """
    Replace the definition ID at the specified position.

    Args:
        text: The text to modify
        old_id: The definition ID to replace
        new_id: The new ID (can be string like 'a1' or integer)
        def_position: The starting position of the definition

    Returns:
        Modified text with the replacement made
    """
    # Find the definition at or near the specified position
    definition = find_numeric_definition(text, old_id, def_position)

    if definition is None:
        return text

    # Replace [old_id]: with [new_id]:
    old_pattern = f"[{old_id}]:"
    new_pattern = f"[{new_id}]:"

    result = (
        text[:definition['start']] +
        new_pattern +
        text[definition['start'] + len(old_pattern):]
    )

    return result


# URL Sanitization Functions


def load_sanitization_keys(filepath: Path) -> set[str]:
    """
    Load URL sanitization keys from a file.
    
    The file should contain one query parameter key per line.
    Empty lines and lines starting with '#' are ignored.
    
    Args:
        filepath: Path to the sanitization keys file
    
    Returns:
        Set of query parameter keys to remove
    
    Raises:
        FileNotFoundError: If the file doesn't exist
        PermissionError: If the file can't be read
    """
    if not filepath.exists():
        raise FileNotFoundError(f"Sanitization keys file not found: {filepath}")
    
    if not filepath.is_file():
        raise ValueError(f"Sanitization keys path is not a file: {filepath}")
    
    keys = set()
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                # Skip empty lines and comments
                if not line or line.startswith('#'):
                    continue
                keys.add(line)
    except PermissionError:
        raise PermissionError(f"No permission to read sanitization keys file: {filepath}")
    except Exception as e:
        raise Exception(f"Error reading sanitization keys file {filepath}: {e}")
    
    return keys


def _rebuild_url_from_query_params(
    parsed_url, query_params: dict[str, list[str]]
) -> str:
    """
    Rebuild a URL from parsed components and query parameters.
    
    This is a helper function to ensure URL reconstruction uses consistent logic
    in both the sanity check and the actual sanitization.
    
    Args:
        parsed_url: ParseResult from urlparse()
        query_params: Dictionary of query parameters (key -> list of values)
                     as returned by parse_qs()
    
    Returns:
        Reconstructed URL string
    """
    # Flatten query_params dict to list of (key, value) tuples
    # Note: parse_qs returns lists of values, so we need to flatten
    query_list = []
    for key, values in query_params.items():
        for value in values:
            query_list.append((key, value))
    
    # Encode query string
    query_string = urlencode(query_list)
    
    # Rebuild complete URL
    rebuilt_url = urlunparse((
        parsed_url.scheme,
        parsed_url.netloc,
        parsed_url.path,
        parsed_url.params,
        query_string,
        parsed_url.fragment
    ))
    
    return rebuilt_url


def sanitize_url(url: str, keys: set[str], verbose: bool = False) -> tuple[str, bool]:
    """
    Remove specified query parameters from a URL.
    
    Before sanitization, verifies that the URL can be reliably reconstructed from
    its parsed components. If reconstruction fails, the URL is treated as malformed
    and returned unchanged.
    
    Args:
        url: The URL to sanitize
        keys: Set of query parameter keys to remove
        verbose: Whether to print warnings for malformed URLs
    
    Returns:
        Tuple of (sanitized_url, was_sanitized)
        - sanitized_url: The URL with specified query parameters removed
        - was_sanitized: True if any parameters were removed, False otherwise
        If URL is malformed or cannot be reliably reconstructed, returns (original_url, False)
    """
    if not keys:
        return url, False
    
    try:
        parsed = urlparse(url)
        
        # If there's no query string, nothing to sanitize
        if not parsed.query:
            return url, False
        
        # Parse query parameters
        query_params = parse_qs(parsed.query, keep_blank_values=True)
        
        # Sanity check: verify we can reliably rebuild the URL from components
        # by attempting to reconstruct the original URL
        try:
            reconstructed_url = _rebuild_url_from_query_params(parsed, query_params)
            
            # Verify reconstruction matches original (allowing for encoding variations)
            # We parse both to normalize them for comparison
            if urlparse(reconstructed_url) != urlparse(url):
                raise ValueError("URL reconstruction does not match original")
        except Exception as e:
            if verbose:
                print(f"Warning: Could not reliably rebuild URL '{url}': {e}")
            return url, False
        
        # Track if we removed anything
        original_count = len(query_params)
        
        # Remove keys that match our sanitization list
        for key in keys:
            query_params.pop(key, None)
        
        was_sanitized = len(query_params) < original_count
        
        # If nothing was removed, return original URL
        if not was_sanitized:
            return url, False
        
        # Rebuild URL with sanitized query parameters
        sanitized = _rebuild_url_from_query_params(parsed, query_params)
        
        return sanitized, True
        
    except Exception as e:
        if verbose:
            print(f"Warning: Could not parse URL '{url}': {e}")
        return url, False


def find_all_definitions(text: str) -> list[dict]:
    """
    Find all markdown definitions in the text.
    
    A definition is a line starting with [id]: url
    
    Args:
        text: The text to search in
    
    Returns:
        List of dictionaries with keys:
        - 'id': The definition ID (string, could be alphanumeric like 'a1')
        - 'url': The URL string
        - 'line_start': Position where the line starts
        - 'line_end': Position where the line ends
        - 'url_start': Position where the URL starts
        - 'url_end': Position where the URL ends
    """
    results = []
    
    # Pattern: line starting with [id]: url [optional_title]
    # The ID can be alphanumeric (e.g., '1', 'a1', 'b2')
    # The URL is non-whitespace characters after ': '
    # Optional title follows (quoted string or parenthesized), which we ignore
    pattern = r'^\[([^\]]+)\]: (\S+)'
    
    for match in re.finditer(pattern, text, re.MULTILINE):
        line_start = match.start()
        line_end = match.end()
        
        def_id = match.group(1)
        url = match.group(2)
        
        # Calculate URL position
        # Format is: [id]: url
        # So URL starts after '[id]: '
        url_start = line_start + len(f"[{def_id}]: ")
        url_end = url_start + len(url)
        
        results.append({
            'id': def_id,
            'url': url,
            'line_start': line_start,
            'line_end': line_end,
            'url_start': url_start,
            'url_end': url_end
        })
    
    return results


def find_all_inline_links(text: str) -> list[dict]:
    """
    Find all inline markdown links in the text.
    
    An inline link has the format [text](url)
    
    Args:
        text: The text to search in
    
    Returns:
        List of dictionaries with keys:
        - 'text': The link text
        - 'url': The URL string
        - 'start': Position where the link starts
        - 'end': Position where the link ends
        - 'url_start': Position where the URL starts
        - 'url_end': Position where the URL ends
    """
    results = []
    
    # Pattern: [text](url)
    # text: anything except ]
    # url: anything except )
    pattern = r'\[([^\]]+)\]\(([^)]+)\)'
    
    for match in re.finditer(pattern, text):
        link_text = match.group(1)
        url = match.group(2)
        
        start = match.start()
        end = match.end()
        
        # Calculate URL position
        # Format is: [text](url)
        # URL starts after '[text]('
        url_start = start + len(f"[{link_text}](")
        url_end = url_start + len(url)
        
        results.append({
            'text': link_text,
            'url': url,
            'start': start,
            'end': end,
            'url_start': url_start,
            'url_end': url_end
        })
    
    return results


def find_all_autolinks(text: str) -> list[dict]:
    """
    Find all autolinks in the text.
    
    An autolink has the format <url> where url starts with http:// or https://
    
    Args:
        text: The text to search in
    
    Returns:
        List of dictionaries with keys:
        - 'url': The URL string (without angle brackets)
        - 'start': Position where the autolink starts (including <)
        - 'end': Position where the autolink ends (including >)
        - 'url_start': Position where the URL starts (after <)
        - 'url_end': Position where the URL ends (before >)
    """
    results = []
    
    # Pattern: <http://...> or <https://...>
    pattern = r'<(https?://[^>]+)>'
    
    for match in re.finditer(pattern, text):
        url = match.group(1)
        start = match.start()
        end = match.end()
        
        # URL starts after '<'
        url_start = start + 1
        url_end = end - 1
        
        results.append({
            'url': url,
            'start': start,
            'end': end,
            'url_start': url_start,
            'url_end': url_end
        })
    
    return results


def sanitize_markdown_urls(
    text: str, keys: set[str], all_links: bool = False, verbose: bool = False
) -> str:
    """
    Sanitize URLs in markdown text by removing specified query parameters.
    
    By default, only sanitizes reference-style definitions ([id]: url).
    If all_links=True, also sanitizes inline links [text](url) and autolinks <url>.
    
    Args:
        text: The markdown text to sanitize
        keys: Set of query parameter keys to remove
        all_links: If True, sanitize all link types; if False, only definitions
        verbose: If True, print warnings for malformed URLs
    
    Returns:
        Sanitized markdown text
    """
    if not keys:
        return text
    
    # Collect all URLs to sanitize with their positions
    urls_to_sanitize = []
    
    # Always process definitions
    definitions = find_all_definitions(text)
    for defn in definitions:
        urls_to_sanitize.append({
            'url': defn['url'],
            'start': defn['url_start'],
            'end': defn['url_end']
        })
    
    if all_links:
        # Also process inline links
        inline_links = find_all_inline_links(text)
        for link in inline_links:
            urls_to_sanitize.append({
                'url': link['url'],
                'start': link['url_start'],
                'end': link['url_end']
            })
        
        # Also process autolinks
        autolinks = find_all_autolinks(text)
        for link in autolinks:
            urls_to_sanitize.append({
                'url': link['url'],
                'start': link['url_start'],
                'end': link['url_end']
            })
    
    # Sort by position (reverse order) to maintain correct positions during replacement
    urls_to_sanitize.sort(key=lambda x: x['start'], reverse=True)
    
    # Replace URLs
    result = text
    sanitized_count = 0
    
    for url_info in urls_to_sanitize:
        original_url = url_info['url']
        sanitized_url, was_sanitized = sanitize_url(original_url, keys, verbose)
        
        if was_sanitized:
            result = result[:url_info['start']] + sanitized_url + result[url_info['end']:]
            sanitized_count += 1
    
    if verbose and sanitized_count > 0:
        print(f"Sanitized {sanitized_count} URL(s)")
    
    return result

