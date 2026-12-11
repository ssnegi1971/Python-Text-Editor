#!/usr/bin/env python3
"""
txt_studio.py - a small desktop browser + editor for text and code files.

Left pane  : the text and code files in the folder you picked, each row with
             a "x" to remove it from the list, plus New File / Open File
             actions that add the file to the list too.
Right pane : an editor for the file you open, with a line-number gutter.

Features
    * Scan a chosen directory for text and code files (.txt, .py, .js, .md,
      .json, .c, .cpp, .java, .go, .rs, .sql, .sh and ~80 more) and list them
    * A "Showing" filter switches between text & code, plain text only, and
      every file in the folder
    * "x" on a row removes that file from the left pane (never from the disk);
      if it is the file you have open, it is closed first (with a save prompt)
    * New File: adds an unsaved buffer to the pane and opens it; nothing is
      written to disk until you save, so closing it with "Don't save" leaves
      no file behind
    * Open File: open any file (files outside the folder join the list too)
    * Save / Save As, with an "unsaved changes" guard
    * Close file, Go to line, Find & replace (case / whole word / regex)
    * Every match is highlighted yellow in the editor as you type; the match
      Find jumps to is amber
    * Syntax colours for Python, JavaScript/TypeScript, Java, C#, C/C++, Go,
      Rust, Ruby, PHP, Swift, SQL, shell, PowerShell, JSON, YAML, TOML, INI,
      HTML/XML, CSS and Markdown - with a light/dark theme and text zoom

Standard library only: tkinter. No third-party packages.

Run:
    python3 txt_studio.py                # then use "Choose Folder..."
    python3 txt_studio.py ~/notes        # start in a folder

Keys:
    Ctrl+N  new file        Ctrl+O  open file       Ctrl+Shift+O  choose folder
    Ctrl+S  save            Ctrl+Shift+S  save as   Ctrl+W  close file
    Ctrl+F  find & replace  Ctrl+G  go to line      F5      rescan folder
    Ctrl+Shift+H  syntax colours on/off    Ctrl+Shift+D  dark theme
    Ctrl+plus / Ctrl+minus  larger / smaller text      Ctrl+0  back to default
    Delete  remove the selected row from the left pane      Ctrl+Q  quit

Notes:
    Files are decoded as UTF-8, then cp1252 / latin-1 as a fallback, and are
    written back in the encoding they were read in. The file's own line-ending
    style (LF or CRLF) is preserved.
"""

from __future__ import annotations

import argparse
import base64
import os
import re
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, simpledialog, ttk

APP_NAME = "txt studio"
APP_VERSION = "2026-12-10"      # shown in the title bar and in Help > Diagnostics
DEFAULT_SUFFIX = ".txt"

FILTER_TEXT_AND_CODE = "Text & code"
FILTER_TEXT_ONLY = "Text files only"
FILTER_ALL_FILES = "All files"
FILTER_CHOICES = (FILTER_TEXT_AND_CODE, FILTER_TEXT_ONLY, FILTER_ALL_FILES)

TEXT_EXTENSIONS = (".txt", ".text", ".md", ".markdown", ".rst", ".log", ".tex")

CODE_EXTENSIONS = TEXT_EXTENSIONS + (
    # data & config
    ".csv", ".tsv", ".json", ".jsonl", ".ndjson", ".yaml", ".yml", ".toml",
    ".ini", ".cfg", ".conf", ".config", ".xml", ".properties", ".env",
    # web
    ".html", ".htm", ".xhtml", ".css", ".scss", ".sass", ".less",
    ".vue", ".svelte", ".svg",
    # python
    ".py", ".pyw", ".pyi", ".ipynb",
    # javascript / typescript
    ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx",
    # c family and jvm
    ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hxx", ".hh",
    ".m", ".mm", ".cs", ".java", ".kt", ".kts", ".scala", ".groovy",
    # other languages
    ".go", ".rs", ".rb", ".erb", ".php", ".swift", ".dart", ".lua",
    ".pl", ".pm", ".r", ".jl", ".hs", ".ex", ".exs", ".erl", ".clj",
    ".cljs", ".vb", ".f", ".f90", ".f95", ".asm", ".s", ".sql",
    ".sh", ".bash", ".zsh", ".fish", ".bat", ".cmd", ".ps1",
)

# extensionless files that are still code / text
CODE_FILENAMES = (
    "makefile", "dockerfile", "gemfile", "rakefile", "procfile", "jenkinsfile",
    "vagrantfile", "pipfile", "cmakelists.txt", ".gitignore", ".gitattributes",
    ".editorconfig", ".env", ".bashrc", ".zshrc",
)
READ_ENCODINGS = ("utf-8", "utf-8-sig", "cp1252", "latin-1")

GUTTER_BG = "#f3f4f6"
GUTTER_FG = "#9ca3af"
GUTTER_FG_CURRENT = "#111827"
EDITOR_BG = "#ffffff"
EDITOR_FG = "#1f2937"
HIGHLIGHT_BG = "#fff3b0"
MATCH_BG = "#fff59d"          # every find hit
MATCH_CURRENT_BG = "#ffb300"    # the hit Find just jumped to
ROW_CURRENT_BG = "#e8f0fe"
CLOSE_GLYPH = "\u00d7"
CLOSE_COL_WIDTH = 36            # wide enough for the x, never clipped

# The window icon (a 64x64 PNG), so the titlebar and taskbar match the
# shortcut even when this runs as a frozen .exe.
ICON_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAH4ElEQVR42u2bXYyVRxnH"
    "f8/MvGc/OGdhoctStIBSC8WSqECxVdsYU1svTCBxaXtlGpNa44URNfHCSLzxIxqjiRfV"
    "xDQxJq0UA6Ze1I/ExGhqoWgvKl1NactClwV2gXKWZc95Z+bx4n33SPnQPWffs3uWdpJJ"
    "zs2Zd57//Of5PzPzPMLVTfIeAbv29u33I+xE+TCwFqjQ2a0KHEP4G8r+Yy8//zsgAAbQ"
    "vL/F2MubyQ1n7cbtD4mRrwJbRAyqimpkMTQRg4jMzPewRv3BseHnn7rSxisA2GPgW3HV"
    "rR8Y6C51/0yM3aEa0RgVNIKYawDWqa0xZzFGRAwaw4Hp+vSjY6+8eGbG1ssBMEBcvX7r"
    "LaUu93sxdmP0qUcwueGLuGlEicYlTmMYrtf8J0ePvnB8xmbJf7B647b+RMxfjbEbQgip"
    "CAk3UFMltdYmMYZ/pRo/Mjp86Fy28kNDAsRE5Alj3Q1pfOYXSEIIqbFuQyLyBBAZGhIB"
    "WLPpzs9Ykzyd0V5cC4MvgHtQVFuigjcucSGmQyNHDu4T7r3XrTl96e/G2Ds0hghimxnP"
    "WoP3gdT7Ql1YA0+9NraJczhnCaFZZdIgxpoYw0sjK3s+JOs2bLsfa59VVW12GY0xXKhW"
    "qVQqDA6sQAvmgQJGhBg1Z9l/8Th1ZoJqtUpfpUKMTcuziogQwgMuitllxaDqm1p9YwzV"
    "yUl2fPpTfO1Lj7Fq1SCIIAVAoIA1wvnqFCEoA/1lUh8ybUdBlbGxU3z/x4/zm98+S6Vc"
    "bhIEjSLWBtFdsnbj9n+KkU3NMMAYw+TFKe66cwsHfvVzBKj7iIgU5bFxVjh7YYpXT4xz"
    "6y0DLOvrwfuMCapKyRkU2PHg53ju4GHKS3qbAUFFRDTqEQOsyWyf/dIZEdJ6nYd37USA"
    "6tQ0qkoIocAe0RiJMXL0+GnGz01iRPEhoKpUp6YR4OFdO0nrdUxz4Etu8xqHUG7B/2Kt"
    "pVIpowrWmFwNivMAM2MZEUSEY6MTiAj9fb14H7HGoAqVShlrbbY1mv4I5TlFeTFGpM3q"
    "p2S0FxFef2OccxemcDn9RWjFAV51+JnzKs1HZD/zvQYIthjWLao4/0omNDzmjQxAdgzP"
    "eoz5b+C1E+NcrAWsNcwFAtfJxhsRSonDmauNDEYYm6hSvVjDGGmZCIUCEKNmTquAsVIf"
    "6ekusWHd4BWOWxAjxBDo6S7xUpdDL4sUFxSAnq75IVQtDagIRqThDBd0C2SxgPDikVcZ"
    "HRvHOYvO0TldS3G8D6xetYL3b3gPM2evuX6mEABKJccbpyb43k9+2YjZ2+UQE2f57je+"
    "wOrBFYWMWQgAwQf6+8rcvW0zY6fPtpUBq1Yup7+vTPCBxJoOASAqPT3dfPGRndTrvq0M"
    "KJUcISj1eto5DJgJSUNQjAhKe5qINAAuCuOC3LYCMb+L12JuRVSveSFdNLuKAUASVLLT"
    "mQgt3QzN/GeGPcYCMbRdUt3cVx5IT9M19jgiZ/MhtfXhREBrhK678Tc9lOucdCYAkj+V"
    "uYvP4c/+gV//YwsnJiyJi6hKC3tcqXvLxzeOsfW2p0iXPoAkK0B920AoZAskxnPy4iBP"
    "H76jcUfQCgesKJO1hIt+KVtvfzE3vKO3QNbqsZeb+07y5U/8heNne0hsbClCE8BHy13r"
    "34DoQEqtb6f5AEBzLx36PkaMj/HRwdNg5hiciED9vfju7UiyDDR0rg9oTEx6SVd+llpB"
    "iyWSX1TE9hpfYBwQkBCxBRJWr3dfI1IoJAUBICgWY/LjaTuUKx8zhEiM2lkAqCrOGWq1"
    "lIlzUxjTHtrGqPSVe+nqSqjVfOcA4Jzl/JtVfvjTvZw7fyG/py/4HACEEOhf1sfuz++i"
    "Uu7tpMNQdkgZP/smU5emMca05TgcYyRELfTEWQgAaeoZHOhnz1ce4czEeVyrLzX/kwGC"
    "D4GBFcsYHOhnulan5GznMCD1kZtXLuddg8vbKltRoZ6GzmJAI35JPdrewK3xONJhMni5"
    "dmvT5G6Xasw7AD2l1oarpWFxA6Ca5Qq9fPQ4Y6dmdymaZahksrbptrWFBjfzDkCp5Dh5"
    "aoJv/+gX1NIUI7N7r5vR9m/ufoTNG9dxqebnfTsUcyscIpUlvWzetJ7T4+dw1v1fGRQg"
    "xEi5t4cVy5figyKySBkQQqS8pIfdjz7IpVp91oaoQlcpwRrT1geVeYgDwMeIAN2lZNY6"
    "IEBUJfV+QYwvNg5oBCqzd2Z6mUNcqLbIM8EXGABVXXADdCFTZEyeqrZwxmdzmJsPUCab"
    "zRUUsiCmWp1EJJMza+28MUJECPn1e7U6SQihtRRdZdIAI7kTmvXsoypJqcSTe/ejQKW3"
    "GxHBWjsvXUSo9HajwJN795OUSk05X7JUWYARu/Smd28xxn5QNcbZlseoKl1dJY6+9jr/"
    "fuU1NrxvPd3dXaTe433Ae9+2nvoUn6YcGznB1/d8hz/+6c9UykuaTpY2xpqo+kxHp8tf"
    "TzqLTJfvzIKJWbTCCibg7V0yYxgasiNHDu6LIX3GuMSpkjY/5lszOuentySbqXGJiyF9"
    "ZuTIwX0MDdl3yubIy0hHhw9NpPVwn2octs4lqPqs+nLRmx5R9da5RDUOp/Vw3+jwoYkZ"
    "RZ+RvQh7zOjRF45P16fv0RgOGJc4MTYvONZAu9+pCxeLbM5irMmrRg9M16fvyapG9zQW"
    "/p3i6eucbN825fP/AR2C5OzYbZ5aAAAAAElFTkSuQmCC"
)


