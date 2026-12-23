# Plan escrito antes de medir (22-12-2026, 15:32)

- **Pregunta:** ¿el mismo Qwen acierta más si piensa y además puede ejecutar programas, que como quedó instalado hoy (no piensa, puede ejecutar programas)?
- **Problemas:** SmallMath de MathArena, competencias de 2026, respuesta entera. Muestra al azar (semilla 20261222) de los niveles 2, 3, 4 y 5, un problema de cada nivel por vuelta. Se dejaron fuera el 1 (muy fácil) y el 6 (casi no separa métodos).
- **Formas:** `directo`, `python`, `piensa_python` (hasta 8.000 tokens de pensamiento por problema). Una respuesta por forma, semilla 1.
- **Por qué 8.000:** en los resultados publicados de Qwen4 en estos problemas, subir de 8.000 a 12.000 no agregaba aciertos (67,5 % en ambos).
- **Comparación principal:** `piensa_python` contra `python`, problema por problema, prueba exacta de McNemar. Las demás comparaciones son secundarias y se corrigen con Holm.
- **Reglas de escalar, fijadas antes:** R1 = pensar solo si `directo` y `python` no coinciden o falta una respuesta. R2 = pensar solo si `python` no ejecutó ningún programa, no dio respuesta o quedó cortado.
- **Cambio después del ensayo y antes de medir (15:38):** `directo` y `python` pueden escribir hasta 8.192 tokens, igual que `qwen-preguntar`; con 3.000 quedaban en desventaja (en el ensayo se cortaron los dos en el problema de nivel 6).
- **Término:** a las 19:50 no empieza nada nuevo, para terminar a las 20:00. Solo cuentan los problemas con las tres formas terminadas. No se mira el resultado para decidir cuándo parar.

## Agregado a las 16:01, sin haber mirado aciertos (iban 2 problemas completos)

- **Horario:** matemática deja de empezar problemas a las 19:05. Después corre la prueba de datos hasta las 19:55. Motivo: la búsqueda de papers mostró que nadie ha probado si pensar ayuda a este modelo a recordar datos, y es donde más falla.
- **Tamaño esperado en matemática:** unos 30 problemas, no 70: gasta cerca de 12.000 tokens por problema, sumando las tres formas. Con ese tamaño solo se ve con claridad una diferencia grande.
- **Preguntas de datos:** 120 al azar de PopQA (semilla 20261222), temas con 5.000 visitas o más, relaciones con respuesta clara. En inglés.
- **Formas:** `rapido` (como hoy), `lista` (sin pensar, anota primero lo que recuerda), `piensa` (hasta 2.048 tokens). Las tres pueden decir «no sé».
- **Comparación principal de datos:** aciertos de `piensa` contra `rapido`, McNemar exacta. Aparte se cuentan los errores afirmados y los «no sé». `lista` contra `rapido` es secundaria. No se mezcla con la prueba de matemática.

## Después de medir (22-12-2026, 20:13)

- **Alcanzó para menos de lo esperado:** 20 problemas completos de matemática (5 por nivel) y 57 preguntas de datos. Una fila de cada prueba quedó incompleta y no cuenta. No hubo errores del servidor.
- **Falla del corrector:** exigía `\boxed{}`. Dos respuestas finales de `piensa_python` eran solo el número correcto («40» y «1012») y quedaron como malas. Ninguna otra respuesta de ninguna forma estaba en ese caso. Se informan las dos cuentas: la regla escrita antes (13 de 20) y la que acepta el número solo (15 de 20, `analizar.py --numero-solo`).
- **Pregunta de datos dudosa:** `rapido` respondió «Empress Dugu» donde se aceptaba «Empress Dugu Qieluo», y quedó como mala. Si se da por buena, la comparación principal pasa de 10 a 2 (p = 0,039) a 9 a 2 (p = 0,065).
- **Cambio en `examen.py` después de medir:** la ruta del motor, la del modelo y la pausa se pueden indicar con variables. Lo que se le pide a Qwen no cambió.
