#!/usr/bin/env python3
"""
Generador de Video 3D Renderizado HD (1280x720, 24 fps, H.264 + AAC)
Explicación Visual Clara — Opción 3 ★ (Sinfín de Traspaso Línea A → Línea B + 3 Sensores + Fase 2 Big Bag)
NOVAMIX Animal Nutrition S.A.S. — Traslado San Isidro -> Bodega Azul Cota
Estética luminosa de estudio arquitectónico (Google/iOS clara, contorno #0f172a).
"""
import json
import pathlib
import shutil
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REPO_ROOT = pathlib.Path(r"C:\Users\ALEJANDRO OCHOA\OneDrive - Nutriavicolajc\PROYECTO-BODEGA-AZUL")
VENDOR_BUNDLE = REPO_ROOT / "01_Visor_CAD_3D" / "vendor" / "three_bundle.min.js"
OUT_VIDEO = REPO_ROOT / "03_Presentaciones_y_Dossier" / "Video_Bypass_Opcion5_NOVAMIX.mp4"
ARTIFACT_DIR = pathlib.Path(r"C:\Users\ALEJANDRO OCHOA\.gemini\antigravity\brain\f1abf06e-11b7-4fb5-9bb5-b460e60334cf")
OUT_ARTIFACT = ARTIFACT_DIR / "Video_Bypass_Opcion5_NOVAMIX.mp4"
BUILD_DIR = ARTIFACT_DIR / "scratch" / "bypass_video_build"
FRAMES_DIR = BUILD_DIR / "frames"

EDGE_TTS = r"C:\Users\ALEJANDRO OCHOA\AppData\Local\Programs\Python\Python312\Scripts\edge-tts.exe"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
FPS = 24
GAP_SEC = 0.35
OUTRO_TAIL_SEC = 1.40

