"""Tests de los textos en español e inglés: API, ejemplos traducidos, scripts y la web."""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import i18n
from app.entrenos import resumir
from app.main import cargar_ejemplos, crear_app, traduccion
from entrenamiento.progreso import Progreso

from tests.test_api import PREGUNTAS, CerebroFalso

RAIZ = Path(__file__).resolve().parent.parent
EN = {"Accept-Language": "en"}


# ------------------------------------------------------------------ elección de idioma
@pytest.mark.parametrize("cabecera, idioma", [
    (None, "es"),
    ("", "es"),
    ("es-ES,es;q=0.9", "es"),
    ("en-US,en;q=0.9,es;q=0.8", "en"),
    ("fr-FR,fr;q=0.9,es;q=0.8", "es"),     # el primero que hablamos
    ("fr-FR,fr;q=0.9", "en"),              # ninguno: inglés
    ("es;q=0.2,en;q=0.8", "en"),           # manda el peso, no el orden
    ("*", "es"),
])
def test_idioma_de_cabecera(cabecera, idioma):
    assert i18n.idioma_de_cabecera(cabecera) == idioma


@pytest.mark.parametrize("entorno, idioma", [
    ({"LAYA_IDIOMA": "en", "LANG": "es_ES.UTF-8"}, "en"),
    ({"LANG": "es_ES.UTF-8"}, "es"),
    ({"LANG": "en_GB.UTF-8"}, "en"),
    ({"LANG": "de_DE.UTF-8"}, "en"),
    ({"LC_ALL": "C", "LANG": "C.UTF-8"}, "es"),
])
def test_idioma_cli(monkeypatch, entorno, idioma):
    for v in ("LAYA_IDIOMA", "LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(v, raising=False)
    for k, v in entorno.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: (None, None))
    assert i18n.idioma_cli() == idioma


def test_todos_los_mensajes_en_los_dos_idiomas():
    for clave, textos in i18n.MENSAJES.items():
        assert set(textos) == set(i18n.IDIOMAS), clave
        # Los mismos parámetros en los dos idiomas.
        campos = [set(re.findall(r"\{(\w+)", textos[l])) for l in i18n.IDIOMAS]
        assert campos[0] == campos[1], clave


def test_errores_traducibles_siguen_siendo_los_de_siempre():
    exc = i18n.ErrorDeValor("entrenos.no_hay_cerebro", nombre="x")
    assert isinstance(exc, ValueError)
    assert str(exc) == "No hay ningún cerebro llamado 'x'"
    assert exc.en("en") == "There is no brain called 'x'"


# ------------------------------------------------------------------ API
@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("LAYA_MIS_PRUEBAS", str(tmp_path / "mis-pruebas"))
    return TestClient(crear_app(CerebroFalso()))


def test_errores_de_la_api_en_ingles(cliente):
    r = cliente.post("/api/predict", json={"state": "x", "questions": {}}, headers=EN)
    assert r.json()["detail"] == "At least one question is needed"
    r = cliente.post("/api/predict", json={"state": "x", "questions": {}})
    assert r.json()["detail"] == "Hace falta al menos una pregunta"

    preguntas = {"humano": {"type": "noul", "instructions": "Human?"}}
    r = cliente.post("/api/permute", json={"state": "x", "questions": preguntas, "question_id": "humano"},
                     headers=EN)
    assert r.json()["detail"] == "'humano' must be a choice question"

    r = cliente.delete("/api/custom/no-existe", headers=EN)
    assert r.status_code == 404 and r.json()["detail"] == "There is no test called 'no-existe'"


def test_errores_de_validacion_propios_traducidos(cliente):
    prueba = {"titulo": "x", "modo": "horda", "questions": PREGUNTAS}
    r = cliente.post("/api/custom", json=prueba, headers=EN)
    assert r.status_code == 422
    assert [e["msg"] for e in r.json()["detail"]] == ["a horde test needs at least one state in 'states'"]
    r = cliente.post("/api/custom", json=prueba)
    assert "una prueba de horda" in r.json()["detail"][0]["msg"]


def test_ejemplos_en_ingles(cliente):
    es = cliente.get("/api/examples").json()
    en = cliente.get("/api/examples", headers=EN).json()
    assert [e["id"] for e in es] == [e["id"] for e in en]
    assert es[0]["titulo"] == "El zombi del parking"
    assert en[0]["titulo"] == "The parking lot zombie"


