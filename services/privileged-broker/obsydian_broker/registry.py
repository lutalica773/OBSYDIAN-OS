"""Operation registry loaded from a TOML allowlist; validates parameters strictly."""
from __future__ import annotations
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
_PARAM_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_SAFE_STR_RE = re.compile(r"^[A-Za-z0-9._+-]{1,64}$")  # no whitespace, quotes, $ ; | & ` / etc.

class RegistryError(ValueError):
    pass

class ParamError(ValueError):
    pass

@dataclass(frozen=True)
class ParamSpec:
    type: str                      # "enum" | "str"
    values: tuple[str, ...] = ()

@dataclass(frozen=True)
class Operation:
    id: str
    description: str
    requires_admin: bool
    ai_callable: bool
    risk: str
    params: dict[str, ParamSpec] = field(default_factory=dict)

    def validate_params(self, given: dict) -> dict[str, str]:
        if not isinstance(given, dict):
            raise ParamError("params must be an object")
        unknown = set(given) - set(self.params)
        if unknown:
            raise ParamError(f"unknown params: {sorted(unknown)}")
        missing = set(self.params) - set(given)
        if missing:
            raise ParamError(f"missing params: {sorted(missing)}")
        clean: dict[str, str] = {}
        for name, spec in self.params.items():
            v = given[name]
            if not isinstance(v, str):
                raise ParamError(f"param {name} must be a string")
            if spec.type == "enum":
                if v not in spec.values:
                    raise ParamError(f"param {name} not in allowed values")
            elif spec.type == "str":
                if not _SAFE_STR_RE.match(v):
                    raise ParamError(f"param {name} contains forbidden characters")
            clean[name] = v
        return clean

    def preview(self, clean_params: dict[str, str]) -> str:
        """Human-readable 'what will change', shown before authorization."""
        return self.description.format(**clean_params)

class Registry:
    def __init__(self, operations: dict[str, Operation], settings: dict):
        self.operations = operations
        self.max_admin_session_seconds = int(settings.get("max_admin_session_seconds", 900))
        self.confirmation_ttl_seconds = int(settings.get("confirmation_ttl_seconds", 60))
        if not 1 <= self.max_admin_session_seconds <= 3600:
            raise RegistryError("max_admin_session_seconds out of range")

    @classmethod
    def from_toml(cls, path: str | Path) -> "Registry":
        data = tomllib.loads(Path(path).read_text())
        ops: dict[str, Operation] = {}
        for op_id, spec in data.get("operations", {}).items():
            if not _NAME_RE.match(op_id):
                raise RegistryError(f"bad operation id {op_id!r}")
            params = {}
            for pname, pspec in spec.get("params", {}).items():
                if not _PARAM_NAME_RE.match(pname):
                    raise RegistryError(f"bad param name {pname!r}")
                t = pspec.get("type")
                if t not in ("enum", "str"):
                    raise RegistryError(f"bad param type for {op_id}.{pname}")
                vals = tuple(pspec.get("values", ()))
                if t == "enum" and (not vals or not all(_SAFE_STR_RE.match(x) for x in vals)):
                    raise RegistryError(f"bad enum values for {op_id}.{pname}")
                params[pname] = ParamSpec(t, vals)
            if spec.get("ai_callable") and spec.get("requires_admin"):
                raise RegistryError(f"{op_id}: admin operations may never be ai_callable")
            ops[op_id] = Operation(op_id, spec["description"], bool(spec["requires_admin"]),
                                   bool(spec.get("ai_callable", False)), spec.get("risk", "high"), params)
        return cls(ops, data.get("settings", {}))

    def get(self, op_id: str) -> Operation | None:
        return self.operations.get(op_id) if isinstance(op_id, str) else None
