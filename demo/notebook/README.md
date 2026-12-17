# Walkthrough notebook

[`wolfpack_walkthrough.ipynb`](wolfpack_walkthrough.ipynb) tells the six Wolfpack Outfitters
scenes from [`../retail/run_demo.py`](../retail/run_demo.py) as a notebook: narrative, the
calls to the reference providers, and a diagram of each sub-graph that comes back. It opens
with a look inside one envelope, including checking it against the JSON Schema and
recomputing its fingerprint with standard Python.

The notebook is committed with its outputs, so GitHub shows it in full. To run it yourself,
from the repository root:

```bash
uv sync --group notebook
uv run --with jupyterlab jupyter lab demo/notebook/wolfpack_walkthrough.ipynb
```

```mermaid
flowchart LR
    NB["wolfpack_walkthrough.ipynb"] -->|display helpers| RD["retail/run_demo.py"]
    NB -->|diagrams| VZ["cxp_viz.py"]
    NB -->|calls| REF["reference providers,<br/>aggregator, MCP server"]
    RD --> REF
```

| File | What it is |
|---|---|
| `wolfpack_walkthrough.ipynb` | The notebook. |
| `cxp_viz.py` | Draws a sub-graph from an envelope or an assembled result: color by provider, edge style by `verificationState`, and boxes for continuation markers and excluded items. |
| `run_notebook.py` | Runs every cell and fails on any error; CI runs it on every PR. `--save` writes fresh outputs back into the notebook. |

The notebook reuses the terminal walkthrough's display helpers rather than copying them, so
a change to the demo shows up in both. After changing the demo or the reference provider,
refresh the saved outputs with `uv run python demo/notebook/run_notebook.py --save`.
