#!/usr/bin/env python3
"""Generate an open62541 nodeset compiler blacklist ("nay list").

Lists every node of the dependency nodesets that neither the application nodesets, the keep
files nor the open62541 server itself need. Standard library only, so the build's own Python
runs it.

What is kept, starting from the seeds (every node of the application nodesets, the keep files,
the nodes open62541's sources name as UA_NS0ID_*, and with --all-refs / --all-data every
reference type / data type):
- every hierarchical parent (so no kept node is orphaned) and, through HasSubtype, the
  supertype chain,
- the targets of non-hierarchical forward references (type definition, modelling rule,
  interfaces, ...; encodings and dictionary descriptions only with --encodings) and every
  reference type used,
- the DataType of variables and variable types, and the field types of data types,
- of a type or an instance declaration: its instance declarations (children with a modelling
  rule); with --prune-optional, Optional ones only when a keep file names them,
- of a plain instance: its properties (method arguments, EnumStrings, ...), not its components.
"""

import argparse
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

UA = "http://opcfoundation.org/UA/"
XSD = "{http://opcfoundation.org/UA/2011/03/UANodeSet.xsd}"
NODE_TAGS = {
    "UAObject",
    "UAVariable",
    "UAMethod",
    "UAView",
    "UAObjectType",
    "UAVariableType",
    "UAReferenceType",
    "UADataType",
}
TYPE_TAGS = {"UAObjectType", "UAVariableType"}

HIERARCHICAL_REFERENCES = (UA, "i", 33)
HAS_SUBTYPE = (UA, "i", 45)
HAS_PROPERTY = (UA, "i", 46)
HAS_MODELLING_RULE = (UA, "i", 37)
HAS_ENCODING = (UA, "i", 38)
HAS_DESCRIPTION = (UA, "i", 39)
OPTIONAL = (UA, "i", 80)
ROOT = (UA, "i", 84)

ID_RE = re.compile(r"^(?:ns=(?P<ns>[^;]+);)?(?P<kind>[isgb])=(?P<value>.+)$", re.S)
# UA_NS0ID_SERVER (1.3 and later) and UA_NS0ID(SERVER) (1.5).
NS0ID_RE = re.compile(r"\bUA_NS0ID(?:_([A-Z0-9_]+)\b|\s*\(\s*([A-Z0-9_]+)\s*\))")
# The server names some nodes only to delete them when a feature is off.
DELETE_CALL_RE = re.compile(r"\b\w*[dD]eleteNode\s*\([^;]*;", re.S)
OPTION_RE = re.compile(
    r'^\s*option\(\s*(UA_ENABLE_[A-Z0-9_]+)\s+"[^"]*"\s+(ON|OFF)\s*\)', re.M
)
DIRECTIVE_RE = re.compile(r"^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)$")
TOKEN_RE = re.compile(r"defined|\|\||&&|!|\(|\)|[A-Za-z_][A-Za-z0-9_]*|\S+")


def condition_value(text, defines):
    """Three-valued value of a #if expression: True, False or None (unknown). A macro takes its
    value from `defines` and is unknown when absent; comparisons are unknown."""
    tokens = TOKEN_RE.findall(text.split("//", 1)[0].split("/*", 1)[0])
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def take():
        nonlocal pos
        pos += 1
        return tokens[pos - 1]

    def macro(name):
        return defines.get(name)

    def primary():
        token = peek()
        if token is None:
            return None
        if token == "!":
            take()
            value = primary()
            return None if value is None else not value
        if token == "(":
            take()
            value = disjunction()
            if peek() == ")":
                take()
            return value
        if token == "defined":
            take()
            if peek() == "(":
                take()
                name = take()
                if peek() == ")":
                    take()
            else:
                name = take()
            return macro(name)
        take()
        if re.match(r"[A-Za-z_]", token):
            if peek() in ("==", "!=", ">=", "<=", ">", "<"):
                take()
                take()
                return None
            return macro(token)
        return None

    def conjunction():
        value = primary()
        while peek() == "&&":
            take()
            other = primary()
            value = (
                False
                if value is False or other is False
                else (None if None in (value, other) else True)
            )
        return value

    def disjunction():
        value = conjunction()
        while peek() == "||":
            take()
            other = conjunction()
            value = (
                True
                if value is True or other is True
                else (None if None in (value, other) else False)
            )
        return value

    return disjunction()


