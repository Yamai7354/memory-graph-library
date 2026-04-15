"""
distill_memory.py — Rule-based memory distillation engine.

Converts raw episodic SourceEvents into semantic Memories according to the
Distilled Memory Contract. Supports one-to-many extraction.
"""

import hashlib
from datetime import datetime, timezone
import re

def deterministic_id(*parts: str) -> str:
    raw = "|".join(str(p) for p in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

def infer_salience(kind: str, text: str) -> float:
    """Assign salience score based on kind and keywords."""
    base = {
        "fact": 0.5,
        "preference": 0.6,
        "plan": 0.7,
        "summary": 0.8,
        "claim": 0.6
    }.get(kind, 0.5)
    
    # Boosts
    text_lower = text.lower()
    if any(k in text_lower for k in ["risk", "blocker", "critical", "fail"]):
        base += 0.3
    if any(k in text_lower for k in ["success", "completed", "resolved"]):
        base += 0.1
    
    return min(1.0, base)

def infer_scope(event_type: str, channel: str) -> str:
    """Assign scope based on event origin."""
    if channel == "private" or event_type == "evaluation":
        return "private"
    if channel == "code" or event_type == "tool_result":
        return "project"
    return "shared"

def infer_retention(kind: str) -> str:
    """Assign retention class."""
    if kind == "plan":
        return "ephemeral"
    if kind in ["summary", "preference"]:
        return "permanent"
    return "standard"

def extract_memories(event: dict) -> list[dict]:
    """
    Apply distillation rules to an event dict to yield 0-N memory dicts.
    
    Returns a list of distilled dictionaries.
    """
    payload = event.get("payload", "").strip()
    evt_type = event.get("type", "")
    channel = event.get("channel", "")
    agent_id = event.get("agent_id", "")
    ts = event.get("ts", "")
    
    if not payload:
        return []
        
    memories = []
    
    # helper
    def add_memory(kind: str, canonical_text: str, summary: str, confidence: float = 0.8):
        mem_hash = deterministic_id(agent_id, ts, kind, canonical_text)
        salience = infer_salience(kind, canonical_text)
        scope = infer_scope(evt_type, channel)
        retention = infer_retention(kind)
        
        memories.append({
            "memory_id": f"mem-{mem_hash}",
            "kind": kind,
            "canonical_text": canonical_text,
            "summary": summary,
            "confidence": confidence,
            "status": "active",
            "evidence_count": 1,
            "salience": salience,
            "scope": scope,
            "retention_class": retention,
            "created_from": evt_type,
            "access_count": 0,
            "last_accessed_at": ts,
            "expires_at": "", # Handle logic in Neo4j or later
            # Note: Event ID linkage happens in the caller (jsonl_to_csv.py)
        })

    # --- RULES ---
    
    if evt_type == "tool_result":
        # Extract the outcome, drop framing
        if "Output:" in payload:
            idx = payload.find("Output:") + 7
            canonical = payload[idx:].strip()
            summary = "Tool execution result"
        else:
            canonical = payload
            summary = "Tool result"
        add_memory("fact", canonical, summary, 0.9)
        
    elif evt_type == "evaluation":
        # Split compound claims by period for demonstration
        sentences = [s.strip() for s in payload.split(".") if s.strip()]
        for s in sentences:
            if "risk" in s.lower() or "problem" in s.lower():
                add_memory("claim", s, "Identified risk/problem", 0.7)
            elif "prefer" in s.lower() or "recommend" in s.lower():
                add_memory("preference", s, "Agent recommendation", 0.8)
            else:
                add_memory("claim", s, "Agent evaluation", 0.8)
                
    elif evt_type == "action":
        # Convert to plan/intent
        canonical = f"Agent intends to: {payload}"
        add_memory("plan", canonical, "Action intent", 0.9)
        
    elif evt_type == "observation":
        if "summary:" in payload.lower() or "kickoff" in payload.lower():
            add_memory("summary", payload, "General summary", 0.9)
        else:
            add_memory("fact", payload, "Observed fact", 0.8)
            
    elif evt_type == "message":
        if "hello" in payload.lower() or "hi" in payload.lower() and len(payload) < 20:
            pass # Discard phatic chatter
        elif "prefer" in payload.lower() or "recommend" in payload.lower():
            add_memory("preference", payload, "Stated preference", 0.9)
        else:
            add_memory("claim", payload, "Message claim", 0.8)
            
    else:
        # Fallback
        add_memory("fact", payload, "Generic extracted fact", 0.8)

    return memories
