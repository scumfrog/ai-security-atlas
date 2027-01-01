"""JSON Schemas generated from the Pydantic models."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from pipelines import models as m
from pipelines.store import write_text

PUBLISHED: dict[str, type[BaseModel]] = {
    "resource": m.Resource,
    "threat": m.Threat,
    "control": m.Control,
    "component": m.Component,
    "pattern": m.Pattern,
    "framework": m.Framework,
    "incident": m.Incident,
    "vulnerability": m.Vulnerability,
    "source": m.Source,
    "taxonomy": m.Taxonomy,
    "relationship-group": m.RelationshipGroup,
    "classification-rules": m.RuleSet,
    "upstream": m.UpstreamConfig,
}


def run(directory: Path, *, check: bool = False) -> list[str]:
    """Write the schemas, or only report which ones are out of date."""
    changed = []
    for name, model in PUBLISHED.items():
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            **model.model_json_schema(mode="validation"),
        }
        text = json.dumps(schema, ensure_ascii=False, indent=2) + "\n"
        path = directory / f"{name}.schema.json"
        if check:
            if not path.exists() or path.read_text("utf-8") != text:
                changed.append(path.name)
        elif write_text(path, text):
            changed.append(path.name)
    return changed
