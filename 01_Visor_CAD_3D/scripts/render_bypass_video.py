#!/usr/bin/env python3
"""
Generador de Video 3D Renderizado HD (1280x720, 24 fps, H.264 + AAC)
Explicación Visual del Sistema Bypass — Opción 5A (Doble Boca) y Opción 5B (Sinfín Traspaso + 3 Sensores)
NOVAMIX Animal Nutrition S.A.S. — Traslado San Isidro -> Bodega Azul Cota
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPO_ROOT = pathlib.Path(r"C:\Users\ALEJANDRO OCHOA\OneDrive - Nutriavicolajc\PROYECTO-BODEGA-AZUL")
CAD_SOURCE = REPO_ROOT / "01_Visor_CAD_3D" / "Visor_CAD_3D_Montaje_EDT_NOVAMIX.html"
OUT_VIDEO = REPO_ROOT / "03_Presentaciones_y_Dossier" / "Video_Bypass_Opcion5_NOVAMIX.mp4"
ARTIFACT_DIR = pathlib.Path(r"C:\Users\ALEJANDRO OCHOA\.gemini\antigravity\brain\f1abf06e-11b7-4fb5-9bb5-b460e60334cf")
OUT_ARTIFACT = ARTIFACT_DIR / "Video_Bypass_Opcion5_NOVAMIX.mp4"
BUILD_DIR = ARTIFACT_DIR / "scratch" / "bypass_video_build"
FRAMES_DIR = BUILD_DIR / "frames"

EDGE_TTS = r"C:\Users\ALEJANDRO OCHOA\AppData\Local\Programs\Python\Python312\Scripts\edge-tts.exe"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
FPS = 24
GAP_SEC = 0.40
OUTRO_TAIL_SEC = 1.60

SCENES = [
    {
        "id": 1,
        "badge": "ESCENA 1/5 · PANORÁMICA",
        "title": "OPCIÓN 5: TRASLADO LISTO PARA BIG BAG FUTURO",
        "text": "Así funciona la Opción 5 para trasladar la planta de Novamix a Bodega Azul, quedando listos hoy para crecer a Big Bag mañana sin parar producción.",
        "subtitle": "Así funciona la Opción 5 para trasladar la planta de NOVAMIX a Bodega Azul, listos hoy para crecer a Big Bag sin parar producción.",
    },
    {
        "id": 2,
        "badge": "ESCENA 2/5 · OPCIÓN 5A ($88,5M BASE)",
        "title": "TOLVA ÚNICA CON FONDO EN 'W' Y 2 GUILLOTINAS",
        "text": "En la Opción 5A, de ochenta y ocho punto cinco millones base, modificamos el fondo de la tolva única a doble boca en acero inoxidable, con dos válvulas guillotina independientes.",
        "subtitle": "Opción 5A ($88,5M Base): fondo de tolva única modificado a doble boca Inox 304, con 2 válvulas guillotina independientes.",
    },
    {
        "id": 3,
        "badge": "ESCENA 3/5 · OPCIÓN 5B RECOMENDADA ($98,7M BASE)",
        "title": "SINFÍN DE TRASPASO AUTOMÁTICO Ø8\" × 3,5 m",
        "text": "Y en la Opción 5B recomendada, de noventa y ocho punto siete millones base, conservamos la Tolva A y la ensacadora cien por ciento intactas, conectando Tolva B con un sinfín inclinado automático de ocho pulgadas.",
        "subtitle": "Opción 5B Recomendada ($98,7M Base): Tolva A y ensacadora 100% intactas + sinfín inclinado Ø8\" automático desde Tolva B.",
    },
    {
        "id": 4,
        "badge": "ESCENA 4/5 · CONTROL AUTOMÁTICO",
        "title": "3 SENSORES DE PALETA ROTATIVA (30% ↔ 85%)",
        "text": "Tres sensores de paleta rotativa controlan el nivel automáticamente: al bajar al treinta por ciento el sinfín enciende, y al llegar al ochenta y cinco se apaga, manteniendo la ensacadora siempre calibrada.",
        "subtitle": "3 sensores de paleta (LSL-A 30%, LSH-A 85%, LSL-B): enciende al 30%, apaga al 85% — ensacadora siempre inundada y calibrada.",
    },
    {
        "id": 5,
        "badge": "ESCENA 5/5 · FASE 2 PLUG & PLAY",
        "title": "BIG BAG SIN PARADAS Y AHORRO EN RETRABAJOS",
        "text": "Así, el día que decidamos instalar la llenadora de Big Bag, solo cerramos la guillotina y la conectamos a la boca libre de Tolva B, con cero días de parada y ahorrando hasta diecinueve millones en retrabajos.",
        "subtitle": "Fase 2 Plug & Play: cerramos guillotina, conectamos Big Bag 600 kg a Tolva B → 0 días de parada y hasta $19M ahorrados.",
    },
]


def probe_duration(path: pathlib.Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def generate_audio() -> tuple[list[dict], float, pathlib.Path]:
    print("[1/4] Generando locucion es-CO-GonzaloNeural con edge-tts...")
    audio_dir = BUILD_DIR / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    timeline = []
    cur = 0.0
    concat_inputs = []
    filter_parts = []

    for i, sc in enumerate(SCENES):
        mp3 = audio_dir / f"scene_{sc['id']}.mp3"
        cmd = [
            EDGE_TTS,
            "--voice", "es-CO-GonzaloNeural",
            "--rate=+4%",
            "--text", sc["text"],
            "--write-media", str(mp3),
        ]
        subprocess.run(cmd, check=True)
        dur = probe_duration(mp3)
        pad = OUTRO_TAIL_SEC if i == len(SCENES) - 1 else GAP_SEC
        scene_dur = dur + pad
        entry = {
            "id": sc["id"],
            "badge": sc["badge"],
            "title": sc["title"],
            "subtitle": sc["subtitle"],
            "start": round(cur, 4),
            "audioDur": round(dur, 4),
            "end": round(cur + scene_dur, 4),
        }
        timeline.append(entry)
        print(f"   Escena {sc['id']}: audio={dur:.2f}s, total={scene_dur:.2f}s ({entry['start']:.2f}->{entry['end']:.2f}s)")
        concat_inputs += ["-i", str(mp3)]
        pad_ms = int(round(pad * 1000))
        filter_parts.append(f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo,apad=pad_dur={pad:.3f}[a{i}]")
        cur += scene_dur

    total_dur = cur
    master_wav = BUILD_DIR / "narration.wav"
    concat_labels = "".join(f"[a{i}]" for i in range(len(SCENES)))
    filter_complex = ";".join(filter_parts) + f";{concat_labels}concat=n={len(SCENES)}:v=0:a=1[outa]"
    cmd = ["ffmpeg", "-y", *concat_inputs, "-filter_complex", filter_complex, "-map", "[outa]", "-c:a", "pcm_s16le", str(master_wav)]
    subprocess.run(cmd, capture_output=True, check=True)
    print(f"   Audio maestro listo: {master_wav.name} ({total_dur:.2f}s)")
    return timeline, total_dur, master_wav


def extract_threejs() -> str:
    txt = CAD_SOURCE.read_text(encoding="utf-8")
    for m in re.finditer(r"<script[^>]*>([\s\S]*?)</script>", txt):
        body = m.group(1)
        if "THREE.Scene" in body or "threejs" in body.lower() or "WebGLRenderer" in body:
            if "OrbitControls" not in body[:400]:
                return body
    raise RuntimeError("No se encontro el bloque Three.js embebido en el visor CAD.")


def build_scene_html(three_js: str, timeline: list[dict], total_dur: float) -> pathlib.Path:
    total_frames = int(round(total_dur * FPS))
    timeline_json = json.dumps(timeline, ensure_ascii=False)

    html = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<title>Bypass 3D Render</title>
<style>
  html, body { margin: 0; padding: 0; overflow: hidden; background: #0b1120; }
  canvas { display: block; }
</style>
</head>
<body>
<canvas id="out" width="1280" height="720"></canvas>
<script>
__THREE_JS__
</script>
<script>
(function() {
  const W = 1280, H = 720, FPS = __FPS__, TOTAL_FRAMES = __TOTAL_FRAMES__, TOTAL_DUR = __TOTAL_DUR__;
  const TIMELINE = __TIMELINE_JSON__;

  const outCanvas = document.getElementById('out');
  const ctx = outCanvas.getContext('2d');

  // WebGLRenderer fuera de DOM con preserveDrawingBuffer: true
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: false });
  renderer.setSize(W, H);
  renderer.setPixelRatio(1);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  const glCanvas = renderer.domElement;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0a1326);
  scene.fog = new THREE.FogExp2(0x0a1326, 0.022);

  const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 120);

  // Iluminacion de estudio PBR
  scene.add(new THREE.HemisphereLight(0xdbeafe, 0x1e293b, 0.85));
  const keyLight = new THREE.DirectionalLight(0xffffff, 1.35);
  keyLight.position.set(10, 14, 10);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(2048, 2048);
  keyLight.shadow.camera.left = -10; keyLight.shadow.camera.right = 10;
  keyLight.shadow.camera.top = 10; keyLight.shadow.camera.bottom = -10;
  keyLight.shadow.bias = -0.0005;
  scene.add(keyLight);

  const rimLight = new THREE.DirectionalLight(0x38bdf8, 0.65);
  rimLight.position.set(-10, 9, -8);
  scene.add(rimLight);

  const warmFill = new THREE.DirectionalLight(0xfde68a, 0.35);
  warmFill.position.set(4, 3, 12);
  scene.add(warmFill);

  // Materiales
  const M = {
    floor: new THREE.MeshStandardMaterial({ color: 0x1f2937, roughness: 0.72, metalness: 0.12 }),
    steel: new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.42, metalness: 0.68 }),
    steelLight: new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.32, metalness: 0.76 }),
    deckBlue: new THREE.MeshStandardMaterial({ color: 0x0369a1, roughness: 0.4, metalness: 0.45 }),
    yellow: new THREE.MeshStandardMaterial({ color: 0xfacc15, roughness: 0.35, metalness: 0.15 }),
    inox: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.22, metalness: 0.85 }),
    inoxGlass: new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.18, metalness: 0.65, transparent: true, opacity: 0.40, side: THREE.DoubleSide }),
    tubeGlass: new THREE.MeshStandardMaterial({ color: 0x7dd3fc, roughness: 0.15, metalness: 0.3, transparent: true, opacity: 0.30, side: THREE.DoubleSide }),
    powder: new THREE.MeshStandardMaterial({ color: 0xfbbf24, roughness: 0.85, metalness: 0.05 }),
    green: new THREE.MeshStandardMaterial({ color: 0x059669, roughness: 0.32, metalness: 0.28 }),
    greenBright: new THREE.MeshStandardMaterial({ color: 0x10b981, roughness: 0.28, emissive: 0x064e3b, emissiveIntensity: 0.45 }),
    amber: new THREE.MeshStandardMaterial({ color: 0xd97706, roughness: 0.32, metalness: 0.28 }),
    orange: new THREE.MeshStandardMaterial({ color: 0xea580c, roughness: 0.38, metalness: 0.2 }),
    red: new THREE.MeshStandardMaterial({ color: 0xdc2626, roughness: 0.35, metalness: 0.25 }),
    blueMotor: new THREE.MeshStandardMaterial({ color: 0x1d4ed8, roughness: 0.32, metalness: 0.55 }),
    bagWhite: new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.72 }),
    sack: new THREE.MeshStandardMaterial({ color: 0xfef3c7, roughness: 0.78 }),
    wood: new THREE.MeshStandardMaterial({ color: 0xb47b49, roughness: 0.85 }),
    belt: new THREE.MeshStandardMaterial({ color: 0x111827, roughness: 0.8 }),
    reserve: new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.22, side: THREE.DoubleSide }),
    ledOff: new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.4 }),
    ledGreen: new THREE.MeshStandardMaterial({ color: 0x10b981, emissive: 0x10b981, emissiveIntensity: 1.8 }),
    ledRed: new THREE.MeshStandardMaterial({ color: 0xef4444, emissive: 0xef4444, emissiveIntensity: 1.8 }),
    ledAmber: new THREE.MeshStandardMaterial({ color: 0xf59e0b, emissive: 0xf59e0b, emissiveIntensity: 1.8 }),
  };

  function box(w, h, d, mat, x, y, z) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z);
    m.castShadow = true; m.receiveShadow = true;
    return m;
  }
  function cyl(rt, rb, h, mat, x, y, z, rx=0, rz=0, seg=24) {
    const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat);
    m.position.set(x, y, z);
    m.rotation.set(rx, 0, rz);
    m.castShadow = true; m.receiveShadow = true;
    return m;
  }

  // Piso y grilla
  const floor = box(36, 0.2, 26, M.floor, 0, -0.1, 0);
  floor.castShadow = false;
  scene.add(floor);
  const grid = new THREE.GridHelper(32, 32, 0x334155, 0x1e293b);
  grid.position.y = 0.01;
  scene.add(grid);

  // =========================================================================
  // ESTRUCTURA COMUN: MEZZANINE (+4.44 m) + MEZCLADORA 1.600 kg + TABLERO T-MZ
  // =========================================================================
  const YP = 4.44;
  const gCommon = new THREE.Group();
  // 4 columnas estructurales
  for (const cx of [-2.4, 2.4]) {
    for (const cz of [-2.8, 2.8]) {
      gCommon.add(box(0.24, 0.22, 0.24, M.red, cx, 0.11, cz));
      gCommon.add(box(0.18, YP, 0.18, M.steel, cx, YP / 2, cz));
    }
  }
  // Losa plataforma
  gCommon.add(box(5.6, 0.18, 6.4, M.deckBlue, 0, YP - 0.09, 0));
  gCommon.add(box(5.4, 0.04, 6.2, M.steelLight, 0, YP + 0.02, 0));
  // Barandas perimetrales
  function rail(x1, z1, x2, z2) {
    const len = Math.hypot(x2 - x1, z2 - z1);
    const ang = Math.atan2(x2 - x1, z2 - z1);
    const rg = new THREE.Group();
    rg.add(box(0.05, 0.06, len, M.yellow, 0, YP + 1.0, len / 2));
    rg.add(box(0.05, 0.05, len, M.yellow, 0, YP + 0.52, len / 2));
    for (let i = 0; i <= Math.round(len / 1.4); i++) {
      const f = i / Math.max(1, Math.round(len / 1.4));
      rg.add(box(0.05, 1.0, 0.05, M.yellow, 0, YP + 0.5, f * len));
    }
    rg.position.set(x1, 0, z1);
    rg.rotation.y = ang;
    gCommon.add(rg);
  }
  rail(-2.7, -3.1, 2.7, -3.1);
  rail(2.7, -3.1, 2.7, 3.1);
  rail(-2.7, 3.1, 2.7, 3.1);

  // Tablero T-MZ
  gCommon.add(box(0.85, 1.45, 0.36, M.steelLight, -1.9, YP + 0.74, -2.55));
  gCommon.add(box(0.36, 1.25, 0.05, M.red, -2.09, YP + 0.74, -2.35));
  gCommon.add(box(0.36, 1.25, 0.05, M.blueMotor, -1.71, YP + 0.74, -2.35));

  // Mezcladora Horizontal 1.600 kg sobre zona Sur (z=1.3)
  const gMix = new THREE.Group();
  gMix.add(cyl(0.62, 0.62, 2.1, M.inox, 0, YP - 0.08, 1.35, Math.PI / 2, 0));
  gMix.add(box(1.32, 0.90, 2.15, M.inox, 0, YP + 0.45, 1.35));
  gMix.add(box(1.42, 0.08, 2.25, M.steelLight, 0, YP + 0.92, 1.35));
  gMix.add(box(0.62, 0.58, 0.58, M.blueMotor, 0, YP + 0.45, 2.68));
  gMix.add(box(0.75, 0.70, 0.18, M.yellow, 0, YP + 0.45, 2.40));
  gCommon.add(gMix);
  scene.add(gCommon);

  // =========================================================================
  // GRUPO OPCIÓN 5A: TOLVA ÚNICA EN "W" + 2 GUILLOTINAS + ENSACADORA + BIG BAG
  // =========================================================================
  const g5A = new THREE.Group();
  // Tolva Única Translucida (centro x=0, z=1.35)
  const t5ACone = new THREE.Mesh(new THREE.ConeGeometry(1.35, 1.65, 4), M.inoxGlass);
  t5ACone.position.set(0, 3.55, 1.35); t5ACone.rotation.set(Math.PI, Math.PI / 4, 0);
  g5A.add(t5ACone);
  const t5AWire = new THREE.Mesh(new THREE.ConeGeometry(1.36, 1.66, 4), new THREE.MeshBasicMaterial({ color: 0xe2e8f0, wireframe: true }));
  t5AWire.position.set(0, 3.55, 1.35); t5AWire.rotation.set(Math.PI, Math.PI / 4, 0);
  g5A.add(t5AWire);
  // Fondo doble boca en "W" (+2.54 m)
  g5A.add(box(1.55, 0.42, 1.05, M.inoxGlass, 0, 2.65, 1.35));
  g5A.add(box(1.58, 0.06, 1.08, M.steel, 0, 2.43, 1.35));
  // Volumen premezcla interna
  const t5AFill = new THREE.Mesh(new THREE.ConeGeometry(1.12, 1.25, 4), M.powder);
  t5AFill.position.set(0, 3.40, 1.35); t5AFill.rotation.set(Math.PI, Math.PI / 4, 0);
  g5A.add(t5AFill);

  // Guillotina #1 (Verde - hacia Ensacadora en -X)
  g5A.add(box(0.56, 0.14, 0.56, M.steel, -0.45, 2.34, 1.35));
  const guill1Blade = box(0.50, 0.07, 0.48, M.greenBright, -0.45, 2.34, 1.35);
  g5A.add(guill1Blade);
  // Ducto hacia Ensacadora 5A (-X)
  const chute5AEns = cyl(0.16, 0.16, 2.1, M.green, -1.55, 2.02, 1.35, 0, 1.25);
  g5A.add(chute5AEns);

  // Guillotina #2 (Ambar - hacia Big Bag en +X)
  g5A.add(box(0.56, 0.14, 0.56, M.steel, 0.45, 2.34, 1.35));
  const guill2Blade = box(0.50, 0.07, 0.48, M.amber, 0.45, 2.34, 1.35);
  g5A.add(guill2Blade);

  // Ensacadora + Catch Gate + Banda para Op 5A (x=-3.2, z=1.35)
  const gEns5A = new THREE.Group();
  gEns5A.add(box(1.10, 0.72, 0.90, M.green, -2.75, 1.68, 1.35)); // catch gate
  gEns5A.add(box(1.00, 1.32, 0.88, M.green, -2.75, 0.66, 1.35)); // cuerpo
  gEns5A.add(box(2.90, 0.14, 0.56, M.belt, -4.65, 0.55, 1.35));  // banda
  gEns5A.add(box(2.90, 0.48, 0.08, M.yellow, -4.65, 0.30, 1.07));
  gEns5A.add(box(2.90, 0.48, 0.08, M.yellow, -4.65, 0.30, 1.63));
  const sacks5A = [];
  for (let i = 0; i < 4; i++) {
    const s = box(0.46, 0.20, 0.34, M.sack, -3.5 - i * 0.75, 0.72, 1.35);
    gEns5A.add(s);
    sacks5A.push(s);
  }
  g5A.add(gEns5A);

  // Estacion Big Bag para Op 5A (lado derecho +X)
  const gBB5A = new THREE.Group();
  gBB5A.position.set(3.25, 0, 1.35);
  const screwBB5A = cyl(0.14, 0.14, 2.9, M.inox, -1.5, 2.52, 0, 0, 1.32);
  gBB5A.add(screwBB5A);
  for (const dx of [-0.78, 0.78]) for (const dz of [-0.78, 0.78]) {
    gBB5A.add(box(0.09, 2.75, 0.09, M.green, dx, 1.375, dz));
  }
  gBB5A.add(box(1.66, 0.12, 1.66, M.green, 0, 2.75, 0));
  gBB5A.add(box(1.30, 0.14, 1.20, M.wood, 0, 0.14, 0));
  const bb5ABody = box(1.00, 1.15, 1.00, M.bagWhite, 0, 0.78, 0);
  gBB5A.add(bb5ABody);
  gBB5A.add(box(1.45, 0.08, 1.45, M.amber, 0, 0.04, 0));
  g5A.add(gBB5A);
  scene.add(g5A);

  // =========================================================================
  // GRUPO OPCIÓN 5B: TOLVA B -> SINFÍN INCLINADO Ø8" CON HÉLICE -> TOLVA A -> ENSACADORA
  // =========================================================================
  const g5B = new THREE.Group();
  // Tolva B (Sur, x=0, z=1.35)
  const tBCone = new THREE.Mesh(new THREE.ConeGeometry(1.30, 1.85, 4), M.inoxGlass);
  tBCone.position.set(0, 3.45, 1.35); tBCone.rotation.set(Math.PI, Math.PI / 4, 0);
  g5B.add(tBCone);
  const tBWire = new THREE.Mesh(new THREE.ConeGeometry(1.31, 1.86, 4), new THREE.MeshBasicMaterial({ color: 0xe2e8f0, wireframe: true }));
  tBWire.position.set(0, 3.45, 1.35); tBWire.rotation.set(Math.PI, Math.PI / 4, 0);
  g5B.add(tBWire);
  const tBFill = new THREE.Mesh(new THREE.ConeGeometry(1.05, 1.30, 4), M.powder);
  tBFill.position.set(0, 3.22, 1.35); tBFill.rotation.set(Math.PI, Math.PI / 4, 0);
  g5B.add(tBFill);

  // Guillotina bajo Tolva B + bota admision + compuerta registro rapido naranja
  g5B.add(box(0.56, 0.14, 0.56, M.steel, 0, 2.46, 1.35));
  const guillBBlade = box(0.50, 0.07, 0.48, M.greenBright, 0, 2.46, 1.35);
  g5B.add(guillBBlade);
  g5B.add(box(0.46, 0.34, 0.52, M.inox, 0, 2.26, 1.35));
  g5B.add(box(0.32, 0.24, 0.09, M.orange, 0, 2.26, 1.65)); // Registro limpieza rapido

  // Brida ciega Oeste (lista para Big Bag futuro)
  const bridaBB = box(0.16, 0.38, 0.42, M.amber, -0.58, 2.66, 1.35);
  g5B.add(bridaBB);

  // Sinfín Inclinado Ø8" translucido con hélice giratoria real
  const pA1 = new THREE.Vector3(0, 2.28, 1.35);
  const pA2 = new THREE.Vector3(0, 4.55, -1.35);
  const aDir = pA2.clone().sub(pA1);
  const aLen = aDir.length();
  const augerGroup = new THREE.Group();
  augerGroup.position.copy(pA1).add(pA2).multiplyScalar(0.5);
  augerGroup.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), aDir.clone().normalize());
  augerGroup.add(new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, aLen, 24, 1, true), M.tubeGlass));

  // Eje + helice 3D giratoria
  const helixPivot = new THREE.Group();
  helixPivot.add(cyl(0.038, 0.038, aLen, M.steelLight, 0, 0, 0));
  const turns = 12, pts = [];
  for (let i = 0; i <= 140; i++) {
    const u = i / 140;
    const ang = u * Math.PI * 2 * turns;
    pts.push(new THREE.Vector3(Math.cos(ang) * 0.125, (u - 0.5) * aLen * 0.96, Math.sin(ang) * 0.125));
  }
  const helixGeo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 140, 0.028, 6, false);
  helixPivot.add(new THREE.Mesh(helixGeo, M.powder));
  augerGroup.add(helixPivot);
  g5B.add(augerGroup);

  // Motorreductor superior 5 HP + chute descarga a Tolva A
  g5B.add(box(0.46, 0.42, 0.46, M.blueMotor, 0, 4.82, -1.52));
  g5B.add(box(0.32, 0.34, 0.32, M.green, 0, 4.46, -1.35));

  // Tolva A (Norte, x=0, z=-1.35) + Tapa cerrada + Venteo
  g5B.add(box(1.75, 0.08, 1.75, M.steelLight, 0, 4.38, -1.35));
  g5B.add(cyl(0.08, 0.08, 0.72, M.steelLight, 0.55, 4.76, -1.35));
  const tACone = new THREE.Mesh(new THREE.ConeGeometry(1.18, 1.80, 4), M.inoxGlass);
  tACone.position.set(0, 3.46, -1.35); tACone.rotation.set(Math.PI, Math.PI / 4, 0);
  g5B.add(tACone);
  const tAWire = new THREE.Mesh(new THREE.ConeGeometry(1.19, 1.81, 4), new THREE.MeshBasicMaterial({ color: 0x6ee7b7, wireframe: true }));
  tAWire.position.set(0, 3.46, -1.35); tAWire.rotation.set(Math.PI, Math.PI / 4, 0);
  g5B.add(tAWire);
  const tAFill = new THREE.Mesh(new THREE.ConeGeometry(0.95, 1.38, 4), M.powder);
  tAFill.position.set(0, 3.30, -1.35); tAFill.rotation.set(Math.PI, Math.PI / 4, 0);
  g5B.add(tAFill);

  // 3 Sensores de paleta rotativa (en cara -X bien visibles)
  g5B.add(box(0.24, 0.16, 0.18, M.steel, -0.58, 3.05, 1.35));
  const ledB = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), M.ledAmber);
  ledB.position.set(-0.74, 3.05, 1.35); g5B.add(ledB);

  g5B.add(box(0.24, 0.16, 0.18, M.steel, -0.44, 3.12, -1.35));
  const ledALow = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), M.ledOff);
  ledALow.position.set(-0.60, 3.12, -1.35); g5B.add(ledALow);

  g5B.add(box(0.24, 0.16, 0.18, M.steel, -0.82, 4.08, -1.35));
  const ledAHigh = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), M.ledOff);
  ledAHigh.position.set(-0.98, 4.08, -1.35); g5B.add(ledAHigh);

  // Ensacadora Original bajo Tolva A (100% intacta y desacoplada)
  const gEns5B = new THREE.Group();
  gEns5B.add(cyl(0.14, 0.14, 1.65, M.green, -0.85, 2.38, -1.35, 0, 1.28));
  gEns5B.add(box(1.10, 0.72, 0.90, M.green, -1.85, 1.68, -1.35));
  gEns5B.add(box(1.00, 1.32, 0.88, M.green, -1.85, 0.66, -1.35));
  gEns5B.add(box(2.90, 0.14, 0.56, M.belt, -3.75, 0.55, -1.35));
  gEns5B.add(box(2.90, 0.48, 0.08, M.yellow, -3.75, 0.30, -1.63));
  gEns5B.add(box(2.90, 0.48, 0.08, M.yellow, -3.75, 0.30, -1.07));
  const sacks5B = [];
  for (let i = 0; i < 4; i++) {
    const s = box(0.46, 0.20, 0.34, M.sack, -2.6 - i * 0.75, 0.72, -1.35);
    gEns5B.add(s);
    sacks5B.push(s);
  }
  g5B.add(gEns5B);

  // Huella reservada futura Big Bag (Oeste de Tolva B)
  const resFloor = box(2.35, 0.04, 2.35, M.reserve, -3.35, 0.02, 1.35);
  const resWire = new THREE.Mesh(new THREE.BoxGeometry(2.35, 2.75, 2.35), new THREE.MeshBasicMaterial({ color: 0x38bdf8, wireframe: true, transparent: true, opacity: 0.45 }));
  resWire.position.set(-3.35, 1.38, 1.35);
  g5B.add(resFloor, resWire);

  // Estacion Big Bag futura que se acopla en Escena 5 (Fase 2)
  const gBB5B = new THREE.Group();
  gBB5B.position.set(-3.35, 0, 1.35);
  gBB5B.add(cyl(0.14, 0.14, 2.85, M.inox, 1.45, 2.68, 0, 0, -1.52));
  for (const dx of [-0.78, 0.78]) for (const dz of [-0.78, 0.78]) {
    gBB5B.add(box(0.09, 2.75, 0.09, M.green, dx, 1.375, dz));
  }
  gBB5B.add(box(1.66, 0.12, 1.66, M.green, 0, 2.75, 0));
  gBB5B.add(box(1.30, 0.14, 1.20, M.wood, 0, 0.14, 0));
  const bb5BBody = box(1.00, 1.15, 1.00, M.bagWhite, 0, 0.78, 0);
  gBB5B.add(bb5BBody);
  gBB5B.add(box(1.45, 0.08, 1.45, M.amber, 0, 0.04, 0));
  g5B.add(gBB5B);
  scene.add(g5B);

  // =========================================================================
  // SISTEMA DE PARTICULAS DORADAS DE PREMEZCLA
  // =========================================================================
  const N_PART = 120;
  const partMeshes = [];
  const pGeo = new THREE.SphereGeometry(0.06, 6, 6);
  for (let i = 0; i < N_PART; i++) {
    const pm = new THREE.Mesh(pGeo, M.powder);
    pm.visible = false;
    scene.add(pm);
    partMeshes.push(pm);
  }

  function lerp(a, b, t) { return a + (b - a) * t; }
  function clamp01(x) { return Math.max(0, Math.min(1, x)); }
  function smooth(x) { const t = clamp01(x); return t * t * (3 - 2 * t); }

  function projectLabel(wx, wy, wz, text, colorBg, colorBorder) {
    const v = new THREE.Vector3(wx, wy, wz).project(camera);
    if (v.z > 1) return;
    const sx = (v.x * 0.5 + 0.5) * W;
    const sy = (-v.y * 0.5 + 0.5) * H;
    if (sx < 60 || sx > W - 60 || sy < 72 || sy > H - 96) return;
    ctx.font = 'bold 14px "Segoe UI", Arial, sans-serif';
    const tw = ctx.measureText(text).width + 18;
    const th = 26;
    ctx.fillStyle = colorBg || 'rgba(15, 23, 42, 0.88)';
    ctx.strokeStyle = colorBorder || '#38bdf8';
    ctx.lineWidth = 2;
    roundRect(ctx, sx - tw / 2, sy - th / 2, tw, th, 7);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#f8fafc';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, sx, sy + 0.5);
  }

  function roundRect(c, x, y, w, h, r) {
    c.beginPath();
    c.moveTo(x + r, y);
    c.lineTo(x + w - r, y);
    c.quadraticCurveTo(x + w, y, x + w, y + r);
    c.lineTo(x + w, y + h - r);
    c.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    c.lineTo(x + r, y + h);
    c.quadraticCurveTo(x, y + h, x, y + h - r);
    c.lineTo(x, y + r);
    c.quadraticCurveTo(x, y, x + r, y);
    c.closePath();
  }

  function updateScene(t) {
    let sc = TIMELINE[0];
    for (const s of TIMELINE) {
      if (t >= s.start && t <= s.end + 0.01) { sc = s; break; }
    }
    const localT = clamp01((t - sc.start) / Math.max(0.01, sc.end - sc.start));
    partMeshes.forEach(p => { p.visible = false; });

    let labels = [];
    let statusPanel = null;

    if (sc.id === 1) {
      g5A.visible = true; g5B.visible = false;
      gBB5A.visible = false;
      guill1Blade.position.x = -0.45;
      guill2Blade.position.x = 0.45;
      const ang = -0.7 + localT * 0.75;
      camera.position.set(Math.sin(ang) * 9.8, 5.2 - localT * 0.7, Math.cos(ang) * 9.8);
      camera.lookAt(0, 2.7, 0.8);
      for (let i = 0; i < 40; i++) {
        const u = ((t * 1.4 + i / 40) % 1);
        const pm = partMeshes[i]; pm.visible = true;
        pm.position.set((Math.sin(i * 7.3) * 0.28), 4.30 - u * 0.85, 1.35 + (Math.cos(i * 5.1) * 0.22));
      }
      labels.push([0, 5.85, 1.35, 'Mezcladora 1.600 kg', '#0b1f52', '#38bdf8']);
      labels.push([0, 3.65, 2.45, 'Tolva Pulmón +4,44 m', '#0f172a', '#fde047']);
      labels.push([-2.75, 2.45, 1.35, 'Ensacadora Actual', '#064e3b', '#34d399']);
    }
    else if (sc.id === 2) {
      g5A.visible = true; g5B.visible = false;
      const firstHalf = localT < 0.52;
      camera.position.set(lerp(-5.2, 4.8, smooth((localT - 0.35) / 0.35)), lerp(3.4, 3.1, localT), lerp(7.4, 7.8, Math.sin(localT * Math.PI)));
      camera.lookAt(lerp(-0.9, 1.2, smooth((localT - 0.35) / 0.35)), 2.25, 1.35);

      if (firstHalf) {
        guill1Blade.position.x = -0.95; // abierta
        guill2Blade.position.x = 0.45;  // cerrada
        gBB5A.visible = false;
        for (let i = 0; i < 55; i++) {
          const u = ((t * 1.5 + i / 55) % 1);
          const pm = partMeshes[i]; pm.visible = true;
          pm.position.set(lerp(-0.45, -2.65, u), lerp(2.40, 1.65, u), 1.35 + Math.sin(i * 3) * 0.08);
        }
        sacks5A.forEach((s, i) => { s.position.x = -3.4 - (((t * 0.55 + i * 0.25) % 1) * 2.4); });
        labels.push([-1.25, 2.82, 1.65, 'Guillotina #1 ABIERTA', '#065f46', '#34d399']);
        labels.push([1.15, 3.02, 1.65, 'Guillotina #2 CERRADA', '#78350f', '#fbbf24']);
        labels.push([-2.75, 2.35, 1.35, 'Sacos 25 kg (HOY)', '#064e3b', '#6ee7b7']);
      } else {
        guill1Blade.position.x = -0.45;
        guill2Blade.position.x = 0.95; // abierta
        gBB5A.visible = true;
        const k = smooth((localT - 0.52) / 0.18);
        gBB5A.position.y = (1 - k) * 0.9;
        bb5ABody.scale.y = 0.35 + 0.65 * clamp01((localT - 0.56) / 0.40);
        for (let i = 0; i < 55; i++) {
          const u = ((t * 1.5 + i / 55) % 1);
          const pm = partMeshes[i]; pm.visible = true;
          if (u < 0.7) {
            const uu = u / 0.7;
            pm.position.set(lerp(0.45, 3.25, uu), lerp(2.40, 2.65, uu), 1.35 + Math.sin(i * 4) * 0.06);
          } else {
            const uu = (u - 0.7) / 0.3;
            pm.position.set(3.25, lerp(2.65, 1.25, uu), 1.35);
          }
        }
        labels.push([-1.25, 2.82, 1.65, 'Guillotina #1 CERRADA', '#334155', '#94a3b8']);
        labels.push([1.15, 3.02, 1.65, 'Guillotina #2 ABIERTA', '#92400e', '#fde047']);
        labels.push([3.25, 3.10, 1.35, 'Big Bag 600 kg (MAÑANA)', '#1e3a8a', '#38bdf8']);
      }
    }
    else if (sc.id === 3) {
      g5A.visible = false; g5B.visible = true;
      gBB5B.visible = false; resFloor.visible = true; resWire.visible = true;
      guillBBlade.position.x = -0.52; // abierta
      helixPivot.rotation.y = t * 5.0;
      const ang = -1.35 + localT * 0.35;
      camera.position.set(Math.sin(ang) * 7.8, 3.9, Math.cos(ang) * 7.8);
      camera.lookAt(-0.5, 3.1, 0.0);
      for (let i = 0; i < 65; i++) {
        const u = ((t * 0.7 + i / 65) % 1);
        const pm = partMeshes[i]; pm.visible = true;
        pm.position.lerpVectors(pA1, pA2, u);
        pm.position.x += Math.sin(u * 25 + i) * 0.07;
      }
      sacks5B.forEach((s, i) => { s.position.x = -2.5 - (((t * 0.55 + i * 0.25) % 1) * 2.4); });
      labels.push([0, 4.15, 2.1, 'Tolva B (1.600 kg)', '#0f172a', '#fde047']);
      labels.push([0, 3.60, 0.0, 'Sinfín Ø8" × 3,5 m (38°)', '#065f46', '#34d399']);
      labels.push([0, 4.95, -1.35, 'Tolva A (Original)', '#064e3b', '#6ee7b7']);
      labels.push([-3.35, 1.4, 1.35, 'Espacio Reservado Big Bag', '#0c4a6e', '#38bdf8']);
    }
    else if (sc.id === 4) {
      g5A.visible = false; g5B.visible = true;
      gBB5B.visible = false; resFloor.visible = true; resWire.visible = true;
      guillBBlade.position.x = -0.52;
      camera.position.set(-5.6, 3.65, -0.35 + Math.sin(localT * Math.PI) * 0.65);
      camera.lookAt(-0.2, 3.35, -0.45);

      // Ciclo nivel Tolva A: baja 55->28%, enciende sinfin y sube 28->86%, apaga
      let lvlA = 0.55;
      let augerOn = false;
      if (localT < 0.28) {
        lvlA = lerp(0.55, 0.26, localT / 0.28);
        augerOn = false;
      } else if (localT < 0.80) {
        lvlA = lerp(0.26, 0.88, (localT - 0.28) / 0.52);
        augerOn = true;
      } else {
        lvlA = lerp(0.88, 0.80, (localT - 0.80) / 0.20);
        augerOn = false;
      }
      tAFill.scale.set(0.45 + 0.55 * lvlA, 0.28 + 0.72 * lvlA, 0.45 + 0.55 * lvlA);
      tAFill.position.y = 2.65 + (0.28 + 0.72 * lvlA) * 0.78;
      if (augerOn) {
        helixPivot.rotation.y = t * 7.5;
        for (let i = 0; i < 75; i++) {
          const u = ((t * 0.95 + i / 75) % 1);
          const pm = partMeshes[i]; pm.visible = true;
          pm.position.lerpVectors(pA1, pA2, u);
          pm.position.x += Math.sin(u * 25 + i) * 0.08;
        }
      }
      ledB.material = M.ledAmber;
      ledALow.material = (lvlA <= 0.34) ? M.ledGreen : M.ledOff;
      ledAHigh.material = (lvlA >= 0.83) ? M.ledRed : M.ledOff;
      sacks5B.forEach((s, i) => { s.position.x = -2.5 - (((t * 0.65 + i * 0.25) % 1) * 2.4); });

      labels.push([-0.74, 3.38, 1.35, 'LSL-B (OK)', '#78350f', '#fbbf24']);
      labels.push([-0.60, 2.75, -1.35, 'LSL-A (30%)', lvlA <= 0.34 ? '#065f46' : '#334155', lvlA <= 0.34 ? '#34d399' : '#94a3b8']);
      labels.push([-0.98, 4.42, -1.35, 'LSH-A (85%)', lvlA >= 0.83 ? '#7f1d1d' : '#334155', lvlA >= 0.83 ? '#f87171' : '#94a3b8']);
      statusPanel = { augerOn, pct: Math.round(lvlA * 100), lowActive: lvlA <= 0.34, highActive: lvlA >= 0.83 };
    }
    else {
      // Escena 5: Fase 2 Plug & Play Big Bag + cierre ejecutivo
      g5A.visible = false; g5B.visible = true;
      resFloor.visible = false; resWire.visible = false;
      gBB5B.visible = true;
      const k = smooth(localT / 0.28);
      gBB5B.position.x = lerp(-5.0, -3.35, k);
      guillBBlade.position.x = 0.0; // cerrada aislando sinfin
      ledB.material = M.ledAmber;
      ledALow.material = M.ledOff;
      ledAHigh.material = M.ledOff;
      bb5BBody.scale.y = 0.35 + 0.65 * clamp01((localT - 0.15) / 0.55);

      const ang = -0.95 + localT * 0.55;
      camera.position.set(Math.sin(ang) * 9.8, 4.4 + localT * 0.9, Math.cos(ang) * 9.8);
      camera.lookAt(-1.4, 2.35, 0.55);
      for (let i = 0; i < 60; i++) {
        const u = ((t * 1.4 + i / 60) % 1);
        const pm = partMeshes[i]; pm.visible = true;
        if (u < 0.72) {
          const uu = u / 0.72;
          pm.position.set(lerp(-0.55, -3.35, uu), lerp(2.65, 2.75, uu), 1.35 + Math.sin(i * 4) * 0.06);
        } else {
          const uu = (u - 0.72) / 0.28;
          pm.position.set(-3.35, lerp(2.75, 1.15, uu), 1.35);
        }
      }
      labels.push([-3.35, 3.18, 1.35, 'Big Bag 600 kg (Fase 2)', '#1e3a8a', '#38bdf8']);
      labels.push([0, 2.25, 1.9, 'Guillotina CERRADA', '#92400e', '#fde047']);
      labels.push([-1.85, 2.40, -1.35, 'Ensacadora (0 días parada)', '#064e3b', '#34d399']);
    }

    renderer.render(scene, camera);

    // Composicion 2D HUD nítida sobre frame WebGL
    ctx.drawImage(glCanvas, 0, 0, W, H);

    // Etiquetas 3D proyectadas
    for (const lb of labels) projectLabel(...lb);

    // Barra superior
    ctx.fillStyle = 'rgba(7, 19, 48, 0.88)';
    ctx.fillRect(0, 0, W, 64);
    ctx.fillStyle = '#10b981';
    ctx.fillRect(0, 61, W, 3);

    // Badge NOVAMIX
    ctx.fillStyle = '#059669';
    roundRect(ctx, 20, 14, 108, 34, 7); ctx.fill();
    ctx.fillStyle = '#ffffff'; ctx.font = '900 15px "Segoe UI", Arial, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText('NOVAMIX', 74, 32);

    // Titulo escena
    ctx.textAlign = 'left';
    ctx.fillStyle = '#7dd3fc'; ctx.font = '800 12px "Segoe UI", Arial, sans-serif';
    ctx.fillText(sc.badge, 144, 21);
    ctx.fillStyle = '#ffffff'; ctx.font = '900 19px "Segoe UI", Arial, sans-serif';
    ctx.fillText(sc.title, 144, 42);

    // Indicador lateral sensores en Escena 4
    if (statusPanel) {
      ctx.fillStyle = 'rgba(15, 23, 42, 0.90)';
      ctx.strokeStyle = statusPanel.augerOn ? '#10b981' : '#f59e0b';
      ctx.lineWidth = 2.5;
      roundRect(ctx, W - 292, 82, 270, 146, 12); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#93c5fd'; ctx.font = '800 12px "Segoe UI", Arial, sans-serif';
      ctx.textAlign = 'left';
      ctx.fillText('PANEL T-MZ · CONTROL EN VIVO', W - 274, 104);
      ctx.fillStyle = statusPanel.augerOn ? '#34d399' : '#fde047';
      ctx.font = '900 19px "Segoe UI", Arial, sans-serif';
      ctx.fillText(statusPanel.augerOn ? '▶ SINFÍN: ENCENDIDO' : '⏹ SINFÍN: DETENIDO', W - 274, 132);
      ctx.fillStyle = '#e2e8f0'; ctx.font = '700 14px "Segoe UI", Arial, sans-serif';
      ctx.fillText('Nivel Tolva A: ' + statusPanel.pct + '%', W - 274, 160);
      // Barra nivel
      ctx.fillStyle = '#1e293b'; roundRect(ctx, W - 274, 174, 234, 14, 6); ctx.fill();
      ctx.fillStyle = statusPanel.augerOn ? '#10b981' : '#f59e0b';
      roundRect(ctx, W - 274, 174, 234 * (statusPanel.pct / 100), 14, 6); ctx.fill();
      ctx.fillStyle = '#cbd5e1'; ctx.font = '700 11.5px "Segoe UI", Arial, sans-serif';
      ctx.fillText('LSL-A: 30%   |   LSH-A: 85%   |   LSL-B: OK', W - 274, 208);
    }

    // Placa ejecutiva final (ultimos 2.5 s de Escena 5)
    if (sc.id === 5 && t > TOTAL_DUR - 2.6) {
      const alpha = clamp01((t - (TOTAL_DUR - 2.6)) / 0.55);
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.fillStyle = 'rgba(7, 19, 48, 0.90)';
      ctx.fillRect(0, 0, W, H);
      ctx.strokeStyle = '#10b981'; ctx.lineWidth = 3;
      roundRect(ctx, 180, 195, 920, 310, 20); ctx.fillStyle = '#0f2559'; ctx.fill(); ctx.stroke();
      ctx.textAlign = 'center';
      ctx.fillStyle = '#6ee7b7'; ctx.font = '800 16px "Segoe UI", Arial, sans-serif';
      ctx.fillText('TRASLADO SAN ISIDRO → BODEGA AZUL (COTA)', W / 2, 248);
      ctx.fillStyle = '#ffffff'; ctx.font = '900 34px "Segoe UI", Arial, sans-serif';
      ctx.fillText('NOVAMIX · OPCIÓN 5 VIABLE', W / 2, 298);
      ctx.fillStyle = '#7dd3fc'; ctx.font = '900 22px "Segoe UI", Arial, sans-serif';
      ctx.fillText('OPCIÓN 5A (Bypass): $88,5M Base   |   OPCIÓN 5B (Sinfín Auto): $98,7M Base', W / 2, 360);
      ctx.fillStyle = '#fde047'; ctx.font = '800 18px "Segoe UI", Arial, sans-serif';
      ctx.fillText('0 días de parada en Fase 2 · Hasta $19M ahorrados en retrabajos', W / 2, 412);
      ctx.fillStyle = '#d1fae5'; ctx.font = '700 17px "Segoe UI", Arial, sans-serif';
      ctx.fillText('LISTO PARA VISTO BUENO TÉCNICO Y DE DIRECCIÓN (CEO)', W / 2, 462);
      ctx.restore();
    }

    // Subtitulo inferior
    ctx.fillStyle = 'rgba(7, 19, 48, 0.88)';
    roundRect(ctx, 48, H - 78, W - 96, 56, 12); ctx.fill();
    ctx.fillStyle = '#f8fafc'; ctx.font = '700 18px "Segoe UI", Arial, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(sc.subtitle, W / 2, H - 51);

    // Barra de progreso
    ctx.fillStyle = '#1e293b'; ctx.fillRect(0, H - 6, W, 6);
    ctx.fillStyle = '#10b981'; ctx.fillRect(0, H - 6, W * clamp01(t / TOTAL_DUR), 6);
  }

  async function run() {
    for (let f = 0; f < TOTAL_FRAMES; f++) {
      updateScene(f / FPS);
      const blob = await new Promise(res => outCanvas.toBlob(res, 'image/jpeg', 0.92));
      await fetch('/frame/' + f, { method: 'POST', body: blob });
    }
    await fetch('/done', { method: 'POST', body: 'ok' });
  }
  run();
})();
</script>
</body>
</html>
"""
    html = (
        html.replace("__THREE_JS__", three_js)
        .replace("__FPS__", str(FPS))
        .replace("__TOTAL_FRAMES__", str(total_frames))
        .replace("__TOTAL_DUR__", f"{total_dur:.4f}")
        .replace("__TIMELINE_JSON__", timeline_json)
    )
    scene_html = BUILD_DIR / "scene_render.html"
    scene_html.write_text(html, encoding="utf-8")
    print(f"[2/4] scene_render.html listo ({total_frames} cuadros a {FPS} fps)")
    return scene_html


