"""
Writes the notebooks, Markdown and Python files that JupyterLite publishes from this repository into the content
folder of the mat3ra-notebooks package, in mat3ra-notebooks, under the paths JupyterLite serves them at, notebooks
as Markdown, before the package is built.
"""

import re
import shutil
from pathlib import Path

import jupytext
from mat3ra.utils.file.directory import copy_files_by_regex

REPOSITORY_ROOT_PATH = Path(__file__).resolve().parents[1]
CONTENT_PATH = REPOSITORY_ROOT_PATH / "mat3ra-notebooks/mat3ra/notebooks/content"
# As in UPDATE_CONTENT of scripts/build.sh in mat3ra/jupyterlite; README.ipynb is left out, its Markdown would
# replace README.md.
SERVED_PATH_BY_SOURCE_PATH = {
    "examples": "api",
    "other/materials_designer": "made",
    "other/experiments/jupyterlite": "experiments",
    "other/experiments/alchemi": "experiments/alchemi",
    "README.md": "README.md",
}
MARKDOWN_FORMAT = {"extension": ".md", "notebook_metadata_filter": "-all"}
# The Python files, copied as they are.
SCRIPT_REGEX = r"\.py$"
NOTEBOOK_LINK_PATTERN = re.compile(r"(\]\((?!https?:)[^)\s]*)\.ipynb\b")


def write_markdown(source_path: Path, content_path: Path) -> None:
    """
    Writes source_path, a file or a folder, and each notebook or Markdown file in it as Markdown at the same relative
    path in content_path, its relative links to notebooks pointed at the Markdown, since the notebooks are not in the
    package.
    """
    file_paths = [path for path in [source_path, *source_path.rglob("*")] if path.suffix in (".ipynb", ".md")]
    for file_path in sorted(file_paths):
        markdown_path = (content_path / file_path.relative_to(source_path)).with_suffix(".md")
        markdown_path.parent.mkdir(parents=True, exist_ok=True)
        markdown_text = jupytext.writes(jupytext.read(file_path), fmt=MARKDOWN_FORMAT)
        markdown_path.write_text(NOTEBOOK_LINK_PATTERN.sub(r"\1.md", markdown_text), encoding="utf-8")


def build_content() -> None:
    """
    Builds CONTENT_PATH anew from SERVED_PATH_BY_SOURCE_PATH; README.md points at the files under their served paths,
    as JupyterLite's build does for examples/.
    """
    shutil.rmtree(CONTENT_PATH, ignore_errors=True)
    for source_path, served_path in SERVED_PATH_BY_SOURCE_PATH.items():
        write_markdown(REPOSITORY_ROOT_PATH / source_path, CONTENT_PATH / served_path)
        copy_files_by_regex(REPOSITORY_ROOT_PATH / source_path, CONTENT_PATH / served_path, SCRIPT_REGEX)
    readme_path = CONTENT_PATH / "README.md"
    readme_text = readme_path.read_text(encoding="utf-8")
    for source_path, served_path in SERVED_PATH_BY_SOURCE_PATH.items():
        readme_text = readme_text.replace(f"{source_path}/", f"{served_path}/")
    readme_path.write_text(readme_text, encoding="utf-8")


if __name__ == "__main__":
    build_content()
