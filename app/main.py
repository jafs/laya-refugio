"""Terminal del refugio: servidor FastAPI que expone el cerebro de Laya a la web de static/."""
import json
import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import pruebas
from .i18n import DEFECTO, ErrorTraducible, Texto, idioma_de_cabecera, mensaje_de, t, traducir
from .entrenos import ORIGINAL, Entrenos, Orden, buscar_cerebro, cerebros_disponibles

RAIZ = Path(__file__).resolve().parent.parent
ESTATICOS = RAIZ / "static"
EJEMPLOS = RAIZ / "ejemplos"


def cerebro_desde_entorno():
    from .cerebro import Cerebro

    checkpoints = [c.strip() for c in os.environ.get("LAYA_CHECKPOINTS", "multilingual").split(",") if c.strip()]
    locales = {}
    for nombre in ("multilingual", "english"):
        ruta = os.environ.get(f"LAYA_MODELO_{nombre.upper()}", "").strip()
        if ruta:
            locales[nombre] = str(RAIZ / ruta)   # relativa a la raíz del repo (o absoluta)
    calibracion = os.environ.get("LAYA_CALIBRACION", "").strip()
    return Cerebro(
        modelos_locales=locales,
        calibracion=str(RAIZ / calibracion) if calibracion else None,
        checkpoints=checkpoints,
        defecto=os.environ.get("LAYA_DEFAULT", checkpoints[0]),
        dispositivo=os.environ.get("LAYA_DEVICE", "auto").strip() or "auto",
        precision=os.environ.get("LAYA_PRECISION", "auto").strip() or "auto",
    )


def _leer_ejemplo(fichero: Path) -> Dict[str, Any]:
    with open(fichero, encoding="utf-8") as f:
        ejemplo = json.load(f)
    ejemplo.setdefault("id", fichero.stem)
    ejemplo["propio"] = False
    return ejemplo


def traduccion(original: Path, idioma: str) -> Optional[Path]:
    """La traducción de un ejemplo: el fichero de ejemplos/<idioma>/ con el mismo número delante
    (`04-puerta-norte.json` → `en/04-north-gate.json`)."""
    if idioma == DEFECTO:
        return None
    numero = original.name.split("-", 1)[0]
    return next(iter(sorted((EJEMPLOS / idioma).glob(f"{numero}-*.json"))), None)


def cargar_ejemplos(idioma: str = DEFECTO) -> List[Dict[str, Any]]:
    """Los ejemplos de ejemplos/*.json, cada uno en `idioma` si tiene traducción. La traducción
    conserva el id del original, para que la web siga en el mismo ejemplo al cambiar de idioma."""
    ejemplos = []
    for fichero in sorted(EJEMPLOS.glob("*.json")):
        ejemplo = _leer_ejemplo(fichero)
        traducido = traduccion(fichero, idioma)
        if traducido:
            ejemplo = {**_leer_ejemplo(traducido), "id": ejemplo["id"]}
        ejemplos.append(ejemplo)
    return ejemplos


def idioma(request: Request) -> str:
    """El idioma de la petición, según su `Accept-Language`."""
    return idioma_de_cabecera(request.headers.get("accept-language"))


def localizar_estado(estado: Dict[str, Any], lengua: str) -> Dict[str, Any]:
    """El estado del cerebro con sus mensajes de error en `lengua`."""
    estado = {**estado, "error": traducir(estado.get("error"), lengua)}
    if isinstance(estado.get("cambio"), dict):
        estado["cambio"] = {**estado["cambio"], "error": traducir(estado["cambio"].get("error"), lengua)}
    return estado


class Peticion(BaseModel):
    state: Any
    questions: Dict[str, Dict[str, Any]]
    model: Optional[str] = None


class PeticionHorda(BaseModel):
    states: List[Any] = Field(min_length=1, max_length=512)
    questions: Dict[str, Dict[str, Any]]
    model: Optional[str] = None
    comparar: bool = True


