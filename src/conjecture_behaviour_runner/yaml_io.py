"""One way to parse YAML: PyYAML's C parser (libyaml) when it is installed, the pure-Python one
otherwise. Same safe semantics either way. The console parses the risk registries, the ontology
and the taxonomy on every request, and the pure-Python parser made a page take seconds."""
from __future__ import annotations

from typing import Any

import yaml

_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def safe_load(stream: Any) -> Any:
    return yaml.load(stream, Loader=_LOADER)
