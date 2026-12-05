# ÍNDICE DE MEMORIA — CreceTrader

Protocolo anti-pérdida de contexto. Hermes es el único que escribe estos archivos.

## Cómo recuperar (en 3 pasos)

1. `read_file` de `00_ESTADO.md` y `02_PENDIENTES.md` → estado real y qué sigue.
2. Si necesitás una decisión pasada → `01_DECISIONES.md`.
3. Si necesitás un número exacto → `04_NUMEROS.md`.
4. Si necesitás una conversación textual exacta → `session_search`:

```
session_search(
  query="<palabras clave>",
  session_id="local-337a3a967c76923daf810150298934942df2272d099ab20c0b8d3042e4a08d48",
  role_filter="user,assistant,tool",
  detail="full"
)
```

## Mapa

| Archivo | Qué contiene | Quién lo escribe |
|---|---|---|
| `00_ESTADO.md` | HEAD, suite, cartera, video, forward_n | `checkpoint.py` (automático) |
| `01_DECISIONES.md` | Qué se decidió y por qué | Hermes, a mano |
| `02_PENDIENTES.md` | Qué sigue, priorizado | Hermes, a mano |
| `03_HALLAZGOS.md` | Bugs ya corregidos (no repetir) | Hermes, a mano |
| `04_NUMEROS.md` | Métricas verificadas | Hermes, a mano |

## Regla de oro

- **`00_ESTADO.md` no se edita a mano**: se regenera con
  `python3 daily_pilot/scripts/checkpoint.py`.
- Al terminar **cada hito**, correr el checkpoint y actualizar
  los `.md` que cambiaron.
- Al iniciar sesión nueva: leer `00` + `02` **antes** de cualquier acción.
- Nunca fiarse de un número recordado: si está en duda, `session_search`.

## Session ID de esta conversación

`local-337a3a967c76923daf810150298934942df2272d099ab20c0b8d3042e4a08d48`
