import re
import sqlite3
from typing import Dict, List


def create_search_table(text_by_path: Dict[str, str]) -> sqlite3.Connection:
    """
    Returns an in-memory SQLite full-text table of the files, their path and text, for find_files.
    """
    # Only read after this, so callers on any thread, such as a server's worker threads, can search it.
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    connection.execute("CREATE VIRTUAL TABLE files USING fts5(path, text)")
    connection.executemany("INSERT INTO files VALUES (?, ?)", text_by_path.items())
    return connection


def find_files(search_table: sqlite3.Connection, query: str) -> List[str]:
    """
    Returns the paths of the files whose path or text holds any word of query, best match first; a word in the path
    counts five times one in the text.
    """
    # Words split at underscores as FTS5 indexes them; each quoted, so FTS5 operators such as OR and NOT are searched as
    # words; no words gives "", matching nothing.
    match = '"' + '" OR "'.join(re.findall(r"[^\W_]+", query)) + '"'
    rows = search_table.execute("SELECT path FROM files WHERE files MATCH ? ORDER BY bm25(files, 5.0, 1.0)", (match,))
    return [path for (path,) in rows]
