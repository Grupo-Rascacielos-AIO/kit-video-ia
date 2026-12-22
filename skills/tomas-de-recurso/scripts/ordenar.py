#!/usr/bin/env python3
"""Ordena las tomas en carpetas por inmueble y tema. NUNCA borra nada.

Uso (siempre en este orden):
    python ordenar.py "<carpeta>" --simular            # enseña la lista de movimientos y la guarda
    python ordenar.py "<carpeta>" --aplicar            # hace exactamente lo simulado (solo con el «sí» del agente)
    python ordenar.py "<carpeta>" --deshacer           # devuelve todo a su sitio (la última tanda)

Opciones de --simular:
    --por inmueble   (por defecto) Inmuebles/<inmueble>/<tema>/ y Recursos/<tema>/ para lo que no es de un inmueble
    --por tema       <tema>/ sin separar por inmueble

Los duplicados y las tomas inservibles van a _revisar/duplicados/ y _revisar/inservibles/
(con su ruta de antes dentro), para que el agente decida. Las tomas sin etiquetar no se mueven.
Cada tanda se apunta en .auditoria/movimientos.json para poder deshacerla.
"""
import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402


def destino_de(t, por):
    rel = Path(t["ruta"])
    if rel.parts and rel.parts[0] == comun.CARPETA_REVISAR:
        return None, "ya está en _revisar"
    if t.get("duplicado_de"):
        return Path(comun.CARPETA_REVISAR, "duplicados", *rel.parts), "duplicado"
    if t.get("inservible"):
        return Path(comun.CARPETA_REVISAR, "inservibles", *rel.parts), ", ".join(t.get("motivos", [])) or "inservible"
    if not t.get("tema"):
        return None, "sin etiquetar"
    tema = comun.nombre_seguro(t["tema"])
    if por == "tema":
        return Path(tema, rel.name), t["tema"]
    inmueble = (t.get("inmueble") or "").strip()
    if inmueble:
        return Path("Inmuebles", comun.nombre_seguro(inmueble), tema, rel.name), t["tema"]
    return Path("Recursos", tema, rel.name), t["tema"]


def libre(carpeta, destino, ocupados):
    """Si ya existe un archivo con ese nombre, añade (2), (3)…"""
    candidato, n = destino, 2
    while (carpeta / candidato).exists() or candidato.as_posix() in ocupados:
        candidato = destino.with_name(f"{destino.stem} ({n}){destino.suffix}")
        n += 1
    return candidato


def simular(carpeta, por):
    cat = comun.cargar_catalogo(carpeta)
    movimientos, quietas, ocupados = [], {}, set()
    for t in cat["tomas"]:
        destino, motivo = destino_de(t, por)
        if destino is None or destino.as_posix() == t["ruta"]:
            quietas[motivo or "ya está en su sitio"] = quietas.get(motivo or "ya está en su sitio", 0) + 1
            continue
        if not (carpeta / t["ruta"]).exists():
            quietas["ya no existe"] = quietas.get("ya no existe", 0) + 1
            continue
        destino = libre(carpeta, destino, ocupados)
        ocupados.add(destino.as_posix())
        movimientos.append({"id": t["id"], "de": t["ruta"], "a": destino.as_posix(), "motivo": motivo})

    plan = {"fecha": datetime.now().strftime("%Y-%m-%d %H:%M"), "por": por, "movimientos": movimientos}
    comun.guardar_json(comun.carpeta_auditoria(carpeta) / "plan-ordenar.json", plan)

    print(f"SIMULACIÓN · no se ha movido nada. Carpeta: {carpeta}\n")
    if not movimientos:
        print("No hay nada que mover.")
    else:
        carpetas = {}
        for m in movimientos:
            carpetas.setdefault(str(Path(m["a"]).parent.as_posix()), []).append(m)
        for destino in sorted(carpetas):
            print(f"{destino}/  ({len(carpetas[destino])})")
            for m in carpetas[destino]:
                print(f"    ← {m['de']}" + (f"   [{m['motivo']}]" if destino.startswith(comun.CARPETA_REVISAR) else ""))
        print(f"\nTotal: {len(movimientos)} archivos se moverían a {len(carpetas)} carpetas.")
    for motivo, n in quietas.items():
        print(f"Se quedan donde están: {n} ({motivo})")
    print("\nNada se borra. Para hacerlo de verdad (solo con el «sí» del agente): --aplicar")