SCENES = [
    {
        "id": 1,
        "badge": "ESCENA 1/5 · OPCIÓN 3 ★ ($116,5M BASE)",
        "title": "LÍNEA A (MEZCLADORA) Y LÍNEA B (ENSACADORA)",
        "text": "Así funciona la Opción 3 recomendada para Bodega Azul. Conservamos las dos tolvas: Línea A recibe de la mezcladora y Línea B mantiene la ensacadora Pesa Pack completamente intacta.",
        "subtitle": "Opción 3 ★ ($116,5M Inox 304 · $112,0M Carbono): Línea A (Mezcladora 1,6 t) y Línea B (Ensacadora EB-30 intacta).",
    },
    {
        "id": 2,
        "badge": "ESCENA 2/5 · SINFÍN DE TRASPASO Ø8\" × 3,5 m",
        "title": "TRASPASO INCLINADO CON REGISTRO DE LIMPIEZA",
        "text": "Entre las dos tolvas instalamos un sinfín inclinado de ocho pulgadas en acero inoxidable. Traslada el producto desde Tolva A hasta Tolva B y cuenta con compuerta de limpieza rápida para evitar contaminación.",
        "subtitle": "Sinfín tubular Ø8\" × 3,5 m: alimenta Tolva B sin modificar la ensacadora e incluye compuerta rápida de limpieza.",
    },
    {
        "id": 3,
        "badge": "ESCENA 3/5 · CONTROL AUTOMÁTICO",
        "title": "3 SENSORES DE PALETA ROTATIVA (30% ↔ 85%)",
        "text": "Tres sensores de paleta controlan el nivel automáticamente: cuando Tolva B baja al treinta por ciento, el sinfín enciende, y al llegar al ochenta y cinco se apaga, dejando la ensacadora siempre calibrada.",
        "subtitle": "Ciclo automático en Tablero T-MZ: bajo 30% (LSL-B) enciende el sinfín; al 85% (LSH-B) se detiene.",
    },
    {
        "id": 4,
        "badge": "ESCENA 4/5 · FASE 2 PLUG & PLAY",
        "title": "BIG BAG 600 kg SIN PARAR LA ENSACADORA",
        "text": "Cuando decidamos instalar la llenadora de Big Bag, se conecta directo a la boca reservada de Línea A. La ensacadora sigue operando en Línea B con cero días de parada y más de catorce millones ahorrados.",
        "subtitle": "Fase 2 en Línea A (Pesa Pack o ENESVAL): 0 días de parada en sacos y ahorro de $14M+ en retrabajos.",
    },
    {
        "id": 5,
        "badge": "ESCENA 5/5 · RESUMEN EJECUTIVO",
        "title": "LISTOS HOY PARA CRECER MAÑANA",
        "text": "Con la Opción 3, Novamix arranca operando con máxima precisión en sacos y deja lista la planta para crecer a Big Bag sin desmontes ni paradas.",
        "subtitle": "Opción 3 ★: $116,5M Base (Inox 304) | $112,0M (Carbono) · Lista para visto bueno técnico y de dirección.",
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
    print("[1/4] Generando locución es-CO-GonzaloNeural con edge-tts...")
    audio_dir = BUILD_DIR / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    for old in audio_dir.glob("scene_*.mp3"):
        old.unlink()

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


def build_scene_html(timeline: list[dict], total_dur: float) -> pathlib.Path:
    total_frames = int(round(total_dur * FPS))
    timeline_json = json.dumps(timeline, ensure_ascii=False)

    html = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<title>NOVAMIX Opción 3 — Video 3D Estudio Luminoso</title>
<style>
  html, body { margin: 0; padding: 0; overflow: hidden; background: #edf3fa; }
  canvas { display: block; }
</style>
</head>
<body>
<canvas id="out" width="1280" height="720"></canvas>
<script src="/vendor/three_bundle.min.js"></script>
<script>
(function() {
  const W = 1280, H = 720, FPS = __FPS__, TOTAL_FRAMES = __TOTAL_FRAMES__, TOTAL_DUR = __TOTAL_DUR__;
  const TIMELINE = __TIMELINE_JSON__;

  const outCanvas = document.getElementById('out');
  const ctx = outCanvas.getContext('2d');

  // WebGLRenderer brillante de estudio arquitectónico (estilo Google / iOS claro)
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: false });
  renderer.setSize(W, H);
  renderer.setPixelRatio(1);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.88;
  renderer.outputEncoding = THREE.sRGBEncoding;
  const glCanvas = renderer.domElement;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xeaf2fb);
  scene.fog = new THREE.FogExp2(0xeaf2fb, 0.011);

  const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 140);

  // Iluminación clara, suave y limpia (sin sombras negras)
  scene.add(new THREE.HemisphereLight(0xffffff, 0x94a3b8, 0.72));
  scene.add(new THREE.AmbientLight(0xffffff, 0.24));
  const keyLight = new THREE.DirectionalLight(0xfff9ef, 1.05);
  keyLight.position.set(11, 16, 12);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  keyLight.shadow.camera.left = -12; keyLight.shadow.camera.right = 12;
  keyLight.shadow.camera.top = 12; keyLight.shadow.camera.bottom = -12;
  keyLight.shadow.bias = -0.0004;
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0xbae6fd, 0.40);
  fillLight.position.set(-12, 8, -10);
  scene.add(fillLight);

  // Materiales claros y precisos
  const M = {
    floor: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.78, metalness: 0.04 }),
    steel: new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.44, metalness: 0.62 }),
    ral7035: new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.36, metalness: 0.42 }),
    deckBlue: new THREE.MeshStandardMaterial({ color: 0x0284c7, roughness: 0.42, metalness: 0.35 }),
    yellow: new THREE.MeshStandardMaterial({ color: 0xfacc15, roughness: 0.32, metalness: 0.12 }),
    inox: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.24, metalness: 0.80 }),
    inoxGlass: new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.18, metalness: 0.45, transparent: true, opacity: 0.32, side: THREE.DoubleSide, depthWrite: false }),
    tubeGlass: new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.14, metalness: 0.25, transparent: true, opacity: 0.26, side: THREE.DoubleSide, depthWrite: false }),
    powder: new THREE.MeshStandardMaterial({ color: 0xf59e0b, roughness: 0.82 }),
    powderLight: new THREE.MeshStandardMaterial({ color: 0xfbbf24, roughness: 0.80 }),
    green: new THREE.MeshStandardMaterial({ color: 0x059669, roughness: 0.34, metalness: 0.25 }),
    lightGreen: new THREE.MeshStandardMaterial({ color: 0x34d399, roughness: 0.34, metalness: 0.22 }),
    orange: new THREE.MeshStandardMaterial({ color: 0xea580c, roughness: 0.36 }),
    red: new THREE.MeshStandardMaterial({ color: 0xdc2626, roughness: 0.36 }),
    goodyearRed: new THREE.MeshStandardMaterial({ color: 0xb91c1c, roughness: 0.52 }),
    blueMotor: new THREE.MeshStandardMaterial({ color: 0x1d4ed8, roughness: 0.32, metalness: 0.45 }),
    bagWhite: new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.72 }),
    sack: new THREE.MeshStandardMaterial({ color: 0xfefce8, roughness: 0.78 }),
    wood: new THREE.MeshStandardMaterial({ color: 0xc08b55, roughness: 0.84 }),
    belt: new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.78 }),
    reserve: new THREE.MeshBasicMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.18, side: THREE.DoubleSide }),
    hmi: new THREE.MeshBasicMaterial({ color: 0x0ea5e9 }),
    screenDark: new THREE.MeshBasicMaterial({ color: 0x0f172a }),
    ledOff: new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.4 }),
    ledGreen: new THREE.MeshBasicMaterial({ color: 0x10b981 }),
    ledRed: new THREE.MeshBasicMaterial({ color: 0xef4444 }),
    ledAmber: new THREE.MeshBasicMaterial({ color: 0xf59e0b }),
  };

  function box(w, h, d, mat, x, y, z) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z);
    m.castShadow = Math.max(w, h, d) >= 0.14;
    m.receiveShadow = true;
    return m;
  }
  function cyl(rt, rb, h, mat, x, y, z, rx=0, rz=0, seg=20) {
    const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat);
    m.position.set(x, y, z);
    m.rotation.set(rx, 0, rz);
    m.castShadow = Math.max(rt * 2, rb * 2, h) >= 0.14;
    m.receiveShadow = true;
    return m;
  }
  function orientBetween(obj, p1, p2) {
    const dir = p2.clone().sub(p1);
    const len = dir.length();
    obj.position.copy(p1).add(p2).multiplyScalar(0.5);
    obj.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
    return len;
  }
  function createSack(w, h, d, upright) {
    const sg = new THREE.Group();
    const g = new THREE.SphereGeometry(0.5, 14, 10); g.scale(w, h, d);
    const body = new THREE.Mesh(g, M.sack); body.castShadow = true; body.receiveShadow = true;
    sg.add(body);
    if (upright) {
      sg.add(box(w * 0.30, 0.04, d * 0.84, M.sack, 0, h * 0.44, 0));
      sg.add(box(0.026, 0.022, d * 0.84, M.ral7035, 0, h * 0.475, 0));
      sg.add(box(w * 0.62, 0.04, d * 0.74, M.sack, 0, -h * 0.43, 0));
    }
    return sg;
  }

  // Piso claro industrial y grilla sutil
  const floor = box(48, 0.2, 34, M.floor, -1.5, -0.1, 0);
  floor.castShadow = false; scene.add(floor);
  const grid = new THREE.GridHelper(36, 36, 0x94a3b8, 0xcbd5e1);
  grid.position.set(-1.5, 0.008, 0); scene.add(grid);

  // =========================================================================
  // MEZZANINE (+4,44 m) + MEZCLADORA 1.600 kg + TABLERO T-MZ + TOLVAS A y B
  // =========================================================================
  const YP = 4.44;
  const xTA = 0.20, zTA = 1.35;   // LÍNEA A (Mezcladora + Big Bag futuro)
  const xTB = 0.20, zTB = -1.35;  // LÍNEA B (Ensacadora EB-30 intacta)

  for (const cx of [-2.2, 2.2]) {
    for (const cz of [-2.65, 2.65]) {
      scene.add(box(0.28, 0.22, 0.28, M.red, cx, 0.11, cz));
      scene.add(box(0.18, YP, 0.18, M.steel, cx, YP / 2, cz));
    }
  }
  scene.add(box(5.0, 0.18, 5.9, M.deckBlue, 0, YP - 0.09, 0));
  scene.add(box(4.88, 0.04, 5.78, M.ral7035, 0, YP + 0.02, 0));

  function rail(x1, z1, x2, z2) {
    const len = Math.hypot(x2 - x1, z2 - z1);
    const ang = Math.atan2(x2 - x1, z2 - z1);
    const rg = new THREE.Group();
    rg.add(box(0.05, 0.06, len, M.yellow, 0, YP + 1.0, len / 2));
    rg.add(box(0.045, 0.045, len, M.yellow, 0, YP + 0.52, len / 2));
    const n = Math.max(2, Math.round(len / 1.4) + 1);
    for (let i = 0; i < n; i++) rg.add(box(0.045, 1.0, 0.045, M.yellow, 0, YP + 0.5, (i / (n - 1)) * len));
    rg.position.set(x1, 0, z1); rg.rotation.y = ang;
    scene.add(rg);
  }
  rail(-2.4, -2.85, 2.4, -2.85);
  rail(2.4, -2.85, 2.4, 2.85);
  rail(-2.4, 2.85, 2.4, 2.85);
  rail(-2.4, -2.85, -2.4, 2.85);

  // Tablero T-MZ en esquina Noroeste P2
  scene.add(box(0.95, 1.50, 0.36, M.ral7035, -1.55, YP + 0.77, -2.35));
  scene.add(box(0.42, 1.32, 0.04, M.red, -1.78, YP + 0.77, -2.15));
  scene.add(box(0.42, 1.32, 0.04, M.blueMotor, -1.32, YP + 0.77, -2.15));

  // Mezcladora Horizontal 1.600 kg sobre Línea A (z = +1,35)
  scene.add(cyl(0.60, 0.60, 2.15, M.inox, xTA, YP - 0.12, zTA, Math.PI / 2, 0));
  scene.add(box(1.26, 0.88, 2.18, M.inox, xTA, YP + 0.44, zTA));
  scene.add(box(1.36, 0.06, 2.28, M.ral7035, xTA, YP + 0.90, zTA));
  scene.add(box(0.58, 0.54, 0.54, M.blueMotor, xTA, YP + 0.42, zTA + 1.36));
  scene.add(box(0.72, 0.66, 0.18, M.yellow, xTA, YP + 0.42, zTA + 1.12));

  // TOLVA A (Línea A — Mezcladora) translúcida con nivel interno de premezcla
  const coneA = new THREE.Mesh(new THREE.ConeGeometry(1.22, 1.88, 4), M.inoxGlass);
  coneA.position.set(xTA, 3.48, zTA); coneA.rotation.set(Math.PI, Math.PI / 4, 0); scene.add(coneA);
  const wireA = new THREE.Mesh(new THREE.ConeGeometry(1.23, 1.89, 4), new THREE.MeshBasicMaterial({ color: 0x334155, wireframe: true }));
  wireA.position.set(xTA, 3.48, zTA); wireA.rotation.set(Math.PI, Math.PI / 4, 0); scene.add(wireA);
  const fillA = new THREE.Mesh(new THREE.ConeGeometry(1.00, 1.30, 4), M.powder);
  fillA.position.set(xTA, 3.24, zTA); fillA.rotation.set(Math.PI, Math.PI / 4, 0); scene.add(fillA);

  // Guillotina bajo Tolva A (Verde = abierta en Op3; cambia a Ámbar en Fase 2 Big Bag)
  const guillA = box(0.48, 0.14, 0.48, M.green, xTA, 2.48, zTA);
  scene.add(guillA);
  // Brida ciega Oeste (para futuro Big Bag)
  scene.add(box(0.14, 0.34, 0.38, M.ledAmber, xTA - 0.46, 2.62, zTA));

  // TOLVA B (Línea B — Ensacadora) translúcida con nivel DINÁMICO animado
  const coneB = new THREE.Mesh(new THREE.ConeGeometry(0.95, 1.76, 4), M.inoxGlass);
  coneB.position.set(xTB, 3.46, zTB); coneB.rotation.set(Math.PI, Math.PI / 4, 0); scene.add(coneB);
  const wireB = new THREE.Mesh(new THREE.ConeGeometry(0.96, 1.77, 4), new THREE.MeshBasicMaterial({ color: 0x065f46, wireframe: true }));
  wireB.position.set(xTB, 3.46, zTB); wireB.rotation.set(Math.PI, Math.PI / 4, 0); scene.add(wireB);
  const fillB = new THREE.Mesh(new THREE.ConeGeometry(0.80, 1.38, 4), M.powderLight);
  fillB.position.set(xTB, 3.28, zTB); fillB.rotation.set(Math.PI, Math.PI / 4, 0); scene.add(fillB);

  // =========================================================================
  // SINFÍN INCLINADO DE TRASPASO Ø8" × 3,5 m (Tolva A -> Tolva B) + 3 SENSORES
  // =========================================================================
  const pAug1 = new THREE.Vector3(xTA, 2.38, zTA + 0.12);
  const pAug2 = new THREE.Vector3(xTB, 4.46, zTB);
  const augDir = pAug2.clone().sub(pAug1);
  const augLen = augDir.length();
  const augGrp = new THREE.Group();
  orientBetween(augGrp, pAug1, pAug2);
  augGrp.add(new THREE.Mesh(new THREE.CylinderGeometry(0.118, 0.118, augLen, 20, 1, true), M.tubeGlass));
  const augSpin = new THREE.Group();
  augSpin.add(cyl(0.026, 0.026, augLen - 0.10, M.steel, 0, 0, 0));
  const hPts = [];
  for (let i = 0; i <= 110; i++) {
    const f = i / 110, a = f * 10 * Math.PI * 2;
    hPts.push(new THREE.Vector3(Math.cos(a) * 0.082, (f - 0.5) * (augLen - 0.16), Math.sin(a) * 0.082));
  }
  augSpin.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(hPts), 120, 0.018, 6, false), M.inox));
  augGrp.add(augSpin);
  scene.add(augGrp);

  // Partículas doradas moviéndose dentro del sinfín
  const augParts = [];
  for (let i = 0; i < 24; i++) {
    const sp = new THREE.Mesh(new THREE.SphereGeometry(0.042, 8, 6), M.powder);
    augGrp.add(sp);
    augParts.push({ m: sp, off: i / 24 });
  }

  // Bota de admisión + compuerta naranja de registro rápido
  scene.add(box(0.42, 0.30, 0.44, M.inox, xTA, 2.34, zTA + 0.06));
  const cleanDoor = box(0.28, 0.22, 0.09, M.orange, xTA, 2.34, zTA + 0.31);
  scene.add(cleanDoor);
  // Motorreductor superior azul + guarda amarilla + chute a Tolva B
  scene.add(box(0.38, 0.34, 0.40, M.blueMotor, xTB, 4.72, zTB - 0.10));
  scene.add(box(0.44, 0.38, 0.12, M.yellow, xTB, 4.72, zTB - 0.34));
  scene.add(box(0.26, 0.28, 0.26, M.green, xTB, 4.42, zTB));

  // 3 Sensores de paleta rotativa (LSL-A, LSL-B 30%, LSH-B 85%)
  scene.add(box(0.22, 0.15, 0.16, M.steel, xTA - 0.56, 3.05, zTA));
  const ledA = new THREE.Mesh(new THREE.SphereGeometry(0.095, 14, 14), M.ledAmber);
  ledA.position.set(xTA - 0.72, 3.05, zTA); scene.add(ledA);

  scene.add(box(0.22, 0.15, 0.16, M.steel, xTB - 0.42, 3.12, zTB));
  const ledBLow = new THREE.Mesh(new THREE.SphereGeometry(0.095, 14, 14), M.ledGreen);
  ledBLow.position.set(xTB - 0.58, 3.12, zTB); scene.add(ledBLow);

  scene.add(box(0.22, 0.15, 0.16, M.steel, xTB - 0.68, 4.02, zTB));
  const ledBHigh = new THREE.Mesh(new THREE.SphereGeometry(0.095, 14, 14), M.ledOff);
  ledBHigh.position.set(xTB - 0.84, 4.02, zTB); scene.add(ledBHigh);

  // =========================================================================
  // LÍNEA B: ENSACADORA PESA PACK EB-30-DS-AC (MODELO FIEL AL PLANO JJ & CIA)
  // =========================================================================
  const gEB = new THREE.Group();
  gEB.position.set(xTB, 0, zTB);
  // Brida + manga + doble tornillo inclinado + doble motor trasero
  gEB.add(box(0.56, 0.05, 0.56, M.inox, 0, 2.58, 0));
  gEB.add(box(0.42, 0.34, 0.42, M.belt, 0, 2.38, 0));
  const fEB = new THREE.Group();
  fEB.position.set(0, 2.02, 0); fEB.rotation.z = -0.32;
  fEB.add(box(2.04, 0.22, 0.34, M.inox, -0.08, 0.03, 0));
  fEB.add(cyl(0.088, 0.088, 2.06, M.ral7035, -0.08, -0.03, -0.095, 0, Math.PI / 2));
  fEB.add(cyl(0.088, 0.088, 2.06, M.ral7035, -0.08, -0.03, 0.095, 0, Math.PI / 2));
  fEB.add(box(0.20, 0.34, 0.44, M.steel, 1.07, 0.01, 0));
  fEB.add(box(0.22, 0.26, 0.03, M.yellow, 1.07, 0.01, 0.23));
  for (const mz of [-0.11, 0.11]) fEB.add(cyl(0.09, 0.09, 0.28, M.blueMotor, 1.30, 0.02, mz, 0, Math.PI / 2));
  gEB.add(fEB);
  // Cabezal pesador + actuador superior + pórtico independiente + saco colgado
  gEB.add(box(0.44, 0.38, 0.44, M.inox, -1.12, 2.38, 0));
  gEB.add(cyl(0.055, 0.055, 0.38, M.inox, -1.12, 2.74, 0));
  gEB.add(cyl(0.16, 0.11, 0.46, M.inox, -1.12, 1.96, 0));
  gEB.add(box(0.24, 0.28, 0.14, M.ral7035, -1.12, 1.88, 0.46));
  gEB.add(box(0.16, 0.08, 0.02, M.screenDark, -1.12, 1.95, 0.535));
  for (const sz of [-0.46, 0.46]) {
    gEB.add(box(0.08, 2.66, 0.08, M.steel, -0.66, 1.33, sz));
    gEB.add(box(0.56, 0.08, 0.08, M.steel, -0.90, 2.64, sz));
  }
  const hangBag = createSack(0.26, 0.66, 0.36, true);
  hangBag.position.set(-1.12, 1.08, 0); gEB.add(hangBag);
  // Banda horizontal verde BC-300 (3,0 m)
  for (const sz of [-0.24, 0.24]) {
    gEB.add(box(3.0, 0.12, 0.04, M.ral7035, -2.35, 0.50, sz));
    gEB.add(cyl(0.013, 0.013, 2.9, M.inox, -2.35, 0.78, sz * 0.94, 0, Math.PI / 2));
    gEB.add(cyl(0.013, 0.013, 2.9, M.inox, -2.35, 1.00, sz * 0.94, 0, Math.PI / 2));
  }
  gEB.add(box(2.96, 0.032, 0.42, M.green, -2.35, 0.54, 0));
  for (const lx of [-1.05, -2.35, -3.65]) for (const sz of [-0.22, 0.22]) gEB.add(box(0.055, 0.48, 0.055, M.steel, lx, 0.25, sz));
  // Pedestal costura PC-F900AT-AC (lado Sur +Z para despejar columna Norte)
  gEB.add(box(0.54, 0.06, 0.54, M.steel, -2.35, 0.03, 0.56));
  gEB.add(box(0.11, 1.86, 0.11, M.ral7035, -2.35, 0.96, 0.56));
  gEB.add(box(1.10, 0.032, 0.032, M.steel, -2.35, 2.02, 0.56));
  gEB.add(box(0.28, 0.24, 0.22, M.blueMotor, -2.35, 1.38, 0.02));
  gEB.add(cyl(0.022, 0.052, 0.16, M.bagWhite, -2.42, 1.60, 0.04));
  gEB.add(cyl(0.022, 0.052, 0.16, M.bagWhite, -2.28, 1.60, 0.04));
  // Banda inclinada guardas verdes BTI-250 (2,5 m)
  const incEB = new THREE.Group();
  incEB.position.set(-3.85, 0.55, 0); incEB.rotation.z = -0.459;
  for (const sz of [-0.30, 0.30]) {
    incEB.add(box(2.49, 0.14, 0.04, M.ral7035, -1.245, 0, sz));
    incEB.add(box(2.45, 0.24, 0.032, M.green, -1.245, 0.13, sz * 1.03));
    incEB.add(box(2.45, 0.03, 0.042, M.lightGreen, -1.245, 0.255, sz * 1.03));
  }
  incEB.add(box(2.45, 0.032, 0.54, M.belt, -1.245, 0.05, 0));
  incEB.add(cyl(0.09, 0.09, 0.26, M.blueMotor, -2.22, -0.08, 0.42, Math.PI / 2, 0));
  incEB.add(box(0.24, 0.20, 0.07, M.yellow, -2.30, -0.02, 0.34));
  const ebInclSacks = [];
  for (let i = 0; i < 2; i++) {
    const sf = createSack(0.46, 0.17, 0.34, false);
    sf.position.set(-0.4 - i * 1.05, 0.15, 0); incEB.add(sf); ebInclSacks.push(sf);
  }
  gEB.add(incEB);
  for (const [lx, lh] of [[-4.30, 0.72], [-5.68, 1.40]]) for (const sz of [-0.28, 0.28]) gEB.add(box(0.06, lh, 0.06, M.steel, lx, lh / 2 + 0.02, sz));
  const ebHorizSacks = [];
  for (let i = 0; i < 3; i++) {
    const s = createSack(0.24, 0.64, 0.34, true);
    s.position.set(-1.55 - i * 0.78, 0.87, 0); gEB.add(s); ebHorizSacks.push(s);
  }
  // Estiba de salida
  gEB.add(box(1.18, 0.14, 0.98, M.wood, -6.75, 0.07, 0));
  for (const sx of [-0.28, 0.28]) for (const sz of [-0.22, 0.22]) {
    const sk = createSack(0.46, 0.17, 0.34, false); sk.position.set(-6.75 + sx, 0.23, sz); gEB.add(sk);
  }
  scene.add(gEB);

  // =========================================================================
  // LÍNEA A (FASE 2 PLUG & PLAY): ZONA RESERVADA + BIG BAG PESA PACK JBPV-1000
  // =========================================================================
  const bxBB = -3.30, bzBB = zTA;
  const gReserve = new THREE.Group();
  gReserve.add(box(2.60, 0.03, 2.60, M.reserve, bxBB, 0.02, bzBB));
  gReserve.add(box(2.60, 2.75, 2.60, new THREE.MeshBasicMaterial({ color: 0x0284c7, wireframe: true }), bxBB, 1.38, bzBB));
  scene.add(gReserve);

  const gBB = new THREE.Group();
  const fBB = new THREE.Group();
  const bbLen = orientBetween(fBB, new THREE.Vector3(xTA, 2.48, zTA), new THREE.Vector3(bxBB, 3.42, bzBB));
  fBB.add(cyl(0.10, 0.10, bbLen, M.inox, 0, 0, -0.10));
  fBB.add(cyl(0.076, 0.076, bbLen, M.ral7035, 0, 0, 0.10));
  fBB.add(cyl(0.085, 0.085, 0.24, M.blueMotor, 0, -bbLen / 2 - 0.18, -0.10));
  gBB.add(fBB);
  gBB.add(box(0.52, 0.42, 0.54, M.inox, bxBB, 3.40, bzBB));
  gBB.add(cyl(0.18, 0.18, 0.09, M.steel, bxBB, 2.68, bzBB));
  gBB.add(box(0.22, 0.14, 0.14, M.red, bxBB, 2.68, bzBB + 0.26));
  gBB.add(cyl(0.14, 0.16, 0.46, M.bagWhite, bxBB, 2.34, bzBB));
  for (const dx of [-0.75, 0.75]) for (const dz of [-0.75, 0.75]) gBB.add(box(0.08, 2.76, 0.08, M.ral7035, bxBB + dx, 1.38, bzBB + dz));
  for (const dz of [-0.75, 0.75]) gBB.add(box(1.58, 0.08, 0.08, M.ral7035, bxBB, 2.74, bzBB + dz));
  for (const dx of [-0.75, 0.75]) gBB.add(box(0.08, 0.08, 1.58, M.ral7035, bxBB + dx, 2.74, bzBB));
  // 4 resortes Goodyear rojos + 2 vibradores azules + mataburro amarillo + mesa vibrante + Big Bag 600 kg
  gBB.add(box(1.66, 0.06, 2.12, M.steel, bxBB, 0.03, bzBB));
  for (const dx of [-0.74, 0.74]) for (const dz of [-0.95, 0.95]) {
    const sg = new THREE.SphereGeometry(0.115, 14, 10); sg.scale(1, 0.72, 1);
    const sp = new THREE.Mesh(sg, M.goodyearRed); sp.position.set(bxBB + dx, 0.14, bzBB + dz); gBB.add(sp);
  }
  for (const dz of [-0.95, 0.95]) gBB.add(cyl(0.095, 0.095, 0.28, M.blueMotor, bxBB, 0.25, bzBB + dz, 0, Math.PI / 2));
  gBB.add(box(1.40, 0.09, 1.40, M.inox, bxBB, 0.24, bzBB));
  gBB.add(box(1.20, 0.14, 1.00, M.wood, bxBB, 0.36, bzBB));
  const bbPts = [new THREE.Vector2(0.01,0), new THREE.Vector2(0.42,0), new THREE.Vector2(0.52,0.3), new THREE.Vector2(0.55,0.75), new THREE.Vector2(0.49,1.15), new THREE.Vector2(0.38,1.38), new THREE.Vector2(0.18,1.52), new THREE.Vector2(0.01,1.52)];
  const bbLathe = new THREE.Mesh(new THREE.LatheGeometry(bbPts, 20), M.bagWhite);
  bbLathe.position.set(bxBB, 0.43, bzBB); bbLathe.castShadow = true; gBB.add(bbLathe);
  gBB.add(cyl(0.055, 0.055, 1.56, M.yellow, bxBB - 0.94, 0.13, bzBB, Math.PI / 2, 0));
  gBB.add(box(0.48, 0.70, 0.22, M.ral7035, bxBB - 0.26, 1.46, bzBB + 0.86));
  gBB.add(box(0.30, 0.19, 0.02, M.hmi, bxBB - 0.26, 1.60, bzBB + 0.975));
  gBB.visible = false;
  scene.add(gBB);

  // =========================================================================
  // HELPERS DE INTERPOLACIÓN Y HUD CLARO (ESTILO GOOGLE / iOS)
  // =========================================================================
  const clamp01 = v => Math.max(0, Math.min(1, v));
  const smooth = v => { const t = clamp01(v); return t * t * (3 - 2 * t); };
  const lerp = (a, b, t) => a + (b - a) * t;

  function roundRect(c, x, y, w, h, r) {
    c.beginPath(); c.moveTo(x+r,y); c.lineTo(x+w-r,y); c.quadraticCurveTo(x+w,y,x+w,y+r);
    c.lineTo(x+w,y+h-r); c.quadraticCurveTo(x+w,y+h,x+w-r,y+h); c.lineTo(x+r,y+h);
    c.quadraticCurveTo(x,y+h,x,y+h-r); c.lineTo(x,y+r); c.quadraticCurveTo(x,y,x+r,y); c.closePath();
  }
  function proj3D(x, y, z) {
    const v = new THREE.Vector3(x, y, z).project(camera);
    if (v.z > 1) return null;
    return { x: (v.x * 0.5 + 0.5) * W, y: (-v.y * 0.5 + 0.5) * H };
  }
  function callout(x, y, z, text, borderCol, bgCol, dx=0, dy=-34) {
    const p = proj3D(x, y, z);
    if (!p) return;
    ctx.save();
    ctx.font = '800 13.5px "Segoe UI", Arial, sans-serif';
    const tw = ctx.measureText(text).width;
    const bw = tw + 18, bh = 28;
    let bx = p.x + dx - bw / 2, by = p.y + dy - bh / 2;
    bx = Math.max(20, Math.min(W - bw - 20, bx));
    by = Math.max(96, Math.min(H - 102, by));
    // Línea guía con contorno blanco + color
    ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 4.2;
    ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(bx + bw / 2, by + bh / 2); ctx.stroke();
    ctx.strokeStyle = borderCol; ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(bx + bw / 2, by + bh / 2); ctx.stroke();
    ctx.fillStyle = borderCol; ctx.beginPath(); ctx.arc(p.x, p.y, 4.5, 0, Math.PI * 2); ctx.fill();
    // Pastilla blanca con contorno oscuro
    ctx.fillStyle = bgCol || '#ffffff';
    roundRect(ctx, bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = '#0f172a'; ctx.lineWidth = 1.8; ctx.stroke();
    ctx.fillStyle = '#0f172a'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(text, bx + bw / 2, by + bh / 2 + 0.5);
    ctx.restore();
  }

  function activeSceneAt(t) {
    for (const sc of TIMELINE) if (t >= sc.start && t < sc.end) return sc;
    return TIMELINE[TIMELINE.length - 1];
  }

  function updateAndRender(t) {
    const sc = activeSceneAt(t);
    const localU = clamp01((t - sc.start) / Math.max(0.1, sc.end - sc.start));

    // Animaciones continuas de máquinas
    augSpin.rotation.y += 0.14;
    ebHorizSacks.forEach((s, i) => { s.position.x = -1.35 - ((t * 0.28 + i * 0.333) % 1) * 2.30; });
    ebInclSacks.forEach((s, i) => { s.position.x = -0.22 - ((t * 0.32 + i * 0.50) % 1) * 1.98; });
    augParts.forEach(p => {
      const f = (t * 0.45 + p.off) % 1;
      const a = f * 20 * Math.PI;
      p.m.position.set(Math.cos(a) * 0.065, (f - 0.5) * (augLen - 0.14), Math.sin(a) * 0.065);
    });

    // Nivel dinámico de Tolva B (entre 25% y 88%) en Escena 3
    let levelB = 0.65;
    if (sc.id === 3) {
      const cyc = (t * 0.36) % 1;
      levelB = cyc < 0.55 ? lerp(0.24, 0.88, cyc / 0.55) : lerp(0.88, 0.24, (cyc - 0.55) / 0.45);
    }
    const augerOn = (sc.id !== 3) || levelB < 0.85;
    fillB.scale.y = 0.35 + levelB * 0.65;
    fillB.position.y = 2.66 + levelB * 0.64;
    ledBLow.material = (levelB <= 0.34) ? M.ledGreen : M.ledOff;
    ledBHigh.material = (levelB >= 0.82) ? M.ledRed : M.ledOff;
    augParts.forEach(p => { p.m.visible = augerOn; });

    // Fase 2 Big Bag visible en Escenas 4 y 5
    const showBB = (sc.id >= 4);
    gBB.visible = showBB;
    gReserve.visible = !showBB;
    guillA.material = showBB ? M.ledAmber : M.green;
    if (showBB) {
      const sIn = sc.id === 4 ? smooth(localU * 2.4) : 1;
      gBB.position.y = lerp(-2.2, 0, sIn);
    }

    // Coreografía de cámara (luminosa, sin cortes bruscos)
    let cp, ct;
    if (sc.id === 1) {
      const a = lerp(-0.82, -0.32, smooth(localU));
      cp = [Math.cos(a) * 11.2 - 1.2, lerp(6.2, 5.0, smooth(localU)), Math.sin(a) * 11.2 + 0.5];
      ct = [-1.4, 2.5, 0.0];
    } else if (sc.id === 2) {
      cp = [lerp(-5.2, -4.6, localU), lerp(4.0, 3.6, localU), lerp(2.2, 0.6, localU)];
      ct = [0.2, 3.35, 0.1];
    } else if (sc.id === 3) {
      cp = [lerp(-4.6, -4.2, localU), 3.7, lerp(-2.4, -1.6, localU)];
      ct = [-0.2, 3.35, -0.6];
    } else if (sc.id === 4) {
      const a = lerp(0.55, 0.92, smooth(localU));
      cp = [-2.6 + Math.cos(a) * 7.8, lerp(4.8, 3.6, smooth(localU)), bzBB + Math.sin(a) * 7.2];
      ct = [-2.1, 1.85, 0.3];
    } else {
      const a = lerp(0.95, 1.65, smooth(localU));
      cp = [-1.6 + Math.sin(a) * 10.6, 5.4, Math.cos(a) * 10.6];
      ct = [-1.8, 2.1, 0.0];
    }
    camera.position.set(...cp);
    camera.lookAt(...ct);

    renderer.render(scene, camera);
    ctx.drawImage(glCanvas, 0, 0);

    // =====================================================================
    // OVERLAY HUD CLARO (GOOGLE / iOS BLANCO CON CONTORNO #0f172a)
    // =====================================================================
    // Barra superior de título
    ctx.fillStyle = 'rgba(255, 255, 255, 0.95)';
    roundRect(ctx, 22, 16, W - 44, 66, 14); ctx.fill();
    ctx.strokeStyle = '#0f172a'; ctx.lineWidth = 2.0; ctx.stroke();

    // Pastilla badge auto-ajustable al ancho real del texto
    ctx.font = '900 11.5px "Segoe UI", Arial, sans-serif';
    const badgeW = Math.max(240, ctx.measureText(sc.badge).width + 24);
    ctx.fillStyle = sc.id === 4 ? '#1d4ed8' : '#059669';
    roundRect(ctx, 36, 26, badgeW, 22, 6); ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillText(sc.badge, 48, 37.5);

    ctx.fillStyle = '#0f172a'; ctx.font = '900 22px "Segoe UI", Arial, sans-serif';
    ctx.fillText(sc.title, 36, 65);

    // Logo NOVAMIX derecha
    ctx.fillStyle = '#eff6ff';
    roundRect(ctx, W - 166, 28, 128, 42, 9); ctx.fill();
    ctx.strokeStyle = '#1d4ed8'; ctx.lineWidth = 1.6; ctx.stroke();
    ctx.fillStyle = '#1e3a8a'; ctx.font = '900 15px "Segoe UI", Arial, sans-serif';
    ctx.textAlign = 'center'; ctx.fillText('NOVAMIX', W - 102, 43);
    ctx.fillStyle = '#334155'; ctx.font = '700 10.5px "Segoe UI", Arial, sans-serif';
    ctx.fillText('Bodega Azul Cota', W - 102, 59);

    // Callouts contextuales 3D por escena
    if (sc.id === 1) {
      callout(xTA, YP + 0.85, zTA, 'LÍNEA A · Mezcladora 1,6 t', '#1d4ed8', '#eff6ff', 40, -32);
      callout(xTB, 3.35, zTB, 'TOLVA B · Línea B', '#059669', '#ecfdf5', -35, -36);
      callout(xTB - 2.35, 1.35, zTB, 'Ensacadora EB-30-DS-AC', '#059669', '#ffffff', -65, 58);
      callout(bxBB, 0.25, bzBB, 'Zona Libre Big Bag (Fase 2)', '#0284c7', '#e0f2fe', -20, -48);
    } else if (sc.id === 2) {
      callout(xTA, 3.55, 0.0, 'Sinfín Inox Ø8" × 3,5 m', '#059669', '#ecfdf5', -10, -56);
      callout(xTA, 2.34, zTA + 0.31, 'Registro rápido limpieza', '#ea580c', '#fff7ed', 75, 42);
      callout(xTB, 4.72, zTB - 0.10, 'Motorreductor superior', '#1d4ed8', '#eff6ff', -75, -38);
    } else if (sc.id === 3) {
      callout(xTA - 0.72, 3.05, zTA, 'LSL-A · Hay producto', '#d97706', '#fef3c7', 92, 0);
      callout(xTB - 0.58, 3.12, zTB, 'LSL-B (30%) · ENCIENDE', '#059669', '#ecfdf5', -110, 34);
      callout(xTB - 0.84, 4.02, zTB, 'LSH-B (85%) · APAGA', '#dc2626', '#fef2f2', -110, -28);

      // Tarjeta HUD lateral: Indicador EN VIVO de nivel Tolva B
      ctx.save();
      ctx.fillStyle = 'rgba(255,255,255,0.96)';
      roundRect(ctx, W - 270, 118, 244, 244, 14); ctx.fill();
      ctx.strokeStyle = '#0f172a'; ctx.lineWidth = 2.0; ctx.stroke();
      ctx.fillStyle = '#0f172a'; ctx.font = '900 13.5px "Segoe UI", Arial, sans-serif';
      ctx.textAlign = 'center'; ctx.fillText('CONTROL AUTOMÁTICO', W - 148, 142);
      ctx.fillStyle = '#334155'; ctx.font = '700 11.5px "Segoe UI", Arial, sans-serif';
      ctx.fillText('Nivel Tolva B (Ensacadora)', W - 148, 160);
      // Tanque barra vertical
      const gx = W - 210, gy = 180, gw = 54, gh = 132;
      ctx.fillStyle = '#f1f5f9'; roundRect(ctx, gx, gy, gw, gh, 8); ctx.fill();
      ctx.strokeStyle = '#334155'; ctx.lineWidth = 1.6; ctx.stroke();
      const fh = Math.max(8, (gh - 6) * levelB);
      ctx.fillStyle = augerOn ? '#10b981' : '#f59e0b';
      roundRect(ctx, gx + 3, gy + gh - 3 - fh, gw - 6, fh, 5); ctx.fill();
      // Líneas 85% y 30%
      ctx.strokeStyle = '#dc2626'; ctx.lineWidth = 2; ctx.setLineDash([4,2]);
      ctx.beginPath(); ctx.moveTo(gx - 8, gy + gh * 0.15); ctx.lineTo(gx + gw + 8, gy + gh * 0.15); ctx.stroke();
      ctx.strokeStyle = '#059669';
      ctx.beginPath(); ctx.moveTo(gx - 8, gy + gh * 0.70); ctx.lineTo(gx + gw + 8, gy + gh * 0.70); ctx.stroke();
      ctx.setLineDash([]);
      ctx.textAlign = 'left'; ctx.font = '800 11.5px "Segoe UI", Arial, sans-serif';
      ctx.fillStyle = '#dc2626'; ctx.fillText('85% APAGA', gx + gw + 14, gy + gh * 0.15 + 4);
      ctx.fillStyle = '#059669'; ctx.fillText('30% ENCIENDE', gx + gw + 14, gy + gh * 0.70 + 4);
      ctx.fillStyle = '#0f172a'; ctx.font = '900 15px "Segoe UI", Arial, sans-serif';
      ctx.textAlign = 'center'; ctx.fillText(Math.round(levelB * 100) + '%', gx + gw / 2, gy + gh / 2);
      ctx.fillStyle = augerOn ? '#059669' : '#64748b';
      roundRect(ctx, W - 246, 326, 196, 24, 6); ctx.fill();
      ctx.fillStyle = '#ffffff'; ctx.font = '900 11.5px "Segoe UI", Arial, sans-serif';
      ctx.fillText(augerOn ? '● SINFÍN ENCENDIDO' : '■ SINFÍN EN ESPERA', W - 148, 338.5);
      ctx.restore();
    } else if (sc.id === 4) {
      callout(bxBB, 2.25, bzBB, 'Big Bag JBPV-1000 (600 kg)', '#1d4ed8', '#eff6ff', -95, -52);
      callout(xTA, 2.48, zTA, 'Guillotina cerrada · Fase 2', '#d97706', '#fef3c7', 120, -48);
      callout(xTB - 2.35, 1.35, zTB, 'Línea B operando (0 parada)', '#059669', '#ecfdf5', -85, 72);
    } else {
      // Tarjeta ejecutiva final clara
      ctx.save();
      ctx.fillStyle = 'rgba(255,255,255,0.95)';
      roundRect(ctx, 220, 492, W - 440, 128, 16); ctx.fill();
      ctx.strokeStyle = '#065f46'; ctx.lineWidth = 2.6; ctx.stroke();
      ctx.fillStyle = '#059669'; ctx.font = '900 13.5px "Segoe UI", Arial, sans-serif';
      ctx.textAlign = 'center'; ctx.fillText('★ OPCIÓN 3 RECOMENDADA · INGENIERÍA NOVAMIX', W / 2, 520);
      ctx.fillStyle = '#0f172a'; ctx.font = '900 28px "Segoe UI", Arial, sans-serif';
      ctx.fillText('$116,5M Inox 304  |  $112,0M Carbono', W / 2, 558);
      ctx.fillStyle = '#1e3a8a'; ctx.font = '800 15px "Segoe UI", Arial, sans-serif';
      ctx.fillText('0 días de parada en Fase 2  ·  $14M+ ahorrados en retrabajos', W / 2, 594);
      ctx.restore();
    }

    // Subtítulo inferior claro y legible
    ctx.fillStyle = 'rgba(255, 255, 255, 0.96)';
    roundRect(ctx, 42, H - 78, W - 84, 54, 12); ctx.fill();
    ctx.strokeStyle = '#0f172a'; ctx.lineWidth = 1.8; ctx.stroke();
    ctx.fillStyle = '#0f172a'; ctx.font = '800 17.5px "Segoe UI", Arial, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(sc.subtitle, W / 2, H - 51);

    // Barra de progreso
    ctx.fillStyle = '#cbd5e1'; ctx.fillRect(0, H - 6, W, 6);
    ctx.fillStyle = '#059669'; ctx.fillRect(0, H - 6, W * clamp01(t / TOTAL_DUR), 6);
  }

  async function run() {
    for (let f = 0; f < TOTAL_FRAMES; f++) {
      updateAndRender(f / FPS);
      const blob = await new Promise(res => outCanvas.toBlob(res, 'image/jpeg', 0.88));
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
        html.replace("__FPS__", str(FPS))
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
    bundle_bytes = VENDOR_BUNDLE.read_bytes()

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
            elif self.path.startswith("/vendor/three_bundle.min.js"):
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(bundle_bytes)))
                self.end_headers()
                self.wfile.write(bundle_bytes)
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
                if received["count"] % 150 == 0 or received["count"] == total_frames:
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
    threading.Thread(target=server.serve_forever, daemon=True).start()

    url = f"http://127.0.0.1:{port}/scene_render.html"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        cmd = [
            CHROME,
            "--headless=new",
            f"--user-data-dir={tmp}",
            "--enable-webgl",
            "--disable-gpu-sandbox",
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist",
            "--window-size=1280,720",
            "--disable-background-timer-throttling",
            "--disable-renderer-backgrounding",
            url,
        ]
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ok = done_event.wait(timeout=780)
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
    server.shutdown()
    if not ok or received["count"] < total_frames:
        raise RuntimeError(f"Render incompleto: recibidos {received['count']}/{total_frames} cuadros.")
    print(f"   Todos los {total_frames} cuadros capturados.")


def encode_video(master_wav: pathlib.Path, timeline: list[dict], total_dur: float):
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
    print(f"[OK] Video generado: {OUT_VIDEO} ({mb:.2f} MB, {total_dur:.2f}s)")
    # Guardar metadatos de línea de tiempo para verificación de fotogramas clave
    (BUILD_DIR / "timeline.json").write_text(json.dumps({"total_dur": total_dur, "scenes": timeline}, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    t0 = time.time()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    timeline, total_dur, master_wav = generate_audio()
    scene_html = build_scene_html(timeline, total_dur)
    render_frames(scene_html, int(round(total_dur * FPS)))
    encode_video(master_wav, timeline, total_dur)
    print(f"TOTAL_DUR={total_dur:.2f}s | Tiempo build: {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