def test_motivo_del_router_traducido():
    class CerebroConNota(CerebroFalso):
        def predecir(self, estado, preguntas, modelo=None):
            return {**super().predecir(estado, preguntas, modelo),
                    "routing": {"model": "multilingual",
                                "reason": i18n.Texto("api.no_descargado", previo="lang=en", defecto="multilingual")}}

    cliente = TestClient(crear_app(CerebroConNota()))
    r = cliente.post("/api/predict", json={"state": "x", "questions": PREGUNTAS}, headers=EN)
    assert r.json()["routing"]["reason"] == "lang=en (not downloaded: using multilingual)"


# ------------------------------------------------------------------ ejemplos traducidos
def _forma(ejemplo):
    """Lo que tiene que coincidir entre un ejemplo y su traducción: todo menos los textos."""
    def tipos(preguntas):
        return [(q["type"], len(q.get("criteria") or [])) for q in preguntas.values()]

    return {
        "modo": ejemplo["modo"],
        "variantes": [bool(v.get("questions")) for v in ejemplo.get("variantes", [])],
        "preguntas": tipos(ejemplo["questions"]),
        "estados": len(ejemplo.get("states") or []),
        "umbral": (ejemplo.get("umbral") or {}).get("min"),
    }


@pytest.mark.parametrize("fichero", sorted(p.stem for p in (RAIZ / "ejemplos").glob("*.json")))
def test_cada_ejemplo_tiene_traduccion_equivalente(fichero):
    with open(RAIZ / "ejemplos" / f"{fichero}.json", encoding="utf-8") as f:
        es = json.load(f)
    ruta = traduccion(RAIZ / "ejemplos" / f"{fichero}.json", "en")
    assert ruta, f"falta ejemplos/en/{fichero.split('-')[0]}-*.json"
    en = json.loads(ruta.read_text(encoding="utf-8"))
    assert _forma(es) == _forma(en)
    # Las referencias a preguntas apuntan a preguntas que existen en la traducción.
    if en.get("umbral"):
        assert en["umbral"]["question"] in en["questions"]
    if en.get("question_id"):
        assert en["question_id"] in en["questions"]


def test_traducciones_mismos_numeros():
    # Una traducción por original, con el mismo número delante.
    def numeros(carpeta):
        return sorted(p.name.split("-")[0] for p in carpeta.glob("*.json"))

    assert numeros(RAIZ / "ejemplos" / "en") == numeros(RAIZ / "ejemplos")


def test_cargar_ejemplos_por_idioma():
    assert {e["id"] for e in cargar_ejemplos("en")} == {e["id"] for e in cargar_ejemplos("es")}
    assert cargar_ejemplos("fr") == cargar_ejemplos("es")      # sin traducción: los originales


# ------------------------------------------------------------------ progreso de los scripts
def test_progreso_con_clave(tmp_path, monkeypatch):
    monkeypatch.setenv("LAYA_IDIOMA", "en")
    ruta = tmp_path / "p.jsonl"
    progreso = Progreso(ruta)
    progreso.fase("entrenando", epoca=1, epocas=3)
    progreso.avance("validacion_epoca", epoca=1)(4, 10)
    eventos = [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines()]
    r = resumir(eventos)
    assert r["fase"] == "training: epoch 1 of 3"
    assert r["fase_clave"] == {"clave": "entrenando", "params": {"epoca": 1, "epocas": 3}}
    assert r["avance"]["etapa"] == "epoch 1 validation" and r["avance"]["clave"] == "validacion_epoca"


# ------------------------------------------------------------------ web
def _claves_js(idioma):
    texto = (RAIZ / "static" / "i18n.js").read_text(encoding="utf-8")
    bloque = re.search(rf"\n  {idioma}: \{{(.*?)\n  \}},", texto, re.S).group(1)
    return set(re.findall(r'^\s+"([\w.]+)":', bloque, re.M))


def test_web_mismas_claves_en_los_dos_idiomas():
    assert _claves_js("es") == _claves_js("en")


def test_web_usa_claves_que_existen():
    claves = _claves_js("es")
    js = (RAIZ / "static" / "terminal.js").read_text(encoding="utf-8")
    html = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
    usadas = set(re.findall(r'\bt\("([\w.]+)"', js)) | set(re.findall(r'data-i18n="([\w.]+)"', html))
    usadas |= set(re.findall(r'data-i18n-attr="[\w-]+: ([\w.]+)"', html))
    assert usadas and not usadas - claves
    # Las fases y etapas de los scripts también tienen texto en la web.
    for clave in i18n.MENSAJES:
        if clave.startswith(("fase.", "etapa.")):
            assert clave in claves, clave