def aplicar(carpeta):
    aud = comun.carpeta_auditoria(carpeta)
    ruta_plan = aud / "plan-ordenar.json"
    if not ruta_plan.exists():
        comun.salir("Primero hay que simular: python ordenar.py \"<carpeta>\" --simular (y enseñar la lista).")
    import json
    plan = json.loads(ruta_plan.read_text(encoding="utf-8"))
    cat = comun.cargar_catalogo(carpeta)
    por_id = {t["id"]: t for t in cat["tomas"]}

    hechos, fallos, creadas = [], [], []
    for m in plan["movimientos"]:
        origen, destino = carpeta / m["de"], carpeta / m["a"]
        if not origen.exists():
            fallos.append(f"{m['de']}: ya no está ahí")
            continue
        if destino.exists():
            fallos.append(f"{m['a']}: ya existe un archivo con ese nombre (no se sobrescribe)")
            continue
        for padre in reversed(destino.parents):
            if padre != carpeta and carpeta in padre.parents and not padre.exists():
                creadas.append(padre.relative_to(carpeta).as_posix())
        destino.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.move(str(origen), str(destino))
        except OSError as e:
            fallos.append(f"{m['de']}: {e}")
            continue
        hechos.append({"de": m["de"], "a": m["a"]})
        if m["id"] in por_id:
            por_id[m["id"]]["ruta"] = m["a"]

    registro = aud / "movimientos.json"
    historial = json.loads(registro.read_text(encoding="utf-8")) if registro.exists() else {"tandas": []}
    historial["tandas"].append({"fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                "deshecha": False, "movimientos": hechos, "carpetas_creadas": creadas})
    comun.guardar_json(registro, historial)
    comun.guardar_catalogo(carpeta, cat)
    ruta_plan.rename(aud / f"plan-ordenar-aplicado-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json")
    print(f"Movidos {len(hechos)} archivos. Registro para deshacer: {registro}")
    for f in fallos:
        print("  NO MOVIDO", f)


def deshacer(carpeta):
    import json
    aud = comun.carpeta_auditoria(carpeta)
    registro = aud / "movimientos.json"
    if not registro.exists():
        comun.salir("No hay nada que deshacer (no existe .auditoria/movimientos.json).")
    historial = json.loads(registro.read_text(encoding="utf-8"))
    tanda = next((t for t in reversed(historial["tandas"]) if not t.get("deshecha")), None)
    if not tanda:
        comun.salir("Todas las tandas ya están deshechas.")
    cat = comun.cargar_catalogo(carpeta, obligatorio=False) or {"tomas": []}
    por_ruta = {t["ruta"]: t for t in cat["tomas"]}
    vueltos, fallos = 0, []
    for m in reversed(tanda["movimientos"]):
        ahora, antes = carpeta / m["a"], carpeta / m["de"]
        if not ahora.exists():
            fallos.append(f"{m['a']}: no está (¿lo has movido a mano?)")
            continue
        if antes.exists():
            fallos.append(f"{m['de']}: ya hay otro archivo ahí (no se sobrescribe)")
            continue
        antes.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(ahora), str(antes))
        vueltos += 1
        if m["a"] in por_ruta:
            por_ruta[m["a"]]["ruta"] = m["de"]
    # Quitar solo las carpetas que creó --aplicar y que se han quedado vacías.
    for rel in sorted(tanda.get("carpetas_creadas", []), key=lambda r: -r.count("/")):
        try:
            (carpeta / rel).rmdir()
        except OSError:
            pass
    tanda["deshecha"] = True
    comun.guardar_json(registro, historial)
    if cat["tomas"]:
        comun.guardar_catalogo(carpeta, cat)
    print(f"Devueltos {vueltos} archivos a su sitio.")
    for f in fallos:
        print("  NO DEVUELTO", f)


def main():
    p = argparse.ArgumentParser(description="Ordena las tomas por carpetas (sin borrar nada).")
    p.add_argument("carpeta")
    modo = p.add_mutually_exclusive_group(required=True)
    modo.add_argument("--simular", action="store_true")
    modo.add_argument("--aplicar", action="store_true")
    modo.add_argument("--deshacer", action="store_true")
    p.add_argument("--por", choices=["inmueble", "tema"], default="inmueble")
    a = p.parse_args()
    carpeta = Path(a.carpeta).expanduser().resolve()
    if a.simular:
        simular(carpeta, a.por)
    elif a.aplicar:
        aplicar(carpeta)
    else:
        deshacer(carpeta)


if __name__ == "__main__":
    main()
