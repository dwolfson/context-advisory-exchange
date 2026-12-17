#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Exchange Protocol project.
"""Execute the walkthrough notebook top to bottom; fail if any cell raises.

    uv sync --group notebook
    uv run python demo/notebook/run_notebook.py            # check it runs (CI does this)
    uv run python demo/notebook/run_notebook.py --save     # also save the outputs into the notebook
"""
import argparse
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

HERE = Path(__file__).resolve().parent
NOTEBOOK = HERE / "wolfpack_walkthrough.ipynb"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--save", action="store_true", help="write the executed outputs back into the notebook")
    args = ap.parse_args()
    nb = nbformat.read(NOTEBOOK, as_version=4)
    client = NotebookClient(nb, timeout=120, kernel_name="python3", resources={"metadata": {"path": str(HERE)}})
    try:
        client.execute()
    except CellExecutionError as err:
        print(err, file=sys.stderr)
        return 1
    if args.save:
        nbformat.write(nb, NOTEBOOK)
        print(f"executed and saved {NOTEBOOK.relative_to(HERE.parents[1])}")
    else:
        print(f"executed {NOTEBOOK.relative_to(HERE.parents[1])}: every cell ran")
    return 0


if __name__ == "__main__":
    sys.exit(main())
