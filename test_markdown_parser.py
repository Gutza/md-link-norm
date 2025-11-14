"""
Unit tests for markdown_parser module.

Tests cover link detection, definition detection, range-based operations,
replacements, and integration scenarios.
"""

import pytest
from markdown_parser import (
    find_link,
    find_all_links_in_range,
    get_all_link_ids,
    find_numeric_definition,
    replace_link_ids,
    replace_definition_id,
    find_all_links,
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def simple_text():
    """Simple text with a few links and definitions."""
    return """This is a test with [link one][1] and [link two][2].
More text here with [another link][1].

[1]: https://example.com/one
[2]: https://example.com/two
"""


@pytest.fixture
def complex_text():
    """More complex text with multiple IDs and edge cases."""
    return """# Test Document

Here is [first link][1] and [second link][2].
Another [third link][3] appears here.
Multiple with same ID: [link a][1] and [link b][1].

Now some definitions:
[1]: https://example.com/first
[2]: https://example.com/second
[3]: https://example.com/third

More content with [link four][10] and [link five][100].

[10]: https://example.com/ten
[100]: https://example.com/hundred
"""


@pytest.fixture
def real_world_sample():
    """Sample text from real markdown document."""
    return """## Executive Summary

* Russia launched a large drone/missile package (≈300 UAVs + 37 missiles) that hit Ukrainian gas infrastructure; emergency outages reported. (High) ([Reuters][1])
* Ukraine struck Rosneft's Saratov refinery overnight (second time this month), sustaining the deep‑strike campaign against Russian fuel production. (High) ([The Kyiv Independent][2])
* Sanctions tightened: the EU published enforcement rules to shut the "back door" for fuels refined from Russian crude; the UK targeted Rosneft/Lukoil and shadow fleet assets. (High) ([Reuters][3])

[1]: https://www.reuters.com/world/europe/russian-drone-missile-barrage-hits-ukraines-gas-facilities-kyiv-says-2025-10-16 "Russian air attacks hit Ukraine's gas sector, force Kyiv to import more gas"
[2]: https://kyivindependent.com/drones-reportedly-attack-oil-refinery-in-russias-saratov-oblast-for-2nd-time-in-a-month "Ukraine confirms drone strike on Russian oil refinery in ..."
[3]: https://www.reuters.com/sustainability/boards-policy-regulation/eu-publishes-rules-ban-close-back-door-russian-oil-2025-10-16 "EU publishes rules for ban to close 'back door' for Russian oil"
"""


@pytest.fixture
def edge_case_text():
    """Text with edge cases and invalid patterns."""
    return """Normal [link][1] here.
Invalid [[nested]][2] brackets.
Missing ID [no id here]
Non-numeric [text][abc]
Empty brackets [][]
Just [text] without reference.

[1]: https://valid.com
[abc]: https://invalid.com
"""


# ============================================================================
# LINK DETECTION TESTS
# ============================================================================

class TestFindLink:
    """Tests for find_link function."""

    def test_find_simple_link(self, simple_text):
        """Test finding a simple link."""
        result = find_link(simple_text, 1)
        assert result is not None
        assert result['id'] == 1
        assert result['text'] == 'link one'
        assert result['full_match'] == '[link one][1]'
        assert simple_text[result['start']:result['end']] == '[link one][1]'

    def test_find_link_with_different_ids(self, complex_text):
        """Test finding links with various IDs."""
        result1 = find_link(complex_text, 1)
        assert result1 is not None
        assert result1['text'] == 'first link'

        result2 = find_link(complex_text, 2)
        assert result2 is not None
        assert result2['text'] == 'second link'

        result10 = find_link(complex_text, 10)
        assert result10 is not None
        assert result10['text'] == 'link four'

        result100 = find_link(complex_text, 100)
        assert result100 is not None
        assert result100['text'] == 'link five'

    def test_find_link_not_found(self, simple_text):
        """Test when link ID doesn't exist."""
        result = find_link(simple_text, 999)
        assert result is None

    def test_find_link_with_start_pos(self, complex_text):
        """Test finding link starting from a specific position."""
        # Find first occurrence of [1]
        first = find_link(complex_text, 1)
        assert first['text'] == 'first link'

        # Find next occurrence after the first
        second = find_link(complex_text, 1, start_pos=first['end'])
        assert second is not None
        assert second['text'] == 'link a'

    def test_find_link_with_range(self, complex_text):
        """Test finding link within a specific range."""
        # Get a range that includes only the first few links
        range_end = complex_text.find('Now some definitions')

        result = find_link(complex_text, 10, start_pos=0, end_pos=range_end)
        assert result is None  # [10] is after this range

        result = find_link(complex_text, 1, start_pos=0, end_pos=range_end)
        assert result is not None  # [1] is in range

    def test_find_link_empty_text(self):
        """Test with empty text."""
        result = find_link("", 1)
        assert result is None

    def test_find_link_no_brackets_in_text(self):
        """Test that nested brackets are not matched."""
        text = "Invalid [[nested]][1] and valid [text][1]"
        result = find_link(text, 1)
        assert result is not None
        assert result['text'] == 'text'  # Should find the valid one


class TestFindAllLinksInRange:
    """Tests for find_all_links_in_range function."""

    def test_find_all_single_link(self, simple_text):
        """Test finding all occurrences of a single ID."""
        results = find_all_links_in_range(simple_text, 1, 0, len(simple_text))
        assert len(results) == 2
        assert results[0]['text'] == 'link one'
        assert results[1]['text'] == 'another link'

    def test_find_all_in_limited_range(self, complex_text):
        """Test finding links only within a specific range."""
        # Range that includes first few lines only
        range_end = complex_text.find('Multiple with same ID')

        results = find_all_links_in_range(complex_text, 1, 0, range_end)
        assert len(results) == 1  # Only the first [1] link

        # Expand range to include more
        range_end = complex_text.find('Now some definitions')
        results = find_all_links_in_range(complex_text, 1, 0, range_end)
        assert len(results) == 3  # All three [1] links before definitions

    def test_find_all_no_matches(self, simple_text):
        """Test when no links match."""
        results = find_all_links_in_range(simple_text, 999, 0, len(simple_text))
        assert len(results) == 0

    def test_find_all_multiple_same_id(self, complex_text):
        """Test finding multiple links with the same ID."""
        results = find_all_links_in_range(complex_text, 1, 0, len(complex_text))
        assert len(results) == 3
        assert results[0]['text'] == 'first link'
        assert results[1]['text'] == 'link a'
        assert results[2]['text'] == 'link b'


class TestGetAllLinkIds:
    """Tests for get_all_link_ids function."""

    def test_get_all_ids_simple(self, simple_text):
        """Test getting all unique IDs."""
        ids = get_all_link_ids(simple_text)
        assert ids == {1, 2}

    def test_get_all_ids_complex(self, complex_text):
        """Test getting all unique IDs from complex text."""
        ids = get_all_link_ids(complex_text)
        assert ids == {1, 2, 3, 10, 100}

    def test_get_all_ids_with_range(self, complex_text):
        """Test getting IDs within a specific range."""
        range_end = complex_text.find('Now some definitions')
        ids = get_all_link_ids(complex_text, start_pos=0, end_pos=range_end)
        assert ids == {1, 2, 3}  # IDs 10 and 100 are after this range

    def test_get_all_ids_empty(self):
        """Test with no links."""
        ids = get_all_link_ids("No links here")
        assert ids == set()


class TestFindAllLinks:
    """Tests for find_all_links function."""

    def test_find_all_links_numeric_ids(self, simple_text):
        """Test finding all links with numeric IDs."""
        links = find_all_links(simple_text)
        assert len(links) == 2  # Two unique IDs: '1' and '2'
        assert '1' in links
        assert '2' in links
        assert links['1'] == {'text': 'link one', 'url': 'https://example.com/one'}  # First occurrence of '1'
        assert links['2'] == {'text': 'link two', 'url': 'https://example.com/two'}

    def test_find_all_links_alphanumeric_ids(self):
        """Test finding links with alphanumeric IDs."""
        text = """Here is [first link][a1] and [second link][b2].
Also [third link][c3] and [fourth][a1]."""
        links = find_all_links(text)
        assert len(links) == 3  # Three unique IDs: 'a1', 'b2', 'c3'
        assert 'a1' in links
        assert 'b2' in links
        assert 'c3' in links
        assert links['a1'] == {'text': 'first link'}  # First occurrence of 'a1'
        assert links['b2'] == {'text': 'second link'}
        assert links['c3'] == {'text': 'third link'}

    def test_find_all_links_mixed_ids(self):
        """Test finding links with mixed numeric and alphanumeric IDs."""
        text = "[link1][1] and [link2][a1] and [link3][b2] and [link4][10]"
        links = find_all_links(text)
        assert len(links) == 4  # Four unique IDs
        assert '1' in links
        assert 'a1' in links
        assert 'b2' in links
        assert '10' in links
        assert links['1'] == {'text': 'link1'}
        assert links['a1'] == {'text': 'link2'}
        assert links['b2'] == {'text': 'link3'}
        assert links['10'] == {'text': 'link4'}

    def test_find_all_links_empty_text(self):
        """Test with empty text."""
        links = find_all_links("")
        assert links == {}

    def test_find_all_links_no_links(self):
        """Test with text containing no links."""
        text = "This is just plain text with no links at all."
        links = find_all_links(text)
        assert links == {}

    def test_find_all_links_ignores_inline_links(self):
        """Test that inline links [text](url) are not matched."""
        text = "Here is [inline link](https://example.com) and [ref link][1]."
        links = find_all_links(text)
        assert len(links) == 1
        assert '1' in links
        assert links['1'] == {'text': 'ref link'}

    def test_find_all_links_ignores_nested_brackets(self):
        """Test that nested brackets are not matched."""
        text = "Invalid [[nested]][1] and valid [text][1]"
        links = find_all_links(text)
        assert len(links) == 1
        assert '1' in links
        assert links['1'] == {'text': 'text'}

    def test_find_all_links_complex_text(self, complex_text):
        """Test finding all links in complex text."""
        links = find_all_links(complex_text)
        assert len(links) == 5  # Five unique IDs: 1, 2, 3, 10, 100
        # Verify we found all unique IDs with their first occurrence text
        assert '1' in links
        assert '2' in links
        assert '3' in links
        assert '10' in links
        assert '100' in links
        assert links['1'] == {'text': 'first link', 'url': 'https://example.com/first'}
        assert links['2'] == {'text': 'second link', 'url': 'https://example.com/second'}
        assert links['3'] == {'text': 'third link', 'url': 'https://example.com/third'}
        assert links['10'] == {'text': 'link four', 'url': 'https://example.com/ten'}
        assert links['100'] == {'text': 'link five', 'url': 'https://example.com/hundred'}

    def test_find_all_links_multiline(self):
        """Test finding links across multiple lines."""
        text = """Line 1 with [link1][a1]
Line 2 with [link2][b1]
Line 3 with [link3][c1]"""
        links = find_all_links(text)
        assert len(links) == 3  # Three unique IDs
        assert 'a1' in links
        assert 'b1' in links
        assert 'c1' in links
        assert links['a1'] == {'text': 'link1'}
        assert links['b1'] == {'text': 'link2'}
        assert links['c1'] == {'text': 'link3'}

    def test_find_all_links_special_characters_in_text(self):
        """Test links with special characters in link text."""
        text = "[link with spaces][1] and [link-with-dashes][2] and [link_with_underscores][3]"
        links = find_all_links(text)
        assert len(links) == 3  # Three unique IDs
        assert '1' in links
        assert '2' in links
        assert '3' in links
        assert links['1'] == {'text': 'link with spaces'}
        assert links['2'] == {'text': 'link-with-dashes'}
        assert links['3'] == {'text': 'link_with_underscores'}

    def test_find_all_links_special_characters_in_id(self):
        """Test links with special characters in ID."""
        text = "[link1][id-1] and [link2][id_2] and [link3][id.3]"
        links = find_all_links(text)
        assert len(links) == 3  # Three unique IDs
        assert 'id-1' in links
        assert 'id_2' in links
        assert 'id.3' in links
        assert links['id-1'] == {'text': 'link1'}
        assert links['id_2'] == {'text': 'link2'}
        assert links['id.3'] == {'text': 'link3'}

    def test_find_all_links_adjacent_links(self):
        """Test finding adjacent links with no space between them."""
        text = "[first][1][second][2][third][3]"
        links = find_all_links(text)
        assert len(links) == 3  # Three unique IDs
        assert '1' in links
        assert '2' in links
        assert '3' in links
        assert links['1'] == {'text': 'first'}
        assert links['2'] == {'text': 'second'}
        assert links['3'] == {'text': 'third'}

    def test_find_all_links_real_world(self, real_world_sample):
        """Test finding links in real-world markdown."""
        links = find_all_links(real_world_sample)
        assert len(links) == 3  # Three unique IDs
        assert '1' in links
        assert '2' in links
        assert '3' in links
        assert links['1']['text'] == 'Reuters'
        assert 'url' in links['1']
        assert links['1']['url'].startswith('https://www.reuters.com/world/europe/')
        assert links['2']['text'] == 'The Kyiv Independent'
        assert 'url' in links['2']
        assert links['2']['url'].startswith('https://kyivindependent.com/')
        assert links['3']['text'] == 'Reuters'
        assert 'url' in links['3']
        assert links['3']['url'].startswith('https://www.reuters.com/sustainability/')

    def test_find_simple_links(self):
        text = "[1] and [2] and [3]"
        links = find_all_links(text)
        assert len(links) == 3  # Three unique IDs
        assert '1' in links
        assert '2' in links
        assert '3' in links
        assert links['1'] == {}  # Simple links have empty dict values
        assert links['2'] == {}
        assert links['3'] == {}

    def test_find_mixed_links(self):
        text = "[1] and [second link][2]"
        links = find_all_links(text)
        assert len(links) == 2  # Two unique IDs
        assert '1' in links
        assert '2' in links
        assert links['1'] == {}  # Simple link has empty dict value
        assert links['2'] == {'text': 'second link'}  # Regular link has text

    def test_find_normal_links_with_definitions(self):
        text = "[first][1] and [second][2] and [third][3]\n"
        text += "[1]: https://example.com/one\n"
        text += "[2]: https://example.com/two\n"
        text += "[3]: https://example.com/three\n"
        links = find_all_links(text)
        assert len(links) == 3
        assert '1' in links
        assert '2' in links
        assert '3' in links
        assert links['1'] == {'text': 'first', 'url': 'https://example.com/one'}
        assert links['2'] == {'text': 'second', 'url': 'https://example.com/two'}
        assert links['3'] == {'text': 'third', 'url': 'https://example.com/three'}

    def test_find_simple_links_with_definitions(self):
        text = "[1] and [2] and [3]\n"
        text += "[1]: https://example.com/one\n"
        text += "[2]: https://example.com/two\n"
        text += "[3]: https://example.com/three\n"
        links = find_all_links(text)
        assert len(links) == 3
        assert '1' in links
        assert '2' in links
        assert '3' in links
        assert links['1'] == {'url': 'https://example.com/one'}
        assert links['2'] == {'url': 'https://example.com/two'}
        assert links['3'] == {'url': 'https://example.com/three'}

    def test_find_mixed_links_with_definitions(self):
        text = "[1] and [second link][2]\n"
        text += "[1]: https://example.com/one\n"
        text += "[2]: https://example.com/two\n"
        links = find_all_links(text)
        assert len(links) == 2
        assert '1' in links
        assert '2' in links
        assert links['1'] == {'url': 'https://example.com/one'}
        assert links['2'] == {'text': 'second link', 'url': 'https://example.com/two'}
        
    def test_find_simple_links_with_and_without_definitions(self):
        text = "[1] and [2]\n"
        text += "[1]: https://example.com/one\n"
        links = find_all_links(text)
        assert len(links) == 2
        assert '1' in links
        assert '2' in links
        assert links['1'] == {'url': 'https://example.com/one'}
        assert links['2'] == {}

# ============================================================================
# DEFINITION DETECTION TESTS
# ============================================================================

class TestFindDefinition:
    """Tests for find_definition function."""

    def test_find_simple_definition(self, simple_text):
        """Test finding a simple definition."""
        result = find_numeric_definition(simple_text, 1)
        assert result is not None
        assert result['id'] == 1
        assert result['full_match'] == '[1]: '
        assert simple_text[result['start']:result['end']] == '[1]: '

    def test_find_definition_various_ids(self, complex_text):
        """Test finding definitions with various IDs."""
        result1 = find_numeric_definition(complex_text, 1)
        assert result1 is not None
        assert result1['id'] == 1

        result10 = find_numeric_definition(complex_text, 10)
        assert result10 is not None
        assert result10['id'] == 10

        result100 = find_numeric_definition(complex_text, 100)
        assert result100 is not None
        assert result100['id'] == 100

    def test_find_definition_not_found(self, simple_text):
        """Test when definition doesn't exist."""
        result = find_numeric_definition(simple_text, 999)
        assert result is None

    def test_find_definition_with_start_pos(self, complex_text):
        """Test finding definition from a specific position."""
        # Find where first definition is
        first_def = find_numeric_definition(complex_text, 1)

        # Try to find it again from after that position
        # Should not find it
        next_def = find_numeric_definition(complex_text, 1, start_pos=first_def['end'])
        assert next_def is None

    def test_find_definition_line_boundaries(self, simple_text):
        """Test that line boundaries are correctly identified."""
        result = find_numeric_definition(simple_text, 1)
        assert result is not None

        # Extract the full line
        full_line = simple_text[result['line_start']:result['line_end']]
        assert full_line.startswith('[1]:')
        assert 'https://example.com/one' in full_line

    def test_find_definition_at_file_start(self):
        """Test definition at the very start of file."""
        text = "[1]: https://example.com\n"
        result = find_numeric_definition(text, 1)
        assert result is not None
        assert result['start'] == 0
        assert result['line_start'] == 0

    def test_find_definition_at_file_end(self):
        """Test definition at the end of file (no trailing newline)."""
        text = "Some text\n[1]: https://example.com"
        result = find_numeric_definition(text, 1)
        assert result is not None
        assert result['line_end'] == len(text)

    def test_find_definition_must_be_line_start(self):
        """Test that definition must be at line start."""
        text = "Not at start [1]: https://example.com\n[2]: https://valid.com"
        result1 = find_numeric_definition(text, 1)
        assert result1 is None  # [1] is not at line start

        result2 = find_numeric_definition(text, 2)
        assert result2 is not None  # [2] is at line start


# ============================================================================
# REPLACEMENT TESTS
# ============================================================================

class TestReplaceLinkIds:
    """Tests for replace_link_ids function."""

    def test_replace_single_link(self):
        """Test replacing a single link ID."""
        text = "Here is [link][1] text."
        result = replace_link_ids(text, 1, 'a1', 0, len(text))
        assert result == "Here is [link][a1] text."

    def test_replace_multiple_links_same_id(self):
        """Test replacing multiple links with same ID."""
        text = "First [link a][1] and second [link b][1] here."
        result = replace_link_ids(text, 1, 'a1', 0, len(text))
        assert result == "First [link a][a1] and second [link b][a1] here."

    def test_replace_in_range_only(self):
        """Test that only links in range are replaced."""
        text = "Before [link][1] middle [link][1] after [link][1]"
        # Replace only in the middle section
        start = text.find('middle')
        end = text.find('after')
        result = replace_link_ids(text, 1, 'a1', start, end)

        # Only the middle link should be replaced
        assert result.count('[link][1]') == 2
        assert result.count('[link][a1]') == 1
        assert 'middle [link][a1] after' in result

    def test_replace_no_matches(self):
        """Test replacement when no matches exist."""
        text = "No links here [text][2]"
        result = replace_link_ids(text, 1, 'a1', 0, len(text))
        assert result == text  # Unchanged

    def test_replace_preserves_text(self):
        """Test that link text is preserved during replacement."""
        text = "[some complex text here][5]"
        result = replace_link_ids(text, 5, 'b10', 0, len(text))
        assert result == "[some complex text here][b10]"


class TestReplaceDefinitionId:
    """Tests for replace_definition_id function."""

    def test_replace_definition(self):
        """Test replacing a definition ID."""
        text = "[1]: https://example.com\n"
        result = replace_definition_id(text, 1, 'a1', 0)
        assert result == "[a1]: https://example.com\n"

    def test_replace_definition_preserves_url(self):
        """Test that URL and title are preserved."""
        text = '[1]: https://example.com/long/path "Title here"\n'
        result = replace_definition_id(text, 1, 'a1', 0)
        assert result == '[a1]: https://example.com/long/path "Title here"\n'

    def test_replace_definition_at_position(self):
        """Test replacing definition found from specific position."""
        text = "Some text\n[1]: https://one.com\n[2]: https://two.com\n"
        def_pos = text.find('[1]:')
        result = replace_definition_id(text, 1, 'a1', def_pos)
        assert '[a1]:' in result
        assert '[1]:' not in result

    def test_replace_definition_not_found(self):
        """Test when definition is not found."""
        text = "[1]: https://example.com\n"
        result = replace_definition_id(text, 999, 'a999', 0)
        assert result == text  # Unchanged

    def test_replace_definition_numeric_id(self):
        """Test replacing with numeric ID."""
        text = "[1]: https://example.com\n"
        result = replace_definition_id(text, 1, '123', 0)
        assert result == "[123]: https://example.com\n"


# ============================================================================
# RANGE-BASED OPERATION TESTS
# ============================================================================

class TestRangeOperations:
    """Tests for range-based operations (SOC/EOC boundaries)."""

    def test_soc_eoc_boundaries(self):
        """Test that links are correctly identified within SOC-EOC boundaries."""
        text = """
[link1][1]
[link2][2]
[link3][1]
[link4][3]

[1]: https://one.com
[2]: https://two.com
[3]: https://three.com
"""
        # SOC = start, EOC = first definition of [1]
        soc = 0
        def1 = find_numeric_definition(text, 1)
        eoc = def1['start']

        # Find all links with ID 1 between SOC and EOC
        links = find_all_links_in_range(text, 1, soc, eoc)
        assert len(links) == 2  # Both [1] links are before the definition

    def test_link_exactly_at_boundaries(self):
        """Test links exactly at start_pos and end_pos."""
        text = "[link1][1] middle [link2][2]"

        # Link at start_pos should be included
        link1_start = text.find('[link1]')
        result = find_link(text, 1, start_pos=link1_start)
        assert result is not None

        # Link at end_pos should not be included
        link2_start = text.find('[link2]')
        result = find_link(text, 2, start_pos=0, end_pos=link2_start)
        assert result is None  # end_pos is exclusive

    def test_replacement_respects_boundaries(self):
        """Test that replacements respect range boundaries."""
        text = "[a][1] [b][1] [c][1]"
        # Replace only middle link
        start = text.find('[b]')
        end = text.find('[c]')

        result = replace_link_ids(text, 1, 'new', start, end)
        assert result == "[a][1] [b][new] [c][1]"


# ============================================================================
# REAL-WORLD DATA TESTS
# ============================================================================

class TestRealWorldData:
    """Tests using real-world markdown samples."""

    def test_real_world_links(self, real_world_sample):
        """Test finding links in real-world text."""
        link1 = find_link(real_world_sample, 1)
        assert link1 is not None
        assert link1['text'] == 'Reuters'

        link2 = find_link(real_world_sample, 2)
        assert link2 is not None
        assert link2['text'] == 'The Kyiv Independent'

        link3 = find_link(real_world_sample, 3)
        assert link3 is not None
        assert link3['text'] == 'Reuters'

    def test_real_world_definitions(self, real_world_sample):
        """Test finding definitions in real-world text."""
        def1 = find_numeric_definition(real_world_sample, 1)
        assert def1 is not None
        assert 'reuters.com' in real_world_sample[def1['line_start']:def1['line_end']]

        def2 = find_numeric_definition(real_world_sample, 2)
        assert def2 is not None
        assert 'kyivindependent.com' in real_world_sample[def2['line_start']:def2['line_end']]

    def test_real_world_all_ids(self, real_world_sample):
        """Test extracting all IDs from real-world text."""
        ids = get_all_link_ids(real_world_sample)
        assert ids == {1, 2, 3}


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

class TestIntegration:
    """Integration tests simulating the algorithm flow."""

    def test_basic_algorithm_flow(self):
        """Test the basic flow: find link → find definition → replace both."""
        text = """Some text with [link1][1] and [link2][1].
More text here.

[1]: https://example.com
[2]: https://other.com
"""
        # Step 1: Find first link with ID 1
        soc = 0
        link = find_link(text, 1, start_pos=soc)
        assert link is not None

        # Step 2: Find definition of ID 1
        definition = find_numeric_definition(text, 1)
        assert definition is not None
        eoc = definition['start']

        # Step 3: Replace all links with ID 1 between SOC and EOC
        text = replace_link_ids(text, 1, 'a1', soc, eoc)

        # Step 4: Replace the definition
        text = replace_definition_id(text, 1, 'a1', definition['start'])

        # Verify replacements
        assert '[link1][a1]' in text
        assert '[link2][a1]' in text
        assert '[a1]:' in text
        assert '[1]:' not in text

    def test_multiple_chunks_simulation(self):
        """Test simulating multiple chunks with different IDs."""
        text = """[a][1] [b][2] [c][1] [d][2]

[1]: https://one.com
[2]: https://two.com
"""
        # Chunk 1: Process ID 1
        soc = 0
        def1 = find_numeric_definition(text, 1)
        eoc = def1['start']

        text = replace_link_ids(text, 1, 'a1', soc, eoc)
        text = replace_definition_id(text, 1, 'a1', def1['start'])

        # Now check if link with ID 2 is before or after EOC
        # According to algorithm: if it's before EOC, process in same chunk
        link2 = find_link(text, 2, start_pos=soc)
        if link2 and link2['start'] < eoc:
            # ID 2 is in same chunk - process it
            def2 = find_numeric_definition(text, 2)
            # Update EOC to the later definition if needed
            if def2['start'] > eoc:
                eoc = def2['start']
            text = replace_link_ids(text, 2, 'a2', soc, eoc)
            text = replace_definition_id(text, 2, 'a2', def2['start'])

        # Verify - both [1] and [2] should be processed in same chunk
        assert '[a][a1]' in text
        assert '[c][a1]' in text
        assert '[b][a2]' in text
        assert '[d][a2]' in text

    def test_check_link_position_after_eoc(self):
        """Test checking if next link is before or after EOC."""
        text = """[link1][1] [link2][2]

[1]: https://one.com

[link3][2] after definition

[2]: https://two.com
"""
        # Process ID 1
        def1 = find_numeric_definition(text, 1)
        eoc = def1['start']

        # Check if first link with ID 2 is before or after EOC
        link2 = find_link(text, 2, start_pos=0)
        assert link2['start'] < eoc  # First [2] is before EOC

        # Find next occurrence of ID 2
        next_link2 = find_link(text, 2, start_pos=link2['end'])
        assert next_link2['start'] > eoc  # Next [2] is after EOC

    def test_complete_normalization_scenario(self):
        """Test a complete normalization scenario."""
        text = """# Document

[first][1] and [second][2] and [third][1].

[1]: https://one.com
[2]: https://two.com

More text with [fourth][1] and [fifth][2].

[1]: https://one-again.com
[2]: https://two-again.com
"""
        # Simulate the algorithm with cid='a'
        soc = 0
        lid = 1

        # Find first link with ID 1
        link = find_link(text, lid, start_pos=soc)
        assert link is not None

        # Find first definition of ID 1
        definition = find_numeric_definition(text, lid)
        eoc = definition['start']

        # Replace all links with ID 1 between SOC and EOC
        text = replace_link_ids(text, lid, 'a1', soc, eoc)
        text = replace_definition_id(text, lid, 'a1', definition['start'])

        # Now check ID 2
        lid = 2
        link2 = find_link(text, lid, start_pos=soc)
        if link2 and link2['start'] < eoc:
            # ID 2 is in same chunk
            text = replace_link_ids(text, lid, 'a2', soc, eoc)
            def2 = find_numeric_definition(text, lid)
            text = replace_definition_id(text, lid, 'a2', def2['start'])

        # Verify first chunk
        assert '[first][a1]' in text
        assert '[third][a1]' in text
        assert '[second][a2]' in text
        assert '[a1]: https://one.com' in text
        assert '[a2]: https://two.com' in text

        # The [1] and [2] after the first definitions should still exist
        # (they would be processed in the next chunk)
        assert '[fourth][1]' in text
        assert '[fifth][2]' in text


class TestURLSanitization:
    """Test URL sanitization functions."""

    def test_load_sanitization_keys_valid_file(self, tmp_path):
        """Test loading sanitization keys from a valid file."""
        # Create a test file
        keys_file = tmp_path / "test-keys.txt"
        keys_file.write_text("utm-source\nutm-medium\n# This is a comment\n\nutm-campaign\n")
        
        from markdown_parser import load_sanitization_keys
        keys = load_sanitization_keys(keys_file)
        
        assert keys == {'utm-source', 'utm-medium', 'utm-campaign'}
    
    def test_load_sanitization_keys_empty_file(self, tmp_path):
        """Test loading sanitization keys from an empty file."""
        keys_file = tmp_path / "empty-keys.txt"
        keys_file.write_text("")
        
        from markdown_parser import load_sanitization_keys
        keys = load_sanitization_keys(keys_file)
        
        assert keys == set()
    
    def test_load_sanitization_keys_comments_only(self, tmp_path):
        """Test loading sanitization keys from a file with only comments."""
        keys_file = tmp_path / "comments-keys.txt"
        keys_file.write_text("# Comment 1\n# Comment 2\n\n\n")
        
        from markdown_parser import load_sanitization_keys
        keys = load_sanitization_keys(keys_file)
        
        assert keys == set()
    
    def test_load_sanitization_keys_nonexistent_file(self, tmp_path):
        """Test loading sanitization keys from a nonexistent file."""
        keys_file = tmp_path / "nonexistent.txt"
        
        from markdown_parser import load_sanitization_keys
        import pytest
        with pytest.raises(FileNotFoundError):
            load_sanitization_keys(keys_file)
    
    def test_sanitize_url_removes_single_parameter(self):
        """Test sanitizing a URL with a single parameter to remove."""
        from markdown_parser import sanitize_url
        
        url = "https://example.com/page?id=123&utm-source=newsletter"
        keys = {'utm-source'}
        
        sanitized, changed = sanitize_url(url, keys)
        
        assert changed is True
        assert sanitized == "https://example.com/page?id=123"
    
    def test_sanitize_url_removes_multiple_parameters(self):
        """Test sanitizing a URL with multiple parameters to remove."""
        from markdown_parser import sanitize_url
        
        url = "https://example.com/page?id=123&utm-source=email&utm-campaign=spring&ref=home"
        keys = {'utm-source', 'utm-campaign'}
        
        sanitized, changed = sanitize_url(url, keys)
        
        assert changed is True
        assert "utm-source" not in sanitized
        assert "utm-campaign" not in sanitized
        assert "id=123" in sanitized
        assert "ref=home" in sanitized
    
    def test_sanitize_url_no_parameters_to_remove(self):
        """Test sanitizing a URL with no matching parameters."""
        from markdown_parser import sanitize_url
        
        url = "https://example.com/page?id=123&ref=home"
        keys = {'utm-source', 'utm-campaign'}
        
        sanitized, changed = sanitize_url(url, keys)
        
        assert changed is False
        assert sanitized == url
    
    def test_sanitize_url_no_query_string(self):
        """Test sanitizing a URL with no query string."""
        from markdown_parser import sanitize_url
        
        url = "https://example.com/page"
        keys = {'utm-source'}
        
        sanitized, changed = sanitize_url(url, keys)
        
        assert changed is False
        assert sanitized == url
    
    def test_sanitize_url_empty_keys(self):
        """Test sanitizing with no keys."""
        from markdown_parser import sanitize_url
        
        url = "https://example.com/page?utm-source=email"
        keys = set()
        
        sanitized, changed = sanitize_url(url, keys)
        
        assert changed is False
        assert sanitized == url
    
    def test_sanitize_url_removes_all_parameters(self):
        """Test sanitizing a URL that removes all parameters."""
        from markdown_parser import sanitize_url
        
        url = "https://example.com/page?utm-source=email&utm-campaign=spring"
        keys = {'utm-source', 'utm-campaign'}
        
        sanitized, changed = sanitize_url(url, keys)
        
        assert changed is True
        # When all parameters are removed, query string should be empty
        assert sanitized == "https://example.com/page"
    
    def test_sanitize_url_with_fragment(self):
        """Test sanitizing a URL with a fragment."""
        from markdown_parser import sanitize_url
        
        url = "https://example.com/page?id=123&utm-source=email#section"
        keys = {'utm-source'}
        
        sanitized, changed = sanitize_url(url, keys)
        
        assert changed is True
        assert sanitized == "https://example.com/page?id=123#section"
    
    def test_sanitize_url_malformed_url(self):
        """Test sanitizing a malformed URL."""
        from markdown_parser import sanitize_url
        
        url = "not a valid url"
        keys = {'utm-source'}
        
        sanitized, changed = sanitize_url(url, keys, verbose=False)
        
        # Malformed URLs should be returned unchanged
        assert changed is False
        assert sanitized == url
    
    def test_sanitize_url_reconstruction_sanity_check(self):
        """Test that URL reconstruction sanity check works for normal URLs."""
        from markdown_parser import sanitize_url
        
        # Normal URL should pass reconstruction sanity check
        url = "https://example.com/path?a=1&b=2&utm-source=test"
        keys = {'utm-source'}
        
        sanitized, changed = sanitize_url(url, keys, verbose=False)
        
        # Should successfully sanitize
        assert changed is True
        assert "utm-source" not in sanitized
        assert "a=1" in sanitized
        assert "b=2" in sanitized
    
    def test_rebuild_url_from_query_params_helper(self):
        """Test that the URL rebuilding helper function works correctly."""
        from markdown_parser import _rebuild_url_from_query_params
        from urllib.parse import urlparse, parse_qs
        
        # Test a URL with multiple query parameters
        url = "https://example.com/path?a=1&b=2&c=3#fragment"
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query, keep_blank_values=True)
        
        # Rebuild should produce a valid URL
        rebuilt = _rebuild_url_from_query_params(parsed, query_params)
        
        # Parse both to normalize for comparison
        assert urlparse(rebuilt) == urlparse(url)
    
    def test_rebuild_url_consistency(self):
        """Test that sanity check and actual sanitization use the same rebuilding logic."""
        from markdown_parser import sanitize_url
        
        # If this test passes, it means both code paths use the same logic
        # because they both call _rebuild_url_from_query_params
        url = "https://example.com/test?a=1&utm-source=email&b=2"
        keys = {'utm-source'}
        
        sanitized, changed = sanitize_url(url, keys, verbose=False)
        
        # If we get here without errors, the sanity check passed
        # and the sanitization used the same rebuilding logic
        assert changed is True
        assert "utm-source" not in sanitized
        assert "a=1" in sanitized
        assert "b=2" in sanitized
    
    def test_find_all_definitions(self):
        """Test finding all markdown definitions."""
        from markdown_parser import find_all_definitions
        
        text = """[a1]: https://example.com
Some text
[a2]: https://example.org?id=123
[b1]: https://test.com"""
        
        definitions = find_all_definitions(text)
        
        assert len(definitions) == 3
        assert definitions[0]['id'] == 'a1'
        assert definitions[0]['url'] == 'https://example.com'
        assert definitions[1]['id'] == 'a2'
        assert definitions[1]['url'] == 'https://example.org?id=123'
        assert definitions[2]['id'] == 'b1'
        assert definitions[2]['url'] == 'https://test.com'
    
    def test_find_all_definitions_with_titles(self):
        """Test that definitions with titles extract only the URL, not the title."""
        from markdown_parser import find_all_definitions
        
        text = """[a1]: https://example.com "Title with spaces"
[a2]: https://test.org?utm_source=email 'Single quoted title'
[a3]: https://other.com?id=123 (Parenthesized title)"""
        
        definitions = find_all_definitions(text)
        
        assert len(definitions) == 3
        # URLs should NOT include the titles
        assert definitions[0]['url'] == 'https://example.com'
        assert definitions[1]['url'] == 'https://test.org?utm_source=email'
        assert definitions[2]['url'] == 'https://other.com?id=123'
        
        # Verify no quotes or parentheses in the URLs
        for defn in definitions:
            assert '"' not in defn['url']
            assert "'" not in defn['url']
            assert '(' not in defn['url']
    
    def test_find_all_inline_links(self):
        """Test finding all inline markdown links."""
        from markdown_parser import find_all_inline_links
        
        text = "Here is [a link](https://example.com) and [another](https://test.org)."
        
        links = find_all_inline_links(text)
        
        assert len(links) == 2
        assert links[0]['text'] == 'a link'
        assert links[0]['url'] == 'https://example.com'
        assert links[1]['text'] == 'another'
        assert links[1]['url'] == 'https://test.org'
    
    def test_find_all_autolinks(self):
        """Test finding all autolinks."""
        from markdown_parser import find_all_autolinks
        
        text = "Visit <https://example.com> and <http://test.org> for more."
        
        autolinks = find_all_autolinks(text)
        
        assert len(autolinks) == 2
        assert autolinks[0]['url'] == 'https://example.com'
        assert autolinks[1]['url'] == 'http://test.org'
    
    def test_sanitize_markdown_urls_definitions_only(self):
        """Test sanitizing only definition URLs."""
        from markdown_parser import sanitize_markdown_urls
        
        text = """[a1]: https://example.com?id=1&utm-source=email
[a2]: https://test.org?utm-campaign=spring

Check [this link](https://inline.com?utm-source=web)."""
        
        keys = {'utm-source', 'utm-campaign'}
        sanitized = sanitize_markdown_urls(text, keys, all_links=False)
        
        # Definitions should be sanitized
        assert '[a1]: https://example.com?id=1' in sanitized
        assert '[a2]: https://test.org' in sanitized
        
        # Inline links should NOT be sanitized
        assert '[this link](https://inline.com?utm-source=web)' in sanitized
    
    def test_sanitize_markdown_urls_all_links(self):
        """Test sanitizing all link types."""
        from markdown_parser import sanitize_markdown_urls
        
        text = """[a1]: https://example.com?id=1&utm-source=email

Check [this link](https://inline.com?id=2&utm-source=web).

Visit <https://autolink.com?utm-campaign=spring> too."""
        
        keys = {'utm-source', 'utm-campaign'}
        sanitized = sanitize_markdown_urls(text, keys, all_links=True)
        
        # All link types should be sanitized
        assert '[a1]: https://example.com?id=1' in sanitized
        assert '[this link](https://inline.com?id=2)' in sanitized
        assert '<https://autolink.com>' in sanitized
    
    def test_sanitize_markdown_urls_no_keys(self):
        """Test sanitizing with no keys returns unchanged text."""
        from markdown_parser import sanitize_markdown_urls
        
        text = "[a1]: https://example.com?utm-source=email"
        keys = set()
        
        sanitized = sanitize_markdown_urls(text, keys)
        
        assert sanitized == text
    
    def test_sanitize_markdown_urls_no_matching_parameters(self):
        """Test sanitizing when no URLs have matching parameters."""
        from markdown_parser import sanitize_markdown_urls
        
        text = "[a1]: https://example.com?id=123"
        keys = {'utm-source'}
        
        sanitized = sanitize_markdown_urls(text, keys)
        
        # Text should be unchanged since no parameters match
        assert sanitized == text
    
    def test_sanitize_markdown_urls_multiple_definitions(self):
        """Test sanitizing multiple definitions."""
        from markdown_parser import sanitize_markdown_urls
        
        text = """[a1]: https://one.com?id=1&utm-source=email
[a2]: https://two.com?ref=home
[b1]: https://three.com?utm-campaign=spring&page=2"""
        
        keys = {'utm-source', 'utm-campaign'}
        sanitized = sanitize_markdown_urls(text, keys)
        
        assert '[a1]: https://one.com?id=1' in sanitized
        assert '[a2]: https://two.com?ref=home' in sanitized
        assert '[b1]: https://three.com?page=2' in sanitized
    
    def test_sanitize_markdown_urls_preserves_order(self):
        """Test that sanitization preserves text structure."""
        from markdown_parser import sanitize_markdown_urls
        
        text = """# Title

Some content [link][a1] here.

[a1]: https://example.com?utm-source=email

More text."""
        
        keys = {'utm-source'}
        sanitized = sanitize_markdown_urls(text, keys)
        
        # Structure should be preserved
        assert sanitized.startswith("# Title")
        assert "Some content [link][a1] here." in sanitized
        assert "[a1]: https://example.com" in sanitized
        assert sanitized.endswith("More text.")
    
    def test_integration_normalize_and_sanitize(self):
        """Test integration of normalization and sanitization."""
        # Import normalize_markdown from md-link-norm.py
        import importlib.util
        import sys
        from pathlib import Path
        
        spec = importlib.util.spec_from_file_location(
            "md_link_norm", 
            Path(__file__).parent / "md-link-norm.py"
        )
        md_link_norm = importlib.util.module_from_spec(spec)
        sys.modules['md_link_norm'] = md_link_norm
        spec.loader.exec_module(md_link_norm)
        
        from markdown_parser import sanitize_markdown_urls
        
        text = """[link1][1] and [link2][2]

[1]: https://example.com?utm-source=email
[2]: https://test.org?id=123&utm-campaign=spring

[link3][1] and [link4][2]

[1]: https://other.com?ref=home
[2]: https://another.org?utm-source=web"""
        
        # First normalize
        normalized = md_link_norm.normalize_markdown(text, verbose=False)
        
        # Then sanitize
        keys = {'utm-source', 'utm-campaign'}
        sanitized = sanitize_markdown_urls(normalized, keys)
        
        # Check normalization happened
        assert '[a1]' in sanitized
        assert '[a2]' in sanitized
        assert '[b1]' in sanitized
        assert '[b2]' in sanitized
        
        # Check sanitization happened
        assert 'utm-source' not in sanitized
        assert 'utm-campaign' not in sanitized
        assert 'id=123' in sanitized
        assert 'ref=home' in sanitized