"""
Make current Google Takeout sidecar JSON files discoverable by the rest of the script.

Takeout currently names sidecars like:
    IMG_1.jpg.supplemental-metadata.json   (suffix is sometimes truncated, e.g. ".supplemental-meta.json")
    IMG_1.jpg.supplemental-metadata(1).json  (belongs to IMG_1(1).jpg)
The rest of the script expects `<photo filename>.json`, so we normalize to that.
Photos whose sidecar lives in a different folder (e.g. an album) or a different
extracted zip part are matched using the "title" field inside the JSON.
"""
import json
import os
import re
from collections import defaultdict
from typing import Dict, List, Optional

_SIDECAR_RE = re.compile(r"^(?P<base>.+?)\.(?:s[a-z-]*)?(?P<n>\(\d+\))?\.json$")


def _all_files(root: str) -> List[str]:
    return [os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs]


def _is_sidecar(fname: str) -> bool:
    return fname.lower().endswith(".json") and fname != "metadata.json"


def _title(path: str) -> Optional[str]:
    try:
        with open(path) as f:
            title = json.load(f).get("title")
    except Exception:
        return None
    # Some sidecars have a missing or non-string title; ignore those
    return title if isinstance(title, str) and title else None


def normalize_sidecars(root: str) -> int:
    """Rename sidecars in place to `<photo filename>.json`. Returns number renamed."""
    renamed = 0
    for dirname, _, fnames in os.walk(root):
        present = set(fnames)
        for fname in fnames:
            if not _is_sidecar(fname):
                continue
            src = os.path.join(dirname, fname)
            candidates = []
            m = _SIDECAR_RE.match(fname)
            if m:
                base, n = m["base"], m["n"] or ""
                if n:
                    stem, ext = os.path.splitext(base)
                    candidates.append(f"{stem}{n}{ext}")
                candidates.append(base)
            title = _title(src)
            if title:
                candidates.append(title)
            media = next((c for c in candidates if c in present and not _is_sidecar(c)), None)
            if not media:
                continue
            dst = os.path.join(dirname, media + ".json")
            if dst != src and not os.path.exists(dst):
                os.rename(src, dst)
                renamed += 1
    return renamed


def _json_key(fname: str) -> str:
    # "a.jpg.json" -> "a"
    return os.path.splitext(fname[: -len(".json")])[0].split("-edited")[0]


def _media_key(fname: str) -> str:
    return os.path.splitext(fname)[0].split("-edited")[0]


def copy_missing_sidecars(root: str) -> int:
    """
    For photos with no sidecar in their own folder, copy a sidecar found elsewhere
    (matched by the JSON "title"). Returns number copied.
    """
    by_title: Dict[str, List[str]] = defaultdict(list)
    keys_in_dir: Dict[str, set] = defaultdict(set)
    media = []
    for path in _all_files(root):
        dirname, fname = os.path.split(path)
        if _is_sidecar(fname):
            keys_in_dir[dirname].add(_json_key(fname))
            title = _title(path)
            if title:
                by_title[title].append(path)
        elif fname != "metadata.json":
            media.append(path)

    copied = 0
    for path in media:
        dirname, fname = os.path.split(path)
        if _media_key(fname) in keys_in_dir[dirname]:
            continue
        stem, ext = os.path.splitext(fname)
        no_edit = re.sub(r"-edited$", "", stem)
        candidates = [fname, no_edit + ext, re.sub(r"\(\d+\)$", "", no_edit) + ext]
        src = next((by_title[c][0] for c in candidates if by_title.get(c)), None)
        if src:
            with open(src, "rb") as s, open(os.path.join(dirname, fname + ".json"), "wb") as d:
                d.write(s.read())
            copied += 1
    return copied
