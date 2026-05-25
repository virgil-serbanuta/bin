#!/usr/bin/env python3
"""Rename every file in a directory by replacing spaces and parentheses with
dashes. Subdirectories are not recursed into and are not themselves renamed.
"""

import argparse
import os
import sys


def new_name(name):
    out = name
    for ch in (" ", "(", ")"):
        out = out.replace(ch, "-")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory", help="Directory whose files will be renamed.")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.directory):
        print(f"Not a directory: {args.directory}", file=sys.stderr)
        sys.exit(1)

    for entry in sorted(os.listdir(args.directory)):
        src = os.path.join(args.directory, entry)
        if not os.path.isfile(src):
            continue
        renamed = new_name(entry)
        if renamed == entry:
            continue
        dst = os.path.join(args.directory, renamed)
        if os.path.exists(dst):
            print(f"Skipping {src}: target {dst} already exists", file=sys.stderr)
            continue
        os.rename(src, dst)
        print(f"{entry} -> {renamed}")


if __name__ == "__main__":
    main()
