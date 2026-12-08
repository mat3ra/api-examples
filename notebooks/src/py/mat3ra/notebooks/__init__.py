from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

from mat3ra.utils.file.directory import read_files_by_regex
from mat3ra.utils.string.markdown import get_markdown_title

from . import db

# The files JupyterLite serves, notebooks as Markdown, under its paths; written by scripts/build_notebooks_content.py.
CONTENT_PATH = Path(__file__).parent / "content"
FILE_REGEX = r"\.(md|py)$"


def read_files(content_path: Path) -> Dict[str, str]:
    """
    Returns the text of every non-blank file in content_path whose path matches FILE_REGEX, by its path there.
    """
    return {path: text for path, text in read_files_by_regex(content_path, FILE_REGEX).items() if text.strip()}


# Each file's text by its served path, e.g. made/create_slab.md: how the files are listed and read.
TEXT_BY_PATH = read_files(CONTENT_PATH)
SEARCH_TABLE = db.create_search_table(TEXT_BY_PATH)


def get_title(path: str) -> str:
    """
    Returns the text of the first Markdown heading of the file at path, or "" when it has none; a Python file has no
    title, its path names it.
    """
    return get_markdown_title(TEXT_BY_PATH[path]) if path.endswith(".md") else ""


def find_files(query: str) -> List[Tuple[str, str]]:
    """
    Returns the path and title of each file whose path or text holds any word of query, best match first.
    """
    return [(path, get_title(path)) for path in db.find_files(SEARCH_TABLE, query)]


def list_folder(path: str) -> List[str]:
    """
    Returns the folder's sub-folders with their file count, then its files.
    """
    path = path.rstrip("/")
    prefix = f"{path}/" if path else ""
    relative_paths = [file_path[len(prefix) :] for file_path in TEXT_BY_PATH if file_path.startswith(prefix)]
    file_count_by_subfolder = Counter(
        relative_path.split("/")[0] for relative_path in relative_paths if "/" in relative_path
    )
    rows = [f"{prefix}{name}/ (files: {count})" for name, count in file_count_by_subfolder.items()]
    return rows + [prefix + relative_path for relative_path in relative_paths if "/" not in relative_path]
