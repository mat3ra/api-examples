# mat3ra-notebooks

The notebooks, Markdown and Python files that Mat3ra JupyterLite serves from
[api-examples](https://github.com/mat3ra/api-examples), under the same paths (`api/`, `made/`, `experiments/`,
`README.md`), notebooks converted to Markdown.

```python
from mat3ra import notebooks

notebooks.find_files("vacancy in boron nitride")  # [(path, title), ...], best match first
notebooks.TEXT_BY_PATH["made/create_slab.md"]  # a file's text; its keys list every file
notebooks.list_folder("made")  # sub-folders with their file count, then files
notebooks.get_title("made/create_slab.md")  # the first Markdown heading
```

## Build

From the repository root:

```bash
python scripts/build_content.py
python -m build src/py/mat3ra/notebooks
```

The first command needs `jupytext` and `mat3ra-utils`.