class PeticionCerebro(BaseModel):
    cerebro: str = ORIGINAL
    calibrado: bool = False


class PeticionBarajar(Peticion):
    question_id: str
    rondas: int = Field(default=6, ge=2, le=24)
    semilla: Optional[int] = None


def crear_app(cerebro=None, entrenos: Optional[Entrenos] = None) -> FastAPI:
    """`cerebro` y `entrenos` se inyectan en los tests; si no se pasa el cerebro, se crea a partir de
    las variables de entorno."""

    @asynccontextmanager
    async def ciclo_de_vida(app: FastAPI):
        modelo_real = app.state.cerebro is None
        if modelo_real:
            app.state.cerebro = cerebro_desde_entorno()
            app.state.cerebro.arrancar()
        yield
        # Un entrenamiento a medias no debe quedarse huérfano ocupando la GPU.
        app.state.entrenos.cancelar()
        if modelo_real:
            # Red de seguridad: si algo nativo (torch, CUDA, los hilos de descarga) impide que el
            # intérprete termine, el proceso se cierra igualmente y suelta la VRAM.
            guardian = threading.Timer(5, os._exit, args=(0,))
            guardian.daemon = True
            guardian.start()

    app = FastAPI(title="Terminal del refugio", lifespan=ciclo_de_vida)
    app.state.cerebro = cerebro
    app.state.entrenos = entrenos or Entrenos(RAIZ)

    @app.exception_handler(RequestValidationError)
    async def validacion(request: Request, exc: RequestValidationError) -> JSONResponse:
        """Como el de FastAPI, pero con los errores propios (los de pruebas.Prueba) traducidos."""
        lengua = idioma(request)
        errores = []
        for e in exc.errors():
            causa = (e.get("ctx") or {}).get("error")
            if isinstance(causa, ErrorTraducible):
                e = {**e, "msg": causa.en(lengua), "ctx": {"error": causa.en(lengua)}}
            errores.append(e)
        return JSONResponse(status_code=422, content={"detail": jsonable_encoder(errores)})

    def cerebro_listo(lengua: str):
        c = app.state.cerebro
        if c is None or not c.listo:
            estado = c.estado() if c else {"fase": "arrancando"}
            if estado.get("fase") == "error":
                raise HTTPException(500, t("api.cerebro_no_carga", lengua, error=estado.get("error")))
            raise HTTPException(503, t("api.cerebro_no_listo", lengua, fase=estado.get("fase")))
        return c

    def ejecutar(lengua: str, funcion, *args, **kwargs):
        try:
            return funcion(*args, **kwargs)
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(400, mensaje_de(exc, lengua)) from exc

    def con_motivo(resultado: Dict[str, Any], lengua: str) -> Dict[str, Any]:
        """El motivo del Router, que puede traer una nota del cerebro, en `lengua`."""
        ruta = resultado.get("routing")
        if isinstance(ruta, dict) and isinstance(ruta.get("reason"), Texto):
            resultado["routing"] = {**ruta, "reason": ruta["reason"].en(lengua)}
        return resultado

    @app.get("/api/status")
    def status(lengua: str = Depends(idioma)) -> Dict[str, Any]:
        c = app.state.cerebro
        return localizar_estado(c.estado(), lengua) if c else {"fase": "arrancando", "listo": False}

    @app.get("/api/examples")
    def examples(lengua: str = Depends(idioma)) -> List[Dict[str, Any]]:
        """Los ejemplos fijos del repositorio (en el idioma pedido) y, detrás, las pruebas propias."""
        return cargar_ejemplos(lengua) + pruebas.listar()

    @app.post("/api/custom")
    def crear_prueba(p: pruebas.Prueba) -> Dict[str, Any]:
        return pruebas.guardar(p)

    @app.put("/api/custom/{id_prueba}")
    def actualizar_prueba(id_prueba: str, p: pruebas.Prueba, lengua: str = Depends(idioma)) -> Dict[str, Any]:
        try:
            return pruebas.guardar(p, id_prueba)
        except ValueError as exc:
            raise HTTPException(400, mensaje_de(exc, lengua)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(404, t("api.prueba_no_existe", lengua, id=id_prueba)) from exc

    @app.delete("/api/custom/{id_prueba}")
    def borrar_prueba(id_prueba: str, lengua: str = Depends(idioma)) -> Dict[str, Any]:
        try:
            pruebas.borrar(id_prueba)
        except ValueError as exc:
            raise HTTPException(400, mensaje_de(exc, lengua)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(404, t("api.prueba_no_existe", lengua, id=id_prueba)) from exc
        return {"borrada": id_prueba}

    @app.post("/api/predict")
    def predict(p: Peticion, lengua: str = Depends(idioma)) -> Dict[str, Any]:
        if not p.questions:
            raise HTTPException(400, t("api.falta_pregunta", lengua))
        return con_motivo(ejecutar(lengua, cerebro_listo(lengua).predecir, p.state, p.questions, p.model), lengua)

    @app.post("/api/horde")
    def horde(p: PeticionHorda, lengua: str = Depends(idioma)) -> Dict[str, Any]:
        if not p.questions:
            raise HTTPException(400, t("api.falta_pregunta", lengua))
        return ejecutar(lengua, cerebro_listo(lengua).horda, p.states, p.questions, p.model, p.comparar)

    @app.post("/api/permute")
    def permute(p: PeticionBarajar, lengua: str = Depends(idioma)) -> Dict[str, Any]:
        return ejecutar(lengua, cerebro_listo(lengua).barajar, p.state, p.questions, p.question_id,
                        p.rondas, p.model, p.semilla)

    # ------------------------------------------------------------------ entrenamiento
    @app.get("/api/brains")
    def brains(lengua: str = Depends(idioma)) -> Dict[str, Any]:
        """Los cerebros que se pueden usar: el original y los que haya en modelos/."""
        c = app.state.cerebro
        estado = localizar_estado(c.estado(), lengua) if c else {}
        return {"cerebros": cerebros_disponibles(app.state.entrenos.raiz, lengua),
                "activo": estado.get("cerebro", ORIGINAL),
                "calibracion": estado.get("calibracion"), "cambio": estado.get("cambio")}

    @app.post("/api/brain")
    def brain(p: PeticionCerebro, lengua: str = Depends(idioma)) -> Dict[str, Any]:
        c = cerebro_listo(lengua)
        try:
            raiz = app.state.entrenos.raiz
            elegido = buscar_cerebro(p.cerebro, raiz)
            if p.calibrado and not elegido["calibracion"]:
                raise HTTPException(400, t("api.sin_calibracion", lengua, cerebro=p.cerebro))
            c.cambiar(str(raiz / elegido["modelo"]) if elegido["modelo"] else None,
                      str(raiz / elegido["calibracion"]) if p.calibrado else None)
        except ValueError as exc:
            raise HTTPException(400, mensaje_de(exc, lengua)) from exc
        except RuntimeError as exc:
            raise HTTPException(409, mensaje_de(exc, lengua)) from exc
        return localizar_estado(c.estado(), lengua)

    @app.get("/api/training")
    def training() -> Dict[str, Any]:
        return app.state.entrenos.estado()

    @app.post("/api/training")
    def lanzar_entreno(orden: Orden, lengua: str = Depends(idioma)) -> Dict[str, Any]:
        try:
            return app.state.entrenos.lanzar(orden, lengua)
        except ValueError as exc:
            raise HTTPException(400, mensaje_de(exc, lengua)) from exc
        except RuntimeError as exc:
            raise HTTPException(409, mensaje_de(exc, lengua)) from exc

    @app.delete("/api/training")
    def cancelar_entreno() -> Dict[str, Any]:
        return app.state.entrenos.cancelar()

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(ESTATICOS / "index.html")

    app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")
    return app


app = crear_app()
