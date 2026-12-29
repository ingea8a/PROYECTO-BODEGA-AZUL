# CONTEXTO MAESTRO — PROYECTO BODEGA AZUL (NOVAMIX)

> **Propósito de este documento:** Servir como fuente única de verdad (Single Source of Truth) para cualquier nueva sesión de trabajo o agente que retome el proyecto de traslado de planta.

---

## 1. Datos Generales del Proyecto

- **Empresa:** NOVAMIX Animal Nutrition S.A.S. (`NIT 901074872`)
- **Responsable de Ingeniería:** Ing. Edgar Alejandro Ochoa Plata (`edochoa@ovosanti.com`)
- **Origen:** Bodega San Isidro (requiere adecuación y entrega formal — `EDT 2.0`)
- **Destino:** Bodega Parcelas de Cota ("Bodega Azul")
- **Dimensiones de la Bodega Destino:**
  - Largo (`X`): `30,00 m`
  - Ancho (`Z`): `10,00 m`
  - Altura útil a muro / cercha (`Y`): `7,40 m` / `7,35 m`
  - Portón principal de acceso: Fachada Oeste (`X = 0,00 m`)

---

## 2. Presupuesto Maestro Conciliado (COP) — Actualizado (6 Opciones Reales)

Todas las opciones incluyen de forma obligatoria:
- **`EDT 2.0 Entrega Bodega San Isidro`:** **`$10.700.000` Base** (`$3,0M` arreglo/resane epóxico piso, `$0,4M` tapar huecos tuberías, `$3,8M` reparación y pintura oficinas, `$3,5M` limpieza industrial 1 sem / 8 personas + insumos).
- **`EDT 1.7 / 1.8 Traslados y Grúas`:** **`$9.750.000` Base** (`$5,0M` montacargas eléctrico, `$0,5M` grúa planta eléctrica, `$1,0M` 2 viajes camión oficinas, `$3,25M` 5 viajes camión maquinaria/estructura).
- **`EDT 1.6 Instalación del Mueble`:** **`$5.000.000` Base** (materiales, pintura, soldadura y adecuación).
- **`EDT 6.1 Cableado de Sensores (Gabriel Rendón)`:** **`$2.000.000` Base**.
- **`EDT 1.5 Overhaul máquinas`:** **`$2.000.000` Base** | **`EDT 1.2 17 Racks`:** **`$7.000.000` Base** | **`EDT 1.3 + 4.1 Redes`:** **`$7.000.000` Base** (0% IVA).

| Opción | Descripción resumida | Total Base (COP) | Total c/IVA (COP) |
|---|---|---:|---:|
| **Opción 1** | Traslado Tal Cual (sin cortar ni agregar bypass; `$89,8M` sin acabados Cota) | **`$99.480.000`** | **`$116.904.900`** |
| **Opción 2** | Solo 1 Tolva + Ensacadora (mueble cortado `+$1,22M`) | **`$100.700.000`** | **`$118.356.700`** |
| **Opción 3 ★** | 2 Tolvas + **Sinfín Traspaso Automático Línea A → Línea B** Inox 304 *(`$111,98M` Carbono; ahorra `$14M` y 0 paradas en Fase 2)* | **`$116.480.000`** | **`$137.134.900`** |
| **Opción 4** | Big Bag Nacional **Pesa Pack** (Inox 304) + Planta Completa *(`$403,78M` Carbono; solo Big Bag `Op4_SoloBB`: `$379,80M` Base)* | **`$411.780.000`** | **`$488.541.900`** |
| **Opción 5** | Big Bag Español **ENESVAL** (`48.000 € EXW +35%` ≈ `$298,1M`) + Cota (`$119,3M`) | **`~$417.360.000`** | *+ IVA nac. import.* |
| **Opción 6** | **Línea A Completa Full Español ENESVAL** (`544.800 € EXW +7%` ≈ `$2.681,5M`) + Cota (`$87,3M`) | **`~$2.768.805.600`** | *+ IVA nac. import.* |

> **Nota histórica:** Las antiguas opciones `Op 4B* ($37,8M)`, `Op 4A ($70M)` y `Op 5A` (doble boca no viable) fueron **eliminadas definitivamente** del CSV maestro, el visor CAD y la presentación ejecutiva.

> **Regla de gobernanza:** Antes de regenerar los entregables de presupuesto/EDT (`02_Presupuesto_y_EDT/`) por cualquier cambio de alcance o precio, presentar el cálculo actualizado y confirmar con el usuario.

