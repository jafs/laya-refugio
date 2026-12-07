"""Textos en español e inglés para la API, los scripts de entrenamiento y la consola.

La web tiene sus propios textos en static/i18n.js. Aquí está todo lo que sale de Python:
errores de la API, descripciones de los cerebros, fases del progreso y lo que imprimen los
scripts de entrenamiento.

- En la API, el idioma sale de la cabecera `Accept-Language` (la web la manda siempre).
- En los scripts, de `LAYA_IDIOMA` o, si no está, del idioma del sistema (`LANG`...).

Español si se prefiere español o no se dice nada; inglés para cualquier otro idioma.
"""
import locale
import os
from typing import Any, Dict, Optional

IDIOMAS = ("es", "en")
DEFECTO = "es"

MENSAJES: Dict[str, Dict[str, str]] = {
    # ------------------------------------------------------------------ API
    "api.cerebro_no_carga": {
        "es": "El cerebro no ha podido cargar: {error}",
        "en": "The brain failed to load: {error}",
    },
    "api.cerebro_no_listo": {
        "es": "El cerebro todavía no está listo (fase: {fase})",
        "en": "The brain is not ready yet (phase: {fase})",
    },
    "api.prueba_no_existe": {
        "es": "No existe la prueba {id!r}",
        "en": "There is no test called {id!r}",
    },
    "api.falta_pregunta": {
        "es": "Hace falta al menos una pregunta",
        "en": "At least one question is needed",
    },
    "api.sin_calibracion": {
        "es": "{cerebro} no tiene calibración todavía",
        "en": "{cerebro} has no calibration yet",
    },
    "api.no_descargado": {
        "es": "{previo} (no descargado: se usa {defecto})",
        "en": "{previo} (not downloaded: using {defecto})",
    },
    "api.error_con_tipo": {"es": "{tipo}: {texto}", "en": "{tipo}: {texto}"},
    # ------------------------------------------------------------------ cerebro
    "cerebro.checkpoints_desconocidos": {
        "es": "Checkpoints desconocidos: {desconocidos}. Opciones: {opciones}",
        "en": "Unknown checkpoints: {desconocidos}. Options: {opciones}",
    },
    "cerebro.defecto_fuera": {
        "es": "El checkpoint por defecto ({defecto}) tiene que estar en {checkpoints}",
        "en": "The default checkpoint ({defecto}) must be one of {checkpoints}",
    },
    "cerebro.precision_desconocida": {
        "es": "Precisión desconocida: {precision}. Opciones: auto, fp16, fp32",
        "en": "Unknown precision: {precision}. Options: auto, fp16, fp32",
    },
    "cerebro.variable_no_es_checkpoint": {
        "es": "LAYA_MODELO_{nombre}={ruta} no es un checkpoint de Laya (falta rl_agent_config.json)",
        "en": "LAYA_MODELO_{nombre}={ruta} is not a Laya checkpoint (rl_agent_config.json is missing)",
    },
    "cerebro.no_es_checkpoint": {
        "es": "{ruta} no es un checkpoint de Laya (falta rl_agent_config.json)",
        "en": "{ruta} is not a Laya checkpoint (rl_agent_config.json is missing)",
    },
    "cerebro.calibracion_fuera": {
        "es": "La calibración {ruta} es para {checkpoint}, que no está en {checkpoints}",
        "en": "The calibration {ruta} is for {checkpoint}, which is not in {checkpoints}",
    },
    "cerebro.calibracion_otro": {
        "es": "La calibración {ruta} es para {checkpoint}, no para {defecto}",
        "en": "The calibration {ruta} is for {checkpoint}, not for {defecto}",
    },
    "cerebro.temperaturas": {
        "es": "{ruta}: 'temperature' tiene que ser una lista de 3 números (choice, score, noul)",
        "en": "{ruta}: 'temperature' must be a list of 3 numbers (choice, score, noul)",
    },
    "cerebro.sin_cuda": {
        "es": "Se pidió LAYA_DEVICE={dispositivo}, pero esta instalación de torch ({version}) "
              "no ve ninguna GPU CUDA.",
        "en": "LAYA_DEVICE={dispositivo} was requested, but this torch install ({version}) "
              "cannot see any CUDA GPU.",
    },
    "cerebro.arrancando": {
        "es": "El cerebro todavía no ha terminado de arrancar",
        "en": "The brain has not finished starting up yet",
    },
    "cerebro.cambio_en_curso": {
        "es": "Ya se está cambiando de cerebro",
        "en": "A brain switch is already in progress",
    },
    "cerebro.barajar_no_choice": {
        "es": "'{pregunta}' tiene que ser una pregunta de tipo choice",
        "en": "'{pregunta}' must be a choice question",
    },
    "cerebro.barajar_pocas_opciones": {
        "es": "Para barajar hacen falta al menos dos opciones",
        "en": "Shuffling needs at least two options",
    },
    # ------------------------------------------------------------------ pruebas propias
    "pruebas.horda_sin_estados": {
        "es": "una prueba de horda necesita al menos un estado en 'states'",
        "en": "a horde test needs at least one state in 'states'",
    },
    "pruebas.sin_estado": {
        "es": "una prueba necesita un estado en 'state'",
        "en": "a test needs a state in 'state'",
    },
    "pruebas.id_invalido": {
        "es": "Identificador de prueba no válido: {id!r}",
        "en": "Invalid test id: {id!r}",
    },
    # ------------------------------------------------------------------ entrenamientos
    "entrenos.original": {
        "es": "Laya multilingüe tal como se descarga",
        "en": "Multilingual Laya, as downloaded",
    },
    "entrenos.local": {"es": "checkpoint local", "en": "local checkpoint"},
    "entrenos.lora": {
        "es": "LoRA r={rango} · {epocas} épocas · {casos} casos · validación {aciertos:.1%}",
        "en": "LoRA r={rango} · {epocas} epochs · {casos} cases · validation {aciertos:.1%}",
    },
    "entrenos.no_hay_cerebro": {
        "es": "No hay ningún cerebro llamado {nombre!r}",
        "en": "There is no brain called {nombre!r}",
    },
    "entrenos.nombre_lora": {
        "es": "El nombre de la LoRA solo admite minúsculas, números y guiones (y no puede ser «{original}»)",
        "en": "The LoRA name only allows lowercase letters, digits and hyphens (and cannot be \"{original}\")",
    },
    "entrenos.evaluar_sin_calibracion": {
        "es": "{modelo} no tiene calibración todavía: calíbralo antes o evalúalo sin ella",
        "en": "{modelo} has no calibration yet: calibrate it first or evaluate it without one",
    },
    "entrenos.en_marcha": {
        "es": "Ya hay un trabajo en marcha: espera a que termine o cancélalo",
        "en": "A job is already running: wait for it to finish or cancel it",
    },
    # ------------------------------------------------------------------ fases del progreso
    "fase.cargando_modelo": {"es": "cargando el modelo", "en": "loading the model"},
    "fase.modelo_cargado": {"es": "modelo cargado en {dispositivo}", "en": "model loaded on {dispositivo}"},
    "fase.validacion_inicial": {"es": "validación antes de entrenar", "en": "validation before training"},
    "fase.entrenando": {"es": "entrenando: época {epoca} de {epocas}", "en": "training: epoch {epoca} of {epocas}"},
    "fase.validando": {"es": "validando la época {epoca}", "en": "validating epoch {epoca}"},
    "fase.exportando": {"es": "exportando el checkpoint", "en": "exporting the checkpoint"},
    "etapa.calibracion": {"es": "situaciones de calibración", "en": "calibration situations"},
    "etapa.prueba": {"es": "situaciones de prueba", "en": "test situations"},
    "etapa.validacion_inicial": {"es": "validación inicial", "en": "initial validation"},
    "etapa.validacion_epoca": {"es": "validación de la época {epoca}", "en": "epoch {epoca} validation"},
    "etapa.orden_inverso": {"es": "opciones en orden inverso", "en": "options in reverse order"},
    # ------------------------------------------------------------------ scripts: comunes
    "cli.modelo": {
        "es": "carpeta de un checkpoint local; por defecto, el de Hugging Face",
        "en": "folder with a local checkpoint; by default, the one from Hugging Face",
    },
    "cli.progreso": {
        "es": "fichero JSONL de eventos para la terminal web",
        "en": "JSONL event file for the web terminal",
    },
    "cli.col_pregunta": {"es": "pregunta", "en": "question"},
    "cli.col_aciertos": {"es": "aciertos", "en": "accuracy"},
    "cli.col_seguridad": {"es": "seguridad", "en": "confidence"},
    # ------------------------------------------------------------------ calibrar.py
    "calibrar.descripcion": {
        "es": "Calibra las probabilidades de Laya: ajusta temperaturas sin tocar ni un peso del modelo.",
        "en": "Calibrates Laya's probabilities: tunes temperatures without touching a single model weight.",
    },
    "calibrar.dispositivo": {"es": "cpu (por defecto), cuda, cuda:1...", "en": "cpu (default), cuda, cuda:1..."},
    "calibrar.minimo_cubeta": {
        "es": "respuestas mínimas para ajustar una cubeta (tipo + nº de opciones) por separado",
        "en": "minimum answers to fit a bucket (type + number of options) on its own",
    },
    "calibrar.salida": {
        "es": "por defecto calibracion/<checkpoint o carpeta>.json",
        "en": "defaults to calibracion/<checkpoint or folder>.json",
    },
    "calibrar.cargado": {"es": "Modelo cargado en {dispositivo} ({s:.0f} s)", "en": "Model loaded on {dispositivo} ({s:.0f} s)"},
    "calibrar.respuestas": {"es": "{n} respuestas en {s:.0f} s\n", "en": "{n} answers in {s:.0f} s\n"},
    "calibrar.sin": {"es": "Prueba SIN calibrar ({fichero})", "en": "Test UNCALIBRATED ({fichero})"},
    "calibrar.con": {"es": "Prueba CALIBRADA ({fichero})", "en": "Test CALIBRATED ({fichero})"},
    "calibrar.por_tipo": {
        "es": "Temperaturas por tipo (choice, score, noul): {t}",
        "en": "Temperatures by type (choice, score, noul): {t}",
    },
    "calibrar.por_cubeta": {"es": "Temperaturas por cubeta: {t}", "en": "Temperatures by bucket: {t}"},
    "calibrar.ninguna": {"es": "ninguna (pocos datos)", "en": "none (not enough data)"},
    "calibrar.nota": {
        "es": "\nLos aciertos no cambian al calibrar; lo que debe bajar es el ECE (y la NLL).",
        "en": "\nAccuracy does not change when calibrating; what should drop is the ECE (and the NLL).",
    },
    "calibrar.guardado": {"es": "\nGuardado en {ruta}", "en": "\nSaved to {ruta}"},
    # ------------------------------------------------------------------ evaluar.py
    "evaluar.descripcion": {
        "es": "Mide un modelo (con o sin calibración) con las situaciones de prueba y las del artículo.",
        "en": "Measures a model (with or without calibration) on the test situations and the article's.",
    },
    "evaluar.calibracion": {"es": "JSON que escribe calibrar.py", "en": "JSON written by calibrar.py"},
    "evaluar.cabecera": {
        "es": "Modelo: {modelo} | calibración: {calibracion} | {dispositivo}\n",
        "en": "Model: {modelo} | calibration: {calibracion} | {dispositivo}\n",
    },
    "evaluar.sin_calibracion": {"es": "ninguna (T = 1)", "en": "none (T = 1)"},
    "evaluar.prueba": {
        "es": "Prueba ({fichero}, frases que no se usan al entrenar)",
        "en": "Test ({fichero}, phrases not used in training)",
    },
    "evaluar.articulo": {"es": "\nEjemplos del artículo ({fichero}):", "en": "\nArticle examples ({fichero}):"},
    "evaluar.mal": {"es": "MAL", "en": "BAD"},
    "evaluar.esperado": {"es": "   (esperado: {esperado})", "en": "   (expected: {esperado})"},
    "evaluar.sesgo": {
        "es": "\nSesgo de orden: al invertir las opciones cambia la respuesta en {cambian} de {preguntas} "
              "preguntas choice ({proporcion:.1%}). La calibración no lo arregla.",
        "en": "\nOrder bias: reversing the options changes the answer in {cambian} of {preguntas} "
              "choice questions ({proporcion:.1%}). Calibration does not fix it.",
    },
    # ------------------------------------------------------------------ lora.py
    "lora.descripcion": {
        "es": "Especializa a Laya con LoRA: congela el modelo y entrena solo unas matrices pequeñas al lado.",
        "en": "Specializes Laya with LoRA: freezes the model and trains only some small matrices alongside it.",
    },
    "lora.dispositivo": {"es": "auto (cuda si hay), cuda, cpu...", "en": "auto (cuda if available), cuda, cpu..."},
    "lora.nombre": {"es": "carpeta de salida dentro de modelos/", "en": "output folder inside modelos/"},
    "lora.rango": {"es": "r: anchura de las matrices A y B", "en": "r: width of the A and B matrices"},
    "lora.objetivos": {"es": "capas lineales a envolver", "en": "linear layers to wrap"},
    "lora.lote": {"es": "filas (pregunta + estado) por pasada", "en": "rows (question + state) per pass"},
    "lora.acumulacion": {"es": "pasadas por paso del optimizador", "en": "passes per optimizer step"},
    "lora.sin_barajar": {"es": "no barajar las opciones al entrenar", "en": "do not shuffle options while training"},
    "lora.checkpointing": {
        "es": "gradient checkpointing en el encoder: menos memoria, algo más lento",
        "en": "gradient checkpointing in the encoder: less memory, somewhat slower",
    },
    "lora.max_casos": {
        "es": "usar solo los primeros N casos (para ensayos)",
        "en": "use only the first N cases (for dry runs)",
    },
    "lora.ninguna_capa": {"es": "Ninguna capa coincide con {objetivos}", "en": "No layer matches {objetivos}"},
    "lora.cabecera": {
        "es": "Dispositivo: {dispositivo} | capas con LoRA: {capas} | parámetros entrenables: "
              "{entrenables:.2f} M de {total:.0f} M ({proporcion:.1%})",
        "en": "Device: {dispositivo} | layers with LoRA: {capas} | trainable parameters: "
              "{entrenables:.2f} M of {total:.0f} M ({proporcion:.1%})",
    },
    "lora.validacion_inicial": {
        "es": "Validación antes de entrenar: aciertos {aciertos:.1%}, NLL {nll:.3f}",
        "en": "Validation before training: accuracy {aciertos:.1%}, NLL {nll:.3f}",
    },
    "lora.lote_linea": {
        "es": "  época {epoca} | lote {lote}/{lotes} | pérdida {perdida:.4f} | {s:.2f} s/lote",
        "en": "  epoch {epoca} | batch {lote}/{lotes} | loss {perdida:.4f} | {s:.2f} s/batch",
    },
    "lora.epoca": {
        "es": "Época {epoca}: validación aciertos {aciertos:.1%}, NLL {nll:.3f}, ECE {ece:.3f} ({s:.0f} s)",
        "en": "Epoch {epoca}: validation accuracy {aciertos:.1%}, NLL {nll:.3f}, ECE {ece:.3f} ({s:.0f} s)",
    },
    "lora.memoria": {"es": "Memoria de GPU máxima: {mb} MB", "en": "Peak GPU memory: {mb} MB"},
    "lora.nada_mejoro": {
        "es": "Ninguna época mejoró la validación: no se exporta nada.",
        "en": "No epoch improved validation: nothing is exported.",
    },
    "lora.exportado": {
        "es": "Checkpoint exportado en modelos/{nombre} (mejor época: {epoca}). "
              "Siguiente paso: python -m entrenamiento.calibrar --modelo modelos/{nombre}",
        "en": "Checkpoint exported to modelos/{nombre} (best epoch: {epoca}). "
              "Next step: python -m entrenamiento.calibrar --modelo modelos/{nombre}",
    },
    # ------------------------------------------------------------------ generar_datos.py
    "generar.descripcion": {
        "es": "Genera situaciones etiquetadas del refugio para calibrar y entrenar a Laya.",
        "en": "Generates labelled shelter situations to calibrate and train Laya.",
    },
    "generar.situaciones": {"es": "{ruta}: {n} situaciones", "en": "{ruta}: {n} situations"},
}


