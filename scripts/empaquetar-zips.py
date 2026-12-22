#!/usr/bin/env python3
"""Crea un ZIP por skill y un todas.zip en zips/, para subirlos a la app de Claude.

Recorre skills/* solo: no hay lista a mano. Para si algo no cumple lo que pide la app (descripción de 200 caracteres
como mucho, nombre igual que la carpeta) o si las copias de estilo.py no son iguales entre sí.
"""
import hashlib
import re
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FUERA = {".DS_Store", "__pycache__", "node_modules", ".auditoria"}


def archivos(carpeta: Path):
    return [f for f in sorted(carpeta.rglob("*")) if f.is_file() and not FUERA & set(f.relative_to(carpeta).parts) and f.suffix != ".pyc"]


def meter(z: zipfile.ZipFile, f: Path, como: str) -> None:
    ficha = zipfile.ZipInfo(como, (2026, 1, 1, 0, 0, 0))              # sin fechas ni datos del ordenador
    ficha.compress_type, ficha.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
    z.writestr(ficha, f.read_bytes())


problemas, hechas = [], []
skills = sorted(c for c in (RAIZ / "skills").iterdir() if c.is_dir())
for c in skills:
    if not (c / "SKILL.md").exists():
        problemas.append(f"{c.name}: no tiene SKILL.md")
        continue
    cab = re.match(r"---\n(.*?)\n---\n", (c / "SKILL.md").read_text(encoding="utf-8"), re.S)
    datos = dict(re.findall(r"^(name|description):\s*(.+)$", cab.group(1), re.M)) if cab else {}
    des = datos.get("description", "").strip()
    pelada = des[1:-1] if des[:1] in "\"'" and des[-1:] == des[:1] else des
    if datos.get("name", "").strip() != c.name:
        problemas.append(f"{c.name}: «name» no coincide con la carpeta")
    if not 1 <= len(pelada) <= 200:
        problemas.append(f"{c.name}: la descripción tiene {len(pelada)} caracteres (máximo 200)")
    if pelada == des and (": " in des or " #" in des):
        problemas.append(f"{c.name}: la descripción lleva «: » o « #» y necesita comillas")
copias = {hashlib.sha256(f.read_bytes()).hexdigest() for f in (RAIZ / "skills").glob("*/scripts/estilo.py")}
if len(copias) > 1:
    problemas.append("las copias de scripts/estilo.py no son iguales: copia la de mi-estilo a las demás")
if problemas:
    sys.exit("NO se ha empaquetado:\n  - " + "\n  - ".join(problemas))

salida = RAIZ / "zips"
salida.mkdir(exist_ok=True)
for c in skills:
    with zipfile.ZipFile(salida / f"{c.name}.zip", "w") as z:
        for f in archivos(c):
            meter(z, f, f"{c.name}/{f.relative_to(c).as_posix()}")
    hechas.append(salida / f"{c.name}.zip")
with zipfile.ZipFile(salida / "todas.zip", "w") as z:
    for f in hechas:
        meter(z, f, f.name)
for f in hechas + [salida / "todas.zip"]:
    print(f"{f.name:26} {f.stat().st_size // 1024:6} KB")
