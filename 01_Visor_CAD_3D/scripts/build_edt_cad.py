import csv
import json
import pathlib
import re
import subprocess

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
REPO_DIR = BASE_DIR.parent
CSV_PATH = REPO_DIR / '02_Presupuesto_y_EDT' / 'EDT_y_Presupuesto_Maestro_NOVAMIX.csv'
SOURCE_HTML = BASE_DIR / 'Visor_CAD_3D_ENESVAL_NOVAMIX.html'
OUTPUT_HTML = BASE_DIR / 'Visor_CAD_3D_Montaje_EDT_NOVAMIX.html'
CAPTURE_DIR = BASE_DIR / 'capturas_verificacion'


def parse_edt_csv(csv_path: pathlib.Path):
    items = []
    summaries = {}
    with csv_path.open('r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, delimiter=';')
        for row in reader:
            code = (row.get('EDT') or '').strip()
            if not code:
                continue
            rec = {
                'edt': code,
                'actividad': (row.get('Actividad / Rubro') or '').strip(),
                'responsable': (row.get('Responsable') or '').strip(),
                'ivaRegimen': (row.get('Regimen IVA') or '').strip(),
                'ops': {}
            }
            for op in ['Op1', 'Op2', 'Op3', 'Op4A', 'Op4B']:
                base = int(float((row.get(f'{op} Base Sin IVA') or '0').strip() or 0))
                iva = int(float((row.get(f'{op} IVA') or '0').strip() or 0))
                tot = int(float((row.get(f'{op} Total Con IVA') or '0').strip() or 0))
                rec['ops'][op] = {'base': base, 'iva': iva, 'total': tot}

            if code[0].isdigit():
                items.append(rec)
            else:
                summaries[code] = rec
    return items, summaries


def extract_embedded_libs(source_html_path: pathlib.Path):
    text = source_html_path.read_text(encoding='utf-8')
    scripts = re.findall(r'<script>\s*([\s\S]*?)\s*</script>', text)
    assert len(scripts) >= 3, f'Se esperaban >=3 scripts embebidos, encontrados: {len(scripts)}'
    return scripts[0], scripts[1]


HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Visor CAD 3D — Montaje Planta NOVAMIX por EDT (Bodega Azul Cota 30×10 m)</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body { width: 100%; height: 100%; overflow: hidden; font-family: 'Segoe UI', Roboto, Arial, sans-serif; background: #0b1120; color: #f8fafc; }
    #canvas-wrap { position: fixed; inset: 0; }
    #labels-wrap { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 10; }

    .lbl3d {
      position: absolute; transform: translate(-50%, -100%);
      background: rgba(15, 23, 42, 0.90); color: #f8fafc;
      border: 1px solid #475569; border-radius: 5px; padding: 2px 6px;
      font-size: 9.6px; font-weight: 800; white-space: nowrap;
      box-shadow: 0 2px 8px rgba(0,0,0,0.45); pointer-events: auto; cursor: pointer;
      transition: transform 0.1s;
    }
    .lbl3d:hover { transform: translate(-50%, -105%) scale(1.06); z-index: 15; border-color: #fde047; }
    .lbl3d.rack { background: rgba(154, 52, 18, 0.88); border-color: #fb923c; font-size: 8.6px; padding: 1px 4px; }
    .lbl3d.edt { background: rgba(6, 78, 59, 0.94); border-color: #34d399; color: #ecfdf5; }
    .lbl3d.edt b { color: #fde047; }
    .lbl3d.civil { background: rgba(30, 58, 138, 0.92); border-color: #60a5fa; color: #eff6ff; }
    .lbl3d.civil b { color: #fde047; }
    .lbl3d.net { background: rgba(120, 53, 15, 0.92); border-color: #f59e0b; color: #fef3c7; }

    /* Barra superior */
    .topbar {
      position: fixed; top: 8px; left: 8px; right: 8px; z-index: 30;
      display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;
      background: rgba(15, 23, 42, 0.94); backdrop-filter: blur(8px);
      border: 1px solid #334155; border-radius: 10px; padding: 6px 11px;
      box-shadow: 0 8px 24px rgba(0,0,0,0.45);
    }
    .brand .kicker { font-size: 9px; font-weight: 800; color: #38bdf8; text-transform: uppercase; letter-spacing: 0.5px; }
    .brand h1 { font-size: 12.4px; font-weight: 900; color: #ffffff; }

    .mode-switch { display: flex; gap: 3px; background: #0f172a; padding: 3px; border-radius: 7px; border: 1px solid #334155; flex-wrap: wrap; }
    .mbtn {
      border: none; background: transparent; color: #94a3b8;
      padding: 4.5px 7.5px; border-radius: 5px; font-size: 9.8px; font-weight: 800; cursor: pointer;
    }
    .mbtn:hover { color: #ffffff; background: #1e293b; }
    .mbtn.active { background: #059669; color: #ffffff; box-shadow: 0 0 8px rgba(16,185,129,0.4); }

    .cam-btns { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; }
    .btn {
      border: 1px solid #475569; background: #1e293b; color: #e2e8f0;
      border-radius: 6px; padding: 4.5px 7.5px; font-size: 9.8px; font-weight: 700; cursor: pointer;
    }
    .btn:hover { background: #334155; border-color: #38bdf8; }
    .btn.active { background: #0284c7; border-color: #7dd3fc; color: #ffffff; }

    /* Restaurar barra/paneles */
    .topbar-restore {
      position: fixed; top: 8px; left: 8px; z-index: 32; display: none;
      align-items: center; gap: 4px; flex-wrap: wrap;
      background: rgba(15, 23, 42, 0.92); backdrop-filter: blur(6px);
      border: 1.5px solid #38bdf8; border-radius: 8px; padding: 4px 8px;
      box-shadow: 0 4px 14px rgba(0,0,0,0.45);
    }
    .topbar-restore .rbtn {
      border: 1px solid #475569; background: #1e293b; color: #fde047;
      border-radius: 5px; padding: 3px 7px; font-size: 10px; font-weight: 900; cursor: pointer;
    }
    .topbar-restore .rbtn.mode { color: #e2e8f0; font-weight: 800; font-size: 9.5px; }
    .topbar-restore .rbtn.mode.active { background: #059669; border-color: #6ee7b7; color: #ffffff; }

    .restore-left-btn, .restore-right-btn {
      position: fixed; z-index: 26; display: none;
      background: rgba(15, 23, 42, 0.92); color: #fde047;
      border-radius: 8px; padding: 5px 10px; font-size: 10.2px; font-weight: 900; cursor: pointer;
      box-shadow: 0 4px 14px rgba(0,0,0,0.4);
    }
    .restore-left-btn { left: 8px; border: 1.5px solid #38bdf8; }
    .restore-right-btn { right: 8px; border: 1.5px solid #10b981; }

    /* Panel Izquierdo */
    .panel-left {
      position: fixed; top: 96px; left: 8px; z-index: 25; width: 274px;
      overflow-y: auto; background: rgba(15, 23, 42, 0.92); backdrop-filter: blur(8px);
      border: 1px solid #334155; border-radius: 10px; padding: 9px 11px; font-size: 10.8px;
    }
    .ptitle-row {
      display: flex; justify-content: space-between; align-items: center;
      margin-bottom: 6px; padding-bottom: 4px; border-bottom: 1px solid #334155;
    }
    .ptitle { font-size: 10.2px; font-weight: 900; color: #fde047; text-transform: uppercase; }
    .min-btn {
      background: #1e293b; color: #93c5fd; border: 1px solid #475569; border-radius: 4px;
      padding: 1px 6px; font-size: 9.5px; font-weight: 800; cursor: pointer;
    }
    .min-btn:hover { background: #334155; color: #ffffff; }

    .chk-row { display: flex; align-items: center; gap: 6px; margin-bottom: 4px; cursor: pointer; font-size: 10.3px; }
    .chk-row input { accent-color: #38bdf8; }

    .opt-box {
      margin: 7px 0; padding: 6px 8px; border-radius: 6px;
      background: rgba(217, 119, 6, 0.16); border: 1px solid #f59e0b; display: none;
    }
    .opt-box label { color: #fde047; font-weight: 800; font-size: 10px; }

    .inspector {
      margin-top: 7px; padding: 8px; border-radius: 7px;
      background: #0f172a; border: 1.5px solid #38bdf8;
    }
    .inspector .badge { display: inline-block; background: #0284c7; color: #ffffff; font-size: 9px; font-weight: 900; padding: 1px 6px; border-radius: 4px; margin-bottom: 4px; }
    .inspector h3 { font-size: 11px; color: #38bdf8; margin-bottom: 3px; }
    .inspector .price { font-size: 11.4px; font-weight: 900; color: #fde047; margin-bottom: 3px; }
    .inspector .resp { font-size: 9.5px; color: #6ee7b7; font-weight: 700; margin-bottom: 4px; }
    .inspector p { font-size: 9.7px; color: #cbd5e1; line-height: 1.35; }

    .stage-list { margin-top: 8px; padding-top: 7px; border-top: 1px solid #334155; }
    .stage-card {
      background: #1e293b; border-left: 3px solid #475569; border-radius: 4px;
      padding: 4.5px 6px; margin-bottom: 4px; cursor: pointer; font-size: 9.6px; line-height: 1.28;
    }
    .stage-card:hover { background: #334155; }
    .stage-card.done { border-left-color: #10b981; }
    .stage-card.current { background: rgba(2, 132, 199, 0.28); border-left-color: #fde047; }
    .stage-card strong { color: #fde047; display: block; }

    /* Panel Derecho EDT */
    .panel-right {
      position: fixed; top: 96px; right: 8px; z-index: 25; width: 356px;
      overflow-y: auto; background: rgba(15, 23, 42, 0.94); backdrop-filter: blur(8px);
      border: 1.5px solid #10b981; border-radius: 10px; padding: 9px 11px; font-size: 10px;
    }
    .phdr { display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; padding-bottom: 4px; border-bottom: 1px solid #475569; }
    .phdr h2 { font-size: 10.6px; font-weight: 900; color: #6ee7b7; }

    .kpi-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 5px; margin-bottom: 6px; }
    .kpi-box { background: #0f172a; border: 1px solid #334155; border-radius: 6px; padding: 5px 7px; }
    .kpi-box .klbl { font-size: 8.6px; color: #94a3b8; font-weight: 800; text-transform: uppercase; }
    .kpi-box .kval { font-size: 11.4px; color: #fde047; font-weight: 900; margin-top: 1px; }
    .kpi-box .ksub { font-size: 8.5px; color: #6ee7b7; }

    table.ptbl { width: 100%; border-collapse: collapse; font-size: 9.2px; }
    table.ptbl td { padding: 3px 4px; border-bottom: 1px solid #1e293b; color: #e2e8f0; vertical-align: top; }
    table.ptbl td.code { font-weight: 900; color: #38bdf8; white-space: nowrap; width: 38px; }
    table.ptbl td.num { text-align: right; font-weight: 700; white-space: nowrap; }
    table.ptbl tr.sec td { background: #1e3a8a; color: #bfdbfe; font-weight: 900; font-size: 9.3px; }
    table.ptbl tr.item { cursor: pointer; }
    table.ptbl tr.item:hover { background: rgba(56, 189, 248, 0.18); }
    table.ptbl tr.item.excluded td { color: #64748b; text-decoration: line-through; opacity: 0.58; }
    table.ptbl tr.item.active-stage td { background: rgba(16, 185, 129, 0.15); }
    table.ptbl tr.item.pending-stage td { opacity: 0.45; }
    table.ptbl tr.tot td { background: #064e3b; color: #6ee7b7; font-weight: 900; font-size: 9.8px; padding: 4px; }
    table.ptbl tr.sub td { background: #1e293b; color: #fde047; font-weight: 800; }

    /* Barra inferior Timeline EDT */
    .timeline-bar {
      position: fixed; bottom: 8px; left: 50%; transform: translateX(-50%); z-index: 30;
      width: min(920px, calc(100vw - 16px));
      background: rgba(15, 23, 42, 0.95); backdrop-filter: blur(8px);
      border: 1.5px solid #38bdf8; border-radius: 10px; padding: 7px 12px;
      box-shadow: 0 10px 30px rgba(0,0,0,0.55);
    }
    .tl-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 6px; }
    .tl-controls { display: flex; align-items: center; gap: 5px; }
    .tl-btn {
      border: 1px solid #475569; background: #1e293b; color: #f8fafc;
      border-radius: 6px; padding: 4px 9px; font-size: 10px; font-weight: 800; cursor: pointer;
    }
    .tl-btn:hover { background: #334155; border-color: #38bdf8; }
    .tl-btn.play { background: linear-gradient(135deg, #059669, #047857); border-color: #6ee7b7; }
    .tl-btn.play.running { background: linear-gradient(135deg, #dc2626, #991b1b); border-color: #fca5a5; }
    .tl-title { font-size: 11px; font-weight: 900; color: #fde047; }
    .tl-cost { font-size: 10.2px; font-weight: 800; color: #6ee7b7; }
    .tl-steps { display: grid; grid-template-columns: repeat(7, 1fr); gap: 4px; }
    .tl-chip {
      border: 1px solid #334155; background: #0f172a; color: #94a3b8;
      border-radius: 6px; padding: 4px 5px; font-size: 9px; font-weight: 800;
      text-align: center; cursor: pointer; transition: all 0.12s;
    }
    .tl-chip:hover { border-color: #38bdf8; color: #ffffff; }
    .tl-chip.done { background: rgba(6, 78, 59, 0.65); border-color: #10b981; color: #d1fae5; }
    .tl-chip.current { background: #0284c7; border-color: #fde047; color: #ffffff; box-shadow: 0 0 8px rgba(56,189,248,0.45); }
  </style>
</head>
<body>
  <div id="canvas-wrap"></div>
  <div id="labels-wrap"></div>

  <!-- RESTAURAR BARRA SUPERIOR -->
  <div class="topbar-restore" id="topbar-restore">
    <button class="rbtn" onclick="toggleTopbar(true)">➕ Barra</button>
    <button class="rbtn mode active" id="rm-Op1" onclick="setOption('Op1')">Op 1</button>
    <button class="rbtn mode" id="rm-Op2" onclick="setOption('Op2')">Op 2</button>
    <button class="rbtn mode" id="rm-Op3" onclick="setOption('Op3')">Op 3</button>
    <button class="rbtn mode" id="rm-Op4A" onclick="setOption('Op4A')">Op 4A</button>
    <button class="rbtn mode" id="rm-Op4B" onclick="setOption('Op4B')">Op 4B*</button>
  </div>

  <button class="restore-left-btn" id="btn-restore-left" onclick="toggleLeftPanel(true)">➕ Capas / Etapas</button>
  <button class="restore-right-btn" id="btn-restore-right" onclick="toggleRightPanel(true)">📋 EDT y Costos</button>

  <!-- BARRA SUPERIOR -->
  <div class="topbar" id="topbar">
    <div class="brand">
      <div class="kicker">CAD 3D Escala 1:1 — Montaje Nueva Planta Bodega Azul Cota (30×10 m) · Vinculado a EDT Maestra</div>
      <h1>Simulador de Montaje por EDT — NOVAMIX Animal Nutrition S.A.S.</h1>
    </div>

    <div class="mode-switch">
      <button class="mbtn active" id="m-Op1" onclick="setOption('Op1')">Op 1 · Completa ($394M)</button>
      <button class="mbtn" id="m-Op2" onclick="setOption('Op2')">Op 2 · Big Bag ($360,8M)</button>
      <button class="mbtn" id="m-Op3" onclick="setOption('Op3')">Op 3 · Intermedia ($81,7M)</button>
      <button class="mbtn" id="m-Op4A" onclick="setOption('Op4A')">Op 4A · Base Amp. ($70M)</button>
      <button class="mbtn" id="m-Op4B" onclick="setOption('Op4B')">Op 4B* · Mínima ($37,8M)</button>
    </div>

    <div class="cam-btns">
      <button class="btn active" onclick="setView('iso', this)">📐 Isométrica</button>
      <button class="btn" onclick="setView('top', this)">⬆️ Planta</button>
      <button class="btn" onclick="setView('mueble', this)">🏗️ Mueble / Mezcl.</button>
      <button class="btn" onclick="setView('redes', this)">⚡ Redes / Aceite</button>
      <button class="btn" onclick="setView('empaque', this)">📦 Big Bag / Sacos</button>
      <button class="btn" onclick="setView('oficinas', this)">🏢 Oficinas / Cota</button>
      <button class="btn" onclick="toggleLeftPanel()">🗂️ Capas</button>
      <button class="btn" onclick="toggleRightPanel()">📋 EDT</button>
      <button class="btn" style="border-color:#38bdf8;color:#fde047;" onclick="toggleTopbar(false)">➖ Barra</button>
      <button class="btn" style="border-color:#10b981;color:#6ee7b7;" onclick="minimizeAllPanels()">🖥️ Vista Limpia</button>
    </div>
  </div>

  <!-- PANEL IZQUIERDO -->
  <div class="panel-left" id="panel-left">
    <div class="ptitle-row">
      <span class="ptitle">Capas CAD y Control</span>
      <button class="min-btn" onclick="toggleLeftPanel(false)">➖ Minimizar</button>
    </div>

    <label class="chk-row"><input type="checkbox" id="chk-lbl-edt" checked onchange="updateLabelVis()" /> Etiquetas Rubros EDT</label>
    <label class="chk-row"><input type="checkbox" id="chk-lbl-rk" checked onchange="updateLabelVis()" /> Numeración Racks (R-01 a R-17)</label>
    <label class="chk-row"><input type="checkbox" id="chk-walls" checked onchange="toggleLayer('walls', this.checked)" /> Muros Perimetrales y Portón</label>
    <label class="chk-row"><input type="checkbox" id="chk-roof" onchange="toggleLayer('roof', this.checked)" /> 🏗️ Techo y Cerchas (Separado)</label>
    <label class="chk-row"><input type="checkbox" id="chk-conn" checked onchange="toggleLayer('redes', this.checked)" /> ⚡ Puentes Aéreos (Eléct./Aceite/Aire)</label>
    <label class="chk-row"><input type="checkbox" id="chk-anim" checked onchange="animOn = this.checked" /> Animación Operación (Etapa 6)</label>

    <div class="opt-box" id="op3-oil-box">
      <label class="chk-row" style="margin:0;">
        <input type="checkbox" id="chk-op3-oil" onchange="refreshScene()" />
        + Opcional 5.1 Tanque Aceite ($8,5M Base)
      </label>
    </div>

    <div class="inspector">
      <span class="badge" id="insp-badge">EDT GENERAL</span>
      <h3 id="insp-title">Montaje Integral Bodega Azul</h3>
      <div class="price" id="insp-price">Opción 1 · $394.000.000 Base / $467.383.700 c/IVA</div>
      <div class="resp" id="insp-resp">Haz clic en cualquier rubro de la EDT o equipo 3D</div>
      <p id="insp-desc">Usa la barra inferior para recorrer paso a paso cómo se construye y monta la planta desde bodega vacía hasta operación completa.</p>
    </div>

    <div class="stage-list">
      <div class="ptitle" style="margin-bottom:5px;">Secuencia de Montaje (Clic)</div>
      <div id="stage-cards-wrap"></div>
    </div>
  </div>

  <!-- PANEL DERECHO: TABLA EDT -->
  <div class="panel-right" id="panel-right">
    <div class="phdr">
      <h2 id="edt-panel-title">EDT MAESTRA — OPCIÓN 1</h2>
      <button class="min-btn" onclick="toggleRightPanel(false)">➖ Minimizar</button>
    </div>

    <div class="kpi-grid">
      <div class="kpi-box">
        <div class="klbl">Total Opción (Base)</div>
        <div class="kval" id="kpi-base">$0</div>
        <div class="ksub" id="kpi-iva">IVA: $0</div>
      </div>
      <div class="kpi-box">
        <div class="klbl">Total con IVA</div>
        <div class="kval" id="kpi-total">$0</div>
        <div class="ksub" id="kpi-exec">Montado: 100%</div>
      </div>
    </div>

    <table class="ptbl">
      <tbody id="edt-tbody"></tbody>
    </table>
  </div>

  <!-- TIMELINE INFERIOR DE MONTAJE -->
  <div class="timeline-bar" id="timeline-bar">
    <div class="tl-top">
      <div class="tl-controls">
        <button class="tl-btn" onclick="stepStage(-1)">⏮ Anterior</button>
        <button class="tl-btn play" id="btn-play" onclick="togglePlay()">▶️ Reproducir Montaje</button>
        <button class="tl-btn" onclick="stepStage(1)">⏭ Siguiente</button>
      </div>
      <div class="tl-title" id="tl-title">Etapa 6/6: Planta Operando (100% Montaje Completado)</div>
      <div class="tl-cost" id="tl-cost">Acumulado montado: $0 Base</div>
    </div>
    <div class="tl-steps" id="tl-steps"></div>
  </div>

  <script>
__THREE_JS__
  </script>
  <script>
__ORBIT_JS__
  </script>
  <script>
    const EDT_ITEMS = __EDT_ITEMS_JSON__;
    const EDT_SUMMARIES = __EDT_SUMMARIES_JSON__;

    const STAGES = [
      { id: 0, short: '0. Vacía', name: 'Bodega Azul Vacía (Base Civil)', desc: 'Estructura civil existente en Parcelas de Cota: losa 30×10 m, muros perimetrales, portón Oeste y placa base de oficinas.' },
      { id: 1, short: '1. Cap. 3 Civil', name: 'Cap. 3: Adecuación Bodega Cota', desc: 'Sellado de rejillas (3.1), cuarto de herramientas Drywall R-07 (3.4), cielo raso PVC (3.2a), división oficina gerencia (3.2b) y 6 reflectores LED (3.3).' },
      { id: 2, short: '2. Cap. 1 Racks', name: 'Cap. 1: Racks (17) y Equipos Pesados', desc: 'Montaje de los 17 Racks de 5 niveles (1.2), ubicación de Planta Eléctrica y traslado del Montacargas Eléctrico con pantógrafo (1.7).' },
      { id: 3, short: '3. Cap. 4 Torre', name: 'Cap. 1.6 y 4: Mueble, Mezcladora y Polvos', desc: 'Armado y soldadura del Mueble (+4,44 m) y caracol (1.6), anclajes (4.2), Mezcladora 1.600 kg empotrada (1.5), Tolva de Relleno (4.3), Aspiración Ø6" (4.4) y 5 LED IP65 (4.5).' },
      { id: 4, short: '4. Cap. 5–6 Redes', name: 'Cap. 4.1, 5 y 6: Puentes Aéreos y Control', desc: 'Acometida eléctrica aérea y Tablero T-MZ (4.1/6.1), Tanque Pesaje Aceite Inox 30 kg (5.1), Hidráulica PVC 1" (5.2) y Neumática Galv 3/4" (5.3).' },
      { id: 5, short: '5. Cap. 7 Empaque', name: 'Cap. 7: Líneas de Empaque (Sacos y Big Bag)', desc: 'Mini-Tolva H=90 cm en Tolva A (7.1.1), Ensacadora 25 kg y puesta en marcha (7.1.2/7.1.3), Estación Big Bag Pesa Pack 600 kg + Inflado (7.2.1/7.2.2).' },
      { id: 6, short: '6. Operando', name: 'Planta Operando (100% Montaje Completado)', desc: 'Todas las etapas instaladas, pruebas en carga y operación continua de producción y empaque en Bodega Azul.' }
    ];

    // Asignación de cada rubro EDT a su etapa constructiva (1..5; 0 = origen/admin San Isidro)
    const EDT_STAGE_MAP = {
      '1.1': 0, '1.3': 0, '1.4': 0, '2.1': 0, '2.2a': 0, '2.2b': 0, '2.3': 0,
      '3.1': 1, '3.2a': 1, '3.2b': 1, '3.3a': 1, '3.3b': 1, '3.4a': 1, '3.4b': 1,
      '1.2': 2, '1.7': 2,
      '1.5': 3, '1.6': 3, '4.2': 3, '4.3': 3, '4.4': 3, '4.5a': 3, '4.5b': 3,
      '4.1': 4, '5.1': 4, '5.2': 4, '5.3': 4, '6.1': 4,
      '7.1.1': 5, '7.1.2': 5, '7.1.3': 5, '7.2.1': 5, '7.2.2': 5, '7.2.3': 5
    };

    const OPTION_LABELS = {
      Op1: 'Opción 1 — Planta Completa + Big Bag + Mejoras',
      Op2: 'Opción 2 — Mueble Cortado + Big Bag (600 kg)',
      Op3: 'Opción 3 — Traslado Intermedio con Mejoras',
      Op4A: 'Opción 4A — Traslado Base Ampliado',
      Op4B: 'Opción 4B* — Traslado Mínimo Optimizado'
    };

    let currentOption = 'Op1';
    let currentStage = 6;
    let animOn = true;
    let playTimer = null;

    function fmtCOP(v) {
      return '$' + Math.round(v || 0).toLocaleString('es-CO');
    }
    function fmtM(v) {
      return '$' + ((v || 0) / 1e6).toFixed(1).replace('.', ',') + 'M';
    }

    function isItemIncluded(item, op) {
      if (item.edt === '5.1' && op === 'Op3') {
        const chk = document.getElementById('chk-op3-oil');
        return chk ? chk.checked : false;
      }
      if (item.edt === '1.5') return op === 'Op1' || op === 'Op2' || op === 'Op3' || op === 'Op4A' || op === 'Op4B'; // La mezcladora física siempre se traslada
      if (item.edt === '7.1.2' || item.edt === '7.1.3') {
        // En Op2 no hay reubicación de ensacadora bajo Tolva A; en Op1, Op3, Op4A, Op4B sí existe ensacadora
        return op !== 'Op2';
      }
      if (item.edt === '6.1' || item.edt === '1.1' || item.edt === '2.1' || item.edt === '2.3' || item.edt === '7.2.3') {
        return true;
      }
      return (item.ops[op] && item.ops[op].base > 0);
    }

    function getItemCost(item, op) {
      if (item.edt === '5.1' && op === 'Op3') {
        const chk = document.getElementById('chk-op3-oil');
        if (chk && chk.checked) return { base: 8500000, iva: 1615000, total: 10115000 };
      }
      return item.ops[op] || { base: 0, iva: 0, total: 0 };
    }

    // =========================================================================
    // CONFIGURACIÓN DE PANELES MINIMIZABLES
    // =========================================================================
    function syncLayout() {
      const tb = document.getElementById('topbar');
      const tbHidden = (tb.style.display === 'none');
      const yTop = tbHidden ? 46 : ((tb ? tb.offsetHeight : 76) + 12);
      const tl = document.getElementById('timeline-bar');
      const yBot = (tl && tl.style.display !== 'none') ? (tl.offsetHeight + 16) : 14;
      const maxH = `calc(100vh - ${yTop + yBot}px)`;
      document.getElementById('panel-left').style.top = yTop + 'px';
      document.getElementById('panel-right').style.top = yTop + 'px';
      document.getElementById('panel-left').style.maxHeight = maxH;
      document.getElementById('panel-right').style.maxHeight = maxH;
      document.getElementById('btn-restore-left').style.top = yTop + 'px';
      document.getElementById('btn-restore-right').style.top = (tbHidden ? 8 : yTop) + 'px';
    }
    window.addEventListener('load', syncLayout);
    window.addEventListener('resize', syncLayout);

    function toggleTopbar(forceOpen) {
      const tb = document.getElementById('topbar');
      const rb = document.getElementById('topbar-restore');
      const open = (typeof forceOpen === 'boolean') ? forceOpen : (tb.style.display === 'none');
      tb.style.display = open ? 'flex' : 'none';
      rb.style.display = open ? 'none' : 'flex';
      syncLayout();
    }
    function toggleLeftPanel(forceOpen) {
      const p = document.getElementById('panel-left');
      const b = document.getElementById('btn-restore-left');
      const open = (typeof forceOpen === 'boolean') ? forceOpen : (p.style.display === 'none');
      p.style.display = open ? 'block' : 'none';
      b.style.display = open ? 'none' : 'block';
    }
    function toggleRightPanel(forceOpen) {
      const p = document.getElementById('panel-right');
      const b = document.getElementById('btn-restore-right');
      const open = (typeof forceOpen === 'boolean') ? forceOpen : (p.style.display === 'none');
      p.style.display = open ? 'block' : 'none';
      b.style.display = open ? 'none' : 'block';
    }
    function minimizeAllPanels() {
      toggleTopbar(false);
      toggleLeftPanel(false);
      toggleRightPanel(false);
    }

    // =========================================================================
    // ESCENA THREE.JS (1:1 BODEGA AZUL COTA 30x10x7.40 m)
    // =========================================================================
    const wrap = document.getElementById('canvas-wrap');
    const labelsWrap = document.getElementById('labels-wrap');

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0b1120);

    const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.1, 180);
    camera.position.set(14.0, 22.0, 23.0);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    wrap.appendChild(renderer.domElement);

    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.target.set(17.5, 2.2, 5.2);
    controls.maxPolarAngle = Math.PI / 2 - 0.01;

    scene.add(new THREE.AmbientLight(0xffffff, 0.70));
    const sun = new THREE.DirectionalLight(0xffffff, 0.88);
    sun.position.set(20, 35, 18);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.camera.left = -22; sun.shadow.camera.right = 22;
    sun.shadow.camera.top = 22; sun.shadow.camera.bottom = -22;
    scene.add(sun);
    const fill = new THREE.DirectionalLight(0x93c5fd, 0.36);
    fill.position.set(-14, 15, -14);
    scene.add(fill);

    const M = {
      floor: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.58, metalness: 0.05 }),
      steelPlate: new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.40, metalness: 0.75 }),
      ral7035: new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.38, metalness: 0.45 }),
      ral5002: new THREE.MeshStandardMaterial({ color: 0x1d4ed8, roughness: 0.35, metalness: 0.35 }),
      darkSteel: new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.48, metalness: 0.62 }),
      deckBlue: new THREE.MeshStandardMaterial({ color: 0x0369a1, roughness: 0.45, metalness: 0.35 }),
      inox: new THREE.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.20, metalness: 0.88 }),
      inoxWarm: new THREE.MeshStandardMaterial({ color: 0xdbe4ee, roughness: 0.28, metalness: 0.78 }),
      yellow: new THREE.MeshStandardMaterial({ color: 0xfacc15, roughness: 0.32 }),
      amberPipe: new THREE.MeshStandardMaterial({ color: 0xd97706, roughness: 0.35 }),
      rackOrange: new THREE.MeshStandardMaterial({ color: 0xea580c, roughness: 0.45 }),
      rackBlue: new THREE.MeshStandardMaterial({ color: 0x1e40af, roughness: 0.45 }),
      bag: new THREE.MeshStandardMaterial({ color: 0xfefce8, roughness: 0.78 }),
      bigbag: new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.68 }),
      powder: new THREE.MeshStandardMaterial({ color: 0xfde047, roughness: 0.85 }),
      wood: new THREE.MeshStandardMaterial({ color: 0xc28e5c, roughness: 0.85 }),
      belt: new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.75 }),
      greenEq: new THREE.MeshStandardMaterial({ color: 0x059669, roughness: 0.38, metalness: 0.3 }),
      lightGreen: new THREE.MeshStandardMaterial({ color: 0x34d399, roughness: 0.35, metalness: 0.3 }),
      wall: new THREE.MeshStandardMaterial({ color: 0xf8fafc, transparent: true, opacity: 0.25, side: THREE.DoubleSide }),
      roofSheet: new THREE.MeshStandardMaterial({ color: 0x94a3b8, transparent: true, opacity: 0.30, side: THREE.DoubleSide }),
      officeWall: new THREE.MeshStandardMaterial({ color: 0xfef3c7, transparent: true, opacity: 0.48, side: THREE.DoubleSide }),
      pvcCeiling: new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.30, transparent: true, opacity: 0.82, side: THREE.DoubleSide }),
      glass: new THREE.MeshStandardMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.42, roughness: 0.1 }),
      redCab: new THREE.MeshStandardMaterial({ color: 0xdc2626, roughness: 0.38, metalness: 0.25 }),
      drywall: new THREE.MeshStandardMaterial({ color: 0xede9fe, roughness: 0.7 }),
      pvcPipe: new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.3 }),
      galvPipe: new THREE.MeshStandardMaterial({ color: 0x94a3b8, metalness: 0.75, roughness: 0.28 }),
      ledGlow: new THREE.MeshBasicMaterial({ color: 0xe0f2fe }),
      ledBeam: new THREE.MeshBasicMaterial({ color: 0xbae6fd, transparent: true, opacity: 0.14, side: THREE.DoubleSide }),
      skin: new THREE.MeshStandardMaterial({ color: 0xfdba74, roughness: 0.7 }),
      vest: new THREE.MeshStandardMaterial({ color: 0x22c55e, roughness: 0.5 })
    };

    const layers = {
      walls: new THREE.Group(),
      roof: new THREE.Group(),
      redes: new THREE.Group()
    };
    layers.roof.visible = false;
    Object.values(layers).forEach(g => scene.add(g));

    // Grupos 3D indexados por rubro EDT
    const edtGroups = {};
    function getEdtGroup(code, parent) {
      if (!edtGroups[code]) {
        const g = new THREE.Group();
        (parent || scene).add(g);
        edtGroups[code] = g;
      }
      return edtGroups[code];
    }

    function box(w, h, d, mat, x, y, z) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
      m.position.set(x, y, z);
      m.castShadow = true; m.receiveShadow = true;
      return m;
    }
    function cyl(rt, rb, h, mat, x, y, z, rx = 0, rz = 0) {
      const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, 24), mat);
      m.position.set(x, y, z);
      m.rotation.set(rx, 0, rz);
      m.castShadow = true; m.receiveShadow = true;
      return m;
    }

    const clickables = [];
    const focusMap = {};
    const labels3D = [];

    function registerItem(obj, key, edtCode, title, desc, camPos, tgtPos, lblText, lblType) {
      obj.userData = { key, edtCode, title, desc };
      obj.traverse(c => { if (c.isMesh) { c.userData = obj.userData; clickables.push(c); } });
      focusMap[key] = { edtCode, title, desc, camPos, tgtPos };
      if (edtCode && !focusMap['EDT_' + edtCode]) {
        focusMap['EDT_' + edtCode] = focusMap[key];
      }
      if (lblText) {
        const div = document.createElement('div');
        div.className = 'lbl3d ' + (lblType || '');
        div.innerHTML = lblText;
        div.onclick = () => focusKey(key);
        labelsWrap.appendChild(div);
        labels3D.push({ div, pos: new THREE.Vector3(...tgtPos), type: lblType || 'edt', refObj: obj });
      }
    }

    // =========================================================================
    // ETAPA 0: BODEGA AZUL BASE (30×10×7.40 m)
    // =========================================================================
    scene.add(box(30, 0.16, 10, M.floor, 15, -0.08, 5));
    const grid = new THREE.GridHelper(30, 30, 0x64748b, 0xcbd5e1);
    grid.position.set(15, 0.01, 5);
    grid.scale.z = 10 / 30;
    scene.add(grid);

    // Demarcación amarilla pasillo Norte y patio trasero
    scene.add(box(24.0, 0.015, 0.09, M.yellow, 17.0, 0.01, 1.15));
    scene.add(box(21.0, 0.015, 0.09, M.yellow, 15.5, 0.01, 3.80));
    scene.add(box(0.09, 0.015, 5.20, M.yellow, 28.75, 0.01, 6.40));

    // Flecha Norte
    const northMarker = new THREE.Group();
    northMarker.add(box(1.3, 0.03, 0.36, M.ral5002, 16.0, 0.02, -0.55));
    const nArrow = new THREE.Mesh(new THREE.ConeGeometry(0.32, 0.65, 4), M.yellow);
    nArrow.position.set(16.0, 0.05, -1.0); nArrow.rotation.x = -Math.PI / 2; nArrow.rotation.z = Math.PI / 4;
    northMarker.add(nArrow);
    scene.add(northMarker);

    // Muros perimetrales y Portón Oeste
    layers.walls.add(box(30, 7.4, 0.14, M.wall, 15, 3.7, -0.07));
    layers.walls.add(box(30, 7.4, 0.14, M.wall, 15, 3.7, 10.07));
    layers.walls.add(box(0.14, 7.4, 10, M.wall, 30.07, 3.7, 5));
    layers.walls.add(box(0.14, 7.4, 4.5, M.wall, -0.07, 3.7, 2.25));
    layers.walls.add(box(0.14, 2.9, 5.0, M.wall, -0.07, 5.95, 7.0));
    layers.walls.add(box(0.18, 4.5, 0.16, M.yellow, 0, 2.25, 4.5));
    layers.walls.add(box(0.18, 4.5, 0.16, M.yellow, 0, 2.25, 9.5));
    layers.walls.add(box(0.18, 0.18, 5.16, M.yellow, 0, 4.5, 7.0));

    // Placa base existente de oficinas 2° piso (50 m²)
    const gOffBase = new THREE.Group();
    gOffBase.add(box(5.0, 0.18, 10.0, M.ral7035, 2.5, 3.2, 5.0));
    gOffBase.add(box(5.0, 3.2, 0.12, M.officeWall, 2.5, 1.6, 4.2));
    gOffBase.add(box(0.12, 3.2, 4.2, M.officeWall, 5.0, 1.6, 2.1));
    layers.walls.add(gOffBase);

    // Techo y cerchas (capa separada, apagada por defecto)
    for (let x = 5; x <= 30; x += 5) {
      layers.roof.add(box(0.14, 0.32, 10.0, M.darkSteel, x, 7.35, 5.0));
    }
    const roofL = box(30.2, 0.08, 5.2, M.roofSheet, 15, 7.85, 2.45); roofL.rotation.x = 0.16;
    const roofR = box(30.2, 0.08, 5.2, M.roofSheet, 15, 7.85, 7.55); roofR.rotation.x = -0.16;
    layers.roof.add(roofL, roofR);

    // =========================================================================
    // ETAPA 1: CAP. 3 — ADECUACIÓN BODEGA COTA
    // =========================================================================
    // EDT 3.1 — Lámina sellado de rejillas piso Cota
    const g31 = getEdtGroup('3.1');
    for (let rx of [4.2, 11.5, 18.8]) {
      g31.add(box(0.55, 0.03, 3.2, M.steelPlate, rx, 0.02, 5.0));
    }
    registerItem(g31, 'edt_3_1', '3.1', 'EDT 3.1 · Sellado Rejillas Piso Cota', 'Láminas de acero soldadas sobre rejillas de piso para tránsito limpio de montacargas y evitar pérdida de premezclas.', [12.0, 7.5, 11.5], [11.5, 0.4, 5.0], '<b>3.1</b> Sellado Rejillas', 'civil');

    // EDT 3.2a — Techo Falso PVC blanco 7mm (Oficinas)
    const g32a = getEdtGroup('3.2a');
    g32a.add(box(4.88, 0.07, 9.8, M.pvcCeiling, 2.5, 6.25, 5.0));
    g32a.add(box(4.88, 0.05, 4.1, M.pvcCeiling, 2.5, 3.05, 2.1));
    registerItem(g32a, 'edt_3_2a', '3.2a', 'EDT 3.2a · Techo Falso PVC Blanco 7mm', 'Cielo raso en lámina PVC blanco 7 mm en área de oficinas Piso 1 y Piso 2 (50 m²). Incluido en Op1, Op2 y Op3.', [9.5, 8.2, 11.5], [2.5, 6.3, 5.0], '<b>3.2a</b> Cielo Raso PVC', 'civil');

    // EDT 3.2b — División Mixta Oficina Gerencia + Ventana Supervisión
    const g32b = getEdtGroup('3.2b');
    g32b.add(box(0.14, 3.1, 10.0, M.drywall, 5.0, 4.78, 5.0));
    g32b.add(box(0.18, 1.25, 2.8, M.glass, 5.0, 4.95, 6.5));
    g32b.add(box(0.20, 0.08, 2.88, M.darkSteel, 5.0, 5.58, 6.5));
    g32b.add(box(0.20, 0.08, 2.88, M.darkSteel, 5.0, 4.32, 6.5));
    registerItem(g32b, 'edt_3_2b', '3.2b', 'EDT 3.2b · División Oficina Gerencia + Ventana', 'Cerramiento mixto Drywall/vidrio en 2° piso con ventana panorámica de supervisión directa sobre la planta.', [11.5, 6.8, 11.0], [5.0, 5.1, 6.5], '<b>3.2b</b> Oficinas + Ventana', 'civil');

    // EDT 3.3a / 3.3b — 6 Reflectores LED Refuerzo Bodega Cota
    const g33 = getEdtGroup('3.3a');
    for (let x = 7.5; x <= 27.5; x += 4.0) {
      g33.add(box(0.45, 0.12, 0.35, M.darkSteel, x, 7.12, 5.0));
      g33.add(box(0.38, 0.06, 0.28, M.ledGlow, x, 7.04, 5.0));
      const cone = new THREE.Mesh(new THREE.ConeGeometry(1.6, 2.4, 16, 1, true), M.ledBeam);
      cone.position.set(x, 5.82, 5.0);
      g33.add(cone);
    }
    registerItem(g33, 'edt_3_3', '3.3a', 'EDT 3.3a/b · 6 Reflectores LED Bodega Cota', 'Suministro e instalación eléctrica de 6 reflectores LED industriales de alto flujo sobre nave principal.', [15.0, 9.5, 15.0], [17.5, 7.0, 5.0], '<b>3.3</b> 6 Reflectores LED', 'civil');

    // EDT 3.4a / 3.4b — Cuarto Herramientas Drywall doble cara (R-07, obligatorio)
    const g34 = getEdtGroup('3.4a');
    g34.add(box(2.35, 2.44, 1.30, M.drywall, 25.6, 1.22, 0.68));
    g34.add(box(0.95, 2.05, 0.06, M.ral5002, 25.2, 1.025, 1.34));
    g34.add(box(1.02, 1.12, 1.02, M.pvcPipe, 26.15, 3.05, 0.68));
    g34.add(cyl(0.26, 0.26, 0.92, M.ral5002, 24.95, 2.80, 0.68, 0, Math.PI / 2));
    registerItem(g34, 'edt_3_4', '3.4a', 'EDT 3.4a/b · Cuarto Herramientas Drywall (R-07)', 'Cuarto hermético en Drywall doble cara (2,40×1,30 m) + Compresor + Isotanque. Obligatorio en las 5 opciones.', [22.0, 5.8, 5.8], [25.6, 3.7, 0.68], '<b>3.4</b> Cuarto Drywall R-07', 'civil');

    // =========================================================================
    // ETAPA 2: CAP. 1 — RACKS (1.2) Y EQUIPOS PESADOS (1.7)
    // =========================================================================
    const g12 = getEdtGroup('1.2');
    function buildRackSection(code, x, z, rotY, customW) {
      const rg = new THREE.Group();
      const w = customW || 2.28, d = 1.00, h = 6.20;
      for (let sx of [-w / 2 + 0.05, w / 2 - 0.05]) {
        for (let sz of [-d / 2 + 0.05, d / 2 - 0.05]) {
          rg.add(box(0.07, h, 0.07, M.rackBlue, sx, h / 2, sz));
        }
      }
      const loadLevels = [0.10, 1.32, 2.54, 3.76, 4.98];
      for (let lvl of loadLevels) {
        rg.add(box(w, 0.09, 0.06, M.rackOrange, 0, lvl, -d / 2 + 0.05));
        rg.add(box(w, 0.09, 0.06, M.rackOrange, 0, lvl, d / 2 - 0.05));
        for (let px of [-w * 0.24, w * 0.24]) {
          rg.add(box(0.90, 0.10, 0.88, M.wood, px, lvl + 0.09, 0));
          rg.add(box(0.82, 0.78, 0.80, M.bag, px, lvl + 0.53, 0));
        }
      }
      rg.add(box(w, 0.07, 0.05, M.rackBlue, 0, 6.14, -d / 2 + 0.05));
      rg.add(box(w, 0.07, 0.05, M.rackBlue, 0, 6.14, d / 2 - 0.05));
      rg.position.set(x, 0, z);
      rg.rotation.y = rotY;
      return rg;
    }

    for (let i = 0; i < 6; i++) {
      const code = `R-0${i + 1}`;
      const rx = 11.2 + i * 2.4;
      const r = buildRackSection(code, rx, 0.54, 0, 2.32);
      g12.add(r);
      registerItem(r, code, '1.2', `EDT 1.2 · Rack ${code} (5 Niveles)`, 'Estantería selectiva de 5 niveles (H = 6,20 m) en costado Norte.', [rx, 6.8, 7.2], [rx, 6.35, 0.54], code, 'rack');
    }
    const r08 = buildRackSection('R-08', 27.95, 0.54, 0, 2.25);
    g12.add(r08);
    registerItem(r08, 'R-08', '1.2', 'EDT 1.2 · Rack R-08 (5 Niveles)', 'Estantería costado Norte junto a R-07.', [25.0, 6.8, 7.0], [27.95, 6.35, 0.54], 'R-08', 'rack');

    for (let i = 0; i < 6; i++) {
      const num = i + 9;
      const code = num < 10 ? `R-0${num}` : `R-${num}`;
      const rx = 6.08 + i * 2.05;
      const r = buildRackSection(code, rx, 9.46, 0, 2.02);
      g12.add(r);
      registerItem(r, code, '1.2', `EDT 1.2 · Rack ${code} (5 Niveles)`, 'Estantería costado Sur hasta X=17,34 m con bahía libre para acceso de montacargas.', [rx, 7.0, 2.8], [rx, 6.35, 9.46], code, 'rack');
    }
    for (let j = 0; j < 3; j++) {
      const code = `R-${15 + j}`;
      const rz = 2.30 + j * 2.25;
      const r = buildRackSection(code, 29.46, rz, Math.PI / 2, 2.18);
      g12.add(r);
      registerItem(r, code, '1.2', `EDT 1.2 · Rack Fondo ${code} (5 Niveles)`, 'Estantería pared de fondo Este dejando esquina libre para Capturador de Polvos.', [23.5, 7.0, rz], [29.46, 6.35, rz], code, 'rack');
    }
    focusMap['EDT_1.2'] = { edtCode: '1.2', title: 'EDT 1.2 · Desmonte, Traslado y Montaje 17 Racks', desc: '17 módulos de estantería selectiva de 5 niveles (H=6,20 m) instalados en Norte, Sur y Fondo.', camPos: [14.0, 18.0, 20.0], tgtPos: [16.0, 3.0, 5.0] };

    // EDT 1.7 — Planta Eléctrica + Gabinete + Montacargas Eléctrico c/ Pantógrafo
    const g17 = getEdtGroup('1.7');
    g17.add(box(2.7, 1.65, 1.05, M.redCab, 6.55, 0.825, 0.58));
    g17.add(cyl(0.08, 0.08, 0.8, M.darkSteel, 7.5, 2.0, 0.58));
    g17.add(box(1.6, 2.0, 0.55, M.ral7035, 9.0, 1.0, 0.38));
    g17.add(box(1.5, 1.85, 0.04, M.redCab, 9.0, 1.0, 0.67));

    const forklift = new THREE.Group();
    forklift.position.set(17.5, 0, 2.35);
    forklift.rotation.y = Math.PI / 2;
    forklift.add(box(1.00, 0.85, 1.50, M.yellow, 0, 0.50, 0));
    forklift.add(box(0.90, 0.45, 0.35, M.darkSteel, 0, 0.48, -0.75));
    forklift.add(box(0.86, 1.15, 0.92, M.darkSteel, 0, 1.48, -0.05));
    for (let [wx, wz] of [[-0.46, 0.50], [0.46, 0.50], [-0.44, -0.52], [0.44, -0.52]]) {
      forklift.add(cyl(0.21, 0.21, 0.15, M.belt, wx, 0.21, wz, 0, Math.PI / 2));
    }
    forklift.add(box(0.10, 3.40, 0.12, M.darkSteel, -0.34, 1.80, 0.78));
    forklift.add(box(0.10, 3.40, 0.12, M.darkSteel, 0.34, 1.80, 0.78));
    forklift.add(box(0.12, 0.05, 1.15, M.darkSteel, -0.25, 0.32, 1.45));
    forklift.add(box(0.12, 0.05, 1.15, M.darkSteel, 0.25, 0.32, 1.45));
    g17.add(forklift);
    registerItem(g17, 'edt_1_7', '1.7', 'EDT 1.7 · Montacargas Eléctrico + Planta Eléctrica', 'Traslado especializado del Montacargas Eléctrico ($5,0M fijo) y Planta Eléctrica de respaldo ($0,7M).', [11.5, 6.5, 8.5], [8.0, 2.1, 1.0], '<b>1.7</b> Planta + Montacargas', 'edt');

    // =========================================================================
    // ETAPA 3: CAP. 1.6, 1.5 y CAP. 4 — MUEBLE, ANCLAJES, MEZCLADORA, POLVOS, LED
    // =========================================================================
    const xM0 = 20.85, xM1 = 25.75, zM0 = 3.85, zM1 = 9.75;
    const xMC = (xM0 + xM1) / 2, zMC = (zM0 + zM1) / 2;
    const yPlat = 4.44;
    const xTB = 23.35, zTB = 7.25;
    const xTA = 23.85, zTA = 4.75;

    // EDT 1.6 — Mueble de Producción (+4,44 m) REAL: 4 Columnas (borde Izq/Norte, 60 cm adentro Der/Sur) + Pies de Amigo
    const g16 = getEdtGroup('1.6');
    const colXs = [xM0 + 0.70, xM1 - 1.15];      // 2 ejes en X (voladizo delantero y trasero)
    const colZs = [zM0 + 0.14, zM1 - 0.60];      // Izquierdo (Norte) al borde; Derecho (Sur) 60 cm hacia adentro!
    function addBrace(parent, x1, y1, z1, x2, y2, z2) {
      const p1 = new THREE.Vector3(x1, y1, z1), p2 = new THREE.Vector3(x2, y2, z2);
      const len = p1.distanceTo(p2);
      const m = new THREE.Mesh(new THREE.BoxGeometry(0.08, len, 0.08), M.darkSteel);
      m.position.copy(p1).add(p2).multiplyScalar(0.5);
      m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), p2.clone().sub(p1).normalize());
      m.castShadow = true;
      parent.add(m);
    }
    for (let px of colXs) {
      for (let pz of colZs) {
        g16.add(box(0.20, yPlat, 0.20, M.darkSteel, px, yPlat / 2, pz));
        // Pies de amigo diagonales hacia bordes en X (voladizos delantero/trasero)
        const targetX = (px === colXs[0]) ? (xM0 + 0.10) : (xM1 - 0.10);
        addBrace(g16, px, yPlat - 1.05, pz, targetX, yPlat - 0.12, pz);
        // Pie de amigo en costado Derecho (Sur) sosteniendo el voladizo de 60 cm
        if (pz === colZs[1]) {
          addBrace(g16, px, yPlat - 0.85, pz, px, yPlat - 0.12, zM1 - 0.08);
        }
      }
      // Travesaño horizontal entre columnas (Izq-Der) a media altura
      g16.add(box(0.10, 0.10, colZs[1] - colZs[0], M.darkSteel, px, 2.35, (colZs[0] + colZs[1]) / 2));
    }
    for (let pz of colZs) {
      // Vigas horizontales longitudinales entre columna delantera y trasera
      g16.add(box(colXs[1] - colXs[0], 0.10, 0.10, M.darkSteel, (colXs[0] + colXs[1]) / 2, 2.35, pz));
    }
    g16.add(box(4.94, 0.20, 5.94, M.deckBlue, xMC, yPlat - 0.08, zMC));
    g16.add(box(4.86, 0.04, 5.86, M.ral7035, xMC, yPlat + 0.03, zMC));

    function addRailing(parent, x1, z1, x2, z2) {
      const len = Math.hypot(x2 - x1, z2 - z1);
      if (len < 0.15) return;
      const ang = Math.atan2(x2 - x1, z2 - z1);
      const rg = new THREE.Group();
      rg.add(box(0.04, 0.14, len, M.yellow, 0, yPlat + 0.11, len / 2));
      rg.add(box(0.05, 0.05, len, M.yellow, 0, yPlat + 0.56, len / 2));
      rg.add(box(0.06, 0.06, len, M.yellow, 0, yPlat + 1.05, len / 2));
      const nPosts = Math.max(2, Math.round(len / 1.15) + 1);
      for (let i = 0; i < nPosts; i++) {
        rg.add(box(0.05, 1.06, 0.05, M.yellow, 0, yPlat + 0.54, (i / (nPosts - 1)) * len));
      }
      rg.position.set(x1, 0, z1);
      rg.rotation.y = ang;
      parent.add(rg);
    }
    addRailing(g16, xM0 + 0.05, zM0 + 0.05, xM0 + 0.05, zM1 - 0.05);
    addRailing(g16, xM0 + 0.05, zM1 - 0.05, xM1 - 0.05, zM1 - 0.05);
    addRailing(g16, xM0 + 0.05, zM0 + 0.05, 23.05, zM0 + 0.05);
    addRailing(g16, 24.65, zM0 + 0.05, xM1 - 0.05, zM0 + 0.05);
    // Costado Este / Posterior: cerrado en Norte (esquina despejada para montacargas), vano carga Z=6.60..8.35, vano caracol en costado derecho Z=8.65..9.70
    addRailing(g16, xM1 - 0.05, zM0 + 0.05, xM1 - 0.05, 6.60);
    addRailing(g16, xM1 - 0.05, 8.35, xM1 - 0.05, 8.68);

    // Escalera en caracol independiente en costado derecho (Sur) de la bodega (esquina Sureste del mueble)
    // Columna propia en X=26.58, Z=9.12 -> despeja 100% el giro del montacargas desde el pasillo Norte!
    const cxSt = 26.58, czSt = 9.12, rSt = 0.68;
    g16.add(cyl(0.11, 0.11, yPlat + 1.15, M.darkSteel, cxSt, (yPlat + 1.15) / 2, czSt));
    g16.add(cyl(0.32, 0.34, 0.08, M.redCab, cxSt, 0.04, czSt)); // Placa base columna propia
    g16.add(cyl(rSt + 0.05, rSt + 0.05, 0.04, M.darkSteel, cxSt, 0.02, czSt));
    for (let s = 0; s < 18; s++) {
      const frac = (s + 1) / 18;
      // Termina en frac=1 con ang=Math.PI (-X), apuntando directo al ingreso en costado derecho del mueble
      const ang = Math.PI - (1 - frac) * Math.PI * 2.25;
      const stepGrp = new THREE.Group();
      stepGrp.position.set(cxSt, frac * yPlat, czSt);
      stepGrp.rotation.y = ang;
      stepGrp.add(box(rSt, 0.04, 0.28, M.ral7035, rSt / 2 + 0.06, 0, 0));
      stepGrp.add(box(0.03, 0.95, 0.03, M.yellow, rSt + 0.05, 0.48, 0));
      const railSeg = box(0.05, 0.05, 0.34, M.yellow, rSt + 0.05, 0.95, 0.12);
      railSeg.rotation.x = -0.34;
      stepGrp.add(railSeg);
      g16.add(stepGrp);
    }
    // Pasarela de desembarco conectando el último peldaño (-X) con el vano costado derecho (X=25.75, Z=8.70..9.66)
    g16.add(box(0.86, 0.10, 0.96, M.deckBlue, 26.14, yPlat - 0.03, 9.18));
    // Baranda lateral Sur de la pasarela de desembarco
    addRailing(g16, 25.72, 9.66, 26.55, 9.66);
    registerItem(g16, 'edt_1_6', '1.6', 'EDT 1.6 · Mueble Producción (+4,44 m) y Caracol', 'Corte, soldadura y armado de plataforma 2° piso (4 columnas reales) + escalera en caracol reubicada al costado derecho de la bodega para dar paso libre al montacargas.', [21.0, 8.6, 14.5], [cxSt, 2.8, czSt], '<b>1.6</b> Mueble + Caracol', 'edt');

    // EDT 4.2 — Pernos y Chazos de Anclaje (en las 4 columnas reales del mueble)
    const g42 = getEdtGroup('4.2');
    for (let px of colXs) {
      for (let pz of colZs) {
        g42.add(box(0.36, 0.24, 0.36, M.redCab, px, 0.12, pz));
      }
    }
    registerItem(g42, 'edt_4_2', '4.2', 'EDT 4.2 · Pernos y Chazos de Anclaje', 'Anclaje estructural con placas base y pernos de expansión en las 4 columnas reales del mueble (borde izquierdo y 60 cm adentro en costado derecho).', [17.8, 4.2, 12.2], [colXs[0], 0.4, colZs[1]], '<b>4.2</b> Anclajes (4 Col.)', 'edt');

    // EDT 1.5 — Mezcladora 1.600 kg Empotrada (90 cm) + Tolva B + Tolva A inferior + Operario
    const g15 = getEdtGroup('1.5');
    g15.add(cyl(0.62, 0.62, 2.25, M.inox, xTB, yPlat - 0.15, zTB, Math.PI / 2, 0));
    g15.add(box(1.26, 0.90, 2.25, M.inox, xTB, yPlat + 0.45, zTB));
    g15.add(box(1.36, 0.06, 2.35, M.inoxWarm, xTB, yPlat + 0.90, zTB));
    g15.add(box(0.56, 0.54, 0.56, M.ral5002, xTB, yPlat + 0.38, zTB + 1.52));
    g15.add(box(0.72, 0.66, 0.24, M.yellow, xTB, yPlat + 0.38, zTB + 1.28));
    const coneB = new THREE.Mesh(new THREE.ConeGeometry(1.25, 1.90, 4), M.inoxWarm);
    coneB.position.set(xTB, 3.45, zTB); coneB.rotation.set(Math.PI, Math.PI / 4, 0);
    g15.add(coneB);
    const coneA = new THREE.Mesh(new THREE.ConeGeometry(0.86, 1.75, 4), M.inoxWarm);
    coneA.position.set(xTA, 3.48, zTA); coneA.rotation.set(Math.PI, Math.PI / 4, 0);
    g15.add(coneA);
    // Operario 3D
    const gOp = new THREE.Group();
    gOp.position.set(xTB + 0.78, yPlat + 0.04, zTB - 0.92);
    gOp.add(cyl(0.16, 0.14, 0.78, M.darkSteel, 0, 0.39, 0));
    gOp.add(cyl(0.20, 0.17, 0.62, M.vest, 0, 1.08, 0));
    gOp.add(cyl(0.13, 0.13, 0.24, M.skin, 0, 1.54, 0));
    gOp.add(cyl(0.16, 0.17, 0.10, M.yellow, 0, 1.68, 0));
    g15.add(gOp);
    registerItem(g15, 'edt_1_5', '1.5', 'EDT 1.5 · Mezcladora 1.600 kg (90 cm exp.) + Tolvas', 'Overhaul y montaje de Mezcladora horizontal empotrada en Tolva B (90 cm sobre plataforma) + Tolva A.', [20.5, 8.6, 13.5], [xTB, yPlat + 1.1, zTB], '<b>1.5</b> Mezcladora (90cm)', 'edt');

    // EDT 4.3 — Tolva de Relleno Mezcladora 1,25×1,04 m Inox (Op1/Op2)
    const g43 = getEdtGroup('4.3');
    const hopperFill = new THREE.Mesh(new THREE.ConeGeometry(0.74, 0.36, 4), M.inox);
    hopperFill.position.set(xTB, yPlat + 1.10, zTB); hopperFill.rotation.set(Math.PI, Math.PI / 4, 0);
    g43.add(hopperFill);
    g43.add(box(1.04, 0.20, 1.25, M.inoxWarm, xTB, yPlat + 1.36, zTB));
    g43.add(box(0.92, 0.03, 1.12, M.powder, xTB, yPlat + 1.42, zTB));
    registerItem(g43, 'edt_4_3', '4.3', 'EDT 4.3 · Tolva de Relleno Mezcladora Inox', 'Tolva superior 1,25×1,04 m en Acero Inox con cortina y malla de seguridad. Incluida en Op1 y Op2.', [20.2, 8.2, 12.2], [xTB, yPlat + 1.65, zTB], '<b>4.3</b> Tolva Dosis Inox', 'edt');

    // EDT 4.4 — Red Superior Aspiración de Polvos Ø6" + Capturador Compacto (Op1/Op2)
    const g44 = getEdtGroup('4.4');
    const xEx = 29.25, zEx = 9.15;
    for (let dx of [-0.36, 0.36]) for (let dz of [-0.36, 0.36]) {
      g44.add(box(0.06, 1.35, 0.06, M.darkSteel, xEx + dx, 0.675, zEx + dz));
    }
    g44.add(cyl(0.22, 0.22, 0.45, M.ral7035, xEx, 0.23, zEx));
    g44.add(cyl(0.38, 0.10, 0.65, M.greenEq, xEx, 0.85, zEx));
    g44.add(cyl(0.38, 0.38, 1.25, M.greenEq, xEx, 1.80, zEx));
    g44.add(box(0.45, 0.42, 0.38, M.ral5002, xEx, 2.64, zEx));
    g44.add(cyl(0.065, 0.065, 4.1, M.galvPipe, xEx, 4.85, zEx));
    g44.add(cyl(0.065, 0.065, 5.4, M.galvPipe, 26.6, 6.85, zEx, 0, Math.PI / 2));
    g44.add(cyl(0.06, 0.06, 1.7, M.galvPipe, xTB, 6.85, 8.30, Math.PI / 2, 0));
    g44.add(cyl(0.06, 0.06, 1.05, M.galvPipe, xTB, 6.32, zTB));
    g44.add(cyl(0.055, 0.055, 2.70, M.galvPipe, xTA + 0.35, 6.85, 6.10, Math.PI / 2, 0));
    g44.add(cyl(0.055, 0.055, 1.50, M.galvPipe, xTA + 0.35, 6.10, zTA));
    registerItem(g44, 'edt_4_4', '4.4', 'EDT 4.4 · Red Aspiración Polvos Ø6" + Capturador', 'Capturador de polvos compacto en esquina trasera derecha (X=29,25, Z=9,15) + ductería superior Ø6". Incluido en Op1 y Op2.', [24.2, 6.2, 6.0], [xEx, 2.5, zEx], '<b>4.4</b> Aspiración Ø6"', 'edt');

    // EDT 4.5a/b — 5 Lámparas Herméticas LED IP65 bajo Torre (Op1/Op2/Op3)
    const g45 = getEdtGroup('4.5a');
    for (let [lx, lz] of [[22.0, 4.9], [24.5, 4.9], [22.0, 8.2], [24.5, 8.2], [23.3, 6.6]]) {
      g45.add(box(1.05, 0.07, 0.15, M.ledGlow, lx, yPlat - 0.20, lz));
    }
    registerItem(g45, 'edt_4_5', '4.5a', 'EDT 4.5a/b · 5 Lámparas Herméticas LED IP65', 'Iluminación hermética IP65 bajo plataforma de producción. Incluida en Op1, Op2 y Op3.', [17.8, 3.6, 8.5], [23.3, 4.1, 6.6], '<b>4.5</b> 5 LED IP65', 'edt');

    // =========================================================================
    // ETAPA 4: CAP. 4.1, 5 y 6 — PUENTES AÉREOS, ACEITE Y CONTROL
    // =========================================================================
    // EDT 4.1 / 6.1 — Acometida Eléctrica Aérea + Tablero T-MZ
    const g41 = getEdtGroup('4.1', layers.redes);
    g41.add(box(1.10, 1.62, 0.42, M.ral7035, 21.65, yPlat + 0.83, 4.22));
    g41.add(box(0.48, 1.46, 0.04, M.redCab, 21.38, yPlat + 0.83, 4.45));
    g41.add(box(0.48, 1.46, 0.04, M.ral5002, 21.92, yPlat + 0.83, 4.45));
    g41.add(cyl(0.045, 0.045, 5.2, M.redCab, 9.0, 4.4, 0.35));
    g41.add(cyl(0.045, 0.045, 12.65, M.redCab, 15.32, 6.95, 0.35, 0, Math.PI / 2));
    g41.add(cyl(0.045, 0.045, 3.90, M.redCab, 21.65, 6.95, 2.30, Math.PI / 2, 0));
    g41.add(cyl(0.045, 0.045, 1.35, M.redCab, 21.65, 6.28, 4.22));
    registerItem(g41, 'edt_4_1', '4.1', 'EDT 4.1 / 6.1 · Red Eléctrica + Tablero T-MZ + Control', 'Instalación eléctrica de potencia, puente aéreo desde Gabinete hasta Tablero T-MZ (Norte P2) y cableado de sensores.', [17.5, 7.0, 1.8], [21.65, yPlat + 1.5, 4.22], '<b>4.1/6.1</b> Tablero T-MZ', 'net');
    focusMap['EDT_6.1'] = focusMap['edt_4_1'];

    // EDT 5.1 — Tanque Pesaje Aceite Inox 304 (30 kg / 6 bar)
    const g51 = getEdtGroup('5.1');
    g51.add(cyl(0.28, 0.28, 0.84, M.inox, 22.55, yPlat + 0.68, 4.35));
    g51.add(box(0.62, 0.20, 0.62, M.darkSteel, 22.55, yPlat + 0.14, 4.35));
    g51.add(cyl(0.05, 0.05, 0.45, M.amberPipe, 22.55, yPlat + 1.25, 4.35));
    registerItem(g51, 'edt_5_1', '5.1', 'EDT 5.1 · Tanque Pesaje Aceite Inox 304 (30 kg)', 'Tanque presurizado 30 kg / 6 bar con electroválvulas y control (corrige merma >10%). Incluido en Op1/Op2 y opcional en Op3.', [19.0, 6.8, 1.8], [22.55, yPlat + 1.0, 4.35], '<b>5.1</b> Tanque Aceite', 'net');

    // EDT 5.2 — Puente Aéreo Hidráulico PVC Presión 1" (Ámbar)
    const g52 = getEdtGroup('5.2', layers.redes);
    g52.add(cyl(0.042, 0.042, 3.8, M.amberPipe, 25.5, 5.1, 0.68));
    g52.add(cyl(0.042, 0.042, 3.7, M.amberPipe, 25.5, 7.0, 2.52, Math.PI / 2, 0));
    g52.add(cyl(0.042, 0.042, 3.0, M.amberPipe, 24.0, 7.0, 4.35, 0, Math.PI / 2));
    g52.add(cyl(0.042, 0.042, 1.8, M.amberPipe, 22.55, 6.1, 4.35));
    registerItem(g52, 'edt_5_2', '5.2', 'EDT 5.2 · Puente Aéreo Hidráulico PVC 1"', 'Tubería hidráulica PVC Presión 1" (200 PSI) + 3 cheques desde cuarto R-07 hasta zona de dosificación de aceite.', [21.5, 8.2, 1.2], [24.2, 7.0, 3.4], '<b>5.2</b> Red Aceite 1"', 'net');

    // EDT 5.3 — Puente Aéreo Neumático Galv 3/4" + FRL
    const g53 = getEdtGroup('5.3', layers.redes);
    g53.add(cyl(0.036, 0.036, 3.85, M.galvPipe, 25.75, 5.15, 0.68));
    g53.add(cyl(0.036, 0.036, 3.9, M.galvPipe, 25.75, 7.08, 2.60, Math.PI / 2, 0));
    g53.add(cyl(0.036, 0.036, 3.2, M.galvPipe, 24.15, 7.08, 4.55, 0, Math.PI / 2));
    registerItem(g53, 'edt_5_3', '5.3', 'EDT 5.3 · Puente Aéreo Neumático Galv 3/4"', 'Tubería neumática galvanizada 3/4" + unidad FRL + soportería Strut hacia compuertas, ensacadora y Big Bag.', [22.0, 8.4, 1.5], [25.75, 7.1, 2.6], '<b>5.3</b> Red Aire 3/4"', 'net');

    // =========================================================================
    // ETAPA 5: CAP. 7 — LÍNEAS DE EMPAQUE (SACOS Y BIG BAG)
    // =========================================================================
    // EDT 7.1.1 — Mini-Tolva Reempaque Big Bag H=90 cm (Solo Op1)
    const g711 = getEdtGroup('7.1.1');
    const miniHopper = new THREE.Mesh(new THREE.ConeGeometry(0.80, 0.60, 4), M.greenEq);
    miniHopper.position.set(xTA, yPlat + 0.35, zTA); miniHopper.rotation.set(Math.PI, Math.PI / 4, 0);
    g711.add(miniHopper);
    g711.add(box(1.14, 0.30, 1.14, M.lightGreen, xTA, yPlat + 0.78, zTA));
    g711.add(box(1.00, 0.04, 1.00, M.powder, xTA, yPlat + 0.90, zTA));
    registerItem(g711, 'edt_7_1_1', '7.1.1', 'EDT 7.1.1 · Mini-Tolva Reempaque Big Bag (H=90 cm)', 'Tolva superior verde de reempaque sobre Tolva A con extracción de polvos. Incluida en Opción 1.', [18.8, 6.8, 2.0], [xTA, yPlat + 1.0, zTA], '<b>7.1.1</b> Mini-Tolva 90cm', 'edt');

    // EDT 7.1.2 / 7.1.3 — Ensacadora 25 kg bajo Tolva A (Op1, Op3, Op4A, Op4B)
    const g712 = getEdtGroup('7.1.2');
    const zs = zTA;
    g712.add(cyl(0.11, 0.11, 2.3, M.greenEq, 22.6, 2.55, zs, 0, Math.PI / 2));
    g712.add(box(1.02, 2.12, 0.90, M.greenEq, 21.35, 1.06, zs));
    g712.add(box(2.70, 0.50, 0.46, M.yellow, 19.5, 0.44, zs));
    g712.add(box(1.18, 0.14, 0.98, M.wood, 17.45, 0.12, zs));
    const simOutSacks = [];
    for (let i = 0; i < 3; i++) {
      const ms = box(0.45, 0.19, 0.34, M.bag, 20.5 - i * 0.9, 0.80, zs);
      g712.add(ms);
      simOutSacks.push(ms);
    }
    registerItem(g712, 'edt_7_1_2', '7.1.2', 'EDT 7.1.2/7.1.3 · Ensacadora 25 kg + Puesta en Marcha', 'Montaje mecánico/eléctrico y puesta en marcha de la línea de ensacado de 25 kg con banda transportadora.', [15.0, 4.8, 2.2], [20.2, 1.6, zs], '<b>7.1.2</b> Ensacadora 25kg', 'edt');
    focusMap['EDT_7.1.3'] = focusMap['edt_7_1_2'];

    // EDT 7.2.1 / 7.2.2 — Estación Big Bag Pesa Pack Inox 304 (Op1 y Op2)
    const g721 = getEdtGroup('7.2.1');
    const bbx = 19.95, bbz = 6.95;
    g721.add(cyl(0.11, 0.11, 4.3, M.inox, 21.8, 3.05, bbz - 0.12, 0, Math.PI / 2));
    g721.add(cyl(0.08, 0.08, 4.3, M.inox, 21.8, 2.86, bbz + 0.12, 0, Math.PI / 2));
    for (let dx of [-0.70, 0.70]) for (let dz of [-0.70, 0.70]) {
      g721.add(box(0.08, 2.76, 0.08, M.inox, bbx + dx, 1.38, bbz + dz));
    }
    g721.add(box(1.48, 0.10, 1.48, M.greenEq, bbx, 2.76, bbz));
    const bbBody = box(0.90, 1.15, 0.90, M.bigbag, bbx, 1.15, bbz);
    g721.add(bbBody);
    g721.add(box(1.12, 0.13, 1.08, M.wood, bbx, 0.48, bbz));
    g721.add(box(1.36, 0.18, 1.36, M.amberPipe, bbx, 0.24, bbz));
    registerItem(g721, 'edt_7_2_1', '7.2.1', 'EDT 7.2.1/7.2.2 · Llenadora Big Bags Pesa Pack Inox 304', 'Estación JBPV-1000-DS-304-CT (600 kg ±600 g) + sistema de inflado y aspiración (2 válvulas 4"). Incluida en Op1 y Op2.', [14.8, 5.2, 11.8], [bbx, 2.1, bbz], '<b>7.2</b> Big Bag Pesa Pack', 'edt');
    focusMap['EDT_7.2.2'] = focusMap['edt_7_2_1'];

    // Mapeo de visibilidad de cada grupo 3D respecto a su código EDT y etapa
    const GROUP_RULES = [
      { code: '3.1', group: g31, stage: 1 },
      { code: '3.2a', group: g32a, stage: 1 },
      { code: '3.2b', group: g32b, stage: 1 },
      { code: '3.3a', group: g33, stage: 1 },
      { code: '3.4a', group: g34, stage: 1 },
      { code: '1.2', group: g12, stage: 2 },
      { code: '1.7', group: g17, stage: 2 },
      { code: '1.6', group: g16, stage: 3 },
      { code: '4.2', group: g42, stage: 3 },
      { code: '1.5', group: g15, stage: 3 },
      { code: '4.3', group: g43, stage: 3 },
      { code: '4.4', group: g44, stage: 3 },
      { code: '4.5a', group: g45, stage: 3 },
      { code: '4.1', group: g41, stage: 4 },
      { code: '5.1', group: g51, stage: 4 },
      { code: '5.2', group: g52, stage: 4 },
      { code: '5.3', group: g53, stage: 4 },
      { code: '7.1.1', group: g711, stage: 5 },
      { code: '7.1.2', group: g712, stage: 5 },
      { code: '7.2.1', group: g721, stage: 5 }
    ];

    const ITEM_BY_CODE = {};
    EDT_ITEMS.forEach(it => { ITEM_BY_CODE[it.edt] = it; });

    function toggleLayer(name, vis) {
      if (layers[name]) layers[name].visible = vis;
      updateLabelVis();
    }

    function updateLabelVis() {
      const showEdt = document.getElementById('chk-lbl-edt').checked;
      const showRk = document.getElementById('chk-lbl-rk').checked;
      labels3D.forEach(l => {
        let objVis = true;
        let cur = l.refObj;
        while (cur) {
          if (cur.visible === false) { objVis = false; break; }
          cur = cur.parent;
        }
        const ok = objVis && (l.type === 'rack' ? showRk : showEdt);
        l.div.style.display = ok ? 'block' : 'none';
      });
    }

    // =========================================================================
    // CÁMARA E INSPECTOR
    // =========================================================================
    let camLerp = null;
    function moveCam(pos, tgt) {
      camLerp = {
        fromPos: camera.position.clone(),
        toPos: new THREE.Vector3(...pos),
        fromTgt: controls.target.clone(),
        toTgt: new THREE.Vector3(...tgt),
        t: 0
      };
    }

    function setView(v, btn) {
      document.querySelectorAll('.cam-btns .btn').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
      if (v === 'iso') moveCam([14.0, 22.0, 23.0], [17.5, 2.2, 5.2]);
      else if (v === 'top') moveCam([15.5, 34.0, 5.01], [15.5, 0.0, 5.0]);
      else if (v === 'mueble') moveCam([18.5, 9.2, 14.0], [23.5, 4.8, 6.8]);
      else if (v === 'redes') moveCam([18.0, 8.2, 1.2], [23.2, 6.2, 4.2]);
      else if (v === 'empaque') moveCam([14.2, 5.0, 11.2], [20.5, 1.8, 5.8]);
      else if (v === 'oficinas') moveCam([11.5, 7.6, 12.0], [3.8, 4.2, 5.5]);
    }

    function updateInspectorForEdt(edtCode, fallbackTitle, fallbackDesc) {
      const it = ITEM_BY_CODE[edtCode];
      document.getElementById('insp-badge').textContent = edtCode ? ('EDT ' + edtCode) : 'EDT GENERAL';
      document.getElementById('insp-title').textContent = fallbackTitle || (it ? it.actividad : 'Proyecto Bodega Azul');
      if (it) {
        const c = getItemCost(it, currentOption);
        const inc = isItemIncluded(it, currentOption);
        document.getElementById('insp-price').textContent = inc
          ? `${fmtCOP(c.base)} Base · ${fmtCOP(c.total)} c/IVA`
          : `No incluido en ${currentOption} ($0)`;
        document.getElementById('insp-resp').textContent = `Responsable: ${it.responsable} · IVA: ${it.ivaRegimen}`;
      } else {
        document.getElementById('insp-price').textContent = OPTION_LABELS[currentOption];
        document.getElementById('insp-resp').textContent = 'NOVAMIX Animal Nutrition S.A.S.';
      }
      document.getElementById('insp-desc').textContent = fallbackDesc || (it ? it.actividad : '');
    }

    function focusKey(key) {
      const info = focusMap[key];
      if (!info) return;
      moveCam(info.camPos, info.tgtPos);
      updateInspectorForEdt(info.edtCode, info.title, info.desc);
    }

    function focusEdtCode(code) {
      const st = EDT_STAGE_MAP[code] || 0;
      if (st > currentStage) setStage(st);
      const info = focusMap['EDT_' + code];
      if (info) {
        moveCam(info.camPos, info.tgtPos);
        updateInspectorForEdt(code, info.title, info.desc);
      } else {
        updateInspectorForEdt(code, 'EDT ' + code, (ITEM_BY_CODE[code] || {}).actividad || 'Rubro administrativo / entrega origen San Isidro.');
      }
    }

    // Raycaster clic 3D
    const raycaster = new THREE.Raycaster();
    const mouse = new THREE.Vector2();
    let downPos = null;
    renderer.domElement.addEventListener('pointerdown', e => { downPos = { x: e.clientX, y: e.clientY }; });
    renderer.domElement.addEventListener('pointerup', e => {
      if (!downPos || Math.hypot(e.clientX - downPos.x, e.clientY - downPos.y) > 5) return;
      mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
      mouse.y = -(e.clientY / window.innerHeight) * 2 + 1;
      raycaster.setFromCamera(mouse, camera);
      const hits = raycaster.intersectObjects(clickables, false);
      for (let h of hits) {
        let vis = true, cur = h.object;
        while (cur) { if (cur.visible === false) { vis = false; break; } cur = cur.parent; }
        if (vis && h.object.userData && h.object.userData.key) {
          focusKey(h.object.userData.key);
          break;
        }
      }
    });

    // =========================================================================
    // MOTOR DE OPCIONES Y SECUENCIA CONSTRUCTIVA (TIMELINE EDT)
    // =========================================================================
    function setOption(op) {
      currentOption = op;
      ['Op1', 'Op2', 'Op3', 'Op4A', 'Op4B'].forEach(o => {
        document.getElementById('m-' + o).classList.toggle('active', o === op);
        document.getElementById('rm-' + o).classList.toggle('active', o === op);
      });
      document.getElementById('op3-oil-box').style.display = (op === 'Op3') ? 'block' : 'none';
      refreshScene();
    }

    function setStage(st) {
      currentStage = Math.max(0, Math.min(6, st));
      refreshScene();
    }

    function stepStage(delta) {
      stopPlay();
      setStage(currentStage + delta);
    }

    function stopPlay() {
      if (playTimer) {
        clearInterval(playTimer);
        playTimer = null;
      }
      const btn = document.getElementById('btn-play');
      btn.classList.remove('running');
      btn.textContent = '▶️ Reproducir Montaje';
    }

    function togglePlay() {
      if (playTimer) {
        stopPlay();
        return;
      }
      if (currentStage >= 6) setStage(0);
      const btn = document.getElementById('btn-play');
      btn.classList.add('running');
      btn.textContent = '⏹️ Pausar Montaje';
      playTimer = setInterval(() => {
        if (currentStage >= 6) {
          stopPlay();
          return;
        }
        setStage(currentStage + 1);
      }, 2200);
    }

    function refreshScene() {
      // 1. Visibilidad 3D por opción y etapa
      GROUP_RULES.forEach(rule => {
        const it = ITEM_BY_CODE[rule.code];
        const inc = it ? isItemIncluded(it, currentOption) : true;
        rule.group.visible = inc && (currentStage >= rule.stage);
      });

      // 2. Calcular totales y acumulado por etapa
      let totalBase = 0, totalIva = 0, totalConIva = 0;
      let execBase = 0;
      EDT_ITEMS.forEach(it => {
        const c = getItemCost(it, currentOption);
        totalBase += c.base;
        totalIva += c.iva;
        totalConIva += c.total;
        const st = EDT_STAGE_MAP[it.edt] || 0;
        if (st <= currentStage) execBase += c.base;
      });
      const pctExec = totalBase > 0 ? Math.round((execBase / totalBase) * 100) : 100;

      // 3. Actualizar KPIs y encabezados
      document.getElementById('edt-panel-title').textContent = `EDT MAESTRA — ${currentOption.toUpperCase()}`;
      document.getElementById('kpi-base').textContent = fmtCOP(totalBase);
      document.getElementById('kpi-iva').textContent = 'IVA: ' + fmtCOP(totalIva);
      document.getElementById('kpi-total').textContent = fmtCOP(totalConIva);
      document.getElementById('kpi-exec').textContent = `Etapa ${currentStage}/6 · ${pctExec}% ejecutado`;

      const stInfo = STAGES[currentStage];
      document.getElementById('tl-title').textContent = `Etapa ${currentStage}/6: ${stInfo.name}`;
      document.getElementById('tl-cost').textContent = `Acumulado: ${fmtM(execBase)} / ${fmtM(totalBase)} Base (${pctExec}%)`;

      // 4. Chips timeline y tarjetas de etapas
      const tlWrap = document.getElementById('tl-steps');
      tlWrap.innerHTML = STAGES.map(s => {
        const cls = s.id === currentStage ? 'current' : (s.id < currentStage ? 'done' : '');
        return `<div class="tl-chip ${cls}" onclick="stopPlay();setStage(${s.id})">${s.short}</div>`;
      }).join('');

      const scWrap = document.getElementById('stage-cards-wrap');
      scWrap.innerHTML = STAGES.map(s => {
        const cls = s.id === currentStage ? 'current' : (s.id < currentStage ? 'done' : '');
        return `<div class="stage-card ${cls}" onclick="stopPlay();setStage(${s.id})"><strong>${s.id}. ${s.name}</strong>${s.desc}</div>`;
      }).join('');

      // 5. Renderizar tabla EDT derecha
      const chapters = [
        { prefix: '3.', title: 'CAP. 3 — ADECUACIÓN BODEGA COTA (Etapa 1)' },
        { prefix: '1.', title: 'CAP. 1 — TRASLADO, RACKS Y MUEBLE (Etapas 2–3)' },
        { prefix: '4.', title: 'CAP. 4 — MONTAJE TORRE, TOLVA Y POLVOS (Etapa 3)' },
        { prefix: '5.', title: 'CAP. 5 — REDES ACEITE Y NEUMÁTICA (Etapa 4)' },
        { prefix: '6.', title: 'CAP. 6 — CONTROL Y SENSORES (Etapa 4)' },
        { prefix: '7.', title: 'CAP. 7 — ENSACADORA Y BIG BAG (Etapa 5)' },
        { prefix: '2.', title: 'CAP. 2 — ENTREGA BODEGA SAN ISIDRO (Obligatorio)' }
      ];
      let html = '';
      chapters.forEach(ch => {
        const list = EDT_ITEMS.filter(it => it.edt.startsWith(ch.prefix));
        if (!list.length) return;
        html += `<tr class="sec"><td colspan="3">${ch.title}</td></tr>`;
        list.forEach(it => {
          const c = getItemCost(it, currentOption);
          const inc = isItemIncluded(it, currentOption);
          const st = EDT_STAGE_MAP[it.edt] || 0;
          let cls = 'item';
          if (!inc) cls += ' excluded';
          else if (st === currentStage) cls += ' active-stage';
          else if (st > currentStage) cls += ' pending-stage';
          html += `<tr class="${cls}" onclick="focusEdtCode('${it.edt}')">
            <td class="code">${it.edt}</td>
            <td>${it.actividad}</td>
            <td class="num">${c.base > 0 ? fmtM(c.base) : (inc ? '$0' : '—')}</td>
          </tr>`;
        });
      });
      html += `<tr class="sub"><td colspan="2">TOTAL BASE SIN IVA (${currentOption})</td><td class="num">${fmtCOP(totalBase)}</td></tr>`;
      html += `<tr class="tot"><td colspan="2">GRAN TOTAL FASE 1 CON IVA</td><td class="num">${fmtCOP(totalConIva)}</td></tr>`;
      document.getElementById('edt-tbody').innerHTML = html;

      updateLabelVis();
      syncLayout();
    }

    // =========================================================================
    // BUCLE DE RENDERIZADO Y ANIMACIÓN
    // =========================================================================
    const tmpV = new THREE.Vector3();
    let clock = 0;
    function animate() {
      requestAnimationFrame(animate);
      clock += 0.016;

      if (camLerp) {
        camLerp.t = Math.min(1, camLerp.t + 0.055);
        const k = 1 - Math.pow(1 - camLerp.t, 3);
        camera.position.lerpVectors(camLerp.fromPos, camLerp.toPos, k);
        controls.target.lerpVectors(camLerp.fromTgt, camLerp.toTgt, k);
        if (camLerp.t >= 1) camLerp = null;
      }

      if (animOn && currentStage >= 6) {
        simOutSacks.forEach((s, idx) => {
          const cycle = ((clock * 0.55 + idx * 0.33) % 1);
          s.position.x = 20.6 - cycle * 2.55;
        });
        bbBody.scale.y = 0.94 + 0.06 * Math.sin(clock * 2.2);
      }

      controls.update();
      renderer.render(scene, camera);

      labels3D.forEach(l => {
        if (l.div.style.display === 'none') return;
        tmpV.copy(l.pos).project(camera);
        if (tmpV.z > 1) { l.div.style.opacity = '0'; return; }
        l.div.style.opacity = '1';
        l.div.style.left = ((tmpV.x * 0.5 + 0.5) * window.innerWidth) + 'px';
        l.div.style.top = ((-tmpV.y * 0.5 + 0.5) * window.innerHeight) + 'px';
      });
    }

    window.addEventListener('resize', () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    });

    // Parámetros URL para verificación automatizada (?op=Op1&step=6&clean=1&view=caracol)
    const params = new URLSearchParams(window.location.search);
    if (params.get('op') && OPTION_LABELS[params.get('op')]) currentOption = params.get('op');
    if (params.get('step') !== null) currentStage = Math.max(0, Math.min(6, parseInt(params.get('step'), 10) || 0));
    setOption(currentOption);
    setStage(currentStage);
    if (params.get('clean') === '1') minimizeAllPanels();
    if (params.get('view') === 'caracol') {
      camera.position.set(29.0, 8.2, 7.6);
      controls.target.set(25.8, 3.2, 4.6);
    }

    animate();
  </script>
</body>
</html>
'''


def main():
    items, summaries = parse_edt_csv(CSV_PATH)
    three_js, orbit_js = extract_embedded_libs(SOURCE_HTML)

    html = HTML_TEMPLATE
    html = html.replace('__THREE_JS__', three_js)
    html = html.replace('__ORBIT_JS__', orbit_js)
    html = html.replace('__EDT_ITEMS_JSON__', json.dumps(items, ensure_ascii=False))
    html = html.replace('__EDT_SUMMARIES_JSON__', json.dumps(summaries, ensure_ascii=False))

    OUTPUT_HTML.write_text(html, encoding='utf-8')
    print(f'[OK] Generado: {OUTPUT_HTML} ({OUTPUT_HTML.stat().st_size / 1024:.1f} KB, {len(items)} rubros EDT)')

    chrome = pathlib.Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
    if chrome.exists():
        CAPTURE_DIR.mkdir(parents=True, exist_ok=True)
        url_base = OUTPUT_HTML.as_uri()
        shots = [
            ('cad_edt_op1_full.png', f'{url_base}?op=Op1&step=6'),
            ('cad_edt_stage3_torre.png', f'{url_base}?op=Op1&step=3'),
            ('cad_edt_op4b_clean.png', f'{url_base}?op=Op4B&step=6&clean=1'),
        ]
        for fname, url in shots:
            out_png = CAPTURE_DIR / fname
            cmd = [
                str(chrome),
                '--headless=new',
                '--enable-webgl',
                '--use-gl=angle',
                '--use-angle=swiftshader',
                '--window-size=1520,880',
                '--virtual-time-budget=3000',
                f'--screenshot={out_png}',
                url
            ]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0 and out_png.exists():
                print(f'[OK] Captura WebGL: {out_png.name} ({out_png.stat().st_size / 1024:.1f} KB)')
            else:
                print(f'[WARN] Error captura {fname}: {res.stderr[:200]}')


if __name__ == '__main__':
    main()