def normalizar(idioma: Optional[str]) -> Optional[str]:
    """'es-ES', 'Spanish_Spain', 'en_US.UTF-8'... → 'es', 'en' u otro código de dos letras.
    None si no dice nada (vacío, C o POSIX)."""
    if not idioma:
        return None
    base = idioma.strip().lower().replace("_", "-").split(".")[0].split("-")[0]
    if base in ("", "c", "posix", "*"):
        return None
    if base == "spanish":
        return "es"
    if base == "english":
        return "en"
    return base


def elegir(preferidos) -> str:
    """El idioma para una lista de preferencias, de más a menos preferida."""
    vistos = [n for n in (normalizar(p) for p in preferidos) if n]
    if not vistos:
        return DEFECTO
    for n in vistos:
        if n in IDIOMAS:
            return n
    return "en"


def idioma_de_cabecera(cabecera: Optional[str]) -> str:
    """El idioma de una cabecera `Accept-Language` (`es-ES,es;q=0.9,en;q=0.8`)."""
    if not cabecera:
        return DEFECTO
    opciones = []
    for orden, trozo in enumerate(cabecera.split(",")):
        partes = trozo.strip().split(";")
        peso = 1.0
        for p in partes[1:]:
            if p.strip().startswith("q="):
                try:
                    peso = float(p.strip()[2:])
                except ValueError:
                    peso = 0.0
        if partes[0] and peso > 0:
            opciones.append((-peso, orden, partes[0]))
    return elegir([o[2] for o in sorted(opciones)])