# --------------------------------------------------------------------------- #
# Pure helpers (no Tk needed - easy to test)
# --------------------------------------------------------------------------- #
def matches_filter(name: str, extensions=CODE_EXTENSIONS, all_files: bool = False,
                   named=CODE_FILENAMES) -> bool:
    """True when *name* belongs in the left pane under the current filter."""
    if all_files:
        return True
    lower = name.lower()
    if named and lower in named:
        return True
    return lower.endswith(tuple(e.lower() for e in extensions))


def scan_files(folder: str, recursive: bool = True, extensions=CODE_EXTENSIONS,
               all_files: bool = False, named=CODE_FILENAMES) -> list[str]:
    """Return sorted paths of matching files under *folder*, relative to it."""
    found: list[str] = []
    if recursive:
        for root, dirs, names in os.walk(folder, onerror=lambda e: None):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for name in names:
                if matches_filter(name, extensions, all_files, named):
                    found.append(os.path.relpath(os.path.join(root, name), folder))
    else:
        try:
            entries = os.listdir(folder)
        except OSError:
            entries = []
        for name in entries:
            full = os.path.join(folder, name)
            if os.path.isfile(full) and matches_filter(name, extensions, all_files, named):
                found.append(name)
    found.sort(key=lambda p: (p.count(os.sep), p.lower()))
    return found


def file_patterns(extensions) -> str:
    """Tk filetype pattern string, e.g. '*.txt *.md *.py'."""
    return " ".join("*" + e for e in extensions)


def is_inside(path: str, folder: str) -> bool:
    """True when *path* lives under *folder* (after normalising both)."""
    if not folder:
        return False
    path = os.path.abspath(path)
    folder = os.path.abspath(folder)
    try:
        return os.path.commonpath([path, folder]) == folder
    except ValueError:          # different drives on Windows
        return False


def display_label(path: str, folder: str | None) -> str:
    """Short label for the left pane: relative when inside the folder."""
    if folder and is_inside(path, folder):
        try:
            rel = os.path.relpath(path, folder)
            return rel.replace(os.sep, "/")
        except ValueError:
            pass
    return path.replace(os.sep, "/")


def merge_entries(scanned: list[str], external: list[str],
                  folder: str | None, keep=()) -> list[str]:
    """Combine scan results with files opened from elsewhere.

    Duplicates are dropped, missing files are skipped, and entries inside the
    folder are listed before outside ones.
    """
    keep_norm = {os.path.normcase(os.path.abspath(p)) for p in keep}
    result: list[str] = []
    seen: set[str] = set()
    for path in list(scanned) + list(external) + list(keep):
        if not path:
            continue
        norm = os.path.normcase(os.path.abspath(path))
        if norm in seen:
            continue
        if not os.path.isfile(path) and norm not in keep_norm:
            continue
        seen.add(norm)
        result.append(os.path.abspath(path))
    inside = [p for p in result if is_inside(p, folder)] if folder else []
    outside = [p for p in result if p not in inside]
    inside.sort(key=lambda p: (display_label(p, folder).count("/"),
                               display_label(p, folder).lower()))
    outside.sort(key=lambda p: os.path.basename(p).lower())
    return inside + outside


def read_text_file(path: str) -> tuple[str, str, str]:
    """Read *path* and return (text, encoding, newline).

    Newlines are normalised to "\\n" in memory; the original style is returned
    so it can be written back unchanged.
    """
    with open(path, "rb") as fh:
        raw = fh.read()
    newline = "\r\n" if b"\r\n" in raw else ("\r" if b"\r" in raw else "\n")
    text, encoding = None, "utf-8"
    for enc in READ_ENCODINGS:
        try:
            text = raw.decode(enc)
            encoding = enc
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text, encoding = raw.decode("utf-8", "replace"), "utf-8"
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text, encoding, newline


def write_text_file(path: str, text: str, encoding: str, newline: str) -> None:
    """Write *text* (LF in memory) back out with the original newline style."""
    data = text if newline == "\n" else text.replace("\n", newline)
    with open(path, "w", encoding=encoding, newline="") as fh:
        fh.write(data)


def compile_pattern(needle: str, case: bool = False, whole: bool = False,
                    regex: bool = False):
    """Compile *needle* into a regex, honouring the search options."""
    if not needle:
        return None
    pattern = needle if regex else re.escape(needle)
    if whole:
        pattern = r"\b(?:" + pattern + r")\b"
    return re.compile(pattern, 0 if case else re.IGNORECASE)


def offset_to_index(content: str, offset: int) -> str:
    """Convert a character offset into a Tk text index ("line.col")."""
    offset = max(0, min(offset, len(content)))
    line = content.count("\n", 0, offset) + 1
    col = offset - (content.rfind("\n", 0, offset) + 1)
    return f"{line}.{col}"


def index_to_offset(content: str, index: str) -> int:
    """Convert a Tk text index ("line.col") into a character offset."""
    line_s, _, col_s = str(index).partition(".")
    line = int(line_s or 1)
    col = int(col_s or 0)
    pos = 0
    for _ in range(line - 1):
        nxt = content.find("\n", pos)
        if nxt < 0:
            return len(content)
        pos = nxt + 1
    return min(pos + col, len(content))


# --------------------------------------------------------------------------- #
# Syntax colours (pure functions - no Tk needed, so they can be tested)
# --------------------------------------------------------------------------- #
LANGUAGE_BY_EXT = {
    ".py": "python", ".pyw": "python", ".pyi": "python",
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript",
    ".cjs": "javascript", ".ts": "javascript", ".tsx": "javascript",
    ".java": "java", ".kt": "java", ".kts": "java", ".scala": "java",
    ".cs": "csharp", ".swift": "swift",
    ".c": "c", ".h": "c", ".cc": "c", ".cpp": "c", ".cxx": "c",
    ".hpp": "c", ".hxx": "c", ".hh": "c",
    ".go": "go", ".rs": "rust", ".rb": "ruby", ".php": "php",
    ".sql": "sql", ".sh": "shell", ".bash": "shell", ".zsh": "shell",
    ".ps1": "powershell", ".bat": "batch", ".cmd": "batch",
    ".json": "json", ".jsonl": "json",
    ".yaml": "yaml", ".yml": "yaml", ".toml": "toml",
    ".ini": "ini", ".cfg": "ini", ".conf": "ini", ".properties": "ini",
    ".html": "html", ".htm": "html", ".xml": "html", ".svg": "html", ".vue": "html",
    ".css": "css", ".scss": "css", ".sass": "css", ".less": "css",
    ".md": "markdown", ".markdown": "markdown", ".rst": "markdown",
}

_STR = r'"(?:\\.|[^"\\\n])*"' + "|" + r"'(?:\\.|[^'\\\n])*'"