def active_lines(text, defines):
    """The lines of a C file outside #if blocks known to be off. Unknown conditions count as on."""
    # (this branch active, some earlier branch of this group was surely taken)
    stack = []
    result = []
    for line in text.splitlines():
        m = DIRECTIVE_RE.match(line)
        if m:
            kind, rest = m.group(1), m.group(2)
            enclosing = all(active for active, _ in stack)
            if kind in ("if", "ifdef", "ifndef"):
                if kind == "if":
                    value = condition_value(rest, defines)
                else:
                    value = defines.get(rest.split()[0]) if rest.split() else None
                    if kind == "ifndef" and value is not None:
                        value = not value
                stack.append((value is not False, value is True))
            elif kind == "elif" and stack:
                _, taken = stack[-1]
                value = condition_value(rest, defines)
                stack[-1] = (not taken and value is not False, taken or value is True)
            elif kind == "else" and stack:
                _, taken = stack[-1]
                stack[-1] = (not taken, True)
            elif kind == "endif" and stack:
                stack.pop()
            continue
        if all(active for active, _ in stack):
            result.append(line)
    return "\n".join(result)


class Node:
    __slots__ = ("key", "tag", "data_type", "field_types", "source")

    def __init__(self, key, tag, source):
        self.key = key
        self.tag = tag
        self.data_type = None
        self.field_types = []
        self.source = source


def make_key(uri, kind, value):
    return (uri, kind, int(value) if kind == "i" else value)


def key_text(key):
    uri, kind, value = key
    return "%s=%s" % (kind, value) if uri == UA else "ns=%s;%s=%s" % (uri, kind, value)


def sort_key(key):
    uri, kind, value = key
    return (uri != UA, uri, kind, value if kind == "i" else 0, str(value))


class Graph:
    def __init__(self):
        self.nodes = {}
        self.out = {}
        self.inn = {}

    def _edge(self, src, ref, dst):
        self.out.setdefault(src, set()).add((ref, dst))
        self.inn.setdefault(dst, set()).add((ref, src))

    def load(self, path, role):
        root = ET.parse(path).getroot()
        uris = [UA] + [
            u.text.strip() for u in root.findall(XSD + "NamespaceUris/" + XSD + "Uri")
        ]
        aliases = {
            a.get("Alias"): a.text.strip()
            for a in root.findall(XSD + "Aliases/" + XSD + "Alias")
        }

        def resolve(text):
            text = (text or "").strip()
            text = aliases.get(text, text)
            m = ID_RE.match(text)
            if not m:
                raise ValueError("%s: cannot parse node id %r" % (path, text))
            ns = m.group("ns")
            if ns is None:
                uri = UA
            elif ns.isdigit():
                uri = uris[int(ns)]
            else:
                uri = ns
            return make_key(uri, m.group("kind"), m.group("value"))

        keys = []
        for element in root:
            tag = element.tag.replace(XSD, "")
            if tag not in NODE_TAGS:
                continue
            key = resolve(element.get("NodeId"))
            node = Node(key, tag, role)
            if element.get("DataType"):
                node.data_type = resolve(element.get("DataType"))
            for field in element.findall(XSD + "Definition/" + XSD + "Field"):
                if field.get("DataType"):
                    node.field_types.append(resolve(field.get("DataType")))
            self.nodes[key] = node
            keys.append(key)
            if element.get("ParentNodeId"):
                parent = resolve(element.get("ParentNodeId"))
                self.inn.setdefault(key, set()).add((None, parent))
            for ref in element.findall(XSD + "References/" + XSD + "Reference"):
                ref_type = resolve(ref.get("ReferenceType"))
                target = resolve(ref.text)
                if ref.get("IsForward", "true").lower() == "false":
                    self._edge(target, ref_type, key)
                else:
                    self._edge(key, ref_type, target)
        return keys

    def hierarchical_types(self):
        result = {HIERARCHICAL_REFERENCES}
        todo = [HIERARCHICAL_REFERENCES]
        while todo:
            for ref, dst in self.out.get(todo.pop(), ()):
                if ref == HAS_SUBTYPE and dst not in result:
                    result.add(dst)
                    todo.append(dst)
        return result

    def modelling_rule(self, key):
        for ref, dst in self.out.get(key, ()):
            if ref == HAS_MODELLING_RULE:
                return dst
        return None


