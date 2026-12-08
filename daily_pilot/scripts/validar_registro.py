#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validar_registro.py — valida registro/registro.json contra su esquema JSON.

Uso:
    python3 scripts/validar_registro.py [--registro RUTA] [--schema RUTA] [--make-backup]

Hace, en orden:
  1) parseo JSON (falla si hay sintaxis rota)
  2) validación contra registro/schema_registro.json (draft-07)
  3) opcional: copia de seguridad timestamped en registro/backups/

Usa `jsonschema` si está instalado; si no, un validador mínimo del subconjunto
de palabras clave que usa el esquema (type/required/properties/
additionalProperties/items/minLength/enum), para no romper CI por dependencia.

Exit 0 si el JSON es válido y cumple el esquema; 1 si no; 2 si falta algo.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DEFAULT_REG = BASE / "registro" / "registro.json"
DEFAULT_SCHEMA = BASE / "registro" / "schema_registro.json"


# ---------------------------------------------------------------------------
# validador mínimo (solo si no hay jsonschema)
# ---------------------------------------------------------------------------
def _tipo_ok(v, t: str) -> bool:
    if t == "object":
        return isinstance(v, dict)
    if t == "array":
        return isinstance(v, list)
    if t == "string":
        return isinstance(v, str)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == "boolean":
        return isinstance(v, bool)
    if t == "null":
        return v is None
    return True


def _validate_subset(inst, schema, path="$", errors=None):
    if errors is None:
        errors = []
    if "enum" in schema and inst not in schema["enum"]:
        errors.append(f"{path}: no está en enum {schema['enum']!r}")
    if "type" in schema:
        tipos = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_tipo_ok(inst, t) for t in tipos):
            errors.append(f"{path}: tipo {type(inst).__name__}, se esperaba {tipos}")
            return errors
    if isinstance(inst, dict):
        for req in schema.get("required", []):
            if req not in inst:
                errors.append(f"{path}: falta la propiedad obligatoria {req!r}")
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for k, v in inst.items():
            if k in props:
                _validate_subset(v, props[k], f"{path}.{k}", errors)
            elif extra is False:
                errors.append(f"{path}: propiedad no permitida {k!r}")
            elif isinstance(extra, dict):
                _validate_subset(v, extra, f"{path}.{k}", errors)
    if isinstance(inst, list) and "items" in schema:
        for i, v in enumerate(inst):
            _validate_subset(v, schema["items"], f"{path}[{i}]", errors)
    if isinstance(inst, str) and "minLength" in schema and len(inst) < schema["minLength"]:
        errors.append(f"{path}: longitud {len(inst)} < minLength {schema['minLength']}")
    return errors


# ---------------------------------------------------------------------------
def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="Valida registro.json contra su schema")
    ap.add_argument("--registro", default=str(DEFAULT_REG))
    ap.add_argument("--schema", default=str(DEFAULT_SCHEMA))
    ap.add_argument("--make-backup", action="store_true",
                    help="copia el registro a registro/backups/ antes de validar")
    a = ap.parse_args()

    reg = Path(a.registro)
    sch = Path(a.schema)
    if not reg.is_file():
        print(f"ERROR | no existe el registro: {reg}", file=sys.stderr)
        return 2
    if not sch.is_file():
        print(f"ERROR | no existe el schema: {sch}", file=sys.stderr)
        return 2

    # 1) sintaxis JSON
    try:
        raw = reg.read_text(encoding="utf-8")
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"JSON   | FALLO | {e.msg} (línea {e.lineno}, columna {e.colno})")
        return 1
    print(f"JSON   | OK    | {len(raw.encode('utf-8'))} B | {len(data.get('videos', {}))} videos")

    # 2) backup opcional
    if a.make_backup:
        outdir = reg.parent / "backups"
        outdir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        dst = outdir / f"{reg.stem}_{ts}.json"
        shutil.copy2(reg, dst)
        print(f"BACKUP | OK    | {dst} | {_sha(dst)[:16]}…")

    # 3) esquema
    schema = json.loads(sch.read_text(encoding="utf-8"))
    try:
        import jsonschema  # noqa: F401
        validator = jsonschema.Draft7Validator(schema)
        errores = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
        validador = "jsonschema"
    except ImportError:
        errores = _validate_subset(data, schema)
        validador = "stdlib-subset"

    if errores:
        print(f"SCHEMA | FALLO | {validador} | {len(errores)} error(es)")
        for e in errores[:10]:
            print(f"         - {'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}")
        return 1
    print(f"SCHEMA | OK    | {validador} | draft-07 | {sch.name}")

    # 4) resumen
    vids = data.get("videos", {})
    estados = Counter(str(v.get("estado", "")) for v in vids.values())
    print("RESUMEN|       | " + " | ".join(f"{k}={n}" for k, n in estados.most_common()))
    print("RESULTADO: OK — registro.json es JSON válido y cumple el esquema")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())