def idioma_cli() -> str:
    """El idioma de los scripts: `LAYA_IDIOMA` y, si no, el del sistema."""
    pedido = normalizar(os.environ.get("LAYA_IDIOMA"))
    if pedido in IDIOMAS:
        return pedido
    candidatos = [os.environ.get(v) for v in ("LC_ALL", "LC_MESSAGES", "LANG")]
    if not any(normalizar(c) for c in candidatos):
        try:
            candidatos.append(locale.getlocale()[0])
        except ValueError:
            pass
    return elegir(candidatos)


def t(clave: str, idioma: Optional[str] = None, **params: Any) -> str:
    """El texto de `clave` en `idioma` (por defecto, el de los scripts), con los parámetros puestos."""
    idioma = idioma or idioma_cli()
    textos = MENSAJES[clave]
    plantilla = textos.get(idioma) or textos[DEFECTO]
    if not params:
        return plantilla
    return plantilla.format(**{k: traducir(v, idioma) for k, v in params.items()})


class Texto:
    """Un mensaje que todavía no sabe en qué idioma se va a leer."""

    def __init__(self, clave: str, **params: Any):
        self.clave = clave
        self.params = params

    def en(self, idioma: Optional[str]) -> str:
        return t(self.clave, idioma, **self.params)

    def __str__(self) -> str:
        return self.en(DEFECTO)


def traducir(valor: Any, idioma: str) -> Any:
    """Un `Texto` en `idioma`; cualquier otra cosa, tal cual."""
    return valor.en(idioma) if isinstance(valor, Texto) else valor


class ErrorTraducible(Exception):
    """Error con mensaje en los dos idiomas. `str()` lo da en español, como siempre."""

    def __init__(self, clave: str, **params: Any):
        self.texto = Texto(clave, **params)
        super().__init__(str(self.texto))

    def en(self, idioma: Optional[str]) -> str:
        return self.texto.en(idioma)


class ErrorDeValor(ErrorTraducible, ValueError):
    pass


class ErrorDeEstado(ErrorTraducible, RuntimeError):
    pass


def mensaje_de(exc: BaseException, idioma: str) -> str:
    return exc.en(idioma) if isinstance(exc, ErrorTraducible) else str(exc)
