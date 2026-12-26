#!/usr/bin/env python3
"""Validate the staged widget and system catalogs for a pure-QML package."""

import argparse
import gettext
import json
from pathlib import Path
import re


def validate(source, widget, locale):
    cmake = source / "package/CMakeLists.txt"
    if cmake.is_file() and re.search(r"^\s*add_subdirectory\s*\(\s*plugin(?:\s|\))", cmake.read_text(), re.M):
        raise ValueError("The compiled plugin is enabled; use architecture-specific packaging")

    metadata = json.loads((source / "package/metadata.json").read_text())
    installed = json.loads((widget / "metadata.json").read_text())
    if installed != metadata:
        raise ValueError("Installed metadata does not match the source")
    contents = widget / "contents"
    if not (contents / "ui/main.qml").is_file():
        raise ValueError("Missing widget entry point contents/ui/main.qml")

    for path in contents.rglob("*"):
        if not path.is_file():
            continue
        with path.open("rb") as handle:
            prefix = handle.read(4)
        if prefix == b"\x7fELF":
            raise ValueError(f"Native ELF file in pure-QML payload: {path}")
        executable = bool(path.stat().st_mode & 0o111)
        if prefix.startswith(b"#!") and not executable:
            raise ValueError(f"Script with a shebang must be executable: {path}")
        if executable and not prefix.startswith(b"#!"):
            raise ValueError(f"Executable data file without a shebang: {path}")

    if locale is not None:
        for duplicate in (contents / "locale", widget / "LICENSE", widget / "LICENSES", widget / "NOTICE.md"):
            if duplicate.exists():
                raise ValueError(f"System package contains a duplicate widget-local file or directory: {duplicate}")
        domain = "plasma_applet_" + metadata["KPlugin"]["Id"]
        for po in (source / "translate").glob("*/*.po"):
            if po.name != domain + ".po":
                raise ValueError(f"Translation domain does not match plugin ID: {po}")
            path = locale / po.parent.name / "LC_MESSAGES" / (domain + ".mo")
            with path.open("rb") as handle:
                gettext.GNUTranslations(handle)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("widget", type=Path)
    parser.add_argument("locale", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        validate(args.source, args.widget, args.locale)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"FAIL: {exc}\n")
    print(f"OK: {args.widget}")


if __name__ == "__main__":
    main()