def render_frames(scene_html: pathlib.Path, total_frames: int):
    print("[3/4] Renderizando cuadros 3D WebGL en Chrome Headless...")
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    for old in FRAMES_DIR.glob("frame_*.jpg"):
        old.unlink()

    done_event = threading.Event()
    received = {"count": 0}
    scene_bytes = scene_html.read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def do_GET(self):
            if self.path.startswith("/scene_render.html"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(scene_bytes)))
                self.end_headers()
                self.wfile.write(scene_bytes)
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            data = self.rfile.read(length)
            if self.path.startswith("/frame/"):
                idx = int(self.path.split("/")[-1])
                (FRAMES_DIR / f"frame_{idx:05d}.jpg").write_bytes(data)
                received["count"] += 1
                if received["count"] % 120 == 0 or received["count"] == total_frames:
                    print(f"   Cuadro {received['count']}/{total_frames}")
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")
            elif self.path == "/done":
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")
                done_event.set()
            else:
                self.send_response(404)
                self.end_headers()

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    url = f"http://127.0.0.1:{port}/scene_render.html"
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [
            CHROME,
            "--headless=new",
            f"--user-data-dir={tmp}",
            "--enable-webgl",
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--ignore-gpu-blocklist",
            "--window-size=1280,720",
            "--disable-background-timer-throttling",
            "--disable-renderer-backgrounding",
            url,
        ]
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ok = done_event.wait(timeout=360)
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
    server.shutdown()
    if not ok or received["count"] < total_frames:
        raise RuntimeError(f"Render incompleto: recibidos {received['count']}/{total_frames} cuadros.")
    print(f"   Todos los {total_frames} cuadros capturados.")


def encode_video(master_wav: pathlib.Path):
    print("[4/4] Compilando MP4 H.264 + AAC con FFmpeg...")
    OUT_VIDEO.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", str(FRAMES_DIR / "frame_%05d.jpg"),
        "-i", str(master_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        "-shortest",
        str(OUT_VIDEO),
    ]
    subprocess.run(cmd, capture_output=True, check=True)
    shutil.copy2(OUT_VIDEO, OUT_ARTIFACT)
    mb = OUT_VIDEO.stat().st_size / (1024 * 1024)
    print(f"[OK] Video generado: {OUT_VIDEO} ({mb:.2f} MB)")


def main():
    t0 = time.time()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    timeline, total_dur, master_wav = generate_audio()
    three_js = extract_threejs()
    scene_html = build_scene_html(three_js, timeline, total_dur)
    render_frames(scene_html, int(round(total_dur * FPS)))
    encode_video(master_wav)
    print(f"Tiempo total: {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
