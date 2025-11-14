"""
Markdown Link Recover - Main CLI entry point.

This script recovers links lost during aggregation by collecting all the links in the collated
document, and then filling in the missing links in the aggregated document.
"""

import argparse
import sys
from pathlib import Path
from markdown_parser import (
    find_numeric_definition,
    find_all_links
)

def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Recover links lost during aggregation.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-c", "--collated-document", type=str, help="The collated document to recover links from.")
    parser.add_argument("-a", "--aggregated_document", type=str, help="The aggregated document to recover links into.")
    args = parser.parse_args()

    # Validate input files
    collated_document = Path(args.collated_document)
    aggregated_document = Path(args.aggregated_document)
    
    if not collated_document.exists():
        print(f"Error: Collated document does not exist: {collated_document}", file=sys.stderr)
        sys.exit(1)
    
    if not aggregated_document.exists():
        print(f"Error: Aggregated document does not exist: {aggregated_document}", file=sys.stderr)
        sys.exit(1)
    
    if not collated_document.is_file():
        print(f"Error: Collated document is not a file: {collated_document}", file=sys.stderr)
        sys.exit(1)
    
    if not aggregated_document.is_file():
        print(f"Error: Aggregated document is not a file: {aggregated_document}", file=sys.stderr)
        sys.exit(1)
    
    # Read the collated document
    with open(collated_document, 'r', encoding='utf-8') as f:
        collated_text = f.read()
    
    # Extract the links from the collated document
    original_links = find_all_links(collated_text)
    
    # Read the aggregated document
    with open(aggregated_document, 'r', encoding='utf-8') as f:
        aggregated_text = f.read()
    
    # Recover the links in the aggregated document
    aggregated_links = find_all_links(aggregated_text)

    has_unfixable_errors = False
    links_to_recover = []
    for aggregated_link_id in aggregated_links:
        if aggregated_link_id not in original_links:
            # Deal breaker
            has_unfixable_errors = True
            print(f"Link #{aggregated_link_id} from the aggregated document was not found in the collated document", file=sys.stderr)
            continue

        if 'url' not in aggregated_links[aggregated_link_id]:
            # This is what we have to recover
            if aggregated_link_id in links_to_recover:
                continue # We've already added this link to the list
            links_to_recover.append(aggregated_link_id)
            continue

        if original_links[aggregated_link_id]['url'] == aggregated_links[aggregated_link_id]['url']:
            # These are already fine
            continue

        if original_links[aggregated_link_id]['url'] != aggregated_links[aggregated_link_id]['url']:
            # These are deal breakers
            has_unfixable_errors = True
            print(f"Link #{aggregated_link_id} from the aggregated document has a different URL than the collated document", file=sys.stderr)
            print(f"Original URL:   {original_links[aggregated_link_id]['url']}")
            print(f"Aggregated URL: {aggregated_links[aggregated_link_id]['url']}")

            # Sanity check: does the aggregated URL even exist in the collated document?
            equivalent_original_link_id = None
            for original_link_id, original_link_info in original_links.items():
                if original_link_info['url'] == aggregated_links[aggregated_link_id]['url']:
                    equivalent_original_link_id = original_link_id  
                    break

            if equivalent_original_link_id is not None:
                print(f"The aggregated URL exists in the collated document as link #{equivalent_original_link_id}")
            else:
                print(f"The aggregated URL does not exist in the collated document", file=sys.stderr)

        print("---")

    if has_unfixable_errors:
        print("The errors above are unfixable by this script. Please fix the errors manually and run the script again.", file=sys.stderr)
        print("Hint: if you still have access to the LLM aggregation context, you can typically just copy/paste the errors above in the chat.")
        sys.exit(1)

    if len(links_to_recover) == 0:
        print("All links are already fine")
        sys.exit(0)

    with open(aggregated_document, 'a', encoding='utf-8') as f:
        for link_id in links_to_recover:
            f.write(f"[{link_id}]: {original_links[link_id]['url']}\n")

    print(f"Recovered {len(links_to_recover)} links into {aggregated_document}")

if __name__ == "__main__":
    main()
