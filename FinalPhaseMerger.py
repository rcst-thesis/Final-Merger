"""
merge_clean_files.py
--------------------
Merges all clean_N.csv files into a single final dataset CSV.

- Accepts files with any columns as long as 'english' and 'hiligaynon' exist
- Also accepts headerless 2-column files (treats col1=english, col2=hiligaynon)
- Output: english and hiligaynon values only, no header, no id

Usage:
    python merge_clean_files.py
"""

import os
import glob
import pandas as pd


def load_file(fpath):
    """
    Load a CSV file and return a DataFrame with columns [english, hiligaynon].
    Handles:
      - Files with 'english' and 'hiligaynon' headers (any number of columns)
      - Headerless 2-column files (col1=english, col2=hiligaynon)
    Returns (df, warning_message_or_None)
    """
    # Peek at the first row to detect header
    peek = pd.read_csv(fpath, dtype=str, nrows=1)
    cols = [c.strip().lower() for c in peek.columns]

    if 'english' in cols and 'hiligaynon' in cols:
        # Standard format with header
        df = pd.read_csv(fpath, dtype=str)
        df.columns = [c.strip().lower() for c in df.columns]
        return df[['english', 'hiligaynon']], None

    elif len(peek.columns) == 2:
        # Headerless 2-column file — treat col1=english, col2=hiligaynon
        df = pd.read_csv(fpath, dtype=str, header=None, names=['english', 'hiligaynon'])
        return df[['english', 'hiligaynon']], "no header detected — treated as (english, hiligaynon)"

    else:
        return None, f"cannot determine columns: {list(peek.columns)}"


def main():
    print("=" * 55)
    print("  CLEAN CSV MERGER")
    print("=" * 55)

    # ── ASK FOR INPUT FOLDER ──────────────────────────────────────────────────
    input_dir = input("\nEnter the folder path containing your clean_N.csv files\n> ").strip()
    if not input_dir:
        input_dir = "."
    if not os.path.isdir(input_dir):
        print(f"\nERROR: Folder not found: '{input_dir}'")
        return

    # ── ASK FOR OUTPUT FILE ───────────────────────────────────────────────────
    output_path = input(
        "\nEnter the full path/filename to save the merged CSV\n"
        "(e.g. C:/Users/You/Desktop/final_dataset.csv)\n> "
    ).strip()

    if not output_path:
        output_path = os.path.join(input_dir, "final_dataset.csv")
        print(f"  No path given — defaulting to: {output_path}")

    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.isdir(output_dir):
        print(f"\nERROR: Output folder does not exist: '{output_dir}'")
        return

    if not output_path.lower().endswith(".csv"):
        output_path += ".csv"

    print()

    # ── FIND AND SORT FILES ───────────────────────────────────────────────────
    pattern = os.path.join(input_dir, "clean_*.csv")
    files   = glob.glob(pattern)

    def sort_key(path):
        name = os.path.basename(path)
        num  = name.replace("clean_", "").replace(".csv", "")
        return int(num) if num.isdigit() else 0

    files = sorted(files, key=sort_key)

    if not files:
        print(f"ERROR: No clean_*.csv files found in '{input_dir}'")
        return

    print(f"Found {len(files)} clean_*.csv files\n")

    # ── LOAD FILES ────────────────────────────────────────────────────────────
    all_dfs    = []
    total_rows = 0
    skipped    = []

    for fpath in files:
        name = os.path.basename(fpath)
        try:
            df, warn = load_file(fpath)
            if df is None:
                print(f"  SKIP {name:20s} — {warn}")
                skipped.append(name)
                continue

            # Drop rows where either column is empty/null
            df = df.dropna(subset=['english', 'hiligaynon'])
            df = df[df['english'].str.strip() != '']
            df = df[df['hiligaynon'].str.strip() != '']

            note = f" [{warn}]" if warn else ""
            print(f"  OK  {name:20s} — {len(df):>5} rows{note}")
            all_dfs.append(df)
            total_rows += len(df)

        except Exception as e:
            print(f"  ERR {name:20s} — {e}")
            skipped.append(name)

    if not all_dfs:
        print("\nNo data loaded. Exiting.")
        return

    # ── MERGE & DEDUPLICATE ───────────────────────────────────────────────────
    merged = pd.concat(all_dfs, ignore_index=True)

    before_dedup  = len(merged)
    merged        = merged.drop_duplicates(subset=['english', 'hiligaynon']).reset_index(drop=True)
    dupes_removed = before_dedup - len(merged)

    # ── SAVE: 2 columns only, no header, no id ────────────────────────────────
    merged[['english', 'hiligaynon']].to_csv(output_path, index=False, header=False)

    print(f"\n{'='*55}")
    print(f"Files merged:        {len(all_dfs)}")
    print(f"Files skipped:       {len(skipped)}")
    print(f"Total rows loaded:   {total_rows:,}")
    print(f"Duplicates removed:  {dupes_removed:,}")
    print(f"Final dataset rows:  {len(merged):,}")
    print(f"Saved to:            {output_path}")
    print(f"{'='*55}")


if __name__ == "__main__":
    main()