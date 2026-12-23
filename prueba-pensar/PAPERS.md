# Qué dicen los papers sobre hacer acertar más a un modelo local (22-12-2026)

Tres búsquedas y una revisión en contra: 36 hallazgos, 24 confirmados y 12 exagerados. Aquí van con la corrección aplicada. Ninguno midió Qwen3.6-35B-A3B en 4 bits con estas técnicas, así que sirven para elegir qué probar, no como resultado para este PC.

## Vale la pena probar

| Idea | Qué midieron | Límite | Fuente |
|---|---|---|---|
| Pensar solo si dos respuestas rápidas no coinciden | Qwen3-8B, MATH-500: 76,6 % sin pensar, 85,6 % pensando siempre, 88,2 % con la regla | Solo Qwen3 densos. No sirve en alternativas. De 59 errores, 36 fueron coincidencias en una respuesta mala. Tokens totales: −35 % en MATH-500, −9 % en olimpiadas | [DART, EMNLP 2026](https://aclanthology.org/2026.findings-emnlp.1347.pdf) |
| Resolver en palabras y con un programa, y confiar si coinciden | Qwen3-Coder-30B: 85,6 % en palabras, 83,6 % con programa, 88,4 % con la regla | En MATH empata con votar 40 veces. No probaron mandar los desacuerdos a pensar | [ACL 2026](https://aclanthology.org/2026.findings-acl.1642.pdf) |
| Pensar para recordar datos | Mejora en Gemini 2.5 y Qwen3-32B | La medida principal es acertar en alguno de varios intentos | [arXiv 2603.09906](https://arxiv.org/abs/2603.09906) |
| Lo contrario: pensar vuelve más cauto, no más sabio | Qwen3-8B en SimpleQA: aciertos de 3,8 a 3,3 %, errores de 77,1 a 30,0 % | En modelos más grandes sí subieron los aciertos | [arXiv 2509.06861](https://arxiv.org/abs/2509.06861) |
| Buscar en Wikipedia | SimpleQA de 10,5 a 29,6 % en un Qwen de 32B | Un corpus equivocado empeora: SciQ de 70,5 a 62,1 %. Usarlo solo en preguntas de datos | [ACL 2026](https://aclanthology.org/2026.findings-acl.849.pdf) |

## Advertencias

- **Una herramienta puede empeorar lo que ya se sabía.** Con pistas engañosas puestas a propósito, los modelos cambian respuestas correctas ([arXiv 2508.15754](https://arxiv.org/abs/2508.15754)).
- **Qwen3.6-35B-A3B casi nunca avisa cuando le piden demostrar algo falso:** 3,4 % en BrokenArXiv ([MathArena](https://matharena.ai/models/qwen_qwen3_6_35b)).
- **El «96 % en SimpleQA con búsqueda web» no es confiable:** el mismo modelo corrigió sus respuestas ([datos](https://huggingface.co/datasets/local-deep-research/ldr-benchmarks)).
- **Los 4 bits no son el freno.** En Qwen3-30B-A3B-Thinking, 74,1 a 77,3 % en 4 bits contra 74,8 % en 16 bits; en 3 bits baja a 64,4–74,7 % ([arXiv 2606.25519](https://arxiv.org/abs/2606.25519)). No probaron el formato GGUF.

## Descartado para este PC

- **Votar entre muchas respuestas:** cuesta unas 8 veces el cómputo ([arXiv 2606.06915](https://arxiv.org/html/2606.06915)).
- **Que el modelo decida cuánto pensar:** en los modelos de tamaño parecido pierde entre 3,5 y 5,2 puntos contra pensar siempre ([arXiv 2605.28398](https://arxiv.org/abs/2605.28398)).
- **optillm:** la técnica que mejora matemática (CePO) no figura entre las que admite con llama.cpp ([repositorio](https://github.com/algorithmicsuperintelligence/optillm)).
- **Cambiar a otro modelo chico por los datos:** todos quedan entre 15 y 23 % en el mismo examen de datos ([Artificial Analysis](https://artificialanalysis.ai/leaderboards/models)).

## Pruebas públicas útiles

- [SmallMath](https://huggingface.co/datasets/MathArena/smallmath): 600 problemas de 2026, respuesta entera, CC BY-NC-SA 4.0. **La que se usa aquí.**
- [PopQA](https://huggingface.co/datasets/akariasai/PopQA): preguntas de datos con respuestas aceptadas. **La que se usa aquí.**
- [Reasoning Gym](https://github.com/open-thought/reasoning-gym): genera problemas nuevos con corrector, Apache 2.0.
- [PolyMath](https://github.com/QwenLM/PolyMath): 500 problemas en español, en 4 niveles.
- [AIME 2026](https://huggingface.co/datasets/MathArena/aime_2026): solo como control, el modelo ya está cerca del techo.
