#!/usr/bin/env python3
"""
jsonl_to_csv.py — Normalize agent log JSONL into CSVs for Neo4j import.

Input:  logs.jsonl (one JSON object per line)
Output: agents.csv, source_events.csv, memories.csv, concepts.csv, memory_mentions.csv
"""

import csv
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from distill_memory import extract_memories


def deterministic_id(*parts: str) -> str:
    """Generate a deterministic SHA-256 hex ID from component parts."""
    raw = "|".join(str(p) for p in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def slugify(name: str) -> str:
    """Convert a concept name to a URL-friendly slug."""
    return re.sub(r"[^a-z0-9-]", "", name.strip().lower().replace(" ", "-"))


def parse_jsonl(input_path: str) -> list[dict]:
    """Read a JSONL file and return a list of dicts."""
    rows = []
    with open(input_path, "r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                print(f"⚠  Skipping line {lineno}: {exc}", file=sys.stderr)
    return rows


def normalize(rows: list[dict], output_dir: str) -> dict[str, int]:
    """
    Transform raw log rows into 5 CSVs.

    Returns a summary dict with row counts per file.
    """
    os.makedirs(output_dir, exist_ok=True)

    agents: dict[str, dict] = {}
    events: list[dict] = []
    memories: list[dict] = []
    concepts: dict[str, dict] = {}
    mentions: list[dict] = []
    lineage_edges: list[dict] = []
    reasoning_edges: list[dict] = []

    # Track latest memory for linear SUPERCEDES/DERIVED_FROM mocking
    latest_memory_for_agent = {}

    for row in rows:
        agent_id = row["agent_id"]
        ts = row["ts"]
        evt_type = row.get("type", "unknown")
        channel = row.get("channel", "")
        payload = row.get("payload", "")
        kind = row.get("kind", "fact")
        concept_names = row.get("concepts", [])
        confidence = row.get("confidence", 0.8)

        # --- Agent ---
        if agent_id not in agents:
            agents[agent_id] = {
                "agent_id": agent_id,
                "name": agent_id.replace("-", " ").title(),
                "role": agent_id.split("-")[0] if "-" in agent_id else "agent",
                "created_at": ts,
            }

        # --- SourceEvent ---
        event_hash = deterministic_id(agent_id, ts, payload)
        event_id = f"evt-{event_hash}"
        events.append({
            "event_id": event_id,
            "agent_id": agent_id,
            "ts": ts,
            "type": evt_type,
            "channel": channel,
            "payload": payload,
            "hash": event_hash,
        })

        # --- Memory ---
        distilled = extract_memories(row)
        for mem in distilled:
            mem["event_id"] = event_id
            mem["agent_id"] = agent_id
            mem["ts"] = ts
            memories.append(mem)
            
            # Mock lineage: Action events supersede the previous memory from this agent
            if evt_type == "action" and agent_id in latest_memory_for_agent:
                lineage_edges.append({
                    "source_id": mem["memory_id"],
                    "target_id": latest_memory_for_agent[agent_id],
                    "type": "SUPERCEDES"
                })
            
            # Track latest memory for lineage tracking
            latest_memory_for_agent[agent_id] = mem["memory_id"]
            
            # Mock derivation: Tool results derive from previous plan/action if exists
            if evt_type == "tool_result" and agent_id in latest_memory_for_agent:
                if mem["memory_id"] != latest_memory_for_agent[agent_id]:
                    lineage_edges.append({
                        "source_id": mem["memory_id"],
                        "target_id": latest_memory_for_agent[agent_id],
                        "type": "DERIVED_FROM"
                    })
                    
            # Mock reasoning edges based on keywords in evaluation events
            if evt_type == "evaluation" and mem["kind"] == "claim":
                text_lower = mem["canonical_text"].lower()
                # Link to the latest plan memory generically for demonstration
                target_plan = latest_memory_for_agent.get("planner-alpha")
                if target_plan and target_plan != mem["memory_id"]:
                    if "risk" in text_lower or "problem" in text_lower:
                        reasoning_edges.append({
                            "source_id": mem["memory_id"],
                            "target_id": target_plan,
                            "type": "CONTRADICTS"
                        })
                    elif "good" in text_lower or "recommend" in text_lower or "sufficient" in text_lower:
                        reasoning_edges.append({
                            "source_id": mem["memory_id"],
                            "target_id": target_plan,
                            "type": "SUPPORTS"
                        })

        # --- Concepts + Mentions ---
        # Note: Since one event can yield multiple memories, we link concepts to ALL memories for this event.
        # A more precise semantic extraction would only link concepts mentioned in the specific distilled text.
        for cname in concept_names:
            cid = slugify(cname)
            if not cid:
                continue
            
            # Simple rule-based concept type normalization
            ctype = "topic"
            if "risk" in cid or "issue" in cid or "bug" in cid or "debt" in cid:
                ctype = "risk"
            elif "tool" in cid or "lib" in cid or "pytest" in cid or cid in ["docker", "neo4j"]:
                ctype = "tool"
            elif ".md" in cid or ".py" in cid or ".csv" in cid or ".json" in cid:
                ctype = "artifact"
            elif "planning" in cid or "sprint" in cid or "process" in cid:
                ctype = "process"
            
            if cid not in concepts:
                concepts[cid] = {
                    "concept_id": cid,
                    "name": cname,
                    "type": ctype,
                }
            for mem in distilled:
                mentions.append({
                    "memory_id": mem["memory_id"],
                    "concept_id": cid,
                })

    # ---- Write CSVs ----
    def write_csv(filename: str, fieldnames: list[str], data: list[dict]):
        path = os.path.join(output_dir, filename)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

    write_csv("agents.csv", ["agent_id", "name", "role", "created_at"], list(agents.values()))
    write_csv("source_events.csv", ["event_id", "agent_id", "ts", "type", "channel", "payload", "hash"], events)
    
    memory_headers = [
        "memory_id", "event_id", "agent_id", "ts", "kind", "canonical_text", 
        "summary", "confidence", "status", "evidence_count", "salience", 
        "scope", "retention_class", "created_from", "access_count", "last_accessed_at", "expires_at"
    ]
    write_csv("memories.csv", memory_headers, memories)
    
    write_csv("concepts.csv", ["concept_id", "name", "type"], list(concepts.values()))
    write_csv("memory_mentions.csv", ["memory_id", "concept_id"], mentions)
    write_csv("memory_lineage.csv", ["source_id", "target_id", "type"], lineage_edges)
    write_csv("memory_edges.csv", ["source_id", "target_id", "type"], reasoning_edges)

    return {
        "agents": len(agents),
        "source_events": len(events),
        "memories": len(memories),
        "concepts": len(concepts),
        "mentions": len(mentions),
    }


def main():
    input_path = sys.argv[1] if len(sys.argv) > 1 else "sample_data/logs.jsonl"
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "sample_data"

    print(f"📖 Reading {input_path}")
    rows = parse_jsonl(input_path)
    print(f"   Found {len(rows)} log entries")

    print(f"📝 Writing CSVs to {output_dir}/")
    counts = normalize(rows, output_dir)
    for label, count in counts.items():
        print(f"   {label}: {count} rows")

    print("✅ Done")


if __name__ == "__main__":
    main()