---

## 3. Comparativo Tecnológico y Costos Puestos en Planta (Landed Cost)

Tasa de referencia utilizada para análisis europeo: **`1 € = $4.600 COP`**.
Costos de importación desde Europa estimados por el usuario:
- **Volumen grande (línea completa):** `~7%` sobre valor EXW.
- **Volumen pequeño (equipo puntual):** `~35%` sobre valor EXW.

| Propuesta / Proveedor | Alcance | Precio Base / EXW | Factor Importación | Costo Estimado Puesto en Planta (COP) |
|---|---|---:|---:|---:|
| **Pesa Pack — Inox 304** | Sistema Big Bag + Ensaque en Acero Inoxidable 304 | `$292,5M` COP | Nacional | **`$292,5M`** Base |
| **Pesa Pack — Acero al Carbono** | Misma propuesta en Acero al Carbono (reducción `~$8M`) | `$284,5M` COP | Nacional | **`$284,5M`** Base |
| **ENESVAL (España, Oferta `3322026`) — Solo Big Bag** | Estación de llenado de Big Bag | `48.000 €` EXW | `+35%` (vol. pequeño) | **`~$298,1M`** COP |
| **ENESVAL (España, Oferta `3322026`) — Línea Completa** | Ensacadora + Big Bag + Paletizador + Enfardadora | `544.800 €` EXW | `+7%` (vol. grande) | **`~$2.681,5M`** COP |
| **Tecnisol (Soporte)** | Ensacadora semiautomática | `$27,7M` COP | Nacional | **`$27,7M`** Base |

---

## 4. Arquitectura y Especificaciones del Visor CAD 3D (v5)

Archivo principal: [`01_Visor_CAD_3D/Visor_CAD_3D_ENESVAL_NOVAMIX.html`](./01_Visor_CAD_3D/Visor_CAD_3D_ENESVAL_NOVAMIX.html)  
Script generador: [`01_Visor_CAD_3D/scripts/build_faithful_cad.py`](./01_Visor_CAD_3D/scripts/build_faithful_cad.py)

### Modos de Propuesta Comparables en el Visor
1. **`1. Proyecto NOVAMIX (Pesa Pack)`**
2. **`2. Solo Big Bag ENESVAL`**
3. **`3. Todo ENESVAL`**

### Decisiones de Layout y Coordenadas Clave (`X`: 0→30m, `Z`: 0→10m, `Y`: altura)
- **Mueble de Producción (Plataforma 2do Piso a `Y = +4,44 m`):**
  - **Estructura de 4 Columnas Reales:** Solo 4 columnas estructurales (con pies de amigo diagonales para los voladizos): en el costado izquierdo/Norte (`Z = 3,99 m`) van pegadas al borde, y en el costado derecho/Sur (`Z = 9,15 m`) van **60 cm hacia adentro** respecto al borde de la plataforma (`Z = 9,75 m`).
  - **Mezcladora 1.600 kg (`Tolva B`):** Ubicada en `X = 23,35 m, Z = 7,25 m`. Orientación **horizontal transversal** (eje a lo largo de `Z`), artesa inferior empotrada dentro de `Tolva B` bajo la plataforma, con **exactamente `90 cm` expuestos** sobre el nivel de la plataforma (`+4,44 m` a `+5,34 m`). Sobre ella descansa la **Nueva Tolva de Dosis (`1,04 × 1,25 m`)** y el operario 3D de alimentación.
  - **Tolva A (`X = 23,85 m, Z = 4,75 m`):** Destinada a re-ensaque desde Big Bag. Incorpora **Mini-Tolva superior verde (`H = 90 cm`)** sobre la plataforma para dosificación al ensaque.
  - **Tablero de Potencia (`T-MZ`):** Ubicado al costado izquierdo/Norte del mueble en el segundo piso.
  - **Barandas / Rejas de Seguridad:** Perimetrales en plataforma P2 con compuertas de carga.
  - **Escalera en Caracol:** Helicoidal independiente de 18 pasos sobre su propia columna reubicada al **costado derecho (Sur) de la bodega** detrás del mueble (`X = 26,58 m, Z = 9,12 m`, 100% libre de las columnas del mueble), con pasarela de desembarco a `+4,44 m`, dejando completamente libre la esquina Noreste y el giro del montacargas hacia el patio trasero.
