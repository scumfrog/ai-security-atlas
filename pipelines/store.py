"""Safe, deterministic reading and writing of knowledge files."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, TypeAdapter

from pipelines import models as m
from pipelines.paths import Layout

MAX_FILE_BYTES = 5_000_000


# The libyaml classes are about ten times faster and behave the same; fall back without them.
_SafeLoader: Any = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
_SafeDumper: Any = getattr(yaml, "CSafeDumper", yaml.SafeDumper)


class _UniqueKeyLoader(_SafeLoader):
    """Safe loader that also rejects duplicate keys, which YAML would silently override."""

    def construct_mapping(self, node: Any, deep: bool = False) -> dict[Any, Any]:
        seen: set[Any] = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=True)
            if key in seen:
                line = key_node.start_mark.line + 1
                raise yaml.YAMLError(f"duplicate key {key!r} at line {line}")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


class _Dumper(_SafeDumper):
    def ignore_aliases(self, data: Any) -> bool:
        return True


def _reject_aliases(text: str) -> None:
    """Aliases are never needed here and allow documents that expand without limit."""
    if "*" in text and any(
        isinstance(event, yaml.events.AliasEvent) for event in yaml.parse(text, Loader=_SafeLoader)
    ):
        raise yaml.YAMLError("YAML aliases are not allowed in knowledge files")


def load_yaml(path: Path) -> Any:
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"{path} exceeds {MAX_FILE_BYTES} bytes")
    text = path.read_text(encoding="utf-8")
    _reject_aliases(text)
    return yaml.load(text, Loader=_UniqueKeyLoader)  # noqa: S506 - SafeLoader subclass


def dump_yaml(data: Any) -> str:
    return yaml.dump(data, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=100)


def to_plain(model: BaseModel) -> dict[str, Any]:
    return model.model_dump(mode="json")


def write_text(path: Path, text: str) -> bool:
    """Write only when the content changes. Returns whether the file changed."""
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def write_json(path: Path, data: Any) -> bool:
    return write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def write_models(path: Path, items: Iterable[BaseModel], header: str = "") -> bool:
    return write_text(path, header + dump_yaml([to_plain(item) for item in items]))


def _yaml_files(directory: Path) -> list[Path]:
    return sorted(directory.glob("*.yaml")) if directory.is_dir() else []


def load_list[T: BaseModel](directory: Path, model: type[T]) -> list[T]:
    """Load every YAML list in a directory."""
    adapter = TypeAdapter(list[model])
    items: list[T] = []
    for path in _yaml_files(directory):
        try:
            items.extend(adapter.validate_python(load_yaml(path) or []))
        except (ValueError, yaml.YAMLError) as error:
            raise ValueError(f"{path.name}: {error}") from error
    return items


def load_each[T: BaseModel](directory: Path, model: type[T]) -> list[tuple[Path, T]]:
    """Load one record per YAML file."""
    items: list[tuple[Path, T]] = []
    for path in _yaml_files(directory):
        try:
            items.append((path, model.model_validate(load_yaml(path))))
        except (ValueError, yaml.YAMLError) as error:
            raise ValueError(f"{path.name}: {error}") from error
    return items


class Knowledge:
    """All records, loaded and schema-validated. Referential checks live in `validation`."""

    def __init__(self, layout: Layout) -> None:
        base = layout.knowledge
        self.layout = layout
        self.upstream = m.UpstreamConfig.model_validate(load_yaml(base / "upstream.yaml"))
        self.taxonomy = m.Taxonomy.model_validate(load_yaml(base / "taxonomy" / "taxonomy.yaml"))
        self.rules = m.RuleSet.model_validate(
            load_yaml(base / "taxonomy" / "classification-rules.yaml")
        )
        self.sources = load_list(base / "sources", m.Source)
        self.resource_files = load_each(base / "resources", m.Resource)
        self.resources = [record for _, record in self.resource_files]
        self.threats = load_list(base / "threats", m.Threat)
        self.controls = load_list(base / "controls", m.Control)
        self.components = load_list(base / "components", m.Component)
        self.patterns = load_list(base / "patterns", m.Pattern)
        self.frameworks = [record for _, record in load_each(base / "frameworks", m.Framework)]
        self.incidents = load_list(base / "incidents", m.Incident)
        self.vulnerabilities = load_list(base / "vulnerabilities", m.Vulnerability)
        self.relationships = load_list(base / "relationships", m.RelationshipGroup)
