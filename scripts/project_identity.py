"""Shared package identity rules for the initializer and metadata validator."""
import re

SEGMENT = r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*'
ID_RE = re.compile(rf'{SEGMENT}(?:\.{SEGMENT}){{2,}}\Z')
SLUG_RE = re.compile(SEGMENT + r'\Z')


def valid_slug(value):
    return bool(SLUG_RE.fullmatch(value))