- **Almacenamiento — Racks `R-01` a `R-17` (5 Niveles):**
  - Todos los racks tienen **`6,20 m` de altura** y **5 niveles completos de carga** (`+0,10 / +1,32 / +2,54 / +3,76 / +4,98 m`, etiquetas a `+6,35 m`).
  - Los racks del costado derecho (`R-09`–`R-14`) terminan en `X = 17,34 m`, mientras la estación de Big Bag está en `X = 19,95 m, Z = 6,95 m`, garantizando radio de giro y acceso libre para `R-13` y `R-14`.
- **Capturador de Polvos (Compacto):**
  - Unidad compacta (`Ø 0,76 m × 2,85 m`) reubicada en la esquina trasera derecha de la bodega (`X = 29,25 m, Z = 9,15 m`).
- **Capas Independientes:**
  - `⚡ Conexiones Eléctricas y Puente Aéreo` (encendida por defecto) separada de `🏗️ Techo y Cerchas Metálicas` (apagada por defecto).
- **Simulaciones Operativas Libres de Colisión:**
  - **Sim 1 — Alimentación Mezcladora (`Tolva B`):** El montacargas entra por la parte posterior del mueble, eleva la estiba verticalmente fuera de la estructura hasta `+5,42 m`, abre la compuerta trasera y extiende el **pantógrafo doble-X naranja (`1,22 m`)** deteniendo la carga en `X = 24,87 m` (`38 cm` libre de la Tolva de Dosis, al alcance de la mano del operario), y retrae antes de bajar.
  - **Sim 2 — Carga Big Bag → `Tolva A`:** El montacargas se detiene en el pasillo Norte (`Z = 1,95 m`), eleva el Big Bag verticalmente hasta `+6,90 m` *primero*, gira `90°` por encima de las barandas, extiende el pantógrafo sobre `Tolva A`, descarga y retrae antes de descender.
- **Interfaz Minimizable:**
  - Panel izquierdo (`Capas`), panel derecho (`Precios`) y barra superior (`➖ Barra` + `🖥️ Vista Limpia`) se minimizan por completo; al minimizar la barra superior queda una píldora flotante compacta arriba a la izquierda con acceso rápido a los 3 modos.

---

## 5. Notas Técnicas para Futuras Sesiones

- **Entorno:** Windows + PowerShell 5.1 (evitar `&&`, usar `;` o scripts `.py`).
- **Verificación Visual WebGL en Chrome Headless:**
  ```powershell
  "C:\Program Files\Google\Chrome\Application\chrome.exe" --headless=new --enable-webgl --use-gl=angle --use-angle=swiftshader --window-size=1520,880 --virtual-time-budget=2500 --screenshot=out.png file:///ruta/al/archivo.html
  ```
- **Sincronización con Google Drive:** La carpeta de entrega previa está en `G:\Mi unidad\Entrega_Final_Traslado_Planta_NOVAMIX` (no crear carpetas directamente en la raíz `G:\`).
- **Web App Traslado San Isidro (`06_App_Web_Traslado_San_Isidro/`):** Migrada desde `AI-Factory-A8a/04-APPS/traslado-san-isidro` con su workflow `.github/workflows/deploy-apps-script.yml` (usa `clasp` y el secret `CLASPRC_JSON` en GitHub Actions, preservando el `scriptId` y `.webapp-deploy-id` originales).

---

## 6. Trabajo en Paralelo con Varias IAs

- **Reglas completas:** [`FLUJO_DE_TRABAJO_IA.md`](./FLUJO_DE_TRABAJO_IA.md) (leerlo justo después de este documento).
- **Regla corta:** antes de cada tarea `git pull origin main`; cada frente en su propia rama `tarea/nombre-corto`; se fusiona a `main` solo por Pull Request revisado por el usuario. Nadie edita `main` directamente.
- **Portal en línea (GitHub Pages, rama `main`, carpeta raíz):** `https://ingea8a.github.io/PROYECTO-BODEGA-AZUL/`. Todo HTML nuevo debe enlazarse en `index.html`.

---

## 7. Estado y cierre (actualizar en cada cierre)

**Corte 29-dic-2026**

- **Hecho:** portal en línea (GitHub Pages desde el 18-dic). Visor CAD 3D con las 6 opciones, capas y paneles minimizables; líneas de ensaque Pesa Pack, ENESVAL y PFT-900.1/ENF-500 modeladas; librería Three.js separada del HTML.
- **Pendiente:** no hay una tarea abierta registrada.
- **Siguiente paso:** el que indique Alejandro; antes de cambiar cifras, confirmar con él.
