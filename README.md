# PROYECTO BODEGA AZUL — Traslado y Modernización Planta NOVAMIX

Librería y repositorio centralizado de ingeniería, presupuestos, planos, cotizaciones y visor CAD 3D interactivo para el proyecto de traslado de la planta de **NOVAMIX Animal Nutrition S.A.S.** (`NIT 901074872`) desde **Bodega San Isidro** hacia **Bodega Parcelas de Cota (Bodega Azul)**.

> **Portal en línea (todos los HTML y visores 3D):** https://ingea8a.github.io/PROYECTO-BODEGA-AZUL/

> **Para otras sesiones de IA / Antigravity:** Lee primero [`CONTEXTO_MAESTRO.md`](./CONTEXTO_MAESTRO.md) antes de modificar planos, costos o el visor 3D. Contiene todas las especificaciones técnicas, cifras conciliadas y convenciones del proyecto.

---

## Estructura de la Librería

| Carpeta | Contenido |
|---|---|
| [`01_Visor_CAD_3D/`](./01_Visor_CAD_3D/) | Visores interactivos 3D offline (`Visor_CAD_3D_ENESVAL_NOVAMIX.html` y `Visor_CAD_3D_Montaje_EDT_NOVAMIX.html`), scripts generadores portables (`scripts/build_faithful_cad.py`, `scripts/build_edt_cad.py`) y capturas de verificación WebGL. |
| [`index.html`](./index.html) | Portal web unificado con acceso directo a todos los visores 3D, planos HTML, presupuesto/EDT y presentaciones (compatible con GitHub Pages y servidor local). |
| [`presentacion_ceo.html`](./presentacion_ceo.html) | Presentación ejecutiva estilo claro Google/iOS con contornos definidos: inicio corto, comparativo Pesa Pack vs ENESVAL (fotos, renders y PDFs), calculadora en vivo, video 3D del bypass, letra ajustable (`A−`/`A+`), edición directa y selector 1-clic al Visor CAD 3D de ambos proveedores. |
| [`02_Presupuesto_y_EDT/`](./02_Presupuesto_y_EDT/) | EDT y Presupuesto Maestro conciliado en PDF, HTML y CSV (Excel). |
| [`03_Presentaciones_y_Dossier/`](./03_Presentaciones_y_Dossier/) | Presentación Ejecutiva Sencilla, Dossier Maestro Conciliado (13 láminas), Lámina Render ENESVAL y guiones de envío. |
| [`04_Ingenieria_Planos_y_Montaje/`](./04_Ingenieria_Planos_y_Montaje/) | Plan maestro de desmonte y 17 pasos de montaje, memoria de cálculo de cables y redes, oficinas 2do piso, sistema de aceite, Big Bags y láminas PNG. |
| [`05_Cotizaciones_Renders_y_Fotos/`](./05_Cotizaciones_Renders_y_Fotos/) | Cotización Tecnisol (`$27,7M`), Oferta ENESVAL (`3322026`), renders conceptuales y fotos reales de la planta actual en San Isidro. |
| [`06_App_Web_Traslado_San_Isidro/`](./06_App_Web_Traslado_San_Isidro/) | Web App en Google Apps Script (`Codigo.gs`, `Index.html`, `.clasp.json`, `.webapp-deploy-id`) migrada desde `AI-Factory-A8a` con despliegue automático en [`.github/workflows/deploy-apps-script.yml`](./.github/workflows/deploy-apps-script.yml). |

---

## Uso Rápido

### 1. Abrir el Visor CAD 3D (100% offline)
Abre directamente en Chrome o Edge:
```text
01_Visor_CAD_3D/Visor_CAD_3D_ENESVAL_NOVAMIX.html
```
No requiere conexión a internet ni servidor local (Three.js r128 y OrbitControls están embebidos).

### 2. Regenerar el Visor CAD 3D tras editarlo
```powershell
python 01_Visor_CAD_3D/scripts/build_faithful_cad.py
```
El script actualiza `01_Visor_CAD_3D/Visor_CAD_3D_ENESVAL_NOVAMIX.html`, genera capturas de verificación en `01_Visor_CAD_3D/capturas_verificacion/` (si Chrome está instalado) y sincroniza automáticamente la copia en Google Drive si la carpeta está montada.

### 3. Iniciar una nueva sesión de trabajo con esta librería
Abre esta carpeta (`PROYECTO BODEGA AZUL`) como workspace en Antigravity o indica en tu prompt a cualquier otra IA:
> *"Clona o lee `https://github.com/ingea8a/PROYECTO-BODEGA-AZUL`, revisa primero `CONTEXTO_MAESTRO.md` y luego `FLUJO_DE_TRABAJO_IA.md`, y con base en esa información ayúdame con..."*

### 4. Trabajo en paralelo con varias IAs y revisión de HTMLs
Reglas completas en [`FLUJO_DE_TRABAJO_IA.md`](./FLUJO_DE_TRABAJO_IA.md).
- **Sincronización segura:** Antes de editar, ejecutar `git pull origin main`. Si dos IAs van a trabajar al mismo tiempo sobre archivos distintos, cada una puede crear una rama (`git checkout -b tarea/nombre`) y luego fusionar a `main` mediante Pull Request.
- **Revisión directa de todos los HTML:** Abre [`index.html`](./index.html) o directamente [`presentacion_ceo.html`](./presentacion_ceo.html) en local, o activa **GitHub Pages** en *Settings → Pages → Branch: `main` / `/ (root)`* para usar la presentación en línea en `https://ingea8a.github.io/PROYECTO-BODEGA-AZUL/presentacion_ceo.html`.
