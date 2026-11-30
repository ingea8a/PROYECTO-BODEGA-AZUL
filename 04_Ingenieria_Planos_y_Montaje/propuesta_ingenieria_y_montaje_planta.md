# Ingeniería de Detalle (Rev. D): Cadena de Suministro con Montacargas (Paso Lateral e Izaje Posterior de Materia Prima), 14 Racks, Cuarto Sellado y Sistema Big Bag

> [!IMPORTANT]
> **Planos Interactivos Actualizados (`Rev. D`):** Ya están actualizados los 4 planos CAD (`PL-01` a `PL-04`) en [planos_planta_y_bigbag.html](file:///C:/Users/ALEJANDRO%20OCHOA/.gemini/antigravity/brain/b6f53d71-32b4-40eb-a690-61b736f8b1d1/planos_planta_y_bigbag.html) integrando la operación real con **Montacargas como eje de toda la cadena de suministro y almacenaje (Materia Prima y Producto Terminado)**:
> 1. **Orientación Real del Mueble de Mezclado (`6.00 m × 5.30 m`):** El frente de carga de las mezcladoras —que tiene el **espacio amplio de `2.56 m` (`2560 mm`) libres**— queda ubicado en la **PARTE DE ATRÁS de la plataforma (`+4.442 m`)**, provisto de su **Reja Corrediza Motorizada Posterior**, mientras que las tolvas (`1600 kg` y `800 kg`) y las 4 columnas quedan hacia la parte delantera descargando hacia las líneas de empaque.
> 2. **Paso Lateral y Patio Posterior para el Montacargas:** La Torre de Mezclado se ubica en `X = 14.90 m a 20.20 m` recostada al costado Norte (`Y = 0.20 m a 6.20 m`), habilitando un **Canal Lateral Sur de Paso de Montacargas de `2.65 m` libres** (`entre la torre y la estantería Sur`) que conecta con un **Patio Posterior de Maniobra e Izaje de `4.80 m` detrás de la plataforma (`6.31 m` libres a nivel de piso detrás de las columnas)** para que el montacargas pase por el lado de la torre y **suba por la parte de atrás los pallets de Materia Prima a `+4.442 m`**.
> 3. **Reubicación Estratégica del Cuarto de Herramientas y Compresor Sellado (`4.20 m × 2.30 m`):** Se sitúa en la esquina **Nor-Oriental (`X = 20.60 m a 24.80 m`)**, justo detrás de la escalera de caracol amarilla (donde el montacargas no iza carga), dejando **100% despejado el giro y el frente trasero de carga de la mezcladora (`7.30 m` de ancho)**.

---

## 1. Cadena de Suministro y Almacenaje Integral con Montacargas (`Plano PL-01 Rev. D`)

El diseño en planta convierte al **Montacargas (`MC`)** en el articulador continuo de los **4 flujos logísticos de la planta** (Recepción MP $\rightarrow$ Alimentación a Producción por detrás de la Torre $\rightarrow$ Retiro de Producto Terminado por delante de la Torre $\rightarrow$ Almacenaje en Racks y Despacho):

```mermaid
flowchart LR
    subgraph BODEGA["CADENA DE SUMINISTRO Y ALMACENAJE CON MONTACARGAS (BODEGA 25.0m x 10.0m)"]
        direction LR
        PORTON["Portón Vehicular (5.00m)<br/>Recepción MP y Despacho PT"]
        RACKS_MP["Estantería Materia Prima (MP)<br/>R-01 a R-04 (Norte) + R-11 a R-13 (Sur/Post)"]
        PASO_LAT["Canal Lateral Sur de Montacargas<br/>(Ancho libre recto: 2.65 m)"]
        PATIO_POST["Patio Posterior de Maniobra e Izaje<br/>(4.80m tras plataforma / 6.31m tras columnas)"]
        TORRE_ATRAS["PARTE DE ATRÁS DE LA TORRE (+4.44m)<br/>Reja Corrediza + Zona Amplia 2.56m (Carga MP)"]
        TORRE_FRENTE["FRENTE DE LA TORRE (±0.00m)<br/>Línea 1: PesaPack 25kg | Línea 2: Big Bag 1000kg"]
        RACKS_PT["Estantería Producto Terminado (PT)<br/>R-05 a R-10 (Muro Sur próximo a salida)"]

        PORTON ===>|"1. Ingreso MP"| RACKS_MP
        RACKS_MP ===>|"2. Toma Pallet MP"| PASO_LAT
        PASO_LAT ===>|"3. Pasa al lado de Torre"| PATIO_POST
        PATIO_POST ===>|"4. Sube Pallet MP por atrás"| TORRE_ATRAS
        TORRE_ATRAS -.->|"Mezclado y Dosificación"| TORRE_FRENTE
        TORRE_FRENTE ===>|"5. Retira Pallets PT y Big Bags"| RACKS_PT
        RACKS_PT ===>|"6. Carga Camión"| PORTON
    end
```

### Dimensionamiento Geométrico del Circuito de Montacargas y de la Torre:

| Zona Operativa | Coordenadas en `Plano PL-01` | Dimensiones Libres | Función en la Cadena de Suministro con Montacargas |
| :--- | :---: | :---: | :--- |
| **1. Pasillo Central Principal** | `X = 5.00 m a 14.90 m`<br/>`Y = 1.20 m a 8.80 m` | **`7.60 m` de ancho × `9.90 m` de largo** | Giro libre de `360°` del montacargas, estibado frontal en racks Norte/Sur, retiro de estibas de sacos `25 kg` (**PesaPack**) y retiro frontal de **Big Bags (`500–1000 kg`)**. |
| **2. Canal Lateral Sur (Paso junto a Torre)** | `X = 14.90 m a 20.20 m`<br/>`Y = 6.15 m a 8.80 m` | **`2.65 m` de ancho libre × `5.30 m` de largo** | Corredor recto entre el costado Sur de la Torre (`Y = 6.15 m`) y los racks del Muro Sur (`Y = 8.80 m`) por donde el montacargas pasa con los pallets de Materia Prima hacia atrás. |
| **3. Patio Posterior de Izaje de MP** | `X = 20.20 m a 24.80 m`<br/>`Y = 2.50 m a 8.80 m` | **`4.60 m` tras plataforma (`6.31 m` a nivel de piso) × `7.30 m` de ancho** | Como la parte trasera del mueble vuela `1.71 m` sin columnas a nivel de piso, el montacargas dispone de **`6.31 m` de piso libre detrás de las columnas** para girar y enfrentar la **Reja Corrediza Posterior**. |
| **4. Parte de Atrás de Plataforma (`+4.442 m`)** | `X = 17.64 m a 20.20 m`<br/>`Y = 1.80 m a 6.15 m` | **`2.56 m` de fondo libre × `4.35 m` de ancho** | **Es el lado con más espacio del mueble (`256 cm`) y corresponde al frente de carga de las mezcladoras**, ubicado en la parte de atrás de la plataforma para recibir los pallets de MP que sube el montacargas. |

````carousel
![Vista posterior de la Torre: Escalera de caracol amarilla a la derecha, reja corrediza de carga de estibas a la izquierda y patio posterior para el montacargas](C:/Users/ALEJANDRO OCHOA/.gemini/antigravity/brain/b6f53d71-32b4-40eb-a690-61b736f8b1d1/foto_escalera_torre.jpeg)
<!-- slide -->
![Vista lateral: Columnas desplazadas hacia el frente de ensacado (derecha) y amplio voladizo trasero con pie de amigo (izquierda) para subir estibas por detrás](C:/Users/ALEJANDRO OCHOA/.gemini/antigravity/brain/b6f53d71-32b4-40eb-a690-61b736f8b1d1/foto_lateral_tolva800.jpeg)
<!-- slide -->
![Nivel superior del Mezzanine (+4.44 m): Amplio espacio de 2.56 m en lámina alfajor azul frente a las bocas de carga y rejas corredizas perimetrales](C:/Users/ALEJANDRO OCHOA/.gemini/antigravity/brain/b6f53d71-32b4-40eb-a690-61b736f8b1d1/foto_piso_mezzanine.jpeg)
<!-- slide -->
![Vista frontal de la Torre: Tolva de 800 kg (izquierda) y Tolva de 1600 kg con línea PesaPack saliendo hacia el frente (derecha)](C:/Users/ALEJANDRO OCHOA/.gemini/antigravity/brain/b6f53d71-32b4-40eb-a690-61b736f8b1d1/foto_frente_torre.jpeg)
````

---

## 2. Balance y Zonificación Logística de los 14 Racks (`R-01` a `R-14`)

Los **14 módulos de estantería selectiva (`2.40 m × 1.00 m × 6.84 m` c/u)** ([PLANOS ESTANTERIA.pdf](file:///c:/Users/ALEJANDRO%20OCHOA/OneDrive%20-%20Nutriavicolajc/3.%20NOVAMIX/2%20-%20PROYECTOS/1-%20PROYECTO%20SAN%20ISIDRO%20PLANTA%20PREMEZCLA/PROYECTO%20BUSQUEDA%20BODEGA/PLANOS%20ESTANTERIA.pdf)) quedan integrados al circuito del montacargas sin interferir con la escalera del 2° piso ni con el paso hacia la parte trasera de la torre:

| Grupo Logístico | Código en Plano | Ubicación Exacta (`Plano PL-01 Rev. D`) | Cant. Racks | Longitud | Rol en la Cadena de Suministro |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **Estantería Norte (MP)** | `R-01` a `R-04` | **Muro Norte** (`X = 5.05 m a 14.65 m`, entre la escalera del 2° piso y el frente de la Torre) | **4 Racks** | `9.60 m` | **`40 estibas` de Materia Prima (MP)** de alta rotación, junto al inicio del circuito hacia la torre. |
| **Estantería Sur (PT + MP)** | `R-05` a `R-12` | **Muro Sur** (`X = 2.60 m a 21.80 m`, fila continua desde el portón vehicular hasta pasar la torre) | **8 Racks** | `19.20 m` | **`80 estibas`:** `R-05` a `R-09` para **Producto Terminado (PT)** frente a las líneas de empaque y salida; `R-10` a `R-12` para **Materia Prima** sobre el canal lateral hacia atrás. |
| **Pulmón Posterior (MP)** | **`R-13`** | **Muro Posterior Sur** (`X = 23.80 m a 24.80 m`, esquina Sur-Oriental del patio trasero) | **1 Rack** | `2.40 m` | **`10 estibas` de Materia Prima / Microingredientes** inmediatamente al lado del punto de izaje trasero de la torre. |
| **Cuarto Sellado** | **`R-14`** | **Interior del Cuarto de Herramientas y Compresor Sellado** (Esquina Nor-Oriental `X = 20.60 m a 24.80 m`) | **1 Rack** | `2.40 m` | Almacenamiento hermético de herramientas, repuestos, chumaceras, correas e insumos de mantenimiento. |
| **TOTAL PLANTA** | **`R-01` a `R-14`** | **13 Racks Logísticos (MP/PT) + 1 Rack en Cuarto Sellado** | **14 Racks** | **`33.60 m`** | **`130 posiciones de estiba` operadas por Montacargas + `1 módulo` de taller/repuestos** |

---

## 3. Cuarto de Herramientas y Compresor Sellado en Esquina Nor-Oriental (`Plano PL-01`)

Para que el montacargas tenga **todo el costado Sur y el Patio Posterior libres**, el **Cuarto de Herramientas y Compresor Sellado (`4.20 m × 2.30 m × 2.80 m = 9.66 m²`)** se ubica en la **esquina Nor-Oriental (`X = 20.60 m a 24.80 m, Y = 0.20 m a 2.50 m`)**, exactamente detrás de la escalera de caracol amarilla de la torre:
1. **Cero interferencia con el montacargas:** La esquina Nor-Oriental está detrás de la escalera de caracol (`Ø 1.35 m`), zona por donde no se suben pallets; así, los **`7.30 m` restantes del ancho de la bodega (`Y = 2.50 m a 9.80 m`)** quedan 100% libres para el giro y elevación del montacargas frente a la Reja Corrediza Posterior.
2. **Protección del `Rack R-14` y del Compresor `15 HP`:** Cerramiento hermético al polvo de premezclas y acústicamente aislado, con admisión filtrada `G4/F7` y desfogue de aire caliente al exterior.
3. **Conexión neumática ultracorta (`40 cm` a la Torre):** La tubería matriz `Ø 1"` (`90 PSI`) sale de la unidad `FRL` del cuarto sellado directamente a las compuertas de las mezcladoras (`1600 kg` y `800 kg`), a la mordaza de la ensacadora **PesaPack `EB-30-DS`** y a la válvula mariposa `Ø 8"` + vibrador del sistema **Big Bag**.

---

## 4. Diseño del Mecanismo de Llenado de Big Bags y Retiro con Montacargas (`Plano PL-03 Rev. D`)

En el `Plano PL-03 (Rev. D)` se ilustra el corte transversal completo mostrando **simultáneamente**:
* **Por la parte de atrás de la torre (Izquierda):** El **Montacargas** en el patio posterior elevando el pallet de Materia Prima a **`+4,442 mm`** sobre el voladizo trasero amplio de **`2.56 m`**.
* **Por la parte delantera de la torre (Derecha):** La **Tolva Cónica de `800 kg` (`Ø 521 mm` a `+2,540 mm`)** acoplada al **Tornillo Sinfín Dosificador `Ø 8"` (`L = 2,400 mm`, `5.0 HP` con `VFD`)**, la **Válvula Mariposa Neumática `Ø 8"` (`90 PSI`)**, el **Cabezal Concéntrico Antipolvo con manga filtro**, el **Bastidor Portante (`1,400 × 1,400 × 2,750 mm`)** y la **Báscula de Piso (`1,300 × 1,300 mm`, `2,000 kg`)**, desde donde el montacargas retira frontalmente el Big Bag terminado (`500 / 800 / 1,000 kg`) sobre su estiba.
