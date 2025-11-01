"""
Markdown link and definition parser for renormalization.

This module provides functions to identify and manipulate markdown links
of the form [text][id] and definitions of the form [id]: url.
"""

import re
from typing import Optional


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


def find_definition(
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
    definition = find_definition(text, old_id, def_position)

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