LANGUAGES = {
    "python": {
        "keywords": """and as assert async await break class continue def del elif
            else except finally for from global if import in is lambda nonlocal not
            or pass raise return try while with yield None True False self""",
        "line": r"#[^\n]*",
        "block": None,
        "triple": r'\"\"\"(?:.|\n)*?\"\"\"|\'\'\'(?:.|\n)*?\'\'\'',
        "strings": _STR,
        "decorator": r"@[A-Za-z_][\w.]*",
    },
    "javascript": {
        "keywords": """await async break case catch class const continue debugger
            default delete do else export extends finally for from function get if
            import in instanceof let new of return set static super switch this throw
            try typeof var void while with yield null true false undefined""",
        "line": r"//[^\n]*",
        "block": r"/\*(?:.|\n)*?\*/",
        "strings": _STR + "|" + r"`(?:\\.|[^`\\])*`",
    },
    "java": {
        "keywords": """abstract boolean break byte case catch char class const
            continue default do double else enum extends final finally float for if
            implements import instanceof int interface long native new package private
            protected public return short static super switch synchronized this throw
            throws try void volatile while var record fun val null true false""",
        "line": r"//[^\n]*",
        "block": r"/\*(?:.|\n)*?\*/",
        "strings": _STR,
        "decorator": r"@[A-Za-z_][\w.]*",
    },
    "csharp": {
        "keywords": """abstract as base bool break byte case catch char class const
            continue decimal default delegate do double else enum event explicit
            extern false finally fixed float for foreach get goto if implicit in int
            interface internal is lock long namespace new null object operator out
            override params private protected public readonly ref return sealed set
            short sizeof static string struct switch this throw true try typeof uint
            using var virtual void while async await""",
        "line": r"//[^\n]*",
        "block": r"/\*(?:.|\n)*?\*/",
        "strings": _STR,
    },
    "c": {
        "keywords": """auto break case char const continue default do double else
            enum extern float for goto if inline int long register restrict return
            short signed sizeof static struct switch typedef union unsigned void
            volatile while class namespace template public private protected virtual
            using new delete nullptr true false bool constexpr auto""",
        "line": r"//[^\n]*",
        "block": r"/\*(?:.|\n)*?\*/",
        "strings": _STR,
    },
    "go": {
        "keywords": """break case chan const continue default defer else fallthrough
            for func go goto if import interface map package range return select
            struct switch type var nil true false iota""",
        "line": r"//[^\n]*",
        "block": r"/\*(?:.|\n)*?\*/",
        "strings": _STR + "|" + r"`[^`]*`",
    },
    "rust": {
        "keywords": """as async await break const continue crate dyn else enum extern
            false fn for if impl in let loop match mod move mut pub ref return self
            Self static struct super trait true type unsafe use where while""",
        "line": r"//[^\n]*",
        "block": r"/\*(?:.|\n)*?\*/",
        "strings": _STR,
        "decorator": r"#!?\[[^\]\n]*\]",
    },
    "ruby": {
        "keywords": """alias and begin break case class def defined do else elsif end
            ensure false for if in module next nil not or redo rescue retry return
            self super then true undef unless until when while yield require attr""",
        "line": r"#[^\n]*",
        "block": None,
        "strings": _STR,
    },
    "php": {
        "keywords": """abstract and array as break callable case catch class clone
            const continue declare default do echo else elseif empty enddeclare endfor
            endforeach endif endswitch endwhile extends final finally fn for foreach
            function global goto if implements include instanceof insteadof interface
            isset list namespace new or print private protected public require return
            static switch throw trait try unset use var while yield null true false""",
        "line": r"//[^\n]*|#[^\n]*",
        "block": r"/\*(?:.|\n)*?\*/",
        "strings": _STR,
    },
    "swift": {
        "keywords": """associatedtype class deinit enum extension fileprivate func
            import init inout internal let open operator private protocol public
            rethrows static struct subscript typealias var break case continue
            default defer do else fallthrough for guard if in repeat return switch
            where while as catch false is nil super self throw throws true try""",
        "line": r"//[^\n]*",
        "block": r"/\*(?:.|\n)*?\*/",
        "strings": _STR,
        "decorator": r"@[A-Za-z_]\w*",
    },
    "sql": {
        "ignore_case": True,
        "keywords": """select from where insert into values update set delete create
            table alter drop index join left right inner outer on group by order having
            limit offset as and or not null is in like between distinct union all case
            when then else end primary key foreign references default unique view
            begin commit rollback transaction with exists count sum avg min max""",
        "line": r"--[^\n]*",
        "block": r"/\*(?:.|\n)*?\*/",
        "strings": _STR,
    },
    "shell": {
        "keywords": """if then else elif fi for while until do done case esac function
            return in select local export readonly declare unset shift source alias
            echo cd exit set trap""",
        "line": r"#[^\n]*",
        "block": None,
        "strings": _STR,
    },
    "powershell": {
        "ignore_case": True,
        "keywords": """begin break catch class continue data do dynamicparam else
            elseif end exit filter finally for foreach from function if in param
            process return switch throw trap try until using var while""",
        "line": r"#[^\n]*",
        "block": r"<#(?:.|\n)*?#>",
        "strings": _STR,
    },
    "batch": {
        "ignore_case": True,
        "keywords": """echo set if else goto call exit for in do rem not exist errorlevel
            defined start cd pushd popd""",
        "line": r"(?i)\brem\b[^\n]*|::[^\n]*",
        "block": None,
        "strings": _STR,
    },
    "json": {
        "keywords": "true false null",
        "line": None,
        "block": None,
        "strings": _STR,
    },
    "yaml": {
        "keywords": "true false null yes no on off",
        "line": r"#[^\n]*",
        "block": None,
        "strings": _STR,
    },
    "toml": {
        "keywords": "true false",
        "line": r"#[^\n]*",
        "block": None,
        "strings": _STR,
    },
    "ini": {
        "keywords": "true false",
        "line": r"[;#][^\n]*",
        "block": None,
        "strings": _STR,
    },
    "html": {
        "ignore_case": True,
        "keywords": "html head body div span script style link meta title a p img form input button table tr td th",
        "line": None,
        "block": r"<!--(?:.|\n)*?-->",
        "strings": _STR,
    },
    "css": {
        "keywords": "important media import keyframes font-face supports",
        "line": None,
        "block": r"/\*(?:.|\n)*?\*/",
        "strings": _STR,
    },
    "markdown": {
        "keywords": "",
        "line": None,
        "block": None,
        "strings": _STR,
    },
}

SYNTAX_TAGS = ("syn_comment", "syn_string", "syn_keyword", "syn_number",
               "syn_decorator", "syn_func")

THEMES = {
    "light": {
        "bg": "#ffffff", "fg": "#1f2937", "insert": "#111827",
        "sel_bg": "#bfdbfe", "sel_fg": "#111827",
        "gutter_bg": "#f3f4f6", "gutter_fg": "#9ca3af", "gutter_current": "#111827",
        "comment": "#8c8c8c", "string": "#067d17", "keyword": "#0033b3",
        "number": "#1750eb", "decorator": "#9c27b0", "func": "#795e26",
    },
    "dark": {
        "bg": "#1e1e1e", "fg": "#d4d4d4", "insert": "#e5e7eb",
        "sel_bg": "#264f78", "sel_fg": "#ffffff",
        "gutter_bg": "#252526", "gutter_fg": "#6b7280", "gutter_current": "#e5e7eb",
        "comment": "#6a9955", "string": "#ce9178", "keyword": "#569cd6",
        "number": "#b5cea8", "decorator": "#c586c0", "func": "#dcdcaa",
    },
}

MAX_HIGHLIGHT_CHARS = 400_000
DEFAULT_FONT_SIZE = 12
MIN_FONT_SIZE = 8
MAX_FONT_SIZE = 28


def detect_language(path: str | None) -> str:
    """Language id for a file, or 'text' when we have no colouring for it."""
    if not path:
        return "text"
    ext = os.path.splitext(path)[1].lower()
    return LANGUAGE_BY_EXT.get(ext, "text")


def _language_pattern(language: str):
    spec = LANGUAGES.get(language)
    if not spec:
        return None
    parts = []
    if spec.get("block"):
        parts.append(f"(?P<block>{spec['block']})")
    if spec.get("triple"):
        parts.append(f"(?P<triple>{spec['triple']})")
    if spec.get("line"):
        parts.append(f"(?P<comment>{spec['line']})")
    if spec.get("strings"):
        parts.append(f"(?P<string>{spec['strings']})")
    if spec.get("decorator"):
        parts.append(f"(?P<decorator>{spec['decorator']})")
    words = spec.get("keywords", "").split()
    if words:
        alternation = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
        parts.append(rf"(?P<keyword>\b(?:{alternation})\b)")
    parts.append(r"(?P<number>\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b)")
    parts.append(r"(?P<func>\b[A-Za-z_]\w*(?=\s*\())")
    flags = re.MULTILINE | (re.IGNORECASE if spec.get("ignore_case") else 0)
    return re.compile("|".join(parts), flags)


_PATTERN_CACHE: dict[str, object] = {}

TAG_FOR_GROUP = {
    "block": "syn_comment",
    "triple": "syn_string",
    "comment": "syn_comment",
    "string": "syn_string",
    "decorator": "syn_decorator",
    "keyword": "syn_keyword",
    "number": "syn_number",
    "func": "syn_func",
}


def tokenize_source(text: str, language: str) -> list[tuple[str, int, int]]:
    """Return [(tag, start, end), ...] for one file. Pure, no Tk."""
    pattern = _PATTERN_CACHE.get(language)
    if pattern is None:
        pattern = _language_pattern(language)
        _PATTERN_CACHE[language] = pattern
    if pattern is None:
        return []
    spans = []
    for match in pattern.finditer(text):
        tag = TAG_FOR_GROUP.get(match.lastgroup or "")
        if tag and match.end() > match.start():
            spans.append((tag, match.start(), match.end()))
    return spans