def read_keep_file(path):
    keys = set()
    for number, line in enumerate(
        Path(path).read_text(encoding="utf-8").splitlines(), 1
    ):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        m = ID_RE.match(line)
        if not m:
            raise ValueError("%s:%d: cannot parse node id %r" % (path, number, line))
        ns = m.group("ns")
        if ns is not None and ns.isdigit():
            raise ValueError(
                "%s:%d: name the namespace by URI, not by index: %r"
                % (path, number, line)
            )
        keys.add(make_key(ns or UA, m.group("kind"), m.group("value")))
    return keys


def option_defaults(open62541_dir):
    """The UA_ENABLE_* options open62541's CMakeLists.txt declares, with their defaults."""
    text = (Path(open62541_dir) / "CMakeLists.txt").read_text(
        encoding="utf-8", errors="replace"
    )
    return {name: value == "ON" for name, value in OPTION_RE.findall(text)}


def server_seeds(open62541_dir, defines, nodeids=()):
    """NS0 nodes named in open62541's server sources (UA_NS0ID_*) outside #if blocks of features
    that are off, so a blacklist never removes a node the server's own namespace zero setup
    expects. `defines` maps UA_ENABLE_* names to True/False; names not in it count as unknown,
    which keeps their nodes."""
    base = Path(open62541_dir)
    # The UA_NS0ID_* names come from tools/schema/NodeIds.csv, or for a FULL namespace zero
    # from the NodeIds.csv of deps/ua-nodeset, which knows newer nodes.
    csv_paths = [
        base / "tools" / "schema" / "NodeIds.csv",
        base / "deps" / "ua-nodeset" / "Schema" / "NodeIds.csv",
        *map(Path, nodeids),
    ]
    names = {}
    for csv_path in csv_paths:
        if not csv_path.exists():
            continue
        with open(csv_path, newline="", encoding="utf-8") as handle:
            for row in csv.reader(handle):
                if len(row) >= 2 and row[1].strip().isdigit():
                    names[row[0].strip().upper()] = int(row[1])
    seeds = set()
    for folder in ("src", "plugins"):
        for path in sorted((base / folder).rglob("*.[ch]")):
            if (
                defines.get("UA_ENABLE_PUBSUB") is False
                and "pubsub" in path.relative_to(base).parts
            ):
                continue
            text = active_lines(
                path.read_text(encoding="utf-8", errors="replace"), defines
            )
            text = DELETE_CALL_RE.sub("", text)
            for prefixed, macro in NS0ID_RE.findall(text):
                name = prefixed or macro
                if name in names:
                    seeds.add(make_key(UA, "i", names[name]))
    return seeds


def close(graph, seeds, optional_keep, prune_optional, encodings=False):
    hierarchical = graph.hierarchical_types()
    kept = set(seeds)
    todo = list(kept)

    def keep(key):
        if key is not None and key not in kept:
            kept.add(key)
            todo.append(key)

    while todo:
        key = todo.pop()
        node = graph.nodes.get(key)
        for ref, src in graph.inn.get(key, ()):
            if ref is None or ref in hierarchical:
                keep(src)
        if node is None:
            continue
        declaration = node.tag in TYPE_TAGS or graph.modelling_rule(key) is not None
        for ref, dst in graph.out.get(key, ()):
            if ref in (HAS_ENCODING, HAS_DESCRIPTION) and not encodings:
                continue
            keep(ref)
            if ref not in hierarchical:
                keep(dst)
            elif ref == HAS_SUBTYPE:
                continue
            elif declaration:
                rule = graph.modelling_rule(dst)
                if prune_optional and rule == OPTIONAL and dst not in optional_keep:
                    continue
                keep(dst)
            elif ref == HAS_PROPERTY:
                keep(dst)
        keep(node.data_type)
        for field_type in node.field_types:
            keep(field_type)
    return kept


