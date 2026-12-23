# ¿Qwen3.6-35B-A3B acierta más si piensa? Prueba en un notebook con 4 GB de video

El mismo modelo en 4 bits (UD-Q4_K_M), en una GTX 1650 de 4 GB, con tres formas de responder. Medido el 22-12-2026, con el plan escrito antes en [PLAN.md](PLAN.md).

> **In English:** same local model, three ways of answering. On 20 competition maths problems from 2026, a thinking budget of 8,000 tokens did not beat no-thinking plus a Python tool (13/20 or 15/20 against 15/20, depending on the grading rule) and used 2.3 times the tokens. On 57 factual questions, thinking up to 2,048 tokens gave 38/57 against 30/57 (exact McNemar p = 0.039; p = 0.065 if one doubtful grade is changed). Small samples: treat this as a hint, not proof.

## Matemática: 20 problemas de SmallMath, 5 de cada nivel del 2 al 5

| Forma | Aciertos | IC 95 % | Tokens (media) |
|---|---|---|---|
| Sin pensar | 12/20 | 39 a 78 % | 4.261 |
| **Sin pensar, con Python** | **15/20** | 53 a 89 % | 3.572 |
| Pensando hasta 8.000 tokens, con Python | 13/20 (15/20 si se acepta el número sin `\boxed`) | 43 a 82 % (53 a 89 %) | 8.179 |

Ninguna diferencia es concluyente. Pensar llegó al tope en 14 de 20 problemas.

## Datos: 57 preguntas de PopQA

| Forma | Bien | IC 95 % | Mal | Tokens (mediana) |
|---|---|---|---|---|
| Sin pensar | 30/57 | 40 a 65 % | 25 | 64 |
| Sin pensar, anotando antes lo que recuerda | 35/57 | 48 a 73 % | 22 | 116 |
| **Pensando hasta 2.048 tokens** | **38/57** | 54 a 78 % | 19 | 714 |

Pensar ganó 10 preguntas y perdió 2 contra no pensar: +14 puntos [+4; +26], p = 0,039. Una pregunta dudosa la deja en p = 0,065.

## Límites

- Muestras chicas, una sola respuesta por forma, preguntas en inglés.
- Hay 5 problemas de cada nivel, por eso los porcentajes no son el puntaje de SmallMath.
- Las tres formas de la prueba de datos podían ejecutar programas, aislados y sin red.

## Repetirlo

Se necesita `llama-server`, el modelo y `bubblewrap`. Los enunciados no están aquí: los bajan los programas desde su origen.

```bash
mkdir -p datos res
python3 -I preparar.py datos
python3 -I preparar_hechos.py datos
export LLAMA_SERVER=/ruta/llama-server MODELO=/ruta/modelo.gguf
python3 examen.py 19:05      # no empieza nada nuevo después de esa hora
python3 hechos.py 19:55
python3 analizar.py && python3 analizar_hechos.py
```

`res/` trae nuestros resultados por pregunta. Para medir de nuevo, muévelos a otra carpeta. Las respuestas van como letras, sin la solución.

## Origen de las preguntas

- [MathArena/smallmath](https://huggingface.co/datasets/MathArena/smallmath), CC BY-NC-SA 4.0, de [MathArena](https://matharena.ai).
- [akariasai/PopQA](https://huggingface.co/datasets/akariasai/PopQA). Su página no declara licencia.

Qué dicen los papers sobre el tema: [PAPERS.md](PAPERS.md).
