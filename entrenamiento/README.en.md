# Training the shelter's brain

[Español](README.md) · **English**

Laya comes out of the factory as a base model to be specialized. Here are two ways to do it, from lighter to heavier:

1. **Calibrate.** Doesn't touch the model: it tunes the temperatures Laya uses to turn its scores into probabilities. The answers stay the same, but 90% comes to mean "right nine times out of ten". Runs fine on CPU, in a few minutes.
2. **LoRA.** Freezes the model and trains some small matrices alongside its linear layers (about 3 million parameters out of 322). This one does change the answers. It fits on a modest GPU (a 6 GB GTX 1660) and, with patience, on CPU.

## From the web terminal

Everything below can also be done from the terminal: in the menu, `> train()`. There you pick the brain that answers (the original or any of `modelos/`, calibrated or not) without restarting the server, and launch `calibrate()`, `trainLoRA()` and `evaluate()` while watching the progress: batches, loss curve, per-epoch validation and, at the end, the result tables.

Each job runs in its own process (if it runs out of memory, the terminal stays alive) and leaves its trail in `entrenos/`: the order, the events (`progreso.jsonl`) and the script's output. Only one job at a time. Mind the GPU memory: the server keeps its brain loaded while training, and on a 6 GB card both fit, but with little headroom.

The script's output (the "log" panel) is written in the language the terminal had when the job was launched. Phases and tables are shown in the current language.

## Data

```bash
python -m entrenamiento.generar_datos
```

It writes to `entrenamiento/datos/` situations from the parking lot zombie and the north gate, labelled by rules. The data is in Spanish (the multilingual checkpoint handles both languages):

| File | What for | Phrases |
| --- | --- | --- |
| `entrenamiento.jsonl` | train the LoRA (800) | half A |
| `validacion.jsonl` | pick the LoRA's best epoch (300) | half A |
| `calibracion.jsonl` | tune temperatures (300) | half B, never seen in training |
| `prueba.jsonl` | measure (300), situations different from calibration | half B |
| `articulo.jsonl` | the variants of the article's examples, labelled by hand | the article's |

Calibrating with the training phrases is a mistake: the LoRA gets nearly all of them right and calibration concludes it can be even more confident, exactly the opposite of what then happens with new phrases.

Each line is a situation with its questions (the same as in `ejemplos/`) and the correct answers:

```json
{"state": {...}, "questions": {...}, "respuestas": {"accion": "atacar", "hambre": 2, "humano_cerca": true}}
```

`choice` is labelled with the option's name, `score` with the level and `noul` with `true`/`false`. You can add your own situations in the same format.

## 1. Calibrate

```bash
python -m entrenamiento.calibrar                     # CPU; --dispositivo cuda if you like
python -m entrenamiento.evaluar --calibracion calibracion/multilingual.json
LAYA_CALIBRACION=calibracion/multilingual.json ./run.sh
```

The ECE (the gap between how sure it claims to be and how often it is right) should drop. Accuracy does not change.

## 2. LoRA

```bash
python -m entrenamiento.lora                         # GPU if available
python -m entrenamiento.calibrar --modelo modelos/lora-refugio
python -m entrenamiento.evaluar --modelo modelos/lora-refugio --calibracion calibracion/lora-refugio.json
LAYA_MODELO_MULTILINGUAL=modelos/lora-refugio LAYA_CALIBRACION=calibracion/lora-refugio.json ./run.sh
```

Useful options: `--max-casos 40 --epocas 1` for a quick dry run, `--dispositivo cpu`, `--rango 16`, `--checkpointing` if memory is short and `--sin-barajar` to compare with what happens when options are not shuffled.

While training, the options of every `choice` are shuffled to fight order bias. `evaluar.py` measures how many answers change when the order is reversed.

`modelos/lora-refugio/` ends up with a complete Laya checkpoint (loaded with `laya.Agent("modelos/lora-refugio")`), the standalone adapter (`lora.safetensors`, a few MB) and `lora.json` with the configuration and history. LoRA layers are stored in fp32 so that rounding to fp16 doesn't eat the adjustment.

The scripts print in Spanish or English depending on `LAYA_IDIOMA` or, if unset, the system language (`LANG`).

## Caveats

- The data is synthetic: if the LoRA scores 99%, what it has learned are my rules, not the apocalypse. The test set uses other phrases so that at least it's not pure memory.
- `comun.py` uses private methods of `laya.Agent` (`_encode_state` and friends), tested with laya 0.3.20.
