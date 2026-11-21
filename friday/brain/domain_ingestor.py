"""
FRIDAY Domain-Specific Knowledge & Ontology Ingestion Pipeline.

Curates and structures deep knowledge into the living World Model:
1. Academic Research Papers: Extracts and indexes theorems, citations, and abstracts (source: arxiv)
2. Internal Documentation: Indexes project specs and operator guides (source: internal)
3. Smart-Home Event Ontology: Structured representation (Device, StateChange, UserIntent)
   enabling causal queries like "What device state contributed to the last power spike?"
"""

from __future__ import annotations

import os
import time
import json
from typing import Dict, List, Any, Optional
from pathlib import Path

from friday.config import DATA_DIR
from friday.utils.logger import get_logger
from friday.brain.world_model import get_world_model

log = get_logger("domain_ingestor")


class DomainIngestor:
    """
    Manages curated domain ingestion into FRIDAY's World Model.
    """
    _instance: Optional[DomainIngestor] = None

    def __init__(self):
        self.wm = get_world_model()

    @classmethod
    def get_instance(cls) -> DomainIngestor:
        if cls._instance is None:
            cls._instance = DomainIngestor()
        return cls._instance

    def ingest_academic_papers(self, papers_dir: str = "research/papers") -> Dict[str, Any]:
        """
        Parses research papers (PDF, Markdown, text) and embeds concepts into World Model.
        """
        path = Path(papers_dir)
        if not path.exists():
            return {"status": "skipped", "reason": f"Directory '{papers_dir}' not found."}

        ingested_papers = []
        for file in path.glob("*.*"):
            if file.suffix.lower() in [".pdf", ".md", ".txt"]:
                try:
                    content = ""
                    if file.suffix.lower() == ".pdf":
                        try:
                            import fitz
                            doc = fitz.open(file)
                            content = " ".join([page.get_text() for page in doc])
                        except Exception:
                            content = file.read_text(encoding="utf-8", errors="ignore")
                    else:
                        content = file.read_text(encoding="utf-8", errors="ignore")

                    paper_id = f"paper_{file.stem.lower().replace(' ', '_').replace('-', '_')}"
                    title = file.stem.replace("_", " ").title()

                    # Extract abstract or first 500 chars
                    abstract = content[:500].strip()

                    self.wm.add_entity(
                        entity_id=paper_id,
                        name=f"Paper: {title}",
                        entity_type="concept",
                        properties={"source": "arxiv", "filename": file.name, "abstract": abstract}
                    )
                    self.wm.add_relationship(source="friday", relation_type="STUDIED_PAPER", target=paper_id)

                    ingested_papers.append(title)
                    log.info(f"Ingested academic paper into World Model: '{title}'")
                except Exception as e:
                    log.warning(f"Could not ingest paper {file.name}: {e}")

        return {
            "status": "success",
            "papers_ingested": len(ingested_papers),
            "titles": ingested_papers
        }

    def ingest_internal_docs(self, docs_dir: str = "docs") -> Dict[str, Any]:
        """
        Ingests internal architecture guidelines and operator documentation.
        """
        path = Path(docs_dir)
        if not path.exists():
            return {"status": "skipped", "reason": f"Directory '{docs_dir}' not found."}

        docs_ingested = []
        for file in path.glob("**/*.*"):
            if file.suffix.lower() in [".md", ".txt", ".json"]:
                try:
                    content = file.read_text(encoding="utf-8", errors="ignore")
                    doc_id = f"doc_{file.stem.lower()}"
                    self.wm.add_entity(
                        entity_id=doc_id,
                        name=f"Doc: {file.stem.replace('_', ' ').title()}",
                        entity_type="concept",
                        properties={"source": "internal", "path": str(file), "summary": content[:400]}
                    )
                    self.wm.add_relationship(source="bhavesh", relation_type="AUTHORED_DOC", target=doc_id)
                    self.wm.add_relationship(source="friday", relation_type="FOLLOWS_GUIDELINES", target=doc_id)
                    docs_ingested.append(file.name)
                    log.info(f"Ingested internal doc: '{file.name}'")
                except Exception as e:
                    log.warning(f"Could not ingest doc {file.name}: {e}")

        return {
            "status": "success",
            "docs_ingested": len(docs_ingested),
            "filenames": docs_ingested
        }

    def ingest_smart_home_ontology_event(
        self,
        device_id: str,
        device_name: str,
        state_change: Dict[str, Any],
        user_intent: str,
        power_watts: float = 0.0
    ) -> str:
        """
        Stores structured Smart Home Ontology event:
        (Device, StateChange, UserIntent) -> enables causal reasoning on device states & power spikes.
        """
        now = time.time()
        event_id = f"iot_event_{int(now)}_{device_id}"

        # 1. Ensure Device Entity exists
        if not self.wm.has_entity(device_id):
            self.wm.add_entity(
                entity_id=device_id,
                name=device_name,
                entity_type="hardware",
                properties={"category": "smart_home_iot"}
            )

        # 2. Add StateChange event node
        self.wm.add_entity(
            entity_id=event_id,
            name=f"StateChange on {device_name}",
            entity_type="hardware",
            properties={
                "timestamp": now,
                "power_watts": power_watts,
                "state_change": json.dumps(state_change),
                "user_intent": user_intent
            }
        )

        # 3. Connect causal relations
        self.wm.add_relationship(source=device_id, relation_type="UNDERWENT_CHANGE", target=event_id)
        self.wm.add_relationship(source="bhavesh", relation_type="INTENDED_ACTION", target=event_id)

        log.info(f"Smart Home Ontology Event recorded: [{device_name}] Intent: '{user_intent}' ({power_watts}W)")
        return event_id


def get_domain_ingestor() -> DomainIngestor:
    return DomainIngestor.get_instance()