def orphans(graph, kept, hierarchical):
    """Kept nodes of the loaded nodesets that have hierarchical parents, none of them kept."""
    result = []
    for key in kept:
        if key not in graph.nodes or key == ROOT:
            continue
        parents = [
            src
            for ref, src in graph.inn.get(key, ())
            if ref is None or ref in hierarchical
        ]
        if parents and not any(p in kept for p in parents):
            result.append(key)
    return sorted(result, key=sort_key)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "full", nargs="+", help="application nodeset files, kept completely"
    )
    parser.add_argument(
        "-d",
        "--dependency",
        action="append",
        default=[],
        help="nodeset file the application depends on (repeatable); its unused nodes are listed",
    )
    parser.add_argument(
        "-k",
        "--keep",
        action="append",
        default=[],
        help="file of node ids to keep, one per line, namespaces by URI, '#' comments (repeatable)",
    )
    parser.add_argument(
        "--open62541",
        help="open62541 source tree: keep the NS0 nodes its server sources name",
    )
    parser.add_argument(
        "-D",
        "--define",
        action="append",
        default=[],
        metavar="UA_ENABLE_X[=ON|OFF]",
        help="with --open62541: an open62541 build option and its state (repeatable); "
        "options not given take open62541's default, other macros count as on",
    )
    parser.add_argument(
        "--not-seeds",
        action="append",
        default=[],
        metavar="FILE",
        help="with --open62541: file of NS0 node ids the server sources name only as "
        "identifiers (e.g. certificate group ids), not seeded from the sources (repeatable)",
    )
    parser.add_argument(
        "--nodeids",
        action="append",
        default=[],
        help="with --open62541: a further NodeIds.csv the UA_NS0ID_* names come from",
    )
    parser.add_argument(
        "--encodings",
        action="store_true",
        help="keep the encoding objects of kept data types (open62541 decodes with its "
        "compiled type tables and does not need them)",
    )
    parser.add_argument(
        "--all-refs", action="store_true", help="keep every reference type"
    )
    parser.add_argument("--all-data", action="store_true", help="keep every data type")
    parser.add_argument(
        "--prune-optional",
        action="store_true",
        help="drop Optional instance declarations unless a keep file names them",
    )
    parser.add_argument("-o", "--output", help="output file (default: stdout)")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)
    log = (lambda *a: print(*a, file=sys.stderr)) if args.verbose else (lambda *a: None)

    graph = Graph()
    seeds = set()
    for path in args.full:
        seeds.update(graph.load(path, "full"))
    dependency_keys = []
    for path in args.dependency:
        dependency_keys.extend(graph.load(path, "dependency"))
    log(
        "application nodes: %d, dependency nodes: %d"
        % (len(seeds), len(dependency_keys))
    )

    explicit = set()
    for path in args.keep:
        explicit.update(read_keep_file(path))
    unknown = sorted((k for k in explicit if k not in graph.nodes), key=sort_key)
    if unknown:
        print(
            "error: keep file names nodes no nodeset has: %s"
            % ", ".join(map(key_text, unknown)),
            file=sys.stderr,
        )
        return 2
    seeds |= explicit
    if args.open62541:
        defines = option_defaults(args.open62541)
        for item in args.define:
            name, _, state = item.partition("=")
            defines[name.strip()] = state.strip().upper() not in (
                "OFF",
                "0",
                "FALSE",
                "NO",
            )
        not_seeds = set()
        for path in args.not_seeds:
            not_seeds.update(read_keep_file(path))
        server = {
            k
            for k in server_seeds(args.open62541, defines, args.nodeids)
            if k in graph.nodes and k not in not_seeds
        }
        log("open62541 server sources name %d NS0 nodes" % len(server))
        seeds |= server
    if args.all_refs:
        seeds |= {k for k, n in graph.nodes.items() if n.tag == "UAReferenceType"}
    if args.all_data:
        seeds |= {k for k, n in graph.nodes.items() if n.tag == "UADataType"}

    kept = close(graph, seeds, explicit, args.prune_optional, args.encodings)
    missing = sorted(orphans(graph, kept, graph.hierarchical_types()), key=sort_key)
    if missing:
        print(
            "error: kept nodes whose parents are all outside the nodesets: %s"
            % ", ".join(map(key_text, missing[:20])),
            file=sys.stderr,
        )
        return 3

    nay = sorted({k for k in dependency_keys if k not in kept}, key=sort_key)
    per_uri = {}
    for key in dependency_keys:
        total, listed = per_uri.get(key[0], (0, 0))
        per_uri[key[0]] = (total + 1, listed + (key not in kept))
    for uri, (total, listed) in per_uri.items():
        log(
            "%-45s %5d nodes, %5d kept, %5d listed"
            % (uri, total, total - listed, listed)
        )

    text = "".join(key_text(k) + "\n" for k in nay)
    if args.output:
        out = Path(args.output)
        if not out.exists() or out.read_text(encoding="utf-8") != text:
            out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
