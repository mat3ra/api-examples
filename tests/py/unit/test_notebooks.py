from concurrent.futures import ThreadPoolExecutor

import jupytext
import pytest
from build_notebooks_content import write_markdown
from mat3ra import notebooks

CREATE_MATERIAL_PATH = "api/material/create_material.md"
CREATE_SLAB_PATH = "made/create_slab.md"
VACANCY_PATH = "made/specific_examples/vacancy_boron_nitride.md"
FORMATION_ENERGY_PATH = "made/specific_examples/vacancy_boron_nitride_formation_energy.md"
SCRIPT_PATH = "experiments/alchemi/scripts/afir_alchemi.py"
SCRIPT_TEXT = "# AFIR reaction-path search with ALCHEMI.\nprint('done')\n"
TEXT_BY_PATH = {
    "README.md": "# Mat3ra API Examples\n\nNotebooks of the REST API and Materials Designer.\n",
    CREATE_MATERIAL_PATH: " # Create Material\n\nUpload a material to the account.\n",
    CREATE_SLAB_PATH: "<!-- #region -->\n# Create a slab\n\nCreate a slab from a bulk material.\n",
    VACANCY_PATH: "# Vacancy in boron nitride\n\nA vacancy in h-BN, as in Bertoldo et al. 2022.\n",
    FORMATION_ENERGY_PATH: "Computes the formation energy of the vacancy in h-BN.\n",
    SCRIPT_PATH: SCRIPT_TEXT,
}
SEARCH_CASES = [
    {"query": "Bertoldo VACANCY", "files": [(VACANCY_PATH, "Vacancy in boron nitride"), (FORMATION_ENERGY_PATH, "")]},
    {"query": "h-BN", "files": [(FORMATION_ENERGY_PATH, ""), (VACANCY_PATH, "Vacancy in boron nitride")]},
    {
        "query": "slab material",
        "files": [(CREATE_SLAB_PATH, "Create a slab"), (CREATE_MATERIAL_PATH, "Create Material")],
    },
    {
        "query": "slab_material",
        "files": [(CREATE_SLAB_PATH, "Create a slab"), (CREATE_MATERIAL_PATH, "Create Material")],
    },
    {
        "query": 'NOT "API',
        "files": [(CREATE_MATERIAL_PATH, "Create Material"), ("README.md", "Mat3ra API Examples")],
    },
    {"query": "afir", "files": [(SCRIPT_PATH, "")]},
    {"query": "", "files": []},
]
FOLDER_CASES = [
    {"path": "", "rows": ["api/ (files: 1)", "experiments/ (files: 1)", "made/ (files: 3)", "README.md"]},
    {"path": "made", "rows": ["made/specific_examples/ (files: 2)", CREATE_SLAB_PATH]},
    {"path": "made/", "rows": ["made/specific_examples/ (files: 2)", CREATE_SLAB_PATH]},
    {"path": "made/specific_examples", "rows": [VACANCY_PATH, FORMATION_ENERGY_PATH]},
]
MARKDOWN_CASES = [
    {"source": "", "file": "notebook.ipynb", "text": "[slab](create_slab.ipynb)", "markdown": "[slab](create_slab.md)"},
    {
        "source": "",
        "file": "notebook.ipynb",
        "text": "[slab](../made/slab.ipynb#top)",
        "markdown": "[slab](../made/slab.md#top)",
    },
    {
        "source": "",
        "file": "notebook.ipynb",
        "text": "[slab](https://a.com/slab.ipynb)",
        "markdown": "[slab](https://a.com/slab.ipynb)",
    },
    {"source": "README.md", "file": "README.md", "text": "[slab](made/slab.ipynb)", "markdown": "[slab](made/slab.md)"},
]


@pytest.fixture
def content(tmp_path, monkeypatch):
    """
    The package's content as build_notebooks_content.py writes it: the files of TEXT_BY_PATH and a blank __init__.py.
    """
    for path, text in {**TEXT_BY_PATH, "made/__init__.py": ""}.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text)
    text_by_path = notebooks.read_files(tmp_path)
    monkeypatch.setattr(notebooks, "TEXT_BY_PATH", text_by_path)
    monkeypatch.setattr(notebooks, "SEARCH_TABLE", notebooks.db.create_search_table(text_by_path))


@pytest.mark.parametrize("case", SEARCH_CASES)
def test_find_files(case, content):
    assert notebooks.find_files(case["query"]) == case["files"]


def test_find_files_from_another_thread(content):
    with ThreadPoolExecutor(1) as executor:
        assert executor.submit(notebooks.find_files, "afir").result() == [(SCRIPT_PATH, "")]


def test_read_files(content):
    assert notebooks.TEXT_BY_PATH == TEXT_BY_PATH


@pytest.mark.parametrize("case", FOLDER_CASES)
def test_list_folder(case, content):
    assert notebooks.list_folder(case["path"]) == case["rows"]


@pytest.mark.parametrize("case", MARKDOWN_CASES)
def test_write_markdown(case, tmp_path):
    (tmp_path / "source").mkdir()
    jupytext.write(jupytext.reads(case["text"], fmt="md"), tmp_path / "source" / case["file"])

    write_markdown(tmp_path / "source" / case["source"], tmp_path / "content" / case["source"])

    markdown_path = (tmp_path / "content" / case["file"]).with_suffix(".md")
    assert markdown_path.read_text(encoding="utf-8") == f"{case['markdown']}\n"
