Authors: Francisco Picazo, Dalila Zovko
Date: October 10, 2025


# DNA_Sequencing

Utility script for scanning CLUSTAL Omega multiple-sequence alignment files and
locating conserved–mutation–conserved patterns of user-specified lengths.

The tool reports every stretch of alignment columns that contains:

1. A first region of fully conserved nucleotides (no gaps, all sequences match).
2. A middle region of the requested length containing at least one mutation,
   gap, or ambiguous base.
3. A second region of fully conserved nucleotides.

All start/end positions are shown using 1-based alignment column numbers so you
can line them up directly with the alignment file.

## Requirements

- Python 3.8 or newer.
- Alignment files in CLUSTAL format (e.g. `*.aln`, `*.aln-clustal_num`).

## Usage

```bash
python3 find_regions.py <alignment_file> <first_length> <middle_length> <second_length>
```

- `alignment_file`: path to the CLUSTAL alignment file to scan.
- `first_length`: number of consecutive conserved columns required up front.
- `middle_length`: size of the mutation-containing window (must include at least
  one non-conserved column).
- `second_length`: number of consecutive conserved columns required afterward.

Example:

```bash
python3 find_regions.py sample.aln-clustal_num 20 14 20
```

The script prints each matching block, the 1-based column range for every
region, and the aligned bases for all sequences. If no block matches the chosen
lengths, it reports `No matching regions found.`.

## Tips

- Consider managing dependencies in a virtual environment:

  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

- Run `python3 find_regions.py -h` to see the argument help message.