# --------------------------------------------------------------------------- #
# Find & replace dialog
# --------------------------------------------------------------------------- #
class FindReplaceDialog(tk.Toplevel):
    def __init__(self, app: "TxtStudio"):
        super().__init__(app)
        self.app = app
        self.title("Find & Replace")
        self.transient(app)
        self.resizable(False, False)

        self.find_var = tk.StringVar()
        self.repl_var = tk.StringVar()
        self.case_var = tk.BooleanVar(value=False)
        self.word_var = tk.BooleanVar(value=False)
        self.regex_var = tk.BooleanVar(value=False)
        self.info_var = tk.StringVar(value="Esc closes this window.")
        self._pending: str | None = None
        self.find_var.trace_add("write", lambda *a: self.schedule_highlight())

        body = ttk.Frame(self, padding=12)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)

        ttk.Label(body, text="Find:").grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.find_entry = ttk.Entry(body, textvariable=self.find_var, width=38)
        self.find_entry.grid(row=0, column=1, sticky="ew", pady=(0, 6))

        ttk.Label(body, text="Replace:").grid(row=1, column=0, sticky="w", pady=(0, 6))
        self.repl_entry = ttk.Entry(body, textvariable=self.repl_var, width=38)
        self.repl_entry.grid(row=1, column=1, sticky="ew", pady=(0, 6))

        opts = ttk.Frame(body)
        opts.grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 10))
        ttk.Checkbutton(opts, text="Match case", variable=self.case_var,
                        command=self.apply_highlights).pack(side="left")
        ttk.Checkbutton(opts, text="Whole word", variable=self.word_var,
                        command=self.apply_highlights).pack(side="left", padx=(10, 0))
        ttk.Checkbutton(opts, text="Regex", variable=self.regex_var,
                        command=self.apply_highlights).pack(side="left", padx=(10, 0))

        buttons = ttk.Frame(body)
        buttons.grid(row=3, column=0, columnspan=2, sticky="ew")
        ttk.Button(buttons, text="Find", width=10, command=self.on_find).pack(side="left")
        ttk.Button(buttons, text="Replace", width=10, command=self.on_replace).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="Replace All", command=self.on_replace_all).pack(side="right")

        ttk.Label(body, textvariable=self.info_var, foreground="#6b7280").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(10, 0))

        self.find_entry.bind("<Return>", lambda e: self.on_find())
        self.repl_entry.bind("<Return>", lambda e: self.on_replace())
        self.bind("<Escape>", lambda e: self._close())
        self.protocol("WM_DELETE_WINDOW", self._close)

        selection = self.app.selected_text()
        if selection and "\n" not in selection and len(selection) < 200:
            self.find_var.set(selection)

        self.show_on_screen()
        self.find_entry.focus_set()
        self.find_entry.select_range(0, "end")

    # -- window handling --------------------------------------------------- #
    def show_on_screen(self) -> None:
        """Put the popup near the main window's top-right and raise it."""
        self.update_idletasks()
        width = max(self.winfo_reqwidth(), 400)
        height = self.winfo_reqheight()
        try:
            x = self.app.winfo_rootx() + self.app.winfo_width() - width - 40
            y = self.app.winfo_rooty() + 70
        except tk.TclError:
            x, y = 120, 120
        x = max(0, min(x, self.winfo_screenwidth() - width - 10))
        y = max(0, min(y, self.winfo_screenheight() - height - 60))
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.deiconify()
        self.lift()
        try:
            self.attributes("-topmost", True)

            def drop_topmost():
                try:
                    self.attributes("-topmost", False)
                except tk.TclError:
                    pass

            self.after(400, drop_topmost)
        except tk.TclError:
            pass
        self.focus_force()

    # -- live highlighting -------------------------------------------------- #
    def apply_highlights(self) -> None:
        """Yellow-highlight every match of whatever is in the Find box."""
        needle, case, whole, regex = self._search_options()
        if not needle:
            self.app.clear_highlights()
            self.info_var.set("Type something to find.")
            return
        count = self.app.highlight_all(needle, case, whole, regex)
        if count:
            self.info_var.set(f"{count} match(es) highlighted in yellow.")
        else:
            self.info_var.set(f"No match for \u201c{needle}\u201d.")

    def schedule_highlight(self, delay: int = 150) -> None:
        """Debounce re-highlighting while the user is still typing."""
        if self._pending is not None:
            try:
                self.after_cancel(self._pending)
            except tk.TclError:
                pass
        self._pending = self.after(delay, self.apply_highlights)

    # -- actions ---------------------------------------------------------- #
    def _search_options(self) -> tuple[str, bool, bool, bool]:
        return (self.find_var.get(), self.case_var.get(),
                self.word_var.get(), self.regex_var.get())

    def on_find(self) -> None:
        needle, case, whole, regex = self._search_options()
        if not needle:
            self.info_var.set("Type something to find.")
            return
        result = self.app.find_next(needle, case, whole, regex)
        if result is None:
            self.info_var.set("No file is open.")
        elif result["count"] == 0:
            self.info_var.set(f"No match for \u201c{needle}\u201d.")
        elif result["wrapped"]:
            self.info_var.set(f"Wrapped to the top \u2014 {result['count']} match(es) in file.")
        else:
            self.info_var.set(f"{result['count']} match(es) in file.")

    def on_replace(self) -> None:
        needle, case, whole, regex = self._search_options()
        if not needle:
            self.info_var.set("Type something to find.")
            return
        status = self.app.replace_current(needle, self.repl_var.get(), case, whole, regex)
        self.info_var.set(status)

    def on_replace_all(self) -> None:
        needle, case, whole, regex = self._search_options()
        if not needle:
            self.info_var.set("Type something to find.")
            return
        status = self.app.replace_all(needle, self.repl_var.get(), case, whole, regex)
        self.info_var.set(status)

    def _close(self) -> None:
        if self._pending is not None:
            try:
                self.after_cancel(self._pending)
            except tk.TclError:
                pass
            self._pending = None
        self.app.clear_highlights()
        self.app._find_dialog = None
        self.destroy()


