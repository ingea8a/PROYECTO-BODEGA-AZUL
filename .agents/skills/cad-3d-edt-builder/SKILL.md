---
name: cad-3d-edt-builder
description: >-
  Diseña y construye visores CAD 3D interactivos en HTML (100% offline con Three.js)
  basados en una EDT y presupuesto maestro de montaje industrial, con simulador de
  secuencia constructiva por etapas y comparativo de opciones presupuestales.
  Activar cuando el usuario pida crear o actualizar un visor CAD 3D HTML vinculado a
  la EDT, al montaje de planta o a opciones de presupuesto, presentando siempre un
  Plan de Construcción para visto bueno antes de generar código.
---

# CAD 3D EDT Builder — Visor de Montaje Industrial basado en EDT

Esta habilidad estandariza la creación y actualización de visores **CAD 3D HTML 100% offline** (Three.js + OrbitControls embebidos) vinculados directamente a la **EDT (Estructura de Desglose de Trabajo)** y al presupuesto maestro de un proyecto de montaje industrial.

## Regla de Gobernanza (Obligatoria)

> **NUNCA generar ni sobreescribir el visor HTML sin antes presentar al usuario el Plan de Construcción y recibir su visto bueno explícito.**

## Procedimiento Paso a Paso

### Paso 1 — Auditoría de Fuentes de Verdad
Antes de proponer el plan, leer:
1. `CONTEXTO_MAESTRO.md` (dimensiones de bodega, coordenadas clave, reglas de ingeniería y cifras conciliadas).
2. El archivo CSV maestro de la EDT (ej. `02_Presupuesto_y_EDT/EDT_y_Presupuesto_Maestro_NOVAMIX.csv`).
3. El visor CAD 3D base y su script generador (ej. `01_Visor_CAD_3D/scripts/build_faithful_cad.py` y `01_Visor_CAD_3D/Visor_CAD_3D_ENESVAL_NOVAMIX.html`) para preservar escala 1:1, estética, materiales y librerías Three.js/OrbitControls embebidas.

### Paso 2 — Presentar Plan de Construcción (Esperar Visto Bueno)
Presentar al usuario un plan estructurado que incluya:
- **Entregables exactos:** ruta del script Python generador (`scripts/build_edt_cad.py`), ruta del HTML offline de salida y carpeta de capturas de verificación.
- **Opciones presupuestales comparables** extraídas del CSV (Base, IVA, Total c/IVA y opcionales).
- **Mapeo 1 a 1 de cada capítulo/ítem de la EDT a objetos 3D** en la bodega destino.
- **Etapas de la secuencia constructiva (Timeline EDT)** desde bodega vacía hasta planta operando.
- **Interactividad:** clic en fila de la EDT → zoom de cámara + ficha técnica/costo en inspector; paneles completamente minimizables (`Vista Limpia`).

Esperar confirmación del usuario antes de continuar al Paso 3.

### Paso 3 — Construcción mediante Script Python Portable
Crear o actualizar un script generador en `01_Visor_CAD_3D/scripts/build_edt_cad.py` que:
1. **Lea dinámicamente** el CSV de la EDT (`;` como separador, UTF-8) para que cualquier ajuste de precios o ítems se refleje al regenerar sin editar manualmente el HTML.
2. **Extraiga Three.js y OrbitControls** del visor base existente para mantener el HTML resultante **100% offline** (sin CDNs externos).
3. **Agrupe la geometría 3D por ítem EDT y etapa constructiva** (`edtGroups['3.1']`, `edtGroups['1.2']`, etc.) respetando la escala real 1:1 y las coordenadas verificadas en `CONTEXTO_MAESTRO.md`.
4. **Incluya:**
   - Barra superior minimizable con selector de opciones EDT, vistas rápidas de cámara y botón `🖥️ Vista Limpia`.
   - Barra inferior de **Secuencia de Montaje (Timeline EDT)** con `▶️ Play/Pausa`, `⏮ Anterior`, `⏭ Siguiente`, deslizador de etapas y medidor de inversión acumulada.
   - Panel izquierdo minimizable con capas separadas (`Techo y Cerchas` apagado por defecto, `Conexiones y Puente Aéreo` encendido) e Inspector técnico-económico.
   - Panel derecho minimizable con la tabla completa de la EDT filtrada por la opción activa, totales conciliados (incluyendo rubros de origen como `EDT 2.0`) y clic para enfocar cada rubro en 3D.

### Paso 4 — Generación y Verificación Visual WebGL
1. Ejecutar el script generador en PowerShell:
   ```powershell
   python 01_Visor_CAD_3D/scripts/build_edt_cad.py
   ```
2. Verificar visualmente el HTML generado usando Chrome Headless con WebGL (guardar capturas en `01_Visor_CAD_3D/capturas_verificacion/`):
   ```powershell
   & "C:\Program Files\Google\Chrome\Application\chrome.exe" --headless=new --enable-webgl --use-gl=angle --use-angle=swiftshader --window-size=1520,880 --virtual-time-budget=3000 --screenshot="<ruta_png>" "file:///<ruta_html>"
   ```
3. Inspeccionar las capturas resultantes (vista completa y vista limpia o etapa intermedia) confirmando:
   - Renderizado WebGL sin errores ni pantalla negra.
   - Sin superposición de paneles ni etiquetas desbordadas.
   - Coherencia espacial de los elementos respecto a `CONTEXTO_MAESTRO.md`.
4. Entregar al usuario el enlace directo al HTML, al script generador y a las capturas verificadas.
