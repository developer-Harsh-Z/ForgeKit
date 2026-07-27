"""
Knowledge Graph using NetworkX + Qdrant
Replaces Cognee with a lightweight, controllable knowledge graph.
Tracks: project entities, relationships, decisions, context.
"""
import json
import logging
from pathlib import Path
from datetime import datetime

import networkx as nx

log = logging.getLogger("forgekit.knowledge")

KG_FILE = Path(__file__).parent.parent.parent / "data" / "knowledge_graph.json"


class KnowledgeGraph:
    def __init__(self):
        self.graph = nx.DiGraph()
        self._load()

    def _load(self):
        try:
            if KG_FILE.exists():
                data = json.loads(KG_FILE.read_text())
                self.graph = nx.node_link_graph(data, directed=True)
        except Exception as e:
            log.warning("Failed to load knowledge graph: %s", e)
            self.graph = nx.DiGraph()

    def _save(self):
        try:
            KG_FILE.parent.mkdir(parents=True, exist_ok=True)
            data = nx.node_link_data(self.graph)
            KG_FILE.write_text(json.dumps(data, indent=2, default=str))
        except Exception as e:
            log.warning("Failed to save knowledge graph: %s", e)

    def add_entity(self, name: str, entity_type: str, properties: dict | None = None):
        props = properties or {}
        props["type"] = entity_type
        props["created_at"] = datetime.now().isoformat()
        self.graph.add_node(name, **props)
        self._save()

    def add_relationship(self, source: str, target: str, relationship: str, properties: dict | None = None):
        props = properties or {}
        props["relationship"] = relationship
        props["created_at"] = datetime.now().isoformat()
        self.graph.add_edge(source, target, **props)
        self._save()

    def add_project_context(self, project_name: str, files: list[str], tech_stack: list[str], description: str):
        self.add_entity(project_name, "project", {"description": description})
        for f in files:
            self.add_entity(f, "file")
            self.add_relationship(project_name, f, "contains")
        for tech in tech_stack:
            self.add_entity(tech, "technology")
            self.add_relationship(project_name, tech, "uses")

    def add_decision(self, decision: str, rationale: str, agent: str, phase: str):
        node_id = f"decision_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.add_entity(node_id, "decision", {
            "decision": decision,
            "rationale": rationale,
            "agent": agent,
            "phase": phase,
        })
        return node_id

    def add_code_entity(self, filepath: str, language: str, functions: list[str], classes: list[str]):
        self.add_entity(filepath, "code_file", {"language": language})
        for func in functions:
            func_id = f"{filepath}::{func}"
            self.add_entity(func_id, "function")
            self.add_relationship(filepath, func_id, "defines")
        for cls in classes:
            cls_id = f"{filepath}::{cls}"
            self.add_entity(cls_id, "class")
            self.add_relationship(filepath, cls_id, "defines")

    def get_context(self, query: str, limit: int = 10) -> str:
        query_lower = query.lower()
        relevant = []
        for node, attrs in self.graph.nodes(data=True):
            node_str = str(node).lower()
            type_str = str(attrs.get("type", "")).lower()
            if any(word in node_str or word in type_str for word in query_lower.split()):
                relevant.append((node, attrs))
            if len(relevant) >= limit:
                break

        if not relevant:
            return ""

        lines = []
        for node, attrs in relevant:
            etype = attrs.get("type", "unknown")
            if etype == "decision":
                lines.append(f"- Decision: {attrs.get('decision', node)} (by {attrs.get('agent', '?')})")
            elif etype == "project":
                lines.append(f"- Project: {node} — {attrs.get('description', '')}")
            elif etype == "code_file":
                lines.append(f"- File: {node} ({attrs.get('language', '?')})")
            else:
                lines.append(f"- {etype}: {node}")

        return "\n".join(lines)

    def get_entity_relationships(self, entity: str) -> list[dict]:
        results = []
        if entity in self.graph:
            for _, target, data in self.graph.out_edges(entity, data=True):
                results.append({"target": target, "relationship": data.get("relationship", "unknown"), "direction": "outgoing"})
            for source, _, data in self.graph.in_edges(entity, data=True):
                results.append({"source": source, "relationship": data.get("relationship", "unknown"), "direction": "incoming"})
        return results

    def get_stats(self) -> dict:
        return {
            "nodes": self.graph.number_of_nodes(),
            "edges": self.graph.number_of_edges(),
            "entities": {etype: sum(1 for _, a in self.graph.nodes(data=True) if a.get("type") == etype)
                        for etype in set(a.get("type", "") for _, a in self.graph.nodes(data=True))},
        }

    def clear(self):
        self.graph.clear()
        self._save()


knowledge_graph = KnowledgeGraph()
