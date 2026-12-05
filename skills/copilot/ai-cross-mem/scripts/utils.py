#!/usr/bin/env python3
"""
Shared utilities for ai-cross-mem.
Functions to detect the project, validate memories and search text.
"""

import os
import sys
import re
import unicodedata
from pathlib import Path
from datetime import datetime


def get_project_name():
    """
    Get the current project name from the working directory.

    Returns:
        str: Project name (current directory name)
    """
    cwd = os.getcwd()
    project_name = os.path.basename(cwd)

    # Clean the name so it can be used as a folder name
    project_name = re.sub(r'[^\w\s-]', '', project_name)
    project_name = re.sub(r'[-\s]+', '-', project_name)

    return project_name.lower()


def get_memory_dir(project=None):
    """
    Get the memory directory path.

    Args:
        project (str, optional): Project name. If not given, uses the current project.

    Returns:
        Path: Path to the project's memory directory
    """
    if project is None:
        project = get_project_name()

    # Detect OS and use the appropriate path
    if sys.platform == 'win32':
        home = Path(os.environ.get('USERPROFILE', os.path.expanduser('~')))
    else:
        home = Path.home()

    memory_base = home / 'Documents' / 'ai-cross-mem'
    memory_dir = memory_base / project

    return memory_dir


def ensure_memory_dir(project=None):
    """
    Make sure the memory directory exists, creating it if needed.

    Args:
        project (str, optional): Project name

    Returns:
        Path: Path to the memory directory
    """
    memory_dir = get_memory_dir(project)
    memory_dir.mkdir(parents=True, exist_ok=True)
    return memory_dir


def validate_frontmatter(content):
    """
    Validate that the content has valid frontmatter.

    Args:
        content (str): Content of the memory file

    Returns:
        tuple: (bool, str) - (is_valid, error_message)
    """
    lines = content.strip().split('\n')

    # Must start with ---
    if not lines or lines[0].strip() != '---':
        return False, "Frontmatter must start with '---'"

    # Find the closing frontmatter delimiter
    end_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == '---':
            end_idx = i
            break

    if end_idx == -1:
        return False, "Frontmatter is not closed with '---'"

    # Validate required frontmatter fields
    frontmatter = '\n'.join(lines[1:end_idx])
    required_fields = ['title:', 'date:', 'project:', 'type:']

    for field in required_fields:
        if field not in frontmatter:
            return False, f"Required field '{field.rstrip(':')}' not found in frontmatter"

    return True, ""


def parse_memory(file_path):
    """
    Parse a memory file.

    Args:
        file_path (Path or str): Path to the memory file

    Returns:
        dict: Dictionary with 'frontmatter' (dict) and 'content' (str).
              Returns None if the file does not exist or is invalid.
    """
    file_path = Path(file_path)

    if not file_path.exists():
        return None

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"Error reading file: {e}", file=sys.stderr)
        return None

    lines = content.split('\n')

    # Look for frontmatter
    if not lines or lines[0].strip() != '---':
        return None

    end_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == '---':
            end_idx = i
            break

    if end_idx == -1:
        return None

    # Parse frontmatter (simple key: value)
    frontmatter = {}
    for line in lines[1:end_idx]:
        if ':' in line:
            key, value = line.split(':', 1)
            frontmatter[key.strip()] = value.strip()

    # Content after the frontmatter
    body = '\n'.join(lines[end_idx + 1:])

    return {
        'frontmatter': frontmatter,
        'content': body.strip()
    }


def _normalize_search_word(word):
    word = ''.join(
        char for char in unicodedata.normalize('NFKD', word)
        if not unicodedata.combining(char)
    ).lower()
    if word == 'branches':
        return 'branch'
    if word == 'prs':
        return 'pr'
    if len(word) > 4 and word.endswith('ies'):
        return word[:-3] + 'y'
    if len(word) > 4 and word.endswith('ces'):
        return word[:-3] + 'z'
    if len(word) > 3 and word.endswith('s'):
        return word[:-1]
    return word