# --------------------------------------------------------------------------- #
# Main window
# --------------------------------------------------------------------------- #
class TxtStudio(tk.Tk):
    def __init__(self, folder: str | None = None):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1040x660")
        self.minsize(700, 440)
        self._apply_window_icon()

        self.folder: str | None = None
        self.current_path: str | None = None
        self.encoding = "utf-8"
        self.newline = "\n"
        self.dirty = False
        self.entries: list[str] = []      # absolute paths shown in the left pane
        self.external: list[str] = []     # files opened from outside the folder
        self.pending_new: set[str] = set()  # new files not yet written to disk
        self._iid_path: dict[str, str] = {}
        self._find_dialog: FindReplaceDialog | None = None
        self.syntax_on = True                 # syntax colours
        self.theme = "light"                  # "light" or "dark"
        self._syntax_job = None               # pending re-highlight
        self._syntax_configured = False
        self._syntax_partial = False       # large file: only visible lines

        base = tkfont.nametofont("TkFixedFont").actual()
        self.editor_font = tkfont.Font(family=base["family"], size=DEFAULT_FONT_SIZE)
        self.bold_editor_font = tkfont.Font(family=base["family"],
                                            size=DEFAULT_FONT_SIZE, weight="bold")
        self.italic_editor_font = tkfont.Font(family=base["family"],
                                              size=DEFAULT_FONT_SIZE, slant="italic")
        self.ui_font = tkfont.nametofont("TkDefaultFont")
        self.bold_font = tkfont.Font(font=self.ui_font)
        self.bold_font.configure(weight="bold")

        ttk.Style(self).configure("Treeview", rowheight=24)

        self._build_toolbar()
        self._build_status()
        self._build_body()
        self._build_menu()
        self._bind_keys()

        self.set_editor_enabled(False)
        self.update_status()

        if folder and os.path.isdir(folder):
            self.load_folder(folder)
        self.protocol("WM_DELETE_WINDOW", self.on_quit)

    # -- layout ----------------------------------------------------------- #
    def _build_toolbar(self) -> None:
        bar = ttk.Frame(self, padding=(10, 8))
        bar.pack(side="top", fill="x")

        ttk.Button(bar, text="Choose Folder\u2026", command=self.choose_folder).pack(side="left")

        self.recursive_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Include subfolders", variable=self.recursive_var,
                        command=self.rescan).pack(side="left", padx=(12, 0))

        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y", padx=12)

        ttk.Button(bar, text="Save", command=self.save).pack(side="left")
        ttk.Button(bar, text="Save As\u2026", command=self.save_as).pack(side="left", padx=(6, 0))
        ttk.Button(bar, text="Close File", command=self.close_file).pack(side="left", padx=(6, 0))

        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y", padx=12)

        ttk.Button(bar, text="Find & Replace\u2026", command=self.open_find_dialog).pack(side="left")
        ttk.Button(bar, text="Go to Line\u2026", command=self.go_to_line).pack(side="left", padx=(6, 0))

    def _build_body(self) -> None:
        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=10, pady=(0, 8))

        # ---- left pane: the file list ---- #
        left = ttk.Frame(paned, padding=(0, 0, 6, 0))
        self.folder_label = ttk.Label(left, text="No folder selected", anchor="w",
                                      foreground="#6b7280")
        self.folder_label.pack(fill="x", pady=(0, 4))

        actions = ttk.Frame(left)
        actions.pack(fill="x", pady=(0, 6))
        ttk.Button(actions, text="New File", command=self.new_file).pack(side="left")
        ttk.Button(actions, text="Open File\u2026", command=self.open_any_file).pack(side="left", padx=(6, 0))
        ttk.Button(actions, text="Rescan", command=self.rescan).pack(side="left", padx=(6, 0))

        filter_row = ttk.Frame(left)
        filter_row.pack(fill="x", pady=(0, 6))
        ttk.Label(filter_row, text="Showing:").pack(side="left")
        self.filter_var = tk.StringVar(value=FILTER_TEXT_AND_CODE)
        self.filter_box = ttk.Combobox(filter_row, textvariable=self.filter_var,
                                       values=FILTER_CHOICES, state="readonly",
                                       width=16)
        self.filter_box.pack(side="left", padx=(6, 0), fill="x", expand=True)
        self.filter_box.bind("<<ComboboxSelected>>", lambda e: self.rescan())

        list_wrap = ttk.Frame(left)
        list_wrap.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(list_wrap, columns=("name", "close"),
                                 show="headings", selectmode="browse")
        self.tree.heading("name", text="File", anchor="w")
        self.tree.heading("close", text="", anchor="center")
        self.tree.column("name", anchor="w", width=200, minwidth=70, stretch=True)
        self.tree.column("close", anchor="center", width=CLOSE_COL_WIDTH,
                         minwidth=CLOSE_COL_WIDTH, stretch=False)
        self.tree.tag_configure("current", background=ROW_CURRENT_BG, font=self.bold_font)

        scroll = ttk.Scrollbar(list_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.count_label = ttk.Label(left, text="", anchor="w", foreground="#6b7280")
        self.count_label.pack(fill="x", pady=(4, 0))
        ttk.Label(left, text="\u00d7 closes a file \u00b7 double-click opens",
                  anchor="w", foreground="#9ca3af").pack(fill="x")
        paned.add(left, weight=1)

        # ---- right pane: the editor ---- #
        right = ttk.Frame(paned)
        right.rowconfigure(0, weight=1)
        right.columnconfigure(1, weight=1)

        self.gutter = tk.Canvas(right, width=56, background=GUTTER_BG,
                                highlightthickness=0, borderwidth=0)
        self.gutter.grid(row=0, column=0, sticky="ns")

        self.text = tk.Text(
            right, wrap="none", undo=True, maxundo=-1, autoseparators=True,
            font=self.editor_font, background=EDITOR_BG, foreground=EDITOR_FG,
            insertbackground="#111827", selectbackground="#bfdbfe",
            selectforeground="#111827", borderwidth=0, highlightthickness=0,
            padx=10, pady=6, tabs=("4c",),
        )
        self.text.grid(row=0, column=1, sticky="nsew")

        self.vbar = ttk.Scrollbar(right, orient="vertical", command=self.on_vscroll)
        self.vbar.grid(row=0, column=2, sticky="ns")
        self.hbar = ttk.Scrollbar(right, orient="horizontal", command=self.text.xview)
        self.hbar.grid(row=1, column=1, sticky="ew")

        self.text.configure(yscrollcommand=self.on_yscroll, xscrollcommand=self.hbar.set)
        self.configure_syntax_tags()
        self.text.tag_configure("goto", background=HIGHLIGHT_BG)
        self.text.tag_configure("match", background=MATCH_BG)
        self.text.tag_configure("match_current", background=MATCH_CURRENT_BG)

        paned.add(right, weight=4)

        # ---- events ---- #
        self.tree.bind("<Configure>", self.fit_tree_columns)
        self.tree.bind("<Button-1>", self.on_tree_click)
        self.tree.bind("<Button-3>", self.on_tree_right_click)
        self.tree.bind("<Double-Button-1>", self.on_tree_double_click)
        self.tree.bind("<Return>", self.on_list_open)
        self.tree.bind("<Delete>", self.on_list_close_key)
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.tree.bind(seq, self.on_list_wheel)

        self.text.bind("<<Modified>>", self.on_modified)
        self.text.bind("<KeyRelease>", self.update_status)
        self.text.bind("<ButtonRelease-1>", self.update_status)
        self.text.bind("<Configure>", lambda e: self.redraw_gutter())

    def _build_status(self) -> None:
        bar = ttk.Frame(self, padding=(10, 5))
        bar.pack(side="bottom", fill="x")
        self.status_left = ttk.Label(bar, text="No file open", anchor="w", foreground="#374151")
        self.status_left.pack(side="left")
        self.status_right = ttk.Label(bar, text="", anchor="e", foreground="#6b7280")
        self.status_right.pack(side="right")

    def _build_menu(self) -> None:
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New File\u2026", command=self.new_file, accelerator="Ctrl+N")
        file_menu.add_command(label="Open File\u2026", command=self.open_any_file, accelerator="Ctrl+O")
        file_menu.add_command(label="Choose Folder\u2026", command=self.choose_folder,
                              accelerator="Ctrl+Shift+O")
        file_menu.add_command(label="Rescan Folder", command=self.rescan, accelerator="F5")
        file_menu.add_separator()
        file_menu.add_command(label="Save", command=self.save, accelerator="Ctrl+S")
        file_menu.add_command(label="Save As\u2026", command=self.save_as, accelerator="Ctrl+Shift+S")
        file_menu.add_command(label="Close File", command=self.close_file, accelerator="Ctrl+W")
        file_menu.add_command(label="Remove From List",
                              command=self.remove_selected_row, accelerator="Delete")
        file_menu.add_separator()
        file_menu.add_command(label="Quit", command=self.on_quit, accelerator="Ctrl+Q")
        menubar.add_cascade(label="File", menu=file_menu)

        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="Find & Replace\u2026", command=self.open_find_dialog,
                              accelerator="Ctrl+F")
        edit_menu.add_command(label="Go to Line\u2026", command=self.go_to_line, accelerator="Ctrl+G")
        edit_menu.add_separator()
        edit_menu.add_command(label="Undo", command=self.undo, accelerator="Ctrl+Z")
        edit_menu.add_command(label="Redo", command=self.redo, accelerator="Ctrl+Y")
        menubar.add_cascade(label="Edit", menu=edit_menu)

        view_menu = tk.Menu(menubar, tearoff=0)
        self.syntax_var = tk.BooleanVar(value=True)
        self.dark_var = tk.BooleanVar(value=False)
        view_menu.add_checkbutton(label="Syntax colours", variable=self.syntax_var,
                                  command=self.toggle_syntax, accelerator="Ctrl+Shift+H")
        view_menu.add_checkbutton(label="Dark theme", variable=self.dark_var,
                                  command=self.toggle_theme, accelerator="Ctrl+Shift+D")
        view_menu.add_separator()
        view_menu.add_command(label="Larger text", command=lambda: self.change_font_size(1),
                              accelerator="Ctrl++")
        view_menu.add_command(label="Smaller text", command=lambda: self.change_font_size(-1),
                              accelerator="Ctrl+-")
        view_menu.add_command(label="Reset text size",
                              command=self.reset_font_size, accelerator="Ctrl+0")
        menubar.add_cascade(label="View", menu=view_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Diagnostics\u2026", command=self.show_diagnostics)
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.configure(menu=menubar)

    def _bind_keys(self) -> None:
        for mod in ("Control", "Command"):
            self.bind(f"<{mod}-s>", self._event(self.save))
            self.bind(f"<{mod}-Shift-S>", self._event(self.save_as))
            self.bind(f"<{mod}-Shift-s>", self._event(self.save_as))
            self.bind(f"<{mod}-w>", self._event(self.close_file))
            self.bind(f"<{mod}-f>", self._event(self.open_find_dialog))
            self.bind(f"<{mod}-g>", self._event(self.go_to_line))
            self.bind(f"<{mod}-n>", self._event(self.new_file))
            self.bind(f"<{mod}-o>", self._event(self.open_any_file))
            self.bind(f"<{mod}-Shift-O>", self._event(self.choose_folder))
            self.bind(f"<{mod}-Shift-o>", self._event(self.choose_folder))
            self.bind(f"<{mod}-q>", self._event(self.on_quit))
        for mod in ("Control", "Command"):
            self.bind(f"<{mod}-Shift-H>", self._event(self.toggle_syntax))
            self.bind(f"<{mod}-Shift-h>", self._event(self.toggle_syntax))
            self.bind(f"<{mod}-Shift-D>", self._event(self.toggle_theme))
            self.bind(f"<{mod}-Shift-d>", self._event(self.toggle_theme))
            for seq in (f"<{mod}-plus>", f"<{mod}-equal>", f"<{mod}-KP_Add>"):
                self.bind(seq, self._event(lambda: self.change_font_size(1)))
            for seq in (f"<{mod}-minus>", f"<{mod}-KP_Subtract>"):
                self.bind(seq, self._event(lambda: self.change_font_size(-1)))
            for seq in (f"<{mod}-0>", f"<{mod}-KP_0>"):
                self.bind(seq, self._event(self.reset_font_size))
        self.bind("<F5>", self._event(self.rescan))

    @staticmethod
    def _event(func):
        def handler(event=None):
            func()
            return "break"
        return handler

    def _apply_window_icon(self) -> None:
        """Titlebar / taskbar icon, embedded so a frozen exe keeps it too."""
        try:
            raw = base64.b64decode(ICON_PNG_B64)
            self._icon_photo = tk.PhotoImage(data=raw)
            self.iconphoto(True, self._icon_photo)
        except Exception:
            pass        # an old Tk without PNG support keeps the default

    # -- scrolling / gutter ----------------------------------------------- #
    def on_yscroll(self, first: str, last: str) -> None:
        self.vbar.set(first, last)
        self.redraw_gutter()
        if self._syntax_partial:
            self.schedule_syntax(80)

    def on_vscroll(self, *args) -> None:
        self.text.yview(*args)
        self.redraw_gutter()
        if self._syntax_partial:
            self.schedule_syntax(80)

    def redraw_gutter(self) -> None:
        self.gutter.delete("all")
        if not self.current_path:
            return
        cursor_line = self.text.index("insert").split(".")[0]
        index = self.text.index("@0,0")
        while True:
            info = self.text.dlineinfo(index)
            if info is None:
                break
            y = info[1]
            number = index.split(".")[0]
            theme = THEMES[self.theme]
            self.gutter.create_text(
                46, y, anchor="ne", text=number, font=self.editor_font,
                fill=theme["gutter_current"] if number == cursor_line
                else theme["gutter_fg"],
            )
            nxt = self.text.index(f"{index}+1line")
            if nxt == index:
                break
            index = nxt

    # -- syntax colours, theme, text size ---------------------------------- #
    def configure_syntax_tags(self) -> None:
        """(Re)create the colour tags from the current theme."""
        theme = THEMES[self.theme]
        for tag, key in (("syn_comment", "comment"), ("syn_string", "string"),
                         ("syn_keyword", "keyword"), ("syn_number", "number"),
                         ("syn_decorator", "decorator"), ("syn_func", "func")):
            options = {"foreground": theme[key]}
            if tag == "syn_comment":
                options["font"] = self.italic_editor_font
            elif tag == "syn_keyword":
                options["font"] = self.bold_editor_font
            self.text.tag_configure(tag, **options)
        self._syntax_configured = True

    def apply_theme(self, name: str | None = None) -> None:
        """Switch the editor between the light and dark palettes."""
        if name:
            self.theme = name
        theme = THEMES[self.theme]
        self.text.configure(background=theme["bg"], foreground=theme["fg"],
                            insertbackground=theme["insert"],
                            selectbackground=theme["sel_bg"],
                            selectforeground=theme["sel_fg"])
        self.gutter.configure(background=theme["gutter_bg"])
        self.configure_syntax_tags()
        if hasattr(self, "dark_var"):
            self.dark_var.set(self.theme == "dark")
        self.redraw_gutter()

    def toggle_theme(self) -> None:
        self.apply_theme("light" if self.theme == "dark" else "dark")
        self.flash_status(f"{self.theme.capitalize()} theme")

    def apply_syntax(self) -> None:
        """Colour the open file according to its language."""
        self.clear_syntax()
        if not self.syntax_on or not self.current_path:
            return
        language = detect_language(self.current_path)
        if language == "text":
            return
        content = self.text.get("1.0", "end-1c")
        if not content:
            return
        if len(content) > MAX_HIGHLIGHT_CHARS:
            # Too big to tag the whole buffer on every keystroke: colour the
            # lines on screen and redo it as the user scrolls.
            self._syntax_partial = True
            self.highlight_visible(content, language)
            return
        self._syntax_partial = False
        for tag, start, end in tokenize_source(content, language):
            self.text.tag_add(tag, offset_to_index(content, start),
                              offset_to_index(content, end))

    def highlight_visible(self, content: str, language: str) -> None:
        """Colour only the lines currently on screen (large-file path)."""
        try:
            height = int(self.text.winfo_height() or 0)
            top = int(self.text.index("@0,0").split(".")[0])
            bottom = int(self.text.index(f"@0,{max(height, 1)}").split(".")[0])
        except (tk.TclError, ValueError, TypeError):
            height, top, bottom = 0, 1, 200
        if height < 10:                      # widget not mapped yet
            top, bottom = 1, 200
        lines = content.split("\n")
        first = max(1, top - 30)
        last = min(len(lines), bottom + 30)
        offset = sum(len(line) + 1 for line in lines[:first - 1])
        chunk = "\n".join(lines[first - 1:last])
        for tag, start, end in tokenize_source(chunk, language):
            self.text.tag_add(tag,
                              offset_to_index(content, offset + start),
                              offset_to_index(content, offset + end))

    def clear_syntax(self) -> None:
        for tag in SYNTAX_TAGS:
            self.text.tag_remove(tag, "1.0", "end")

    def schedule_syntax(self, delay: int = 220) -> None:
        """Re-colour shortly after typing stops."""
        if self._syntax_job is not None:
            try:
                self.after_cancel(self._syntax_job)
            except tk.TclError:
                pass
        self._syntax_job = self.after(delay, self.run_scheduled_syntax)

    def run_scheduled_syntax(self) -> None:
        self._syntax_job = None
        self.apply_syntax()

    def toggle_syntax(self) -> None:
        self.syntax_on = not self.syntax_on
        if self.syntax_on:
            self.apply_syntax()
        else:
            self.clear_syntax()
        if hasattr(self, "syntax_var"):
            self.syntax_var.set(self.syntax_on)
        self.flash_status("Syntax colours " + ("on" if self.syntax_on else "off"))

    def set_font_size(self, size: int) -> None:
        """Apply one text size to the editor and its bold/italic variants."""
        size = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, int(size)))
        for font in (self.editor_font, self.bold_editor_font, self.italic_editor_font):
            font.configure(size=size)
        self.redraw_gutter()
        self.flash_status(f"Text size {size}")

    def change_font_size(self, delta: int) -> None:
        self.set_font_size(self.editor_font.cget("size") + delta)

    def reset_font_size(self) -> None:
        self.set_font_size(DEFAULT_FONT_SIZE)

    # -- folder / file list ------------------------------------------------ #
    def choose_folder(self) -> None:
        folder = filedialog.askdirectory(title="Choose a folder to scan for text and code files",
                                         initialdir=self.folder or os.getcwd())
        if folder:
            self.load_folder(folder)

    def filter_spec(self) -> dict:
        """Scan arguments for whatever the Showing box is set to."""
        choice = self.filter_var.get()
        if choice == FILTER_ALL_FILES:
            return {"extensions": CODE_EXTENSIONS, "all_files": True, "named": ()}
        if choice == FILTER_TEXT_ONLY:
            return {"extensions": TEXT_EXTENSIONS, "all_files": False, "named": ()}
        return {"extensions": CODE_EXTENSIONS, "all_files": False, "named": CODE_FILENAMES}

    def load_folder(self, folder: str) -> None:
        self.folder = os.path.abspath(folder)
        self.rescan()

    def ensure_listed(self) -> str | None:
        """Give the open file a row in the left pane, or explain why it has none."""
        if not self.current_path:
            return None
        if self.current_path in self.entries:
            self.select_current_in_list()
            return None
        if self.folder and not is_inside(self.current_path, self.folder):
            if self.current_path not in self.external:
                self.external.append(self.current_path)
                self.rescan()
            return None
        # inside the folder, but the file-type filter is hiding it
        return (f"Saved, but {os.path.basename(self.current_path)} is hidden by "
                f"the filter (Showing: {self.filter_var.get()}).")

    def rescan(self) -> None:
        if not self.folder:
            return
        scanned = [os.path.join(self.folder, rel)
                   for rel in scan_files(self.folder, self.recursive_var.get(),
                                         **self.filter_spec())]
        self.entries = merge_entries(scanned, self.external, self.folder,
                                     keep=sorted(self.pending_new))
        self.external = [p for p in self.external if os.path.isfile(p)]
        self.refresh_list()

        shown = os.path.basename(self.folder.rstrip(os.sep)) or self.folder
        self.folder_label.configure(text=f"{shown}  \u2014  {self.folder}")
        if self.current_path:
            self.select_current_in_list()

    def refresh_list(self) -> None:
        """Rebuild the left pane from self.entries."""
        self.tree.delete(*self.tree.get_children())
        self._iid_path.clear()
        for path in self.entries:
            label = display_label(path, self.folder)
            if path in self.pending_new:
                label += "   (unsaved)"
            iid = self.tree.insert("", "end", values=(label, CLOSE_GLYPH))
            self._iid_path[iid] = path
        self.retag_rows()
        scope = "including subfolders" if self.recursive_var.get() else "top level only"
        self.count_label.configure(
            text=f"{len(self.entries)} file(s) \u00b7 {self.filter_var.get().lower()} "
                 f"\u00b7 {scope}")

    def retag_rows(self) -> None:
        for iid, path in self._iid_path.items():
            self.tree.item(iid, tags=("current",) if path == self.current_path else ())

    def fit_tree_columns(self, event=None) -> None:
        """Size the columns so the x column always sits at the right edge.

        Without this, a narrow pane lets ttk clip the last column and the x
        disappears; here the name column gives up width instead.
        """
        try:
            width = self.tree.winfo_width()
        except tk.TclError:
            return
        if width <= 1:                      # not mapped yet
            return
        name_width = max(60, width - CLOSE_COL_WIDTH - 6)
        try:
            if (int(self.tree.column("close", "width")) == CLOSE_COL_WIDTH
                    and int(self.tree.column("name", "width")) == name_width):
                return                      # already correct, avoid a loop
            self.tree.column("close", width=CLOSE_COL_WIDTH, stretch=False)
            self.tree.column("name", width=name_width, stretch=True)
        except tk.TclError:
            pass

    def path_for_row(self, iid: str | None) -> str | None:
        if not iid:
            return None
        return self._iid_path.get(iid)

    def selected_row_path(self) -> str | None:
        selection = self.tree.selection()
        if not selection:
            return None
        return self.path_for_row(selection[0])

    def select_current_in_list(self) -> None:
        for iid, path in self._iid_path.items():
            if path == self.current_path:
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
                return

    # -- left pane clicks -------------------------------------------------- #
    def on_tree_click(self, event=None) -> str | None:
        """A click on the "x" column closes that row; elsewhere selects."""
        if event is None:
            return None
        region = self.tree.identify_region(event.x, event.y)
        row = self.tree.identify_row(event.y)
        column = self.tree.identify_column(event.x)
        if region == "cell" and row and column == "#2":
            self.close_entry(self.path_for_row(row))
            return "break"
        return None

    def on_tree_right_click(self, event=None) -> None:
        """Right-click menu, so closing a row never depends on the x column."""
        if event is None:
            return
        row = self.tree.identify_row(event.y)
        if not row:
            return
        path = self.path_for_row(row)
        if not path:
            return
        self.tree.selection_set(row)
        self.tree.focus(row)
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="Open", command=lambda: self.open_file(path))
        menu.add_command(label=f"Close {CLOSE_GLYPH}  (remove from list)",
                         command=lambda: self.close_entry(path))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def on_tree_double_click(self, event=None) -> str | None:
        if event is not None and self.tree.identify_column(event.x) == "#2":
            return "break"          # the x column is single-click only
        self.on_list_open()
        return "break"

    def on_list_open(self, event=None) -> None:
        path = self.selected_row_path()
        if path:
            self.open_file(path)

    def on_list_close_key(self, event=None) -> str:
        self.remove_selected_row()
        return "break"

    def on_list_wheel(self, event=None) -> str:
        if event is None:
            return "break"
        num = getattr(event, "num", None)
        if num == 4:
            self.tree.yview_scroll(-1, "units")
        elif num == 5:
            self.tree.yview_scroll(1, "units")
        else:
            delta = getattr(event, "delta", 0) or 0
            if delta:
                self.tree.yview_scroll(-1 if delta > 0 else 1, "units")
        return "break"

    def remove_selected_row(self) -> None:
        path = self.selected_row_path()
        if path:
            self.close_entry(path)

    def close_entry(self, path: str | None) -> None:
        """Drop a file from the left pane. The file on disk is never touched."""
        if not path:
            return
        was_pending = path in self.pending_new
        if path == self.current_path:
            if not self.confirm_discard():
                return
            self.unload_editor()
        self.pending_new.discard(path)
        self.entries = [p for p in self.entries if p != path]
        self.external = [p for p in self.external if p != path]
        self.refresh_list()
        name = os.path.basename(path)
        if was_pending:
            self.flash_status(
                f"Discarded the unsaved file {name} \u2014 nothing was written to disk.")
        else:
            self.flash_status(
                f"Removed {name} from the list \u2014 the file on disk is untouched. "
                f"Press F5 to bring it back.")

    # -- new / open files -------------------------------------------------- #
    def new_file(self) -> None:
        if not self.folder:
            messagebox.showinfo(
                "Choose a folder first",
                "Pick a folder with \u201cChoose Folder\u2026\u201d so the new file "
                "has somewhere to live and can show up in the list.",
                parent=self)
            return
        name = simpledialog.askstring("New file", "File name:", parent=self,
                                      initialvalue="untitled.txt")
        if name is None:
            return
        name = name.strip()
        if not name:
            return
        if not os.path.splitext(name)[1]:
            name += DEFAULT_SUFFIX
        if name in (".", "..") or os.sep in name or (os.altsep and os.altsep in name):
            messagebox.showerror("Bad file name",
                                 "Use a plain file name, without folders in it.",
                                 parent=self)
            return

        path = os.path.join(self.folder, name)
        if os.path.exists(path) or path in self.pending_new:
            messagebox.showerror(
                "Already exists",
                f"\u201c{name}\u201d already exists in this folder.\n"
                "Pick another name, or double-click the existing file to open it.",
                parent=self)
            return

        # Nothing is written to disk here: the buffer stays unsaved until the
        # user saves it, so "Don't save" on close leaves no file behind.
        self.pending_new.add(path)
        self.rescan()
        self.open_file(path)
        self.select_current_in_list()
        self.flash_status(f"New file {name} \u2014 not on disk until you save it.")

    def open_any_file(self) -> None:
        """Pick one or more files. Each joins the left pane; the first opens."""
        paths = filedialog.askopenfilenames(
            title="Open file(s) - Ctrl-click or Shift-click for several",
            parent=self,
            initialdir=self.folder or os.getcwd(),
            filetypes=[(FILTER_TEXT_AND_CODE, file_patterns(CODE_EXTENSIONS)),
                       (FILTER_TEXT_ONLY, file_patterns(TEXT_EXTENSIONS)),
                       ("All files", "*.*")])
        if not paths:
            return
        chosen = [os.path.abspath(p) for p in paths]

        # Every chosen file gets a row. merge_entries drops duplicates, so
        # files already inside the scanned folder are not listed twice.
        for path in chosen:
            if path not in self.external:
                self.external.append(path)
        self.rescan()

        first = chosen[0]
        self.open_file(first)
        self.select_current_in_list()
        if len(chosen) > 1:
            self.flash_status(
                f"Opened {os.path.basename(first)} - {len(chosen) - 1} more "
                f"added to the list.")

    # -- open / save / close ---------------------------------------------- #
    def open_file(self, path: str) -> None:
        path = os.path.abspath(path)
        if self.current_path and path == self.current_path and not self.dirty:
            return
        if not self.confirm_discard():
            return
        if path in self.pending_new and not os.path.exists(path):
            text, encoding, newline = "", "utf-8", "\n"
        else:
            try:
                text, encoding, newline = read_text_file(path)
            except OSError as exc:
                messagebox.showerror("Cannot open file", f"{path}\n\n{exc}", parent=self)
                return

        self.set_editor_enabled(True)
        self.text.delete("1.0", "end")
        self.text.insert("1.0", text)
        self.text.mark_set("insert", "1.0")
        self.text.edit_reset()
        self.text.edit_modified(False)
        self.text.tag_remove("goto", "1.0", "end")
        self.clear_highlights()

        self.current_path = path
        self.encoding = encoding
        self.newline = newline
        self.dirty = False
        self.update_title()
        self.update_status()
        self.redraw_gutter()
        self.retag_rows()
        self.select_current_in_list()
        self.text.focus_set()
        self.apply_syntax()
        if self._find_dialog is not None:
            self._find_dialog.apply_highlights()

    def save(self) -> bool:
        if not self.current_path:
            return self.save_as()
        content = self.text.get("1.0", "end-1c")
        try:
            write_text_file(self.current_path, content, self.encoding, self.newline)
        except OSError as exc:
            messagebox.showerror("Cannot save file",
                                 f"{self.current_path}\n\n{exc}", parent=self)
            return False
        self.text.edit_modified(False)
        self.dirty = False
        note = None
        if self.current_path in self.pending_new:
            self.pending_new.discard(self.current_path)
            self.rescan()
            note = self.ensure_listed()
        self.update_title()
        self.update_status()
        self.apply_syntax()          # colours follow the file's real extension
        self.flash_status(note or f"Saved {os.path.basename(self.current_path)}")
        return True

    def save_as(self) -> bool:
        if not self.current_path:
            return False
        initial_dir = self.folder or os.path.dirname(self.current_path)
        path = filedialog.asksaveasfilename(
            title="Save file as", parent=self, initialdir=initial_dir,
            initialfile=os.path.basename(self.current_path),
            defaultextension=os.path.splitext(self.current_path)[1] or DEFAULT_SUFFIX,
            filetypes=[(FILTER_TEXT_AND_CODE, file_patterns(CODE_EXTENSIONS)),
                       ("All files", "*.*")],
        )
        if not path:
            return False
        content = self.text.get("1.0", "end-1c")
        try:
            write_text_file(path, content, self.encoding, self.newline)
        except OSError as exc:
            messagebox.showerror("Cannot save file", f"{path}\n\n{exc}", parent=self)
            return False
        self.pending_new.discard(self.current_path)
        self.current_path = os.path.abspath(path)
        self.pending_new.discard(self.current_path)
        self.text.edit_modified(False)
        self.dirty = False
        self.update_title()
        self.update_status()
        self.rescan()
        note = self.ensure_listed()
        self.apply_syntax()          # colours follow the file's real extension
        self.flash_status(note or f"Saved {os.path.basename(self.current_path)}")
        return True

    def close_file(self) -> None:
        """Unload the open file, leaving its row in the left pane."""
        if not self.current_path:
            return
        if self.current_path in self.pending_new:
            self.close_entry(self.current_path)   # nothing on disk to keep
            return
        if not self.confirm_discard():
            return
        name = os.path.basename(self.current_path)
        self.unload_editor()
        self.flash_status(f"Closed {name}")

    def unload_editor(self) -> None:
        self.text.delete("1.0", "end")
        self.text.edit_reset()
        self.text.edit_modified(False)
        self.text.tag_remove("goto", "1.0", "end")
        self.clear_highlights()
        self.clear_syntax()
        self.current_path = None
        self.dirty = False
        self.set_editor_enabled(False)
        self.update_title()
        self.update_status()
        self.gutter.delete("all")
        self.retag_rows()

    def confirm_discard(self) -> bool:
        """True if it is OK to drop the buffer (saving first if asked)."""
        if not self.current_path:
            return True
        pending = self.current_path in self.pending_new
        if not self.dirty and not pending:
            return True
        name = os.path.basename(self.current_path)
        if pending:
            question = (f"\u201c{name}\u201d has not been saved yet.\n\n"
                        "Save it before closing?")
        else:
            question = f"Save changes to \u201c{name}\u201d first?"
        answer = messagebox.askyesnocancel("Unsaved changes", question, parent=self)
        if answer is None:      # cancel
            return False
        if answer:              # yes -> save, and only proceed if it worked
            return self.save()
        return True             # no -> discard

    def set_editor_enabled(self, enabled: bool) -> None:
        self.text.configure(state="normal" if enabled else "disabled")
        if not enabled:
            self.text.delete("1.0", "end")

    def on_modified(self, event=None) -> None:
        if self.text.edit_modified():
            if self.current_path and not self.dirty:
                self.dirty = True
                self.update_title()
                self.update_status()
            self.text.edit_modified(False)
            self.redraw_gutter()
            self.schedule_syntax()
            if self._find_dialog is not None:
                self._find_dialog.schedule_highlight()

    # -- go to line -------------------------------------------------------- #
    def go_to_line(self) -> None:
        if not self.current_path:
            self.flash_status("Open a file first.")
            return
        total = max(1, int(self.text.index("end-1c").split(".")[0]))
        current = int(self.text.index("insert").split(".")[0])
        number = simpledialog.askinteger(
            "Go to line", f"Line number (1\u2013{total}):", parent=self,
            minvalue=1, maxvalue=total, initialvalue=current,
        )
        if number is None:
            return
        self.jump_to_line(number)

    def jump_to_line(self, number: int) -> None:
        total = max(1, int(self.text.index("end-1c").split(".")[0]))
        number = max(1, min(int(number), total))
        index = f"{number}.0"
        self.text.mark_set("insert", index)
        self.text.see(index)
        self.text.tag_remove("goto", "1.0", "end")
        self.text.tag_add("goto", index, f"{number}.end")
        self.after(1500, lambda: self.text.tag_remove("goto", "1.0", "end"))
        self.text.focus_set()
        self.update_status()

    # -- find & replace ---------------------------------------------------- #
    def open_find_dialog(self) -> None:
        """Open the Find & Replace popup, or raise it if it is already up."""
        if self._find_dialog is not None:
            try:
                if self._find_dialog.winfo_exists():
                    self._find_dialog.show_on_screen()
                    self._find_dialog.find_entry.focus_set()
                    return
            except tk.TclError:
                pass
            self._find_dialog = None
        try:
            self._find_dialog = FindReplaceDialog(self)
        except Exception as exc:            # never fail silently
            self._find_dialog = None
            messagebox.showerror(
                "Cannot open Find & Replace",
                f"{type(exc).__name__}: {exc}",
                parent=self)

    def selected_text(self) -> str:
        if not self.text.tag_ranges("sel"):
            return ""
        return self.text.get("sel.first", "sel.last")

    def highlight_matches(self, content: str, matches) -> int:
        """Paint every match in *matches* yellow; return how many were painted."""
        self.clear_highlights()
        painted = 0
        for match in matches:
            start, end = match.start(), match.end()
            if end <= start:        # zero-width regex match: nothing to colour
                continue
            self.text.tag_add("match",
                              offset_to_index(content, start),
                              offset_to_index(content, end))
            painted += 1
        return painted

    def highlight_all(self, needle: str, case: bool = False, whole: bool = False,
                      regex: bool = False) -> int:
        """Yellow-highlight every occurrence of *needle* in the open file."""
        pattern = compile_pattern(needle, case, whole, regex)
        if pattern is None:
            self.clear_highlights()
            return 0
        content = self.text.get("1.0", "end-1c")
        return self.highlight_matches(content, pattern.finditer(content))

    def clear_highlights(self) -> None:
        self.text.tag_remove("match", "1.0", "end")
        self.text.tag_remove("match_current", "1.0", "end")

    def find_next(self, needle: str, case: bool = False, whole: bool = False,
                  regex: bool = False) -> dict | None:
        if not self.current_path:
            return None
        pattern = compile_pattern(needle, case, whole, regex)
        if pattern is None:
            self.clear_highlights()
            return None
        content = self.text.get("1.0", "end-1c")
        matches = list(pattern.finditer(content))
        starts = [m.start() for m in matches]
        self.highlight_matches(content, matches)
        if not starts:
            return {"count": 0, "wrapped": False}

        if self.text.tag_ranges("sel"):
            start = index_to_offset(content, self.text.index("sel.last"))
        else:
            start = index_to_offset(content, self.text.index("insert"))

        wrapped = False
        position = next((s for s in starts if s >= start), None)
        if position is None:
            position = starts[0]
            wrapped = True

        match = pattern.match(content, position)
        end = match.end() if match else position + len(needle)
        self.select_offsets(content, position, end)
        return {"count": len(starts), "wrapped": wrapped}

    def replace_current(self, needle: str, replacement: str, case: bool = False,
                        whole: bool = False, regex: bool = False) -> str:
        if not self.current_path:
            return "No file is open."
        pattern = compile_pattern(needle, case, whole, regex)
        if pattern is None:
            return "Type something to find."

        if self.text.tag_ranges("sel"):
            selected = self.text.get("sel.first", "sel.last")
            match = pattern.fullmatch(selected)
            if match:
                try:
                    new_text = match.expand(replacement) if regex else replacement
                except re.error as exc:
                    return f"Bad replacement: {exc}"
                start_index = self.text.index("sel.first")
                self.text.delete("sel.first", "sel.last")
                self.text.insert(start_index, new_text)
                self.text.mark_set("insert", f"{start_index}+{len(new_text)}c")
                self.text.tag_remove("sel", "1.0", "end")
                result = self.find_next(needle, case, whole, regex)
                if result and result["count"]:
                    return "Replaced 1 occurrence."
                return "Replaced 1 occurrence. No further matches."

        result = self.find_next(needle, case, whole, regex)
        if result is None:
            return "No file is open."
        if result["count"] == 0:
            return f"No match for \u201c{needle}\u201d."
        return "Moved to next match \u2014 press Replace again."

    def replace_all(self, needle: str, replacement: str, case: bool = False,
                    whole: bool = False, regex: bool = False) -> str:
        if not self.current_path:
            return "No file is open."
        pattern = compile_pattern(needle, case, whole, regex)
        if pattern is None:
            return "Type something to find."
        content = self.text.get("1.0", "end-1c")

        try:
            if regex:
                new_content, count = pattern.subn(lambda m: m.expand(replacement), content)
            else:
                new_content, count = pattern.subn(lambda m: replacement, content)
        except re.error as exc:
            return f"Bad replacement: {exc}"

        if not count:
            return f"No match for \u201c{needle}\u201d."
        if new_content == content:
            return f"{count} match(es) found, nothing changed."

        insert_at = self.text.index("insert")
        self.text.edit_separator()
        self.text.delete("1.0", "end")
        self.text.insert("1.0", new_content)
        self.text.mark_set("insert", insert_at)
        self.text.edit_separator()
        self.redraw_gutter()
        self.highlight_all(needle, case, whole, regex)
        return f"Replaced {count} occurrence(s)."

    def select_offsets(self, content: str, start: int, end: int) -> None:
        start_index = offset_to_index(content, start)
        end_index = offset_to_index(content, end)
        self.text.tag_remove("sel", "1.0", "end")
        self.text.tag_add("sel", start_index, end_index)
        self.text.tag_remove("match_current", "1.0", "end")
        self.text.tag_add("match_current", start_index, end_index)
        self.text.mark_set("insert", end_index)
        self.text.see(start_index)
        self.update_status()

    # -- misc -------------------------------------------------------------- #
    def undo(self) -> None:
        try:
            self.text.edit_undo()
        except tk.TclError:
            pass

    def redo(self) -> None:
        try:
            self.text.edit_redo()
        except tk.TclError:
            pass

    def update_title(self) -> None:
        if self.current_path:
            name = os.path.basename(self.current_path)
            marker = "\u2022 " if self.dirty else ""
            self.title(f"{marker}{name} \u2014 {APP_NAME} {APP_VERSION}")
        else:
            self.title(f"{APP_NAME} {APP_VERSION}")

    def update_status(self, event=None) -> None:
        if self.current_path:
            line, col = self.text.index("insert").split(".")
            self.status_left.configure(text=self.current_path)
            language = detect_language(self.current_path)
            self.status_right.configure(
                text=f"Ln {line}, Col {int(col) + 1}   |   {self.encoding}   |   "
                     f"{language}   |   {'modified' if self.dirty else 'saved'}")
        else:
            self.status_left.configure(text="No file open")
            self.status_right.configure(text="")
        self.redraw_gutter()

    def flash_status(self, message: str, ms: int = 4000) -> None:
        self.status_left.configure(text=message)
        self.after(ms, self.update_status)

    def diagnostics(self) -> str:
        """A one-screen report: which build, which file, how many colours."""
        lines = [f"{APP_NAME} {APP_VERSION}", ""]
        lines.append(f"python        : {sys.version.split()[0]}")
        lines.append(f"syntax colours: {'ON' if self.syntax_on else 'OFF'}")
        lines.append(f"theme         : {self.theme}")
        if not self.current_path:
            lines.append("file          : (none open)")
            return "\n".join(lines)
        content = self.text.get("1.0", "end-1c")
        language = detect_language(self.current_path)
        spans = tokenize_source(content, language) if language != "text" else []
        lines.append(f"file          : {self.current_path}")
        lines.append(f"language      : {language}")
        lines.append(f"characters    : {len(content):,}")
        lines.append(f"token spans   : {len(spans):,}")
        counts = {tag: len(self.text.tag_ranges(tag)) // 2 for tag in SYNTAX_TAGS}
        lines.append(f"tags applied  : {sum(counts.values()):,}")
        for tag, count in counts.items():
            if count:
                lines.append(f"   {tag:<14} {count:,}")
        if self.syntax_on and language != "text" and not sum(counts.values()):
            lines.append("")
            lines.append("No colours were applied - send this report along.")
        return "\n".join(lines)

    def show_diagnostics(self) -> None:
        messagebox.showinfo("Diagnostics", self.diagnostics(), parent=self)

    def show_about(self) -> None:
        messagebox.showinfo(
            "About",
            f"{APP_NAME}\n\nA tiny text and code browser and editor built with tkinter.\n"
            "Pick a folder, double-click a file, edit, then Save / Close.\n"
            "The \u00d7 on a row removes it from the list \u2014 never from the disk.\n"
            "A new file stays unsaved until you save it.",
            parent=self,
        )

    def on_quit(self) -> None:
        if not self.confirm_discard():
            return
        self.destroy()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Browse and edit text and code files in a folder.")
    parser.add_argument("folder", nargs="?", help="folder to scan on startup")
    args = parser.parse_args(argv)

    folder = args.folder
    if folder and not os.path.isdir(folder):
        print(f"Not a directory: {folder}", file=sys.stderr)
        return 2

    app = TxtStudio(folder)
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
