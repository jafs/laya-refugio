# Shelter terminal

[Español](README.md) · **English**

Welcome to the power plant shelter. Here you can play with [Laya](https://huggingface.co/convaiinnovations/laya), a decision model. Just give it a situation and a handful of closed questions, and it will return an answer from your list along with its probability.

This code accompanies the article [Decision models: the brain of a zombie](https://jafs.github.io/articles/posts/20260926.html) (in Spanish). Every example takes place in a zombie apocalypse, where there is no way around deciding whether we open the north gate to let in the people seeking shelter, or keep it firmly shut.

## Requirements

I hope you have a few floppy disks at hand, because you need:

- Python 3.10 or later.
- About 3 GB of disk (torch and the multilingual checkpoint) and another 3 GB of free RAM.
- Optional NVIDIA GPU. Without one it works just the same, only slower (around half a second per decision).

## Installation

It doesn't matter what machine you have in the shelter: a Linux server, a macOS laptop or a desktop with Git Bash. On all of them just run:

```bash
./setup.sh                      # CPU build of torch
TORCH_VARIANT=cu126 ./setup.sh  # torch with CUDA (also cu130, cu132)
```

And if your shelter only has Windows? Nothing like opening PowerShell and typing:

```powershell
.\setup.ps1
$env:TORCH_VARIANT = "cu126"; .\setup.ps1
```

You can run the setup as many times as you like to switch from CPU to GPU or back.

## Usage

I guess you want some action by now. Type in the terminal:

```bash
./run.sh          # or .\run.ps1 in PowerShell
```

In a browser, go to <http://localhost:8000>. The terminal speaks Spanish and English: pick one with **ES** / **EN** in the header (the first time it follows your browser's language, then it remembers your choice). The built-in examples switch language with it; their translations live in `ejemplos/en/`, with English file names and the same leading number (`04-puerta-norte.json` → `en/04-north-gate.json`).

The first time, the multilingual checkpoint (about 650 MB) is downloaded to the Hugging Face cache. The terminal shows the progress meanwhile. Luckily, after that you can switch off the shelter's radio station, since it loads straight from the cache.

> **🗒️ Note in the cabin** \
> The model is downloaded to the standard Hugging Face cache (`~/.cache/huggingface`) or, if you have an `HF_HOME` environment variable, wherever it points. To free up space, delete the model from there.

The model version is pinned in `REVISION` (`app/cerebro.py`), the same one the examples were tested with. If your cache holds an older one, the right one is downloaded once and that's it.

## Free mode: your own tests

The article's examples are all very well, but the shelter is yours. With `+ newTest()` you start from scratch: write what is perceived, define your questions and press `evaluate()`. If you tick the **horde** box, the state becomes a list with one zombie per item.

When something is worth keeping, `save()` asks for a name and a description and stores it under **MY TESTS**. They show in amber with a dashed border, so they don't get mixed up with the built-in examples. You can also start from any example, change it to taste and use `saveAs()`: if the example had a threshold (like the north gate), your version keeps it.

They are saved as JSON in `mis-pruebas/`, which git ignores, so they never mix with the repository. The format is the same as `ejemplos/`: copy one of your tests there and it becomes another built-in example.

## Configuration

You can always customize things further by writing a .env with any of these variables:

| Variable | Default | What for |
| --- | --- | --- |
| `LAYA_CHECKPOINTS` | `multilingual` | Checkpoints to load, comma-separated: `multilingual`, `english`. With both, Laya's `Router` sends each text to the one that understands it best (the English one takes another 800 MB). |
| `LAYA_DEFAULT` | first in the list | Checkpoint for texts whose language is not recognized. |
| `LAYA_DEVICE` | `auto` | `auto` (CUDA or MPS if available, otherwise CPU), `cpu`, `cuda`, `cuda:1`... |
| `LAYA_PRECISION` | `auto` | `auto`, `fp16` or `fp32`. Laya uses fp16 on GPU, but on cards without tensor cores fp16 is several times slower than fp32; `auto` detects them and uses fp32. |
| `PORT` | `8000` | HTTP port. |
| `LAYA_IDIOMA` | system language | `es` or `en`: language of the scripts' messages (`setup`, `entrenamiento/`). The web has its own selector. |
| `LAYA_MIS_PRUEBAS` | `mis-pruebas` | Folder where free-mode tests are saved. |
| `LAYA_CALIBRACION` | — | Temperature JSON from `entrenamiento/calibrar.py`. See [entrenamiento/README.en.md](entrenamiento/README.en.md). |
| `LAYA_MODELO_MULTILINGUAL` | — | Folder with your own checkpoint (the one from `entrenamiento/lora.py`) instead of the Hugging Face one. Also `LAYA_MODELO_ENGLISH`. |

## API

Error messages and the built-in examples follow the request's `Accept-Language` header (`es` by default, `en` for any other language).

| Method | Path | What it does |
| --- | --- | --- |
| `GET` | `/api/status` | Brain status: `comprobando` (checking), `descargando` (downloading, with MB), `cargando` (loading), `listo` (ready) or `error`. |
| `GET` | `/api/examples` | The examples from `ejemplos/*.json` (or `ejemplos/en/` in English) followed by your own tests (with `"propio": true`). |
| `POST` | `/api/custom` | Saves a new test of your own: `titulo`, `resumen`, `modo` (`predict` or `horda`), `state` or `states` and `questions`. |
| `PUT` | `/api/custom/{id}` | Overwrites one of your tests. |
| `DELETE` | `/api/custom/{id}` | Deletes one of your tests. |
| `POST` | `/api/predict` | `{"state": ..., "questions": {...}}` → Laya's answer, the chosen checkpoint and `latency_ms`. |
| `POST` | `/api/horde` | `{"states": [...], "questions": {...}}` → the same questions for many states in batches, with the time compared against doing them one by one. |
| `GET` | `/api/brains` | Available brains (the original and those in `modelos/`) and which one is answering now. |
| `POST` | `/api/brain` | `{"cerebro": "lora-refugio", "calibrado": true}` → switches brains without restarting. |
| `GET` | `/api/training` | Status of the latest training job: phase, batches, loss curve, epochs, result and log. |
| `POST` | `/api/training` | Launches `calibrar`, `lora` or `evaluar` in a separate process. |
| `DELETE` | `/api/training` | Cancels the running training job. |
| `POST` | `/api/permute` | `{"state": ..., "questions": {...}, "question_id": "action"}` → repeats a `choice` question with the options in different orders to see whether the answer changes. Spoiler: sometimes it does. |

Question format:

```json
{
  "action": {"type": "choice", "instructions": "What does the zombie do?",
             "criteria": {"attack": "there is a living human very close", "wander": "there are no stimuli"}},
  "hunger": {"type": "score", "instructions": "How hungry is it?",
             "criteria": ["none", "some", "a lot"]},
  "human": {"type": "noul", "instructions": "Does it smell a living human?"}
}
```

## Layout

```text
app/cerebro.py   one-off download, background loading, Router, horde and shuffling
app/main.py      FastAPI: endpoints and static files
app/pruebas.py   free-mode tests (mis-pruebas/*.json)
app/i18n.py      Spanish and English texts for the API and the scripts
ejemplos/        shelter situations in JSON (and their translation in ejemplos/en/)
static/          the terminal (HTML + JS, no build step; texts in static/i18n.js)
app/entrenos.py  training jobs launched from the web, in separate processes
entrenamiento/   calibration and LoRA (see entrenamiento/README.en.md)
tests/           API tests with a fake brain (they don't load the model)
```

Tests:

```bash
.venv/bin/python -m pytest      # .venv\Scripts\python -m pytest on Windows
```

## License

[Apache 2.0](LICENSE), the same as Laya.