_SEARCH_STOP_WORDS = {
    'a', 'al', 'algo', 'como', 'con', 'cual', 'cuando', 'de', 'del',
    'dime', 'el', 'en', 'es', 'esta', 'este', 'fue', 'ha', 'hace',
    'haces', 'hay', 'la', 'las', 'lo', 'los', 'me', 'mi', 'mis',
    'mismo', 'muy', 'no', 'o', 'para', 'por', 'que', 'recuerdas',
    'recuerdame', 'app', 'ai', 'cross', 'mem',
    'segun', 'si', 'sobre', 'te', 'tengo', 'tienes', 'un', 'una',
    'unas', 'uno', 'unos', 'y', 'ya', 'hara', 'haras', 'mando',
    'mandas', 'memoria', 'compartida', 'memorie', 'shared', 'what',
    'when', 'should', 'if', 'do', 'does', 'did', 'would', 'could',
    'can', 'the', 'to', 'of', 'in', 'on', 'for', 'with', 'you', 'i',
    'my', 'your', 'is', 'are', 'was', 'were', 'be', 'it',
    'remember', 'remind', 'recall', 'tell', 'again', 'our', 'we',
    'about', 'from', 'which', 'were', 'had', 'has', 'have', 'been',
    'agreed', 'decided', 'habiamos', 'acordamos', 'acordado',
    'decidimos', 'dijimos', 'era', 'eran', 'app', 'ai', 'cross', 'mem',
    'recuerdame', 'did', 'does', 'do', 'was', 'were', 'is', 'are',
    'what', 'when', 'where', 'who', 'how', 'why', 'tell', 'show',
    'me', 'us', 'our', 'your', 'the', 'a', 'an', 'and', 'or', 'of',
    'to', 'for', 'with', 'in', 'on', 'at', 'by', 'from', 'their',
    'they', 'we', 'i', 'my', 'this', 'that', 'these', 'those',
    'please', 'can', 'could', 'would', 'should', 'again', 'last',
    'previous', 'earlier', 'before', 'mentioned', 'talked', 'discussed',
    'said', 'asked', 'saved', 'remembered', 'recall', 'remind',
    'cual', 'que', 'como', 'cuando', 'donde', 'quien', 'por', 'para',
    'del', 'las', 'los', 'una', 'uno', 'unos', 'unas', 'fue', 'era',
    'habia', 'hemos', 'hicimos', 'dijiste', 'dijimos', 'mencionaste',
    'hablamos', 'comentamos', 'acordamos', 'recuerdas', 'recuerdame',
    'puedes', 'podrias', 'dime', 'cuentame', 'muestra', 'busca',
    'quedamos', 'quedado', 'habiamos',
    'say', 'said', 'new', 'use', 'so', 'don', 't', 'which', 'should',
}

_SEARCH_SYNONYMS = {
    'github': {'git'},
    'git': {'github'},
    'workflow': {'process', 'procedure', 'steps', 'flujo', 'proceso', 'pasos', 'procedimiento'},
    'process': {'workflow', 'procedure', 'steps', 'flujo', 'proceso', 'pasos'},
    'procedure': {'workflow', 'process', 'steps', 'flujo', 'proceso', 'pasos'},
    'flujo': {'workflow', 'process', 'procedure', 'proceso', 'pasos', 'procedimiento'},
    'paso': {'step', 'workflow', 'process', 'procedure', 'flujo', 'proceso'},
    'step': {'paso', 'workflow', 'process', 'procedure', 'flujo', 'proceso'},
    'rule': {'rules', 'regla', 'norma', 'standard', 'convention'},
    'regla': {'rule', 'rules', 'norma', 'standard', 'convention'},
    'norma': {'rule', 'rules', 'regla', 'standard', 'convention'},
    'branch': {'rama', 'ramificacion'},
    'rama': {'branch', 'branches', 'ramificacion'},
    'commit': {'commits', 'committed', 'committing', 'commitear'},
    'pull': {'request', 'requests', 'pr', 'merge'},
    'request': {'pull', 'pr', 'merge'},
    'release': {'releases', 'version', 'publish', 'deploy'},
    'workflow': {'process', 'procedure', 'steps', 'flujo', 'proceso', 'pasos', 'procedimiento'},
    'decision': {'decide', 'decided', 'decisions', 'acuerdo', 'decision'},
    'preference': {'prefer', 'preferences', 'preferencia', 'preferencias'},
    'problem': {'issue', 'bug', 'error', 'problema', 'fallo'},
    'solved': {'fixed', 'resolved', 'solution', 'resuelto', 'solucion'},
    'instalar': {'install', 'installation', 'setup', 'configurar'},
    'install': {'instalar', 'installation', 'setup', 'configurar'},
    'pr': {'pull', 'request', 'merge', 'github'},
    'launch': {'release', 'publish', 'deploy', 'version'},
    'launching': {'release', 'publish', 'deploy', 'version'},
    'respond': {'reply', 'answer', 'response', 'responder', 'contestar'},
    'response': {'reply', 'answer', 'respond', 'responder', 'contestar'},
    'answer': {'reply', 'respond', 'response', 'responder', 'contestar'},
    'database': {'sqlite', 'index', 'storage', 'datastore'},
    'simultaneous': {'concurrent', 'parallel'},
    'simultaneou': {'concurrent', 'parallel'},
    'overwrite': {'overwriting', 'clobber', 'replace'},
    'overwriting': {'overwrite', 'clobber', 'replace'},
    'choose': {'chose', 'chosen', 'select', 'selected', 'decision'},
    'chose': {'choose', 'chosen', 'select', 'selected', 'decision'},
    'subir': {'upload', 'publish', 'deploy', 'push', 'release'},
    'cambio': {'change', 'changes', 'commit', 'commits', 'pull', 'request'},
    'publicar': {'publish', 'release', 'deploy', 'upload'},
    'publicacion': {'publish', 'release', 'deploy'},
    'version': {'release', 'publish', 'deploy'},
    'carita': {'cara', 'rostro', 'emoji', 'emoticon', 'smiley', 'face'},
    'cara': {'carita', 'rostro', 'emoji', 'emoticon', 'smiley', 'face'},
    'emoji': {'carita', 'cara', 'rostro', 'emoticon', 'smiley', 'face'},
    'feliz': {'sonriente', 'sonreir', 'sonrie', 'happy', 'smile', 'smiling'},
    'sonriente': {'feliz', 'sonreir', 'sonrie', 'happy', 'smile', 'smiling'},
    'happy': {'feliz', 'sonriente', 'smile', 'smiling'},
    'smiley': {'carita', 'cara', 'emoji', 'feliz', 'happy', 'smile'},
    'smile': {'carita', 'cara', 'emoji', 'feliz', 'happy', 'smiley'},
    'responder': {'responde', 'contestar', 'contesta', 'reply', 'answer'},
    'responde': {'responder', 'contestar', 'contesta', 'reply', 'answer'},
    'contestar': {'responder', 'responde', 'contesta', 'reply', 'answer'},
    'contesta': {'responder', 'responde', 'contestar', 'reply', 'answer'},
    'saludar': {'saludo', 'hola', 'greet', 'greeting'},
    'greet': {'saludar', 'saludo', 'hola', 'greeting'},
}


