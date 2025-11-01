"""
Markdown Link Renormalizer - Main CLI entry point.

This script renormalizes markdown links in a collated document, ensuring
each chunk has unique link IDs following the pattern: a1, a2, b1, b2, etc.
"""

import argparse
import sys
from pathlib import Path
from markdown_parser import (
    find_link,
    find_definition,
    replace_link_ids,
    replace_definition_id,
)


def generate_chunk_id(index: int) -> str:
    """
    Generate chunk IDs in Excel-like column naming: a, b, c...z, aa, ab, ac...
    
    Args:
        index: Zero-based index (0='a', 1='b', 25='z', 26='aa', etc.)
    
    Returns:
        String chunk ID
    
    Examples:
        >>> generate_chunk_id(0)
        'a'
        >>> generate_chunk_id(25)
        'z'
        >>> generate_chunk_id(26)
        'aa'
        >>> generate_chunk_id(27)
        'ab'
    """
    result = ""
    # Convert to 1-based for easier calculation
    index += 1
    
    while index > 0:
        # Get remainder (1-26 maps to a-z)
        index -= 1
        result = chr(ord('a') + (index % 26)) + result
        index //= 26
    
    return result


def renormalize_markdown(text: str, verbose: bool = False) -> str:
    """
    Renormalize markdown links according to the algorithm.
    
    Algorithm:
    1. Initialize SOC=0, lid=1, cid='a'
    2. Find first link with ID lid between SOC and end
    3. If no link found, done
    4. Find first definition of lid, set as EOC
    5. Replace all links with lid between SOC-EOC with {cid}{lid}
    6. Replace first definition of lid with {cid}{lid}
    7. Increment lid, check if next link is before/after EOC
       - If before EOC: continue with same chunk
       - If after EOC or not found: start new chunk
    
    Args:
        text: Input markdown text
        verbose: Print progress information
    
    Returns:
        Renormalized markdown text
    """
    soc = 0  # Start of chunk
    lid = 1  # Link ID
    cid_index = 0  # Chunk ID index (0='a', 1='b', etc.)
    
    if verbose:
        print(f"Starting renormalization...")
        print(f"Document length: {len(text)} characters")
    
    while True:
        cid = generate_chunk_id(cid_index)
        
        if verbose:
            print(f"\n--- Chunk '{cid}' (SOC={soc}, starting with lid={lid}) ---")
        
        # Process all link IDs in current chunk
        while True:
            # Step 2: Find first link with ID lid between SOC and end
            link = find_link(text, lid, start_pos=soc)
            
            if link is None:
                # No more links with this ID - we're done!
                if verbose:
                    print(f"No link found with ID {lid}. Renormalization complete.")
                return text
            
            if verbose:
                print(f"  Found link [{lid}] at position {link['start']}")
            
            # Step 3: Find first definition of lid (search entire document)
            definition = find_definition(text, lid, start_pos=0)
            
            if definition is None:
                if verbose:
                    print(f"  WARNING: No definition found for link ID {lid}, skipping")
                lid += 1
                continue
            
            eoc = definition['start']
            
            if verbose:
                print(f"  Found definition [{lid}] at position {eoc}")
            
            # Step 4: Replace all links with lid between SOC and EOC with {cid}{lid}
            new_id = f"{cid}{lid}"
            if verbose:
                print(f"  Replacing link IDs {lid} -> {new_id} in range [{soc}, {eoc})")
            
            text = replace_link_ids(text, lid, new_id, soc, eoc)
            
            # Step 5: Replace the first definition
            text = replace_definition_id(text, lid, new_id, definition['start'])
            
            if verbose:
                print(f"  Replaced definition [{lid}] -> [{new_id}]")
            
            # Step 6: Increment lid and check position of next link
            lid += 1
            next_link = find_link(text, lid, start_pos=soc)
            
            if next_link is None:
                # No more links with next ID - start new chunk
                if verbose:
                    print(f"  No link found with ID {lid}. Starting new chunk.")
                soc = eoc + 1
                lid = 1
                cid_index += 1
                break
            
            if next_link['start'] >= eoc:
                # Next link is after EOC - start new chunk
                if verbose:
                    print(f"  Next link [{lid}] at {next_link['start']} is after EOC ({eoc}). Starting new chunk.")
                soc = eoc + 1
                lid = 1
                cid_index += 1
                break
            
            # Next link is before EOC - continue in same chunk
            if verbose:
                print(f"  Next link [{lid}] at {next_link['start']} is before EOC ({eoc}). Continuing in chunk '{cid}'.")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Renormalize markdown links in a collated document.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py document.md
  python main.py document.md --verbose
  python main.py data/denormalized-sample1.md -v

The output file will be named: {input}.renormalized.md
        """
    )
    
    parser.add_argument(
        "input_file",
        type=str,
        help="Input markdown file to renormalize"
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Print detailed progress information"
    )
    
    args = parser.parse_args()
    
    # Validate input file
    input_path = Path(args.input_file)
    
    if not input_path.exists():
        print(f"Error: Input file does not exist: {input_path}", file=sys.stderr)
        sys.exit(1)
    
    if not input_path.is_file():
        print(f"Error: Input path is not a file: {input_path}", file=sys.stderr)
        sys.exit(1)
    
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            f.read(1)  # Test readability
    except PermissionError:
        print(f"Error: No permission to read file: {input_path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: Cannot read file {input_path}: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Generate output filename
    output_path = input_path.parent / f"{input_path.stem}.renormalized{input_path.suffix}"
    
    # Validate output path writability
    output_parent = output_path.parent
    if not output_parent.exists():
        print(f"Error: Output directory does not exist: {output_parent}", file=sys.stderr)
        sys.exit(1)
    
    if not output_parent.is_dir():
        print(f"Error: Output parent path is not a directory: {output_parent}", file=sys.stderr)
        sys.exit(1)
    
    # Check write permissions by attempting to create/touch the file
    try:
        # Test if we can write to the output location
        output_path.touch(exist_ok=True)
        if not output_path.exists():
            # This shouldn't happen, but check anyway
            raise PermissionError("Cannot create output file")
    except PermissionError:
        print(f"Error: No permission to write to: {output_path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: Cannot write to {output_path}: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Read input file
    if args.verbose:
        print(f"Reading input file: {input_path}")
    
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            text = f.read()
    except Exception as e:
        print(f"Error reading file {input_path}: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Renormalize
    try:
        renormalized_text = renormalize_markdown(text, verbose=args.verbose)
    except Exception as e:
        print(f"Error during renormalization: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)
    
    # Write output file
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(renormalized_text)
    except Exception as e:
        print(f"Error writing output file {output_path}: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Success
    print(f"Successfully renormalized: {input_path}")
    print(f"Output written to: {output_path}")
    
    if args.verbose:
        print(f"\nOutput file size: {len(renormalized_text)} characters")


if __name__ == "__main__":
    main()
