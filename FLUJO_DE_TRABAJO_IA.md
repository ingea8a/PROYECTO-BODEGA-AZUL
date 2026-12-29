# FLUJO DE TRABAJO MULTI-IA — PROYECTO BODEGA AZUL

> Reglas para que dos o más IAs (Claude, Antigravity/Gemini u otra) y Alejandro trabajen al mismo tiempo sobre este repositorio sin pisarse.

---

## 1. Cómo conectar una IA nueva

Pegarle este mensaje al iniciar:

> *"Trabaja sobre el repositorio `https://github.com/ingea8a/PROYECTO-BODEGA-AZUL`. Lee primero `CONTEXTO_MAESTRO.md` y luego `FLUJO_DE_TRABAJO_IA.md`; sigue sus reglas. Tu frente de trabajo es: **[describir la tarea]**. Crea tu rama `tarea/[nombre-corto]` y entrega por Pull Request."*

Orden de lectura obligatorio para la IA:
1. `CONTEXTO_MAESTRO.md` — fuente única de verdad (cifras, coordenadas, reglas de gobernanza).
2. `FLUJO_DE_TRABAJO_IA.md` — este archivo.
3. Solo los archivos de su frente de trabajo (y `.agents/skills/` si toca el visor 3D).

---

## 2. Regla anticonflictos (obligatoria)

**Una tarea = una rama = un Pull Request. Nadie edita `main` directamente.**

```bash
# 1. Antes de empezar cualquier tarea: traer lo último de main
git checkout main
git pull origin main

# 2. Crear la rama del frente de trabajo
git checkout -b tarea/nombre-corto      # ej.: tarea/visor-escalera, tarea/presupuesto-opcion-3

# 3. Trabajar y guardar cambios
git add <archivos>
git commit -m "Descripción clara del cambio"

# 4. Antes de subir: volver a traer main por si la otra IA ya fusionó algo
git pull origin main
git push -u origin tarea/nombre-corto

# 5. Abrir Pull Request hacia main en GitHub; Alejandro revisa y fusiona
```

En PowerShell 5.1 (Windows) ejecutar los comandos uno por uno o separados con `;` (no `&&`).

### Reparto de frentes (para que dos IAs no toquen el mismo archivo)

| Frente | Carpeta / archivos | Nota |
|---|---|---|
| Visor CAD 3D | `01_Visor_CAD_3D/` (editar el script `scripts/*.py`, no el HTML a mano) | El HTML se regenera con el script |
| Presupuesto y EDT | `02_Presupuesto_y_EDT/` | Confirmar cifras con Alejandro antes de regenerar (regla de gobernanza) |
| Presentaciones | `03_Presentaciones_y_Dossier/` | |
| Ingeniería y montaje | `04_Ingenieria_Planos_y_Montaje/` | |
| Cotizaciones y fotos | `05_Cotizaciones_Renders_y_Fotos/` | Solo agregar archivos, no reemplazar |
| App Web San Isidro | `06_App_Web_Traslado_San_Isidro/` | |
| Archivos compartidos | `CONTEXTO_MAESTRO.md`, `index.html`, `README.md` | **Un solo dueño a la vez**: cambios pequeños y en PR aparte |

- Si dos frentes necesitan el mismo archivo, se hacen uno después del otro (el segundo hace `git pull origin main` cuando el primero ya esté fusionado).
- Si aparece un conflicto al hacer `git pull`, la IA no lo resuelve a ciegas: se detiene, lista los archivos en conflicto y avisa a Alejandro.
- Todo HTML nuevo se agrega también como enlace en `index.html` (portal), en la misma rama.
- Al cerrar una tarea que cambie cifras, coordenadas o decisiones, actualizar `CONTEXTO_MAESTRO.md` en ese mismo PR.

---

### Sesiones cortas y cierre (29-dic-2026)

- Cada hilo o sesión se cierra apenas termina su trabajo. Si a los 2 o 3 días no ha terminado, se anota el cierre (hecho, pendiente, siguiente paso y archivos) en `CONTEXTO_MAESTRO.md`, sección 7, y se retoma en uno nuevo que lo lee.
- Modelo según el nivel: ligero para leer o revisar, medio por defecto, fuerte solo para lo nuevo y difícil. La tabla completa vive en `AI-Factory-A8a` (`02-CEREBRO/equipo-ia/capacidades.md`).

---

## 3. Ver todos los HTML en línea (GitHub Pages)

- **Portal:** `https://ingea8a.github.io/PROYECTO-BODEGA-AZUL/` (abre `index.html`, que enlaza los visores 3D, planos, EDT y presentaciones).
- **Activación (una sola vez, la hace el dueño del repo):** GitHub → *Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main` / `/ (root)` → Save*. En 1–2 minutos queda en línea.
- El archivo `.nojekyll` en la raíz hace que GitHub publique los archivos tal cual, sin procesarlos.
- Cada fusión a `main` actualiza el sitio sola en 1–2 minutos.
- **Importante:** GitHub Pages desde un repositorio privado requiere plan GitHub Pro o superior, y el sitio publicado es visible para cualquiera que tenga el enlace (incluye presupuestos y cotizaciones). Sin Pages, los HTML se ven abriendo `index.html` en local después de `git pull origin main`.
