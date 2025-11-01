# Markdown Link Renormalizer

This is a Python script that re-normalizes markdown links. By renormalization we mean that a collation of markdown files will have multiple links with ID 1, multiple links with ID 2, etc. This script will re-normalize the links so that there is only one link with each ID.

## Definitions
For the purpose of denormalization, we define a markdown link strictly as a string of the form `[text][id]`, where `text` is a string of characters which does not contain square brackets and `id` is an integer. In the same context, we define a markdown definition strictly as a line of text starting with a string of the form `[id]: `, where `id` is an integer.

## Algorithm

We define two movable markers in the document: `SOC` (start of chunk) and `EOC` (end of chunk).
We define two variables: `lid` (link ID, integer, inherited from the markdown) and `cid` (chunk ID, integer, starting from 'a' and incrementing to 'z' and then wrapping around to 'aa' and so on).

The algorithm is as follows:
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
   
The script will output the normalized text corpus to a new file. The output file will have the same name as the input file, but with the extension `.renormalized.md`. A sample file can be found in `data/denormalized-sample1.md`.