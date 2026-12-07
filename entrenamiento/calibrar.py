"""Calibra las probabilidades de Laya: ajusta temperaturas sin tocar ni un peso del modelo.

Pasa las situaciones de calibración por el modelo, busca la temperatura que mejor reparte la
seguridad (la que minimiza la pérdida logarítmica) y lo comprueba con las de prueba. Las dos usan
frases que la LoRA no ha visto al entrenar, pero son situaciones distintas. Las respuestas
elegidas no cambian: solo cambia cuánto presume de ellas.

Va bien en CPU: son unos cientos de pasadas sin gradientes.

Uso:
    python -m entrenamiento.calibrar                                  # el multilingüe tal cual
    python -m entrenamiento.calibrar --modelo modelos/lora-refugio    # el que exporta lora.py
    python -m entrenamiento.calibrar --dispositivo cuda               # si quieres ir más rápido

El resultado se guarda en calibracion/<nombre>.json. Para que lo use la terminal:
    LAYA_CALIBRACION=calibracion/multilingual.json ./run.sh
"""
import argparse
import time
from datetime import date
from pathlib import Path

from app.i18n import t

from . import comun
from .progreso import Progreso


def main() -> None:
    p = argparse.ArgumentParser(description=t("calibrar.descripcion"))
    p.add_argument("--modelo", help=t("cli.modelo"))
    p.add_argument("--checkpoint", default="multilingual", choices=["multilingual", "english"])
    p.add_argument("--dispositivo", default="cpu", help=t("calibrar.dispositivo"))
    p.add_argument("--datos", type=Path, default=comun.DATOS / "calibracion.jsonl")
    p.add_argument("--prueba", type=Path, default=comun.DATOS / "prueba.jsonl")
    p.add_argument("--minimo-cubeta", type=int, default=30,
                   help=t("calibrar.minimo_cubeta"))
    p.add_argument("--salida", type=Path, help=t("calibrar.salida"))
    p.add_argument("--progreso", type=Path, help=t("cli.progreso"))
    a = p.parse_args()
    progreso = Progreso(a.progreso)

    nombre = Path(a.modelo).name if a.modelo else a.checkpoint
    salida = a.salida or comun.RAIZ / "calibracion" / f"{nombre}.json"

    t0 = time.time()
    progreso("inicio", script="calibrar", modelo=nombre)
    progreso.fase("cargando_modelo")
    agente = comun.cargar_agente(a.modelo, a.checkpoint, a.dispositivo)
    print(t("calibrar.cargado", dispositivo=agente.device, s=time.time() - t0))
    progreso.fase("modelo_cargado", dispositivo=str(agente.device))

    t0 = time.time()
    calibracion_reg = comun.logits_crudos(agente, comun.leer_jsonl(a.datos),
                                          avance=progreso.avance("calibracion"))
    prueba_reg = comun.logits_crudos(agente, comun.leer_jsonl(a.prueba),
                                     avance=progreso.avance("prueba"))
    print(t("calibrar.respuestas", n=len(calibracion_reg) + len(prueba_reg), s=time.time() - t0))

    ajuste = comun.calibrar(calibracion_reg, a.minimo_cubeta)
    antes = comun.metricas(prueba_reg)
    despues = comun.metricas(prueba_reg, ajuste)
    print(comun.tabla(t("calibrar.sin", fichero=a.prueba.name), antes))
    print()
    print(comun.tabla(t("calibrar.con", fichero=a.prueba.name), despues))
    print()
    print(t("calibrar.por_tipo", t=ajuste["temperature"]))
    print(t("calibrar.por_cubeta", t=ajuste["temperature_by_options"] or t("calibrar.ninguna")))
    print(t("calibrar.nota"))

    comun.guardar_json(salida, {
        "checkpoint": a.checkpoint,
        "modelo": a.modelo,
        "fecha": date.today().isoformat(),
        "datos": str(a.datos.relative_to(comun.RAIZ)) if a.datos.is_relative_to(comun.RAIZ) else str(a.datos),
        "temperature": ajuste["temperature"],
        "temperature_by_options": ajuste["temperature_by_options"],
        "respuestas_por_cubeta": ajuste["respuestas_por_cubeta"],
        "prueba": {"sin_calibrar": antes["total"], "calibrada": despues["total"]},
    })
    relativa = salida.relative_to(comun.RAIZ) if salida.is_relative_to(comun.RAIZ) else salida
    print(t("calibrar.guardado", ruta=relativa))
    progreso("resultado", antes=antes, despues=despues, temperaturas=ajuste["temperature"],
             por_cubeta=ajuste["temperature_by_options"], salida=relativa.as_posix())
    progreso("fin", segundos=round(time.time() - t0))


if __name__ == "__main__":
    main()
