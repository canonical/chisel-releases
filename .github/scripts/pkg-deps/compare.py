#!/usr/bin/env python3
"""Compare apt dependency groups with the package slices' essentials."""

import json
import re
import subprocess
import sys
from collections import deque
from pathlib import Path

DEPENDENCY = re.compile(r"^\s*(\|?)(?:Pre)?Depends:\s+(\S+)")
PROVIDER = re.compile(r"^ {4}(\S+)$")


def package_name(name):
    return name.strip("<>").removesuffix(":any").removesuffix(":native")


def dependency_groups(lines):
    """Keep apt's alternatives and providers together."""
    group = []
    current = None
    for line in lines:
        match = DEPENDENCY.match(line)
        if match:
            if current and not current[0]:
                yield group
                group = []
            alternative, name = match.groups()
            candidates = {package_name(name)}
            group.append((package_name(name), candidates))
            current = (alternative, name.startswith("<"), candidates)
        elif current and current[1] and (provider := PROVIDER.match(line)):
            current[2].add(package_name(provider[1]))
    if group:
        yield group


def load_slices(path):
    output = subprocess.check_output(["yq", "-o=json", ".", path], text=True)
    return json.loads(output)


def essential_refs(spec, arch):
    refs = spec.get("essential") or ()
    if not isinstance(refs, dict):
        return refs

    matching = []
    for ref, options in refs.items():
        arches = (options or {}).get("arch", ())
        if isinstance(arches, str):
            arches = [arches]
        if not arches or arch in arches:
            matching.append(ref)
    return matching


def compare(definition, lines, arch):
    root = load_slices(definition)
    package = root["package"]
    definitions = {package: root}
    direct_refs = set(essential_refs(root, arch))
    for spec in root["slices"].values():
        direct_refs.update(essential_refs(spec, arch))

    reachable = set()
    visited = set()
    pending = deque(direct_refs)
    while pending:
        ref = pending.popleft()
        if ref in visited:
            continue
        visited.add(ref)
        name, _, slice_name = ref.partition("_")
        reachable.add(name)
        if name not in definitions:
            path = definition.with_name(f"{name}.yaml")
            definitions[name] = load_slices(path) if path.is_file() else {}
        spec = definitions[name]
        pending.extend(essential_refs(spec, arch))
        pending.extend(essential_refs(spec.get("slices", {}).get(slice_name, {}), arch))

    missing = set()
    upstream = set()
    for group in dependency_groups(lines):
        candidates = set().union(*(choices for _, choices in group))
        upstream.update(candidates)
        if not candidates & reachable:
            missing.add(" | ".join(name for name, _ in group))
    direct = {ref.partition("_")[0] for ref in direct_refs} - {package}
    return sorted(missing), sorted(direct - upstream)


if __name__ == "__main__":
    missing, extra = compare(Path(sys.argv[1]), sys.stdin, sys.argv[2])
    for dependency in missing:
        print(f"-{dependency}")
    for dependency in extra:
        print(f"+{dependency}")
