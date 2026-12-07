"""Evidence associations recorded while the detector still owns parsed source."""

import hashlib
import json
from collections import deque


def graph_index(graph):
    nodes = {n["id"]: n for n in graph.get("nodes", [])}
    adjacency = {}
    for edge in graph.get("edges", []):
        if edge["source"] in nodes and edge["target"] in nodes:
            adjacency.setdefault(edge["source"], []).append(edge)
    for edges in adjacency.values():
        edges.sort(key=lambda e: (e["kind"], e["target"]))
    return nodes, adjacency


def bounded_paths(graph, start, target=None, max_hops=8, max_visited=5000, prepared=None):
    nodes, adjacency = prepared or graph_index(graph)
    queue = deque([(start, [], {start})])
    paths, visited, limited = [], 0, False
    while queue and len(paths) < 5:
        current, edges, seen = queue.popleft()
        visited += 1
        if visited > max_visited:
            limited = True
            break
        if (target is not None and current == target) or (target is None and nodes.get(current, {}).get("kind") in {"Model", "Sink"}):
            paths.append(edges)
            continue
        next_edges = [e for e in adjacency.get(current, []) if e["target"] not in seen and e["kind"] in {"CALLS", "QUERIES", "READS", "WRITES", "EXECUTES_STATIC", "MUTATES"}]
        if len(edges) >= max_hops:
            limited |= bool(next_edges)
            continue
        queue.extend((e["target"], [*edges, e], seen | {e["target"]}) for e in next_edges)
    limited |= bool(queue)
    return paths, limited


def attach_trace(finding, nodes, edges, *, start, target, file, operation, via=None):
    graph = {"nodes": list(nodes.values()), "edges": edges}
    paths, limited = bounded_paths(graph, start, via or target, max_hops=7 if via and via != target else 8)
    if via and via != target:
        link = next((e for e in edges if e["source"] == via and e["target"] == target), None)
        paths = [[*path, link] for path in paths] if link else []
        limited |= link is None
    trace_paths = []
    for path in paths:
        identifiers = [start, *[edge["target"] for edge in path]]
        steps = []
        for index, identifier in enumerate(identifiers):
            node = nodes[identifier]
            refs = [e.id for e in finding.evidence if e.file == node.get("file") and e.line <= node.get("line", 0) <= e.end_line]
            steps.append({"node_id": identifier, "label": node["label"], "kind": node["kind"],
                          "file": node.get("file"), "line": node.get("line"), "evidence_ids": refs,
                          "relationship": path[index - 1]["kind"] if index else "ENTRY",
                          "classification": "extracted-structure"})
        trace_paths.append({"steps": steps, "edges": path})
    finding.trace = {"schema_version": 1, "paths": trace_paths,
                     "incomplete": limited or not bool(trace_paths),
                     "interpretation": "Static extracted structure; branches, runtime execution and exploitability are unproven.",
                     "observed_controls": (finding.algorithm or {}).get("policy", {}).get("observed_control_markers", [])}
    semantic = {"version": 1, "rule_id": finding.rule_id, "route": finding.route,
                "file": file, "operation": operation, "scope": "route" if finding.route else "file"}
    finding.comparison = {**semantic, "key": hashlib.sha256(json.dumps(semantic, sort_keys=True).encode()).hexdigest()}