def _search_terms(text):
    text = re.sub(r'(?::|;|=)-?[)dD]', ' smiley ', text)
    for emoji in ('😊', '🙂', '😃', '😄', '😁', '😀'):
        text = text.replace(emoji, ' smiley ')
    terms = {
        _normalize_search_word(word)
        for word in re.findall(r'[A-Za-zÀ-ÿ0-9]+', text)
    }
    return {term for term in terms if term and term not in _SEARCH_STOP_WORDS}


def score_text(query, text):
    """Return lexical/synonym coverage and matching lines, independent of titles."""
    query_terms = _search_terms(query)
    if not query_terms:
        return 0.0, []

    text_terms = _search_terms(text)
    matched_terms = {
        term for term in query_terms
        if ({term} | _SEARCH_SYNONYMS.get(term, set())) & text_terms
    }
    score = len(matched_terms) / float(len(query_terms))
    if score < 0.20:
        return 0.0, []

    matching_lines = []
    for index, line in enumerate(text.split('\n')):
        line_terms = _search_terms(line)
        if any(
            ({term} | _SEARCH_SYNONYMS.get(term, set())) & line_terms
            for term in matched_terms
        ):
            matching_lines.append((index + 1, line.strip()))
    return score, matching_lines


def search_text(query, text):
    """Return whether content is relevant to a query and the matching lines."""
    score, matching_lines = score_text(query, text)
    return score > 0, matching_lines


def create_slug(title):
    """
    Create a slug from a title.

    Args:
        title (str): Title to convert

    Returns:
        str: Slug (kebab-case, without special characters)
    """
    # Convert to lowercase
    slug = title.lower()

    # Remove special characters
    slug = re.sub(r'[^\w\s-]', '', slug)

    # Replace spaces and repeated hyphens with a single hyphen
    slug = re.sub(r'[-\s]+', '-', slug)

    # Remove leading and trailing hyphens
    slug = slug.strip('-')

    return slug


def get_timestamp():
    """
    Get the current timestamp in ISO 8601 format.

    Returns:
        str: Timestamp (e.g., "2026-11-05T14:30:00")
    """
    return datetime.now().strftime('%Y-%m-%dT%H:%M:%S')


def get_date():
    """
    Get the current date in YYYY-MM-DD format.

    Returns:
        str: Date (e.g., "2026-11-05")
    """
    return datetime.now().strftime('%Y-%m-%d')


if __name__ == '__main__':
    # Basic checks
    print(f"Current project: {get_project_name()}")
    print(f"Memory directory: {get_memory_dir()}")
    print(f"Slug for 'OAuth 2.0 Implementation': {create_slug('OAuth 2.0 Implementation')}")
    print(f"Current date: {get_date()}")
