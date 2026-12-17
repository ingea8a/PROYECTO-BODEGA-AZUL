import pathlib, re, shutil, subprocess

base = pathlib.Path(__file__).resolve().parent.parent
existing_html = (base / 'Visor_CAD_3D_ENESVAL_NOVAMIX.html').read_text(encoding='utf-8')

scripts = re.findall(r'<script>\s*([\s\S]*?)\s*</script>', existing_html)
assert len(scripts) >= 3, f'Expected >=3 scripts, found {len(scripts)}'
three_js = scripts[0]
orbit_js = scripts[1]

new_html = r'''<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Visor CAD 3D — Planta NOVAMIX (Mezcladora Empotrada 90cm, Escalera Caracol, Pantógrafo y Propuesta ENESVAL)</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body { width: 100%; height: 100%; overflow: hidden; font-family: 'Segoe UI', Roboto, Arial, sans-serif; background: #0b1120; color: #f8fafc; }
    #canvas-wrap { position: fixed; inset: 0; }
    #labels-wrap { position: fixed; inset: 0; pointer-events: none; overflow: hidden; z-index: 10; }

    .lbl3d {
      position: absolute; transform: translate(-50%, -100%);
      background: rgba(15, 23, 42, 0.90); color: #f8fafc;
      border: 1px solid #475569; border-radius: 5px; padding: 2px 6px;
      font-size: 9.8px; font-weight: 800; white-space: nowrap;
      box-shadow: 0 2px 8px rgba(0,0,0,0.45); pointer-events: auto; cursor: pointer;
      transition: transform 0.1s;
    }
    .lbl3d:hover { transform: translate(-50%, -105%) scale(1.06); z-index: 15; border-color: #fde047; }
    .lbl3d.rack { background: rgba(154, 52, 18, 0.88); border-color: #fb923c; font-size: 8.8px; padding: 1px 4px; }
    .lbl3d.enesval { background: rgba(30, 58, 138, 0.92); border-color: #60a5fa; }
    .lbl3d.enesval b { color: #fde047; }
    .lbl3d.torre { background: rgba(6, 78, 59, 0.94); border-color: #34d399; color: #ecfdf5; }
    .lbl3d.torre b { color: #fde047; }

    /* Barra superior */
    .topbar {
      position: fixed; top: 8px; left: 8px; right: 8px; z-index: 30;
      display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;
      background: rgba(15, 23, 42, 0.94); backdrop-filter: blur(8px);
      border: 1px solid #334155; border-radius: 10px; padding: 6px 11px;
      box-shadow: 0 8px 24px rgba(0,0,0,0.45);
    }
    .brand .kicker { font-size: 9px; font-weight: 800; color: #38bdf8; text-transform: uppercase; letter-spacing: 0.5px; }
    .brand h1 { font-size: 12.5px; font-weight: 900; color: #ffffff; }

    .mode-switch { display: flex; gap: 3px; background: #0f172a; padding: 3px; border-radius: 7px; border: 1px solid #334155; }
    .mbtn {
      border: none; background: transparent; color: #94a3b8;
      padding: 4.5px 8px; border-radius: 5px; font-size: 10px; font-weight: 800; cursor: pointer;
    }
    .mbtn.active { background: #2563eb; color: #ffffff; }
    .mbtn.active-grn { background: #059669; color: #ffffff; }

    .sim-btn {
      border: 1.8px solid #fde047; background: linear-gradient(135deg, #d97706, #b45309);
      color: #ffffff; border-radius: 6px; padding: 4.5px 9px; font-size: 10.3px; font-weight: 900;
      cursor: pointer; box-shadow: 0 0 10px rgba(245, 158, 11, 0.35);
    }
    .sim-btn.alt { background: linear-gradient(135deg, #059669, #047857); border-color: #6ee7b7; }
    .sim-btn.running { background: linear-gradient(135deg, #dc2626, #991b1b) !important; border-color: #fca5a5 !important; }

    .cam-btns { display: flex; flex-wrap: wrap; gap: 4px; align-items: center; }
    .btn {
      border: 1px solid #475569; background: #1e293b; color: #e2e8f0;
      border-radius: 6px; padding: 4.5px 7.5px; font-size: 10px; font-weight: 700; cursor: pointer;
    }
    .btn:hover { background: #334155; border-color: #38bdf8; }
    .btn.active { background: #0284c7; border-color: #7dd3fc; color: #ffffff; }

    /* Banner flotante de simulación */
    .sim-banner {
      position: fixed; bottom: 14px; left: 50%; transform: translateX(-50%); z-index: 35;
      background: rgba(15, 23, 42, 0.95); border: 2px solid #f59e0b; border-radius: 10px;
      padding: 8px 16px; min-width: 500px; max-width: 720px; text-align: center;
      box-shadow: 0 10px 30px rgba(0,0,0,0.6); display: none;
    }
    .sim-banner .st-step { font-size: 10px; font-weight: 900; color: #fde047; text-transform: uppercase; letter-spacing: 0.6px; }
    .sim-banner .st-msg { font-size: 11.8px; font-weight: 700; color: #ffffff; margin-top: 2px; }
    .sim-bar-bg { width: 100%; height: 6px; background: #1e293b; border-radius: 4px; margin-top: 6px; overflow: hidden; }
    .sim-bar-fill { height: 100%; width: 0%; background: #10b981; transition: width 0.08s linear; }

    /* Botón flotante para restaurar barra superior / menús cuando están minimizados */
    .topbar-restore {
      position: fixed; top: 8px; left: 8px; z-index: 32; display: none;
      align-items: center; gap: 5px; flex-wrap: wrap;
      background: rgba(15, 23, 42, 0.90); backdrop-filter: blur(6px);
      border: 1.5px solid #38bdf8; border-radius: 8px; padding: 4px 8px;
      box-shadow: 0 4px 14px rgba(0,0,0,0.45);
    }
    .topbar-restore .rbtn {
      border: 1px solid #475569; background: #1e293b; color: #fde047;
      border-radius: 5px; padding: 3.5px 8px; font-size: 10.5px; font-weight: 900; cursor: pointer;
    }
    .topbar-restore .rbtn:hover { background: #334155; border-color: #fde047; }
    .topbar-restore .rbtn.mode { color: #e2e8f0; font-weight: 800; font-size: 9.8px; }
    .topbar-restore .rbtn.mode.active { background: #059669; border-color: #6ee7b7; color: #ffffff; }
    .topbar-restore .rbtn.mode.active-blue { background: #2563eb; border-color: #93c5fd; color: #ffffff; }

    .restore-left-btn {
      position: fixed; left: 8px; z-index: 26; display: none;
      background: rgba(15, 23, 42, 0.92); color: #fde047; border: 1.5px solid #38bdf8;
      border-radius: 8px; padding: 5px 10px; font-size: 10.5px; font-weight: 900; cursor: pointer;
      box-shadow: 0 4px 14px rgba(0,0,0,0.4);
    }
    .restore-right-btn {
      position: fixed; right: 8px; z-index: 26; display: none;
      background: rgba(15, 23, 42, 0.92); color: #fde047; border: 1.5px solid #d97706;
      border-radius: 8px; padding: 5px 10px; font-size: 10.5px; font-weight: 900; cursor: pointer;
      box-shadow: 0 4px 14px rgba(0,0,0,0.4);
    }

    /* Panel Izquierdo minimizable */
    .panel-left {
      position: fixed; top: 96px; left: 8px; z-index: 25; width: 272px; max-height: calc(100vh - 106px);
      overflow-y: auto; background: rgba(15, 23, 42, 0.92); backdrop-filter: blur(8px);
      border: 1px solid #334155; border-radius: 10px; padding: 9px 11px; font-size: 11px;
    }
    .ptitle-row {
      display: flex; justify-content: space-between; align-items: center;
      margin-bottom: 6px; padding-bottom: 4px; border-bottom: 1px solid #334155;
    }
    .ptitle { font-size: 10.3px; font-weight: 900; color: #fde047; text-transform: uppercase; }
    .min-btn {
      background: #1e293b; color: #93c5fd; border: 1px solid #475569; border-radius: 4px;
      padding: 1px 6px; font-size: 9.5px; font-weight: 800; cursor: pointer;
    }
    .min-btn:hover { background: #334155; color: #ffffff; }

    .chk-row { display: flex; align-items: center; gap: 6px; margin-bottom: 4px; cursor: pointer; font-size: 10.5px; }
    .chk-row input { accent-color: #38bdf8; }

    .flow-box { margin-top: 8px; padding-top: 7px; border-top: 1px solid #334155; }
    .step-card {
      background: #1e293b; border-left: 3px solid #10b981; border-radius: 4px;
      padding: 4.5px 6px; margin-bottom: 4px; cursor: pointer; font-size: 9.8px; line-height: 1.3;
    }
    .step-card:hover { background: #334155; }
    .step-card strong { color: #fde047; display: block; }

    .inspector {
      margin-top: 7px; padding: 7px; border-radius: 7px;
      background: #0f172a; border: 1.5px solid #38bdf8;
    }
    .inspector h3 { font-size: 11px; color: #38bdf8; margin-bottom: 2px; }
    .inspector .price { font-size: 11.8px; font-weight: 900; color: #fde047; margin-bottom: 3px; }
    .inspector p { font-size: 9.8px; color: #cbd5e1; line-height: 1.34; }

    /* Panel Derecho */
    .panel-right {
      position: fixed; top: 96px; right: 8px; z-index: 25; width: 320px; max-height: calc(100vh - 106px);
      overflow-y: auto; background: rgba(15, 23, 42, 0.93); backdrop-filter: blur(8px);
      border: 1.5px solid #d97706; border-radius: 10px; padding: 9px 11px; font-size: 10.3px;
    }
    .phdr { display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; padding-bottom: 4px; border-bottom: 1px solid #475569; }
    .phdr h2 { font-size: 10.8px; font-weight: 900; color: #fde047; }

    table.ptbl { width: 100%; border-collapse: collapse; font-size: 9.6px; }
    table.ptbl td { padding: 2.8px 4px; border-bottom: 1px solid #1e293b; color: #e2e8f0; }
    table.ptbl td.num { text-align: right; font-weight: 700; white-space: nowrap; }
    table.ptbl tr.sec td { background: #1e3a8a; color: #93c5fd; font-weight: 900; }
    table.ptbl tr.sub td { background: #1e293b; color: #38bdf8; font-weight: 900; }
    table.ptbl tr.tot td { background: #064e3b; color: #6ee7b7; font-weight: 900; font-size: 10.2px; padding: 4px; }
    table.ptbl tr.item { cursor: pointer; }
    table.ptbl tr.item:hover { background: rgba(56, 189, 248, 0.18); }

    .torre-audit {
      margin-bottom: 6px; padding: 6px 8px; border-radius: 6px;
      background: rgba(6, 78, 59, 0.55); border: 1px solid #34d399;
      font-size: 9.6px; color: #d1fae5; line-height: 1.34;
    }
    .torre-audit strong { color: #fde047; }
  </style>
</head>
<body>
  <div id="canvas-wrap"></div>
  <div id="labels-wrap"></div>

  <!-- BANNER DE SIMULACIÓN -->
  <div class="sim-banner" id="sim-banner">
    <div class="st-step" id="sim-step">SIMULACIÓN OPERATIVA</div>
    <div class="st-msg" id="sim-msg">Iniciando maniobra...</div>
    <div class="sim-bar-bg"><div class="sim-bar-fill" id="sim-bar"></div></div>
  </div>

  <!-- BARRA FLOTANTE COMPACTA CUANDO LA BARRA SUPERIOR ESTÁ MINIMIZADA -->
  <div class="topbar-restore" id="topbar-restore">
    <button class="rbtn" onclick="toggleTopbar(true)">➕ Mostrar Barra Superior</button>
    <button class="rbtn mode active" id="rm-novamix" onclick="setPlantMode('novamix')">1. NOVAMIX</button>
    <button class="rbtn mode" id="rm-bb" onclick="setPlantMode('bb_only')">2. Big Bag ENESVAL</button>
    <button class="rbtn mode" id="rm-full" onclick="setPlantMode('full')">3. Todo ENESVAL</button>
  </div>

  <!-- BOTONES RESTAURAR PANELES CUANDO ESTÁN MINIMIZADOS -->
  <button class="restore-left-btn" id="btn-restore-left" onclick="toggleLeftPanel(true)">➕ Capas</button>
  <button class="restore-right-btn" id="btn-restore-right" onclick="toggleRightPanel(true)">💰 Precios</button>

  <!-- BARRA SUPERIOR MINIMIZABLE -->
  <div class="topbar" id="topbar">
    <div class="brand">
      <div class="kicker">CAD 3D Escala Real 1:1 — Bodega Cota (30×10 m) | Racks 5 Niveles, Mezcladora Empotrada (90 cm) y Pantógrafo</div>
      <h1>Planta NOVAMIX: Operación Real Mezcladora, Reempaque Big Bag → Tolva A y Comparativo ENESVAL</h1>
    </div>

    <div class="mode-switch">
      <button class="mbtn active-grn" id="m-novamix" onclick="setPlantMode('novamix')">1. Proyecto NOVAMIX (Pesa Pack)</button>
      <button class="mbtn" id="m-bb" onclick="setPlantMode('bb_only')">2. Solo Big Bag ENESVAL (48k €)</button>
      <button class="mbtn" id="m-full" onclick="setPlantMode('full')">3. Todo ENESVAL (544,8k €)</button>
    </div>

    <div class="cam-btns">
      <button class="sim-btn alt" id="btn-sim-mix" onclick="startSim('mix')">▶️ Simular 1: Cargar Mezcladora (Atrás c/ Pantógrafo)</button>
      <button class="sim-btn" id="btn-sim-bb" onclick="startSim('bb')">▶️ Simular 2: Subir Big Bag → Tolva A (Sin Choque)</button>
      <button class="btn active" onclick="setView('iso', this)">📐 Isométrica</button>
      <button class="btn" onclick="setView('top', this)">⬆️ Planta (↑Norte)</button>
      <button class="btn" onclick="setView('mezcladora', this)">🥣 Mezcladora (90cm)</button>
      <button class="btn" onclick="setView('torre_norte', this)">⚡ Tolva A / Tablero</button>
      <button class="btn" onclick="setView('caracol', this)">🌀 Escalera Caracol</button>
      <button class="btn" onclick="setView('extractor', this)">🌪️ Extractor Fondo</button>
      <button class="btn" onclick="toggleLeftPanel()">🗂️ Capas</button>
      <button class="btn" onclick="toggleRightPanel()">💰 Precios</button>
      <button class="btn" style="border-color:#38bdf8;color:#fde047;" onclick="toggleTopbar(false)" title="Minimizar barra superior">➖ Barra</button>
      <button class="btn" style="border-color:#10b981;color:#6ee7b7;" onclick="minimizeAllPanels()" title="Ocultar barra superior y paneles laterales">🖥️ Vista Limpia</button>
    </div>
  </div>

  <!-- PANEL IZQUIERDO MINIMIZABLE -->
  <div class="panel-left" id="panel-left">
    <div class="ptitle-row">
      <span class="ptitle">Capas CAD (Separadas)</span>
      <button class="min-btn" onclick="toggleLeftPanel(false)">➖ Minimizar</button>
    </div>

    <label class="chk-row"><input type="checkbox" id="chk-lbl-eq" checked onchange="updateLabelVis()" /> Etiquetas Equipos y Precios</label>
    <label class="chk-row"><input type="checkbox" id="chk-lbl-rk" checked onchange="updateLabelVis()" /> Numeración Racks (R-01 a R-17)</label>
    <label class="chk-row"><input type="checkbox" id="chk-conn" checked onchange="toggleGroup('conexiones', this.checked)" /> ⚡ Conexiones Eléctricas y Puente Aéreo</label>
    <label class="chk-row"><input type="checkbox" id="chk-roof" onchange="toggleGroup('roof', this.checked)" /> 🏗️ Techo y Cerchas Metálicas (Separado)</label>
    <label class="chk-row"><input type="checkbox" id="chk-walls" checked onchange="toggleGroup('walls', this.checked)" /> Muros y Oficinas Piso 2 (50 m²)</label>
    <label class="chk-row"><input type="checkbox" id="chk-racks-der" checked onchange="toggleGroup('racksDer', this.checked)" /> Racks Derechos R-09 a R-14 (Accesibles)</label>
    <label class="chk-row"><input type="checkbox" id="chk-anim" checked onchange="animOn = this.checked" /> Animación Continua de Empaque</label>

    <div class="inspector">
      <h3 id="insp-title">Ingeniería Conciliada en 3D</h3>
      <div class="price" id="insp-price">Prueba los 2 botones de Simulación arriba</div>
      <p id="insp-desc">1) Carga posterior de Mezcladora con pantógrafo a mano del operario. 2) Izaje previo de Big Bag y giro limpio hacia Tolva A.</p>
    </div>

    <div class="flow-box">
      <div class="ptitle" style="margin-bottom:5px;">Puntos Verificados (Clic para acercar)</div>
      <div class="step-card" onclick="focusKey('mezcladora')">
        <strong>1. Mezcladora Horizontal Empotrada (90 cm)</strong>
        Orientada transversalmente, enterrada dentro de la Tolva B dejando solo 90 cm expuestos sobre plataforma + Tolva de Dosis encima.
      </div>
      <div class="step-card" onclick="startSim('mix')">
        <strong>2. Carga Posterior con Pantógrafo al Operario</strong>
        El montacargas entra por detrás del mueble, sube por encima de los 90 cm + tolva y estira el pantógrafo dejando los sacos a mano del operario.
      </div>
      <div class="step-card" onclick="startSim('bb')">
        <strong>3. Carga Tolva A: Izaje Previo + Giro sin Choque</strong>
        Primero eleva la carga afuera en el corredor hasta superar el mueble, luego gira y estira el pantógrafo sobre la Mini-Tolva H=90 cm.
      </div>
      <div class="step-card" onclick="focusKey('caracol')">
        <strong>4. Escalera en Caracol en Esquina</strong>
        Escalera helicoidal ubicada en la esquina Noreste del mueble, despejando toda la parte trasera para el montacargas.
      </div>
      <div class="step-card" onclick="focusKey('extractor')">
        <strong>5. Capturador de Polvos Compacto (Fondo Der.)</strong>
        Dimensionado compacto y ubicado en la esquina derecha al fondo de la bodega.
      </div>
    </div>
  </div>

  <!-- PANEL DERECHO MINIMIZABLE -->
  <div class="panel-right" id="panel-right">
    <div class="phdr">
      <h2>PRECIOS Y OPERACIÓN REAL</h2>
      <button class="min-btn" onclick="toggleRightPanel()">➖ Minimizar</button>
    </div>

    <div class="torre-audit">
      <strong>✔ 8 Ajustes de Ingeniería Aplicados:</strong><br/>
      • <strong>Mezcladora:</strong> Sentido transversal y enterrada en Tolva B (solo <strong>90 cm</strong> sobre plataforma + Tolva Dosis).<br/>
      • <strong>Racks R-13 y R-14:</strong> Holgura libre &gt;2,3 m junto al Big Bag para acceso de montacargas.<br/>
      • <strong>Escalera Caracol:</strong> En esquina del mueble (sin rampa trasera).<br/>
      • <strong>Capturador Polvos:</strong> Compacto en esquina derecha al fondo.
    </div>

    <table class="ptbl">
      <tbody>
        <tr class="sec"><td colspan="2">COMPARATIVO BIG BAG: PESA PACK vs. ENESVAL</td></tr>
        <tr class="item" onclick="setPlantMode('novamix');focusKey('nova_bb')"><td><strong>Pesa Pack Inox 304</strong> + Inflado (Puesto Cota)</td><td class="num">$292,5M COP</td></tr>
        <tr class="item" onclick="setPlantMode('novamix');focusKey('nova_bb')"><td>Pesa Pack Acero Carbono (-$8M aprox.)</td><td class="num">$284,5M COP</td></tr>
        <tr class="item" onclick="setPlantMode('bb_only');focusKey('bigbag')"><td><strong>ENESVAL Big Bag</strong> (48.000 € + 35% imp.)</td><td class="num">~$298,1M COP</td></tr>
        <tr class="item" onclick="setPlantMode('bb_only');focusKey('bigbag_opt')"><td>+ Opcionales ENESVAL Alim. + Mesa (+22,2k €)</td><td class="num">+~$137,9M COP</td></tr>

        <tr class="sec"><td colspan="2">OFERTA ENESVAL 3322026 (EXW MADRID)</td></tr>
        <tr class="item" onclick="setPlantMode('full');focusKey('bigbag')"><td>A. Llenado Big Bag 600 kg pesada neta</td><td class="num">48.000 €</td></tr>
        <tr class="item" onclick="setPlantMode('full');focusKey('bsb')"><td>B1. 2 Básculas BSB (68k) + Colocador (148k)</td><td class="num">216.000 €</td></tr>
        <tr class="item" onclick="setPlantMode('full');focusKey('cosedora')"><td>B2. Cinta 3m + Fischbein + Vuelca 90°</td><td class="num">61.100 €</td></tr>
        <tr class="item" onclick="setPlantMode('full');focusKey('paletizador')"><td>B3. Paletizador PFT-900.1 + Vallado</td><td class="num">141.900 €</td></tr>
        <tr class="item" onclick="setPlantMode('full');focusKey('enfardadora')"><td>B4. Enfardadora ENF-500 + Montaje (35k)</td><td class="num">77.800 €</td></tr>
        <tr class="tot"><td>TOTAL BASE ENESVAL (EXW)</td><td class="num">544.800 €</td></tr>
        <tr class="sub"><td>Puesto en Cota (+7% vol. grande, Sin IVA)</td><td class="num">~$2.681,5M COP</td></tr>
      </tbody>
    </table>
  </div>

  <script>
__THREE_JS__
  </script>
  <script>
__ORBIT_JS__
  </script>
  <script>
    function syncTopOffset() {
      const tb = document.getElementById('topbar');
      const tbHidden = (tb.style.display === 'none');
      const y = tbHidden ? 46 : ((tb ? tb.offsetHeight : 80) + 12);
      document.getElementById('panel-left').style.top = y + 'px';
      document.getElementById('panel-right').style.top = y + 'px';
      document.getElementById('btn-restore-left').style.top = y + 'px';
      document.getElementById('btn-restore-right').style.top = (tbHidden ? 8 : y) + 'px';
      document.getElementById('panel-left').style.maxHeight = `calc(100vh - ${y + 12}px)`;
      document.getElementById('panel-right').style.maxHeight = `calc(100vh - ${y + 12}px)`;
    }
    window.addEventListener('load', syncTopOffset);
    window.addEventListener('resize', syncTopOffset);

    function toggleTopbar(forceOpen) {
      const tb = document.getElementById('topbar');
      const rb = document.getElementById('topbar-restore');
      const open = (typeof forceOpen === 'boolean') ? forceOpen : (tb.style.display === 'none');
      tb.style.display = open ? 'flex' : 'none';
      rb.style.display = open ? 'none' : 'flex';
      syncTopOffset();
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
    controls.target.set(18.5, 2.2, 5.2);
    controls.maxPolarAngle = Math.PI / 2 - 0.01;

    // Iluminación
    scene.add(new THREE.AmbientLight(0xffffff, 0.68));
    const sun = new THREE.DirectionalLight(0xffffff, 0.88);
    sun.position.set(20, 35, 18);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.camera.left = -22; sun.shadow.camera.right = 22;
    sun.shadow.camera.top = 22; sun.shadow.camera.bottom = -22;
    scene.add(sun);
    const fill = new THREE.DirectionalLight(0x93c5fd, 0.38);
    fill.position.set(-14, 15, -14);
    scene.add(fill);

    const M = {
      floor: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.58, metalness: 0.05 }),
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
      fence: new THREE.MeshStandardMaterial({ color: 0x2563eb, transparent: true, opacity: 0.24, side: THREE.DoubleSide }),
      film: new THREE.MeshStandardMaterial({ color: 0xbae6fd, transparent: true, opacity: 0.42, roughness: 0.15 }),
      wall: new THREE.MeshStandardMaterial({ color: 0xf8fafc, transparent: true, opacity: 0.26, side: THREE.DoubleSide }),
      roofSheet: new THREE.MeshStandardMaterial({ color: 0x94a3b8, transparent: true, opacity: 0.32, side: THREE.DoubleSide }),
      officeWall: new THREE.MeshStandardMaterial({ color: 0xfef3c7, transparent: true, opacity: 0.50, side: THREE.DoubleSide }),
      glass: new THREE.MeshStandardMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.32, roughness: 0.1 }),
      redCab: new THREE.MeshStandardMaterial({ color: 0xdc2626, roughness: 0.38, metalness: 0.25 }),
      drywall: new THREE.MeshStandardMaterial({ color: 0xede9fe, roughness: 0.7 }),
      pvcPipe: new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.3 }),
      galvPipe: new THREE.MeshStandardMaterial({ color: 0x94a3b8, metalness: 0.75, roughness: 0.28 }),
      ledGlow: new THREE.MeshBasicMaterial({ color: 0xe0f2fe }),
      skin: new THREE.MeshStandardMaterial({ color: 0xfdba74, roughness: 0.7 }),
      vest: new THREE.MeshStandardMaterial({ color: 0x22c55e, roughness: 0.5 })
    };

    // CAPAS SEPARADAS: roof (Techo y Cerchas) vs conexiones (Eléctrica + Puente Aéreo)
    const groups = {
      walls: new THREE.Group(),
      roof: new THREE.Group(),
      conexiones: new THREE.Group(),
      racksDer: new THREE.Group(),
      enesvalBB: new THREE.Group(),
      enesvalBBOpt: new THREE.Group(),
      enesvalSacos: new THREE.Group(),
      novamixBB: new THREE.Group(),
      novamixSacos: new THREE.Group()
    };
    groups.roof.visible = false;       // Techo apagado por defecto para ver interior limpio
    groups.conexiones.visible = true;  // Conexiones eléctricas y puente aéreo encendidos por separado
    Object.values(groups).forEach(g => scene.add(g));

    function box(w, h, d, mat, x, y, z) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
      m.position.set(x, y, z);
      m.castShadow = true; m.receiveShadow = true;
      return m;
    }
    function cyl(rt, rb, h, mat, x, y, z, rx=0, rz=0) {
      const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, 24), mat);
      m.position.set(x, y, z);
      m.rotation.set(rx, 0, rz);
      m.castShadow = true; m.receiveShadow = true;
      return m;
    }

    const clickables = [];
    const focusMap = {};
    const labels3D = [];

    function registerItem(obj, key, title, price, desc, camPos, tgtPos, lblText, lblType) {
      obj.userData = { key, title, price, desc };
      obj.traverse(c => { if (c.isMesh) { c.userData = obj.userData; clickables.push(c); } });
      focusMap[key] = { title, price, desc, camPos, tgtPos };
      if (lblText) {
        const div = document.createElement('div');
        div.className = 'lbl3d ' + (lblType || '');
        div.innerHTML = lblText;
        div.onclick = () => focusKey(key);
        labelsWrap.appendChild(div);
        labels3D.push({ div, pos: new THREE.Vector3(...tgtPos), type: lblType || 'eq', refObj: obj });
      }
    }

    // =========================================================================
    // 1. PISO BODEGA COTA (30,00 m X × 10,00 m Z) + MUROS + TECHO SEPARADO
    // =========================================================================
    scene.add(box(30, 0.16, 10, M.floor, 15, -0.08, 5));
    const grid = new THREE.GridHelper(30, 30, 0x64748b, 0xcbd5e1);
    grid.position.set(15, 0.01, 5);
    grid.scale.z = 10 / 30;
    scene.add(grid);

    // Demarcación amarilla Corredor Norte (2,75 m libre) + Patio Posterior de Carga Mezcladora
    scene.add(box(24.0, 0.015, 0.09, M.yellow, 17.0, 0.01, 1.15));
    scene.add(box(21.0, 0.015, 0.09, M.yellow, 15.5, 0.01, 3.80));
    scene.add(box(0.09, 0.015, 5.20, M.yellow, 28.75, 0.01, 6.40)); // Línea seguridad patio trasero

    // Flecha Norte
    const northMarker = new THREE.Group();
    northMarker.add(box(1.3, 0.03, 0.36, M.ral5002, 16.0, 0.02, -0.55));
    const nArrow = new THREE.Mesh(new THREE.ConeGeometry(0.32, 0.65, 4), M.yellow);
    nArrow.position.set(16.0, 0.05, -1.0); nArrow.rotation.x = -Math.PI/2; nArrow.rotation.z = Math.PI/4;
    northMarker.add(nArrow);
    scene.add(northMarker);
    registerItem(northMarker, 'norte', '↑ NORTE (Costado Izquierdo)', 'Corredor Libre 2,75 m', 'Sentido Norte arriba en vista de planta.', [15.5, 34, 5.01], [16.0, 0.3, -0.8], '↑ NORTE', '');

    // Muros y Oficinas Piso 2 (50 m²)
    groups.walls.add(box(30, 7.4, 0.14, M.wall, 15, 3.7, -0.07));
    groups.walls.add(box(30, 7.4, 0.14, M.wall, 15, 3.7, 10.07));
    groups.walls.add(box(0.14, 7.4, 10, M.wall, 30.07, 3.7, 5));
    groups.walls.add(box(0.14, 7.4, 4.5, M.wall, -0.07, 3.7, 2.25));
    groups.walls.add(box(0.14, 2.9, 5.0, M.wall, -0.07, 5.95, 7.0));
    groups.walls.add(box(0.18, 4.5, 0.16, M.yellow, 0, 2.25, 4.5));
    groups.walls.add(box(0.18, 4.5, 0.16, M.yellow, 0, 2.25, 9.5));
    groups.walls.add(box(0.18, 0.18, 5.16, M.yellow, 0, 4.5, 7.0));

    const gOff = new THREE.Group();
    gOff.add(box(5.0, 0.18, 10.0, M.ral7035, 2.5, 3.2, 5.0));
    gOff.add(box(5.0, 3.2, 0.12, M.officeWall, 2.5, 1.6, 4.2));
    gOff.add(box(0.12, 3.2, 4.2, M.officeWall, 5.0, 1.6, 2.1));
    gOff.add(box(0.12, 3.2, 10.0, M.officeWall, 5.0, 4.8, 5.0));
    gOff.add(box(0.16, 1.0, 1.5, M.glass, 5.0, 4.7, 6.5));
    groups.walls.add(gOff);

    // CAPA SEPARADA DE TECHO Y CERCHAS (groups.roof)
    for (let x = 5; x <= 30; x += 5) {
      groups.roof.add(box(0.14, 0.32, 10.0, M.darkSteel, x, 7.35, 5.0));
      groups.roof.add(cyl(0.14, 0.14, 0.18, M.ledGlow, x - 2.5, 7.15, 5.0)); // Reflectores LED bodega
    }
    const roofL = box(30.2, 0.08, 5.2, M.roofSheet, 15, 7.85, 2.45); roofL.rotation.x = 0.16;
    const roofR = box(30.2, 0.08, 5.2, M.roofSheet, 15, 7.85, 7.55); roofR.rotation.x = -0.16;
    groups.roof.add(roofL, roofR);

    // =========================================================================
    // 2. ZONA ELÉCTRICA + RACKS R-01 a R-17 (CON HOLGURA MEJORADA EN R-09..R-14)
    // =========================================================================
    const gPlanta = new THREE.Group();
    gPlanta.add(box(2.7, 1.65, 1.05, M.redCab, 6.55, 0.825, 0.58));
    gPlanta.add(cyl(0.08, 0.08, 0.8, M.darkSteel, 7.5, 2.0, 0.58));
    scene.add(gPlanta);

    const gGab = new THREE.Group();
    gGab.add(box(1.6, 2.0, 0.55, M.ral7035, 9.0, 1.0, 0.38));
    gGab.add(box(1.5, 1.85, 0.04, M.redCab, 9.0, 1.0, 0.67));
    scene.add(gGab);

    const rightRackMaterials = [];
    function buildRackSection(code, x, z, rotY, isRightSide, customW) {
      const rg = new THREE.Group();
      const beamMat = isRightSide ? M.rackOrange.clone() : M.rackOrange;
      if (isRightSide) rightRackMaterials.push(beamMat);
      const w = customW || 2.28, d = 1.00, h = 6.20; // Racks de 5 NIVELES reales (H=6,20 m bajo cerchas de 7,35 m)
      for (let sx of [-w/2+0.05, w/2-0.05]) {
        for (let sz of [-d/2+0.05, d/2-0.05]) {
          rg.add(box(0.07, h, 0.07, M.rackBlue, sx, h/2, sz));
        }
      }
      // 5 niveles de almacenamiento completos (piso/viga + 4 vigas elevadas) + amarre superior
      const loadLevels = [0.10, 1.32, 2.54, 3.76, 4.98];
      for (let lvl of loadLevels) {
        rg.add(box(w, 0.09, 0.06, beamMat, 0, lvl, -d/2+0.05));
        rg.add(box(w, 0.09, 0.06, beamMat, 0, lvl, d/2-0.05));
        for (let px of [-w*0.24, w*0.24]) {
          rg.add(box(0.90, 0.10, 0.88, M.wood, px, lvl+0.09, 0));
          rg.add(box(0.82, 0.78, 0.80, M.bag, px, lvl+0.53, 0));
        }
      }
      // Travesaño superior de cierre del bastidor en Y=6.14 m
      rg.add(box(w, 0.07, 0.05, M.rackBlue, 0, 6.14, -d/2+0.05));
      rg.add(box(w, 0.07, 0.05, M.rackBlue, 0, 6.14, d/2-0.05));
      rg.position.set(x, 0, z);
      rg.rotation.y = rotY;
      return rg;
    }

    // R-01 a R-06 (Costado Norte X=10.0..24.4 — 5 Niveles)
    for (let i = 0; i < 6; i++) {
      const code = `R-0${i+1}`;
      const rx = 11.2 + i * 2.4;
      const r = buildRackSection(code, rx, 0.54, 0, false, 2.32);
      scene.add(r);
      registerItem(r, code, `Rack Izquierdo ${code} (5 Niveles)`, 'Estantería Norte · 5 Niveles', `Posición ${code} de 5 niveles de almacenamiento frente al corredor libre.`, [rx, 6.8, 7.2], [rx, 6.35, 0.54], code, 'rack');
    }

    // R-07: Cuarto Drywall + Compresor + Isotanque
    const gR07 = new THREE.Group();
    gR07.add(box(2.35, 2.44, 1.30, M.drywall, 25.6, 1.22, 0.68));
    gR07.add(box(0.95, 2.05, 0.06, M.ral5002, 25.2, 1.025, 1.34));
    gR07.add(box(1.02, 1.12, 1.02, M.pvcPipe, 26.15, 3.05, 0.68));
    gR07.add(cyl(0.26, 0.26, 0.92, M.ral5002, 24.95, 2.80, 0.68, 0, Math.PI/2));
    scene.add(gR07);
    registerItem(gR07, 'R-07', 'R-07: Cuarto Herramientas Drywall + Servicios', 'Fijo ($3,37M COP)', 'Cuarto Drywall 2,40×1,30 m + Compresor + Isotanque.', [22.5, 5.5, 5.5], [25.6, 3.7, 0.68], 'R-07 Cuarto', 'rack');

    // R-08 (Costado Norte X=27.95 — 5 Niveles)
    const r08 = buildRackSection('R-08', 27.95, 0.54, 0, false, 2.25);
    scene.add(r08);
    registerItem(r08, 'R-08', 'Rack Izquierdo R-08 (5 Niveles)', 'Estantería Norte · 5 Niveles', 'Octava posición izquierda de 5 niveles.', [25, 6.8, 7.0], [27.95, 6.35, 0.54], 'R-08', 'rack');

    // R-09 a R-14 (Costado Derecho Z=9.46, X=5.06 a 17.34 — 5 Niveles, cero traslape en X con el Big Bag en X=19.95!)
    // ¡Así R-13 y R-14 tienen corredor frontal completo de 3,96 m libres para giro de 90° del montacargas!
    for (let i = 0; i < 6; i++) {
      const num = i + 9;
      const code = num < 10 ? `R-0${num}` : `R-${num}`;
      const rx = 6.08 + i * 2.05; // R-14 termina en X = 17.34 m!
      const r = buildRackSection(code, rx, 9.46, 0, true, 2.02);
      groups.racksDer.add(r);
      registerItem(r, code, `Rack Derecho ${code} (5 Niveles · Acceso Libre)`, '5 Niveles · Sin Estorbo del Big Bag', `Estantería de 5 niveles ubicada hasta X=17,34 m dejando casi 2,0 m longitudinales y 3,9 m frontales libres antes de la estación Big Bag.`, [rx, 7.0, 2.8], [rx, 6.35, 9.46], code, 'rack');
    }
    // Demarcación verde de bahía libre de maniobra frente a R-13 y R-14
    groups.racksDer.add(box(4.30, 0.016, 0.08, M.lightGreen, 15.30, 0.012, 6.15));
    groups.racksDer.add(box(0.08, 0.016, 2.75, M.lightGreen, 17.45, 0.012, 7.52));

    // R-15 a R-17 (Fondo X=29.46, Z=2.30, 4.55, 6.80 — 5 Niveles, dejando libre la esquina derecha al fondo Z=8.3..9.8 para el Capturador de Polvos!)
    for (let j = 0; j < 3; j++) {
      const code = `R-${15+j}`;
      const rz = 2.30 + j * 2.25;
      const r = buildRackSection(code, 29.46, rz, Math.PI/2, false, 2.18);
      scene.add(r);
      registerItem(r, code, `Rack Fondo ${code} (5 Niveles)`, 'Estantería Fondo · 5 Niveles', `Posición ${code} de 5 niveles en pared de fondo.`, [23.5, 7.0, rz], [29.46, 6.35, rz], code, 'rack');
    }

    // =========================================================================
    // 3. MUEBLE DE PRODUCCIÓN (X: 20.85..25.75 [4,90m] × Z: 3.85..9.75 [5,90m])
    //    Deja 3,15 m libres atrás (X=25.75..28.90) para maniobra posterior del montacargas!
    // =========================================================================
    const gMueble = new THREE.Group();
    const xM0 = 20.85, xM1 = 25.75, zM0 = 3.85, zM1 = 9.75;
    const xMC = (xM0 + xM1)/2, zMC = (zM0 + zM1)/2;
    const yPlat = 4.44;

    // 4 Columnas reales del mueble: costado Izquierdo (Norte) al borde, costado Derecho (Sur) 60 cm hacia adentro + pies de amigo
    const colXs = [xM0 + 0.70, xM1 - 1.15];
    const colZs = [zM0 + 0.14, zM1 - 0.60];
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
        gMueble.add(box(0.34, 0.24, 0.34, M.redCab, px, 0.12, pz));
        gMueble.add(box(0.20, yPlat, 0.20, M.darkSteel, px, yPlat/2, pz));
        const targetX = (px === colXs[0]) ? (xM0 + 0.10) : (xM1 - 0.10);
        addBrace(gMueble, px, yPlat - 1.05, pz, targetX, yPlat - 0.12, pz);
        if (pz === colZs[1]) {
          addBrace(gMueble, px, yPlat - 0.85, pz, px, yPlat - 0.12, zM1 - 0.08);
        }
      }
      gMueble.add(box(0.10, 0.10, colZs[1] - colZs[0], M.darkSteel, px, 2.35, (colZs[0] + colZs[1]) / 2));
    }
    for (let pz of colZs) {
      gMueble.add(box(colXs[1] - colXs[0], 0.10, 0.10, M.darkSteel, (colXs[0] + colXs[1]) / 2, 2.35, pz));
    }
    // Piso plataforma (+4,44 m)
    gMueble.add(box(4.94, 0.20, 5.94, M.deckBlue, xMC, yPlat - 0.08, zMC));
    gMueble.add(box(4.86, 0.04, 5.86, M.ral7035, xMC, yPlat + 0.03, zMC));

    // 5 Lámparas LED IP65 bajo plataforma
    for (let [lx, lz] of [[22.0, 4.9], [24.5, 4.9], [22.0, 8.2], [24.5, 8.2], [23.3, 6.6]]) {
      gMueble.add(box(1.05, 0.07, 0.15, M.ledGlow, lx, yPlat - 0.20, lz));
    }

    // Rejas perimetrales amarillas del 2° piso
    function addRailingSegment(x1, z1, x2, z2) {
      const len = Math.hypot(x2 - x1, z2 - z1);
      if (len < 0.15) return;
      const ang = Math.atan2(x2 - x1, z2 - z1);
      const rg = new THREE.Group();
      rg.add(box(0.04, 0.14, len, M.yellow, 0, yPlat + 0.11, len/2));
      rg.add(box(0.05, 0.05, len, M.yellow, 0, yPlat + 0.56, len/2));
      rg.add(box(0.06, 0.06, len, M.yellow, 0, yPlat + 1.05, len/2));
      const nPosts = Math.max(2, Math.round(len / 1.15) + 1);
      for (let i = 0; i < nPosts; i++) {
        rg.add(box(0.05, 1.06, 0.05, M.yellow, 0, yPlat + 0.54, (i / (nPosts - 1)) * len));
      }
      rg.position.set(x1, 0, z1);
      rg.rotation.y = ang;
      gMueble.add(rg);
    }
    // Frente Oeste (X=20.90)
    addRailingSegment(xM0+0.05, zM0+0.05, xM0+0.05, zM1-0.05);
    // Costado Sur (Z=9.70)
    addRailingSegment(xM0+0.05, zM1-0.05, xM1-0.05, zM1-0.05);
    // Costado Norte (Z=3.90: dejando solo vano puerta Tolva A X=23.05..24.65; esquina Noreste despejada para giro montacargas)
    addRailingSegment(xM0+0.05, zM0+0.05, 23.05, zM0+0.05);
    addRailingSegment(24.65, zM0+0.05, xM1-0.05, zM0+0.05);
    // Costado Este / Posterior (X=25.70: cerrado en Norte, vano carga Mezcladora Z=6.60..8.35, vano caracol costado derecho Z=8.68..9.70)
    addRailingSegment(xM1-0.05, zM0+0.05, xM1-0.05, 6.60);
    addRailingSegment(xM1-0.05, 8.35, xM1-0.05, 8.68);

    // Puerta abatible Norte (para meter Big Bag a Tolva A)
    const gateNorth = new THREE.Group();
    gateNorth.position.set(23.05, yPlat, zM0 + 0.05);
    gateNorth.add(box(1.60, 0.12, 0.04, M.rackOrange, 0.80, 0.11, 0));
    gateNorth.add(box(1.60, 0.05, 0.05, M.rackOrange, 0.80, 0.56, 0));
    gateNorth.add(box(1.60, 0.06, 0.06, M.rackOrange, 0.80, 1.05, 0));
    gMueble.add(gateNorth);

    // Puerta/baranda abatible Posterior (en X=25.70, Z=6.60..8.35 para que entre el pantógrafo a la Mezcladora!)
    const gateRear = new THREE.Group();
    gateRear.position.set(xM1 - 0.05, yPlat, 6.60);
    gateRear.add(box(0.04, 0.12, 1.72, M.rackOrange, 0, 0.11, 0.86));
    gateRear.add(box(0.05, 0.05, 1.72, M.rackOrange, 0, 0.56, 0.86));
    gateRear.add(box(0.06, 0.06, 1.72, M.rackOrange, 0, 1.05, 0.86));
    gMueble.add(gateRear);

    scene.add(gMueble);

    // =========================================================================
    // 3A. ESCALERA EN CARACOL INDEPENDIENTE EN COSTADO DERECHO (SUR) DE LA BODEGA (PUNTO #6)
    //     Columna propia en X=26.58, Z=9.12 (radio 0,68 m -> despeja 100% el giro del montacargas!)
    // =========================================================================
    const gCaracol = new THREE.Group();
    const cxSt = 26.58, czSt = 9.12, rSt = 0.68;
    // Mástil central vertical propio del caracol + placa base independiente
    gCaracol.add(cyl(0.11, 0.11, yPlat + 1.15, M.darkSteel, cxSt, (yPlat + 1.15)/2, czSt));
    gCaracol.add(cyl(0.32, 0.34, 0.08, M.redCab, cxSt, 0.04, czSt));
    gCaracol.add(cyl(rSt + 0.05, rSt + 0.05, 0.04, M.darkSteel, cxSt, 0.02, czSt));
    const nSteps = 18;
    for (let s = 0; s < nSteps; s++) {
      const frac = (s + 1) / nSteps;
      const sy = frac * yPlat;
      // Termina en frac=1 con ang=Math.PI (-X), alineado con el ingreso en costado derecho del mueble
      const ang = Math.PI - (1 - frac) * Math.PI * 2.25;
      const stepGrp = new THREE.Group();
      stepGrp.position.set(cxSt, sy, czSt);
      stepGrp.rotation.y = ang;
      // Peldaño metálico + balaustre vertical + tramo de pasamanos helicoidal amarillo
      stepGrp.add(box(rSt, 0.04, 0.28, M.ral7035, rSt/2 + 0.06, 0, 0));
      stepGrp.add(box(0.03, 0.95, 0.03, M.yellow, rSt + 0.05, 0.48, 0));
      const handrailSeg = box(0.05, 0.05, 0.34, M.yellow, rSt + 0.05, 0.95, 0.12);
      handrailSeg.rotation.x = -0.34;
      stepGrp.add(handrailSeg);
      gCaracol.add(stepGrp);
    }
    // Pasarela de desembarco conectando el último peldaño con el ingreso costado derecho (+4,44 m)
    gCaracol.add(box(0.86, 0.10, 0.96, M.deckBlue, 26.14, yPlat - 0.03, 9.18));
    addRailingSegment(25.72, 9.66, 26.55, 9.66);
    scene.add(gCaracol);
    registerItem(gCaracol, 'caracol', 'Escalera en Caracol (Costado Derecho de Bodega)', 'Gira sobre su propia columna · Paso Libre Montacargas', 'Escalera helicoidal con columna central propia pegada al costado derecho/Sur de la bodega (X=26,58 m, Z=9,12 m), liberando por completo el giro del montacargas desde el pasillo Norte.', [21.0, 8.6, 14.5], [cxSt, 2.8, czSt], '🌀 Escalera Caracol', 'torre');

    // =========================================================================
    // 3B. MEZCLADORA HORIZONTAL EMPOTRADA (SOLO 90 cm EXPUESTOS) + TOLVA B + OPERARIO (PUNTOS #1 y #7)
    //     Sentido transversal (eje largo en Z), enterrada dentro de Tolva B!
    // =========================================================================
    const gMezcl = new THREE.Group();
    const xTB = 23.35, zTB = 7.25; // Deja 1,75 m de plataforma atrás (X=24.00..25.75) para recibir la estiba del pantógrafo sin chocar con la Tolva de Dosis!

    // 1) Cuerpo inferior de la Mezcladora ENTERRADO bajo el piso de plataforma (Y=3.65..4.44) dentro de la Tolva B!
    // Eje horizontal a lo largo de Z (largo 2,25 m en Z × ancho 1,26 m en X)
    gMezcl.add(cyl(0.62, 0.62, 2.25, M.inox, xTB, yPlat - 0.15, zTB, Math.PI/2, 0));

    // 2) Parte EXPUESTA de la Mezcladora sobre la plataforma: ¡EXACTAMENTE 90 cm (0,90 m: de Y=4,44 a Y=5,34 m)!
    gMezcl.add(box(1.26, 0.90, 2.25, M.inox, xTB, yPlat + 0.45, zTB));
    gMezcl.add(box(1.36, 0.06, 2.35, M.inoxWarm, xTB, yPlat + 0.90, zTB)); // Tapa superior a +0,90 m!
    // Bridas laterales, chumaceras y motorreductor en extremo Sur (adentro de las rejas Z=9.70!)
    gMezcl.add(box(1.32, 0.92, 0.08, M.ral7035, xTB, yPlat + 0.45, zTB - 1.16));
    gMezcl.add(box(1.32, 0.92, 0.08, M.ral7035, xTB, yPlat + 0.45, zTB + 1.16));
    gMezcl.add(box(0.56, 0.54, 0.56, M.ral5002, xTB, yPlat + 0.38, zTB + 1.52)); // Motorreductor horizontal en eje Z
    gMezcl.add(box(0.72, 0.66, 0.24, M.yellow, xTB, yPlat + 0.38, zTB + 1.28));  // Guarda amarilla

    // 3) Nueva Tolva de Dosis / Relleno (1,25 × 1,04 m, alto 0,48 m -> boca a +1,38 m sobre plataforma)
    const hopperFill = new THREE.Mesh(new THREE.ConeGeometry(0.74, 0.36, 4), M.inox);
    hopperFill.position.set(xTB, yPlat + 1.10, zTB); hopperFill.rotation.set(Math.PI, Math.PI/4, 0);
    gMezcl.add(hopperFill);
    gMezcl.add(box(1.04, 0.20, 1.25, M.inoxWarm, xTB, yPlat + 1.36, zTB));
    gMezcl.add(box(0.92, 0.03, 1.12, M.powder, xTB, yPlat + 1.42, zTB)); // Rejilla y premezcla

    // 4) TOLVA B (Tolva Pulmón inferior que envuelve la base enterrada de la mezcladora: Y=4.40 -> Brida +2.54 m)
    const coneB = new THREE.Mesh(new THREE.ConeGeometry(1.25, 1.90, 4), M.inoxWarm);
    coneB.position.set(xTB, 3.45, zTB); coneB.rotation.set(Math.PI, Math.PI/4, 0);
    gMezcl.add(coneB);

    // 5) Operario en plataforma parado junto a la Mezcladora y la estiba del pantógrafo rompiendo sacos!
    const gOperario = new THREE.Group();
    gOperario.position.set(xTB + 0.78, yPlat + 0.04, zTB - 0.92);
    gOperario.add(cyl(0.16, 0.14, 0.78, M.darkSteel, 0, 0.39, 0));   // Piernas
    gOperario.add(cyl(0.20, 0.17, 0.62, M.vest, 0, 1.08, 0));        // Chaleco reflectivo verde
    gOperario.add(cyl(0.13, 0.13, 0.24, M.skin, 0, 1.54, 0));        // Cabeza
    gOperario.add(cyl(0.16, 0.17, 0.10, M.yellow, 0, 1.68, 0));      // Casco seguridad
    const armL = cyl(0.05, 0.05, 0.55, M.vest, 0.16, 1.22, 0.26, 1.1, 0);
    const armR = cyl(0.05, 0.05, 0.55, M.vest, -0.18, 1.22, 0.26, 1.1, 0);
    gOperario.add(armL, armR);
    gMezcl.add(gOperario);

    // Saco animado que el operario pasa de la estiba del pantógrafo a la Tolva de Dosis
    const handSack = box(0.42, 0.16, 0.62, M.bag, xTB + 0.85, yPlat + 1.55, zTB);
    handSack.visible = false;
    gMezcl.add(handSack);

    scene.add(gMezcl);
    registerItem(gMezcl, 'mezcladora', 'Mezcladora 1.600 kg (Transversal y Empotrada a 90 cm)', 'Dentro de Tolva B + Tolva Dosis', 'Orientada horizontalmente en sentido transversal y enterrada dentro de la Tolva B dejando solo 90 cm expuestos sobre la plataforma, con la nueva Tolva de Dosis encima a mano del operario.', [21.0, 8.6, 13.6], [xTB + 1.1, yPlat + 1.0, zTB], '🅱️ Mezcladora (90cm exp.) + Tolva Dosis', 'torre');

    // =========================================================================
    // 3C. TABLERO T-MZ (COSTADO NORTE P2) + TOLVA A CON MINI-TOLVA H=90cm
    // =========================================================================
    const gTableroTMZ = new THREE.Group();
    gTableroTMZ.add(box(1.10, 1.62, 0.42, M.ral7035, 21.65, yPlat + 0.83, 4.22));
    gTableroTMZ.add(box(0.48, 1.46, 0.04, M.redCab, 21.38, yPlat + 0.83, 4.45));
    gTableroTMZ.add(box(0.48, 1.46, 0.04, M.ral5002, 21.92, yPlat + 0.83, 4.45));
    gTableroTMZ.add(cyl(0.27, 0.27, 0.80, M.inox, 22.55, yPlat + 0.66, 4.35)); // Tanque Aceite 30kg
    gTableroTMZ.add(box(0.62, 0.20, 0.62, M.darkSteel, 22.55, yPlat + 0.14, 4.35));
    scene.add(gTableroTMZ);
    registerItem(gTableroTMZ, 'tablero_tmz', 'Tablero Potencia T-MZ + Tanque Aceite (Norte P2)', 'Costado Izquierdo (Norte)', 'Instalado en el 2° piso al costado Norte del mueble.', [17.8, 6.4, 2.0], [21.9, yPlat + 1.1, 4.25], '⚡ Tablero T-MZ (Norte)', 'torre');

    const gTolvaA = new THREE.Group();
    const xTA = 23.85, zTA = 4.75;
    const coneA = new THREE.Mesh(new THREE.ConeGeometry(0.86, 1.75, 4), M.inoxWarm);
    coneA.position.set(xTA, 3.48, zTA); coneA.rotation.set(Math.PI, Math.PI/4, 0);
    gTolvaA.add(coneA);
    const miniHopper = new THREE.Mesh(new THREE.ConeGeometry(0.80, 0.60, 4), M.greenEq);
    miniHopper.position.set(xTA, yPlat + 0.35, zTA); miniHopper.rotation.set(Math.PI, Math.PI/4, 0);
    gTolvaA.add(miniHopper);
    gTolvaA.add(box(1.14, 0.30, 1.14, M.lightGreen, xTA, yPlat + 0.78, zTA));
    gTolvaA.add(box(1.00, 0.04, 1.00, M.powder, xTA, yPlat + 0.90, zTA));
    scene.add(gTolvaA);
    registerItem(gTolvaA, 'tolvaA', 'TOLVA A + Mini-Tolva Superior (H = 90 cm)', 'Reempaque desde Big Bag ($5,0M)', 'Recibe la descarga de un Big Bag de 600 kg arriba para dosificar hacia la ensacadora de sacos abajo.', [18.5, 6.6, 2.0], [xTA, yPlat + 0.95, zTA], '🅰️ TOLVA A + Mini-Tolva (90cm)', 'torre');

    // CAPA SEPARADA DE CONEXIONES ELÉCTRICAS Y PUENTE AÉREO (groups.conexiones — PUNTO #5)
    // 1. Bandeja / acometida eléctrica roja desde Gabinete (X=9.0, Z=0.4) -> muro Norte -> cruza aéreo -> T-MZ (X=21.65, Z=4.22)
    groups.conexiones.add(cyl(0.045, 0.045, 5.2, M.redCab, 9.0, 4.4, 0.35));
    groups.conexiones.add(cyl(0.045, 0.045, 12.65, M.redCab, 15.32, 6.95, 0.35, 0, Math.PI/2));
    groups.conexiones.add(cyl(0.045, 0.045, 3.90, M.redCab, 21.65, 6.95, 2.30, Math.PI/2, 0));
    groups.conexiones.add(cyl(0.045, 0.045, 1.35, M.redCab, 21.65, 6.28, 4.22));
    // 2. Hidráulica Aceite PVC Presión 1" (Ámbar) + Aire Galv 3/4" (Gris) desde R-07 (X=25.5, Z=0.68) -> Tanque/Mezcladora
    groups.conexiones.add(cyl(0.04, 0.04, 3.8, M.amberPipe, 25.5, 5.1, 0.68));
    groups.conexiones.add(cyl(0.04, 0.04, 3.7, M.amberPipe, 25.5, 7.0, 2.52, Math.PI/2, 0));
    groups.conexiones.add(cyl(0.04, 0.04, 3.0, M.amberPipe, 24.0, 7.0, 4.35, 0, Math.PI/2));
    groups.conexiones.add(cyl(0.04, 0.04, 1.8, M.amberPipe, 22.55, 6.1, 4.35));
    groups.conexiones.add(cyl(0.035, 0.035, 3.9, M.galvPipe, 25.7, 7.05, 2.60, Math.PI/2, 0));

    // =========================================================================
    // 3D. CAPTURADOR DE POLVOS COMPACTO EN ESQUINA DERECHA AL FONDO (PUNTO #8)
    //     Ubicado en X=29.25, Z=9.15 (compacto Ø 0,72 m × 2,85 m alto total)
    // =========================================================================
    const gExtr = new THREE.Group();
    const xEx = 29.25, zEx = 9.15;
    for (let dx of [-0.36, 0.36]) for (let dz of [-0.36, 0.36]) {
      gExtr.add(box(0.06, 1.35, 0.06, M.darkSteel, xEx+dx, 0.675, zEx+dz));
    }
    gExtr.add(cyl(0.22, 0.22, 0.45, M.ral7035, xEx, 0.23, zEx));     // Caneca compacta polvo
    gExtr.add(cyl(0.38, 0.10, 0.65, M.greenEq, xEx, 0.85, zEx));     // Cono inferior
    gExtr.add(cyl(0.38, 0.38, 1.25, M.greenEq, xEx, 1.80, zEx));     // Cuerpo filtro compacto
    gExtr.add(box(0.45, 0.42, 0.38, M.ral5002, xEx, 2.64, zEx));     // Motor/ventilador arriba
    // Ducto Ø6" pegado a pared derecha/alta hacia Mezcladora y Tolva A (sin estorbar paso trasero!)
    gExtr.add(cyl(0.065, 0.065, 4.1, M.galvPipe, xEx, 4.85, zEx));
    gExtr.add(cyl(0.065, 0.065, 5.4, M.galvPipe, 26.6, 6.85, zEx, 0, Math.PI/2));
    gExtr.add(cyl(0.06, 0.06, 1.7, M.galvPipe, xTB, 6.85, 8.30, Math.PI/2, 0));
    gExtr.add(cyl(0.06, 0.06, 1.05, M.galvPipe, xTB, 6.32, zTB)); // Bajante a Tolva Dosis Mezcladora
    gExtr.add(cyl(0.055, 0.055, 2.70, M.galvPipe, xTA + 0.35, 6.85, 6.10, Math.PI/2, 0));
    gExtr.add(cyl(0.055, 0.055, 1.50, M.galvPipe, xTA + 0.35, 6.10, zTA)); // Bajante a Mini-Tolva A
    scene.add(gExtr);
    registerItem(gExtr, 'extractor', 'Capturador de Polvos Compacto (Esquina Derecha al Fondo)', 'Reubicado y Compacto', 'Colector compacto (Ø0,76 × 2,85 m) ubicado en la esquina derecha al fondo (X=29,25 m, Z=9,15 m), dejando 100% libre el patio trasero de maniobra del montacargas.', [24.5, 5.8, 6.2], [xEx, 2.2, zEx], '🌪️ Capturador Polvos (Compacto)', 'torre');

    // =========================================================================
    // 4. MONTACARGAS ELÉCTRICO CON PANTÓGRAFO EXTENSIBLE (PUNTOS #3 y #7)
    // =========================================================================
    const forkliftGroup = new THREE.Group();
    forkliftGroup.add(box(1.00, 0.85, 1.50, M.yellow, 0, 0.50, 0));
    forkliftGroup.add(box(0.90, 0.45, 0.35, M.darkSteel, 0, 0.48, -0.75));
    forkliftGroup.add(box(0.86, 1.15, 0.92, M.darkSteel, 0, 1.48, -0.05));
    for (let [wx, wz] of [[-0.46, 0.50], [0.46, 0.50], [-0.44, -0.52], [0.44, -0.52]]) {
      forkliftGroup.add(cyl(0.21, 0.21, 0.15, M.belt, wx, 0.21, wz, 0, Math.PI/2));
    }
    // Mástil fijo + telescópico
    forkliftGroup.add(box(0.10, 3.30, 0.12, M.darkSteel, -0.34, 1.75, 0.78));
    forkliftGroup.add(box(0.10, 3.30, 0.12, M.darkSteel, 0.34, 1.75, 0.78));
    const teleMast = new THREE.Group();
    teleMast.add(box(0.08, 3.40, 0.10, M.ral7035, -0.26, 1.80, 0.82));
    teleMast.add(box(0.08, 3.40, 0.10, M.ral7035, 0.26, 1.80, 0.82));
    forkliftGroup.add(teleMast);

    // Carro elevador vertical + PANTÓGRAFO (Tijera extensible hacia +Z local hasta 1,35 m!)
    const liftStage = new THREE.Group();
    liftStage.position.set(0, 0.55, 0.88);
    liftStage.add(box(0.78, 0.44, 0.07, M.darkSteel, 0, 0.22, 0)); // Respaldo en mástil

    // Brazos de tijera del pantógrafo doble X (muy visibles al estirarse en Z)
    const pantoScissors = new THREE.Group();
    for (let sx of [-0.26, 0.26]) {
      const x1 = box(0.05, 0.07, 1.02, M.rackOrange, sx, 0.22, 0.5); x1.rotation.x = 0.28;
      const x2 = box(0.05, 0.07, 1.02, M.rackOrange, sx, 0.22, 0.5); x2.rotation.x = -0.28;
      const rail = box(0.04, 0.05, 1.00, M.yellow, sx, 0.06, 0.5);
      pantoScissors.add(x1, x2, rail);
    }
    liftStage.add(pantoScissors);

    // Porta-horquillas delantero (se desplaza hacia adelante al estirar el pantógrafo!)
    const reachHead = new THREE.Group();
    reachHead.position.set(0, 0, 0.08);
    reachHead.add(box(0.80, 0.42, 0.07, M.darkSteel, 0, 0.22, 0));
    reachHead.add(box(0.12, 0.05, 1.15, M.darkSteel, -0.25, 0.02, 0.58));
    reachHead.add(box(0.12, 0.05, 1.15, M.darkSteel, 0.25, 0.02, 0.58));

    // CARGA TIPO A: Estiba con sacos de materia prima (para Simulación 1: Cargar Mezcladora por atrás)
    const loadPalletMix = new THREE.Group();
    loadPalletMix.add(box(1.10, 0.12, 1.00, M.wood, 0, 0.11, 0.58));
    const mixSackStack = new THREE.Group();
    for (let ly = 0; ly < 3; ly++) {
      for (let lx of [-0.24, 0.24]) {
        mixSackStack.add(box(0.44, 0.18, 0.82, M.bag, lx, 0.26 + ly * 0.19, 0.58));
      }
    }
    loadPalletMix.add(mixSackStack);
    const mixPourStream = cyl(0.10, 0.18, 0.75, M.powder, 0, -0.25, 1.18);
    mixPourStream.visible = false;
    loadPalletMix.add(mixPourStream);
    reachHead.add(loadPalletMix);

    // CARGA TIPO B: Big Bag de 600 kg colgado (para Simulación 2: Subir Big Bag a Tolva A)
    const loadBigBag = new THREE.Group();
    loadBigBag.visible = false;
    for (let [sx, sz] of [[-0.26, 0.26], [0.26, 0.26], [-0.26, 0.90], [0.26, 0.90]]) {
      loadBigBag.add(box(0.04, 0.36, 0.04, M.ral5002, sx, -0.16, sz));
    }
    const liftedBagBody = box(0.90, 1.05, 0.90, M.bigbag, 0, -0.84, 0.58);
    loadBigBag.add(liftedBagBody);
    const bbPourStream = cyl(0.12, 0.20, 0.85, M.powder, 0, -1.75, 0.58);
    bbPourStream.visible = false;
    loadBigBag.add(bbPourStream);
    reachHead.add(loadBigBag);

    liftStage.add(reachHead);
    forkliftGroup.add(liftStage);
    scene.add(forkliftGroup);
    registerItem(forkliftGroup, 'forklift', 'Montacargas Eléctrico con Pantógrafo ($5,0M Fijo)', 'Doble Maniobra Operativa', 'Equipado con mástil de gran altura y pantógrafo extensible: carga sacos a la Mezcladora por detrás del mueble y sube Big Bags a la Tolva A por el Norte.', [17.0, 6.2, 1.8], [19.5, 2.0, 2.3], '🚜 Montacargas c/ Pantógrafo', '');

    function setPantographReach(reachMeters) {
      // reachMeters: 0.08 (retraído) a 1.35 m (extendido)
      reachHead.position.z = reachMeters;
      pantoScissors.scale.z = Math.max(0.08, reachMeters);
      pantoScissors.visible = reachMeters > 0.10;
    }

    // =========================================================================
    // 5. ESTACIÓN BIG BAG COMPACTA Y DESPEJADA DE R-13/R-14 (PUNTO #2)
    //    Ubicada en X=19.95, Z=6.95 -> cero traslape en X con R-14 (X<=17.34)!
    // =========================================================================
    const bbx = 19.95, bbz = 6.95;
    // Pesa Pack Big Bag Inox 304 (Modo 1 NOVAMIX)
    groups.novamixBB.add(cyl(0.11, 0.11, 4.3, M.inox, 21.8, 3.05, bbz - 0.12, 0, Math.PI/2));
    groups.novamixBB.add(cyl(0.08, 0.08, 4.3, M.inox, 21.8, 2.86, bbz + 0.12, 0, Math.PI/2));
    for (let dx of [-0.70, 0.70]) for (let dz of [-0.70, 0.70]) {
      groups.novamixBB.add(box(0.08, 2.76, 0.08, M.inox, bbx+dx, 1.38, bbz+dz));
    }
    groups.novamixBB.add(box(1.48, 0.10, 1.48, M.greenEq, bbx, 2.76, bbz));
    groups.novamixBB.add(box(0.90, 1.15, 0.90, M.bigbag, bbx, 1.15, bbz));
    groups.novamixBB.add(box(1.12, 0.13, 1.08, M.wood, bbx, 0.48, bbz));
    groups.novamixBB.add(box(1.36, 0.18, 1.36, M.amberPipe, bbx, 0.24, bbz));
    registerItem(groups.novamixBB, 'nova_bb', 'Estación Big Bag Pesa Pack Inox 304 (Despejada de Racks)', '$292,5M COP Base', 'Ubicada en Z=7,10 m con holgura amplia para que el montacargas acceda sin obstáculos a los racks R-13 y R-14.', [15.5, 5.2, 11.5], [bbx, 2.1, bbz], 'Big Bag Inox ($292,5M)', 'torre');

    // ENESVAL Big Bag (Modos 2 y 3)
    groups.enesvalBB.add(cyl(0.14, 0.14, 4.3, M.ral7035, 21.8, 3.05, bbz, 0, Math.PI/2));
    for (let dx of [-0.82, 0.82]) for (let dz of [-0.80, 0.80]) {
      groups.enesvalBB.add(box(0.09, 3.30, 0.09, M.ral7035, bbx+dx, 1.65, bbz+dz));
    }
    groups.enesvalBB.add(box(1.74, 0.10, 1.68, M.ral7035, bbx, 3.30, bbz));
    groups.enesvalBB.add(box(1.05, 0.68, 1.05, M.ral7035, bbx, 2.84, bbz));
    groups.enesvalBB.add(box(0.90, 1.15, 0.90, M.bigbag, bbx, 1.22, bbz));
    groups.enesvalBB.add(box(1.12, 0.13, 1.06, M.wood, bbx, 0.56, bbz));
    groups.enesvalBB.add(box(1.48, 0.44, 1.35, M.darkSteel, bbx, 0.22, bbz));
    registerItem(groups.enesvalBB, 'bigbag', 'Estación Big Bag ENESVAL (En Tolva B)', '48.000 € EXW', 'Llenado por pesada neta en acero al carbono RAL 7035.', [15.5, 5.2, 11.5], [bbx, 2.3, bbz], 'Big Bag ENESVAL <b>48k €</b>', 'enesval');

    groups.enesvalBBOpt.add(box(1.20, 1.35, 1.20, M.ral5002, bbx+1.45, 0.68, bbz));
    groups.enesvalBBOpt.add(box(1.75, 0.44, 1.25, M.ral7035, bbx-1.65, 0.22, bbz));
    registerItem(groups.enesvalBBOpt, 'bigbag_opt', 'Opcionales Big Bag ENESVAL', '+22.200 € EXW', 'Alimentador de palés + mesa evacuación.', [15.0, 4.5, 11.0], [bbx-1.65, 1.1, bbz], '+Opc. <b>22,2k €</b>', 'enesval');

    // Ensacadora Actual NOVAMIX bajo Tolva A (Modos 1 y 2)
    const zs = zTA;
    groups.novamixSacos.add(cyl(0.11, 0.11, 2.3, M.greenEq, 22.6, 2.55, zs, 0, Math.PI/2));
    groups.novamixSacos.add(box(1.02, 2.12, 0.90, M.greenEq, 21.35, 1.06, zs));
    groups.novamixSacos.add(box(2.70, 0.50, 0.46, M.yellow, 19.5, 0.44, zs));
    groups.novamixSacos.add(box(1.18, 0.14, 0.98, M.wood, 17.45, 0.12, zs));
    const simOutSacks = [];
    for (let i = 0; i < 3; i++) {
      const ms = box(0.45, 0.19, 0.34, M.bag, 20.5 - i * 0.9, 0.80, zs);
      groups.novamixSacos.add(ms);
      simOutSacks.push(ms);
    }
    registerItem(groups.novamixSacos, 'ens_actual', 'Ensacadora Sacos Pesa Pack (Bajo Tolva A)', 'Equipo Actual NOVAMIX', 'Ensaca sacos de 25–40 kg alimentada desde la Tolva A.', [17.0, 5.2, 1.6], [19.6, 1.3, zs], 'Ensacadora (Bajo Tolva A)', 'torre');

    // Tren Automático Sacos ENESVAL (Modo 3)
    const gBSB = new THREE.Group();
    gBSB.add(box(1.75, 0.12, 1.85, M.darkSteel, 20.9, 2.35, zs));
    for (let offsetZ of [-0.45, 0.45]) {
      gBSB.add(box(1.55, 0.65, 0.68, M.ral7035, 21.0, 2.75, zs + offsetZ));
    }
    gBSB.add(box(1.40, 2.02, 2.00, M.ral7035, 20.15, 1.01, zs));
    groups.enesvalSacos.add(gBSB);
    registerItem(gBSB, 'bsb', '2×BSB + Colocador Doble Boca ENESVAL', '216.000 € EXW', 'Dosificación y colocación automática de sacos.', [17.5, 4.8, 1.2], [20.3, 2.4, zs], '2×BSB+Coloc. <b>216k €</b>', 'enesval');

    const gCos = new THREE.Group();
    gCos.add(box(2.90, 0.12, 0.45, M.ral7035, 17.80, 0.52, zs));
    gCos.add(box(0.32, 1.92, 0.32, M.ral7035, 17.95, 0.96, zs - 0.45));
    gCos.add(box(0.50, 0.36, 0.50, M.ral5002, 17.95, 1.50, zs - 0.18));
    gCos.add(box(0.72, 1.12, 0.74, M.ral7035, 15.95, 0.56, zs));
    groups.enesvalSacos.add(gCos);
    registerItem(gCos, 'cosedora', 'Cinta 3m + Fischbein + Vuelca 90°', '61.100 € EXW', 'Costura automática y giro de saco.', [16.5, 4.2, 1.4], [17.7, 1.5, zs], 'Fischbein <b>61,1k €</b>', 'enesval');

    const gPal = new THREE.Group();
    const cInc = box(3.80, 0.16, 0.58, M.ral5002, 13.85, 1.62, zs); cInc.rotation.z = -0.48;
    gPal.add(cInc);
    const px = 10.65, pz = 5.35;
    for (let dx of [-1.42, 1.42]) for (let dz of [-1.18, 1.18]) {
      gPal.add(box(0.14, 3.32, 0.14, M.ral7035, px+dx, 1.66, pz+dz));
    }
    gPal.add(box(2.98, 0.18, 2.48, M.ral7035, px, 3.32, pz));
    const palCar = box(1.32, 0.26, 1.60, M.ral5002, px, 2.72, pz);
    gPal.add(palCar);
    gPal.add(box(1.20, 0.14, 1.00, M.wood, px, 0.52, pz));
    gPal.add(box(1.12, 0.92, 0.92, M.bag, px, 1.05, pz));
    gPal.add(box(3.25, 2.12, 0.04, M.fence, px, 1.06, pz - 1.32));
    gPal.add(box(3.25, 2.12, 0.04, M.fence, px, 1.06, pz + 2.45));
    groups.enesvalSacos.add(gPal);
    registerItem(gPal, 'paletizador', 'Paletizador PFT-900.1 + Vallado', '141.900 € EXW', 'Paletizado robotizado.', [10.5, 6.2, 0.8], [px, 2.2, pz], 'PFT-900.1 <b>141,9k €</b>', 'enesval');

    const gEnf = new THREE.Group();
    const ex = 6.55, ez = pz;
    gEnf.add(box(2.00, 0.22, 2.00, M.darkSteel, ex, 0.11, ez));
    const turnTable = new THREE.Group();
    turnTable.position.set(ex, 0, ez);
    turnTable.add(cyl(1.00, 1.00, 0.16, M.ral5002, 0, 0.30, 0));
    turnTable.add(box(1.18, 0.14, 0.98, M.wood, 0, 0.48, 0));
    turnTable.add(box(1.12, 1.38, 0.92, M.bag, 0, 1.24, 0));
    turnTable.add(box(1.16, 1.32, 0.96, M.film, 0, 1.24, 0));
    gEnf.add(turnTable);
    gEnf.add(box(0.40, 3.14, 0.40, M.ral7035, ex, 1.57, ez - 1.52));
    const filmCarriage = new THREE.Group();
    filmCarriage.position.set(ex, 1.4, ez - 1.20);
    filmCarriage.add(box(0.36, 0.50, 0.30, M.ral5002, 0, 0, 0));
    gEnf.add(filmCarriage);
    groups.enesvalSacos.add(gEnf);
    registerItem(gEnf, 'enfardadora', 'Enfardadora ENF-500', '42.800 € EXW', 'Enfardadora automática.', [5.2, 4.8, 1.2], [ex, 1.8, ez], 'ENF-500 <b>42,8k €</b>', 'enesval');

    const animSacks = [];
    for (let i = 0; i < 4; i++) {
      const sb = box(0.50, 0.18, 0.35, M.bag, 15.4 - i * 1.1, 0.9, zs);
      groups.enesvalSacos.add(sb);
      animSacks.push(sb);
    }

    // =========================================================================
    // DOS SIMULACIONES REALISTAS CON PANTÓGRAFO Y CERO COLISIONES
    //   simMode = 'mix' -> Carga posterior de Mezcladora con pantógrafo a mano del operario
    //   simMode = 'bb'  -> Izaje previo en corredor + giro sin choque + pantógrafo sobre Tolva A
    // =========================================================================
    let simMode = null;
    let simTime = 0;
    const SIM_CYCLE = 20.0;

    function resetForkliftIdle() {
      forkliftGroup.position.set(17.8, 0, 2.35);
      forkliftGroup.rotation.y = Math.PI / 2;
      liftStage.position.y = 0.65;
      teleMast.position.y = 0;
      setPantographReach(0.08);
      loadPalletMix.visible = true;
      mixSackStack.scale.set(1, 1, 1);
      mixPourStream.visible = false;
      handSack.visible = false;
      loadBigBag.visible = false;
      liftedBagBody.scale.set(1, 1, 1);
      bbPourStream.visible = false;
      gateNorth.rotation.y = 0;
      gateRear.rotation.y = 0;
    }
    resetForkliftIdle();

    function startSim(type) {
      const btnMix = document.getElementById('btn-sim-mix');
      const btnBB = document.getElementById('btn-sim-bb');
      const banner = document.getElementById('sim-banner');

      if (simMode === type) {
        // Detener si pulsa el mismo botón activo
        simMode = null;
        btnMix.classList.remove('running');
        btnBB.classList.remove('running');
        btnMix.innerHTML = '▶️ Simular 1: Cargar Mezcladora (Atrás c/ Pantógrafo)';
        btnBB.innerHTML = '▶️ Simular 2: Subir Big Bag → Tolva A (Sin Choque)';
        banner.style.display = 'none';
        resetForkliftIdle();
        return;
      }

      resetForkliftIdle();
      simMode = type;
      simTime = 0;
      banner.style.display = 'block';
      camera.up.set(0, 1, 0);

      if (type === 'mix') {
        btnMix.classList.add('running');
        btnBB.classList.remove('running');
        btnMix.innerHTML = '⏹️ Detener Sim. Mezcladora';
        btnBB.innerHTML = '▶️ Simular 2: Subir Big Bag → Tolva A (Sin Choque)';
        loadPalletMix.visible = true;
        loadBigBag.visible = false;
        // Cámara panorámica Sur-Oeste que muestra en el centro: Mezcladora (90cm), Tolva Dosis, Operario, Puerta Trasera, Pantógrafo y Montacargas atrás!
        animateCamera([20.8, 8.8, 13.8], [25.2, 4.7, 7.1]);
      } else {
        btnBB.classList.add('running');
        btnMix.classList.remove('running');
        btnBB.innerHTML = '⏹️ Detener Sim. Tolva A';
        btnMix.innerHTML = '▶️ Simular 1: Cargar Mezcladora (Atrás c/ Pantógrafo)';
        loadPalletMix.visible = false;
        loadBigBag.visible = true;
        // Cámara desde el corredor Norte viendo cómo sube PRIMERO afuera sin golpear y luego gira!
        animateCamera([17.0, 6.8, 1.95], [23.6, 4.4, 4.4]);
      }
    }

    function updateSimulations(dt) {
      simTime = (simTime + dt) % SIM_CYCLE;
      const p = simTime / SIM_CYCLE;
      document.getElementById('sim-bar').style.width = (p * 100).toFixed(1) + '%';
      const stepEl = document.getElementById('sim-step');
      const msgEl = document.getElementById('sim-msg');

      if (simMode === 'mix') {
        // --- SIMULACIÓN 1: CARGA DE MEZCLADORA POR LA PARTE POSTERIOR CON PANTÓGRAFO (PUNTO #7) ---
        if (p < 0.22) {
          // 1. Recorre el corredor Norte y dobla hacia la parte posterior del mueble (X=27.6, Z=7.45)
          const u = p / 0.22;
          stepEl.textContent = 'MEZCLADORA (1/4) — INGRESO POR PARTE POSTERIOR DEL MUEBLE';
          msgEl.textContent = 'El montacargas entra por el corredor y se ubica detrás del mueble con la estiba de sacos...';
          if (u < 0.6) {
            const k = u / 0.6;
            forkliftGroup.position.set(18.5 + k * 9.1, 0, 2.35);
            forkliftGroup.rotation.y = Math.PI / 2;
          } else {
            const k = (u - 0.6) / 0.4;
            forkliftGroup.position.set(27.6, 0, 2.35 + k * 5.10);
            forkliftGroup.rotation.y = Math.PI / 2 - k * (Math.PI / 2); // Gira mirando al Sur (+Z) mientras baja a Z=7.45
          }
          liftStage.position.y = 0.65;
          setPantographReach(0.08);
        } else if (p < 0.44) {
          // 2. Detenido detrás del mueble (X=27.55, Z=7.45, afuera de la estructura X=25.75!):
          //    Gira mirando hacia la Mezcladora (-X) y SUBE VERTICALMENTE por encima de 4,44m + 90cm + Tolva Dosis!
          const u = (p - 0.22) / 0.22;
          stepEl.textContent = 'MEZCLADORA (2/4) — IZAJE HASTA SUPERAR LOS 90 cm DE LA MEZCLADORA + TOLVA DOSIS';
          msgEl.textContent = 'Sin tocar el mueble, eleva la carga hasta +5,55 m (superando plataforma + 90 cm de mezcladora)...';
          const turnK = Math.min(1, u * 2.5);
          forkliftGroup.position.set(27.45, 0, zTB);
          forkliftGroup.rotation.y = -turnK * (Math.PI / 2); // -PI/2 = mirando hacia -X (hacia la Mezcladora!)
          const liftK = Math.max(0, (u - 0.25) / 0.75);
          liftStage.position.y = 0.65 + liftK * 4.90; // Sube hasta Y = 5,55 m!
          teleMast.position.y = liftK * 2.75;
          gateRear.rotation.y = liftK * 1.45; // Se abre reja trasera
          setPantographReach(0.08);
          mixPourStream.visible = false;
        } else if (p < 0.78) {
          // 3. ESTIRA EL PANTÓGRAFO hacia adentro dejando los sacos prácticamente en las manos del operario sobre la Mezcladora!
          const u = (p - 0.44) / 0.34;
          stepEl.textContent = 'MEZCLADORA (3/4) — PANTÓGRAFO EXTENDIDO A MANO DEL OPERARIO';
          msgEl.textContent = 'El pantógrafo acerca la estiba sobre la plataforma para que el operario rompa los sacos en la Tolva de Dosis.';
          forkliftGroup.position.set(27.55, 0, zTB);
          forkliftGroup.rotation.y = -Math.PI / 2;
          liftStage.position.y = 5.42;
          teleMast.position.y = 2.70;
          gateRear.rotation.y = 1.45;
          const reachK = Math.min(1, u * 3.0);
          setPantographReach(0.08 + reachK * 1.22); // Estira el pantógrafo dejando la estiba en X=24.87 (justo al lado de la Tolva de Dosis sin tocarla!)
          if (u > 0.25) {
            const cyc = ((u - 0.25) / 0.25) % 1;
            handSack.visible = true;
            handSack.position.set((xTB + 1.45) - cyc * 1.35, yPlat + 1.56 + Math.sin(cyc * Math.PI) * 0.22, zTB - 0.15);
            mixPourStream.visible = (cyc > 0.55);
          } else {
            handSack.visible = false;
            mixPourStream.visible = false;
          }
          mixSackStack.scale.y = Math.max(0.35, 1.0 - Math.max(0, u - 0.25) * 0.85);
        } else {
          // 4. PRIMERO retrae el pantógrafo afuera de la estructura y LUEGO baja el mástil!
          const u = (p - 0.78) / 0.22;
          stepEl.textContent = 'MEZCLADORA (4/4) — RETRACCIÓN DE PANTÓGRAFO Y DESCENSO SEGURO';
          msgEl.textContent = 'Primero recoge el pantógrafo fuera de la plataforma y luego desciende el mástil sin golpear la estructura.';
          mixPourStream.visible = false;
          handSack.visible = false;
          const retractK = Math.min(1, u * 2.5);
          setPantographReach(1.30 - retractK * 1.22);
          const downK = Math.max(0, (u - 0.4) / 0.6);
          liftStage.position.y = 5.42 - downK * 4.77;
          teleMast.position.y = 2.75 * (1 - downK);
          gateRear.rotation.y = 1.45 * (1 - downK);
        }
      }
      else if (simMode === 'bb') {
        // --- SIMULACIÓN 2: SUBIR BIG BAG A TOLVA A — PRIMERO ALZA AFUERA SIN GOLPEAR Y LUEGO GIRA + PANTÓGRAFO (PUNTO #3) ---
        if (p < 0.18) {
          // 1. Llega por el corredor Norte lejos del mueble (Z=1.95, X=18.0 -> 23.85)
          const u = p / 0.18;
          stepEl.textContent = 'TOLVA A (1/4) — LLEGADA POR EL CORREDOR A DISTANCIA SEGURA';
          msgEl.textContent = 'El montacargas se posiciona en el corredor Norte lejos de las columnas del mueble...';
          forkliftGroup.position.set(18.0 + u * 5.85, 0, 1.95);
          forkliftGroup.rotation.y = Math.PI / 2;
          liftStage.position.y = 1.65; // Big Bag bajo pero sin arrastrar
          teleMast.position.y = 0;
          setPantographReach(0.08);
          bbPourStream.visible = false;
          liftedBagBody.scale.set(1, 1, 1);
          gateNorth.rotation.y = 0;
        } else if (p < 0.42) {
          // 2. ¡PRIMERO SUBE LA CARGA HASTA LA ALTURA FINAL (+6,85 m) MIENTRAS ESTÁ PARADO EN EL CORREDOR (SIN GIRAR CONTRA EL MUEBLE)!
          const u = (p - 0.18) / 0.24;
          stepEl.textContent = 'TOLVA A (2/4) — IZAJE VERTICAL PREVIO EN EL CORREDOR (CERO GOLPES)';
          msgEl.textContent = 'Primero alza el Big Bag hasta +6,85 m (por encima de la plataforma y las rejas) antes de girar hacia el mueble...';
          forkliftGroup.position.set(xTA, 0, 1.95);
          // Solo empieza a girar en el último 30% cuando la bolsa YA superó los +5,6 m de las rejas!
          const liftK = Math.min(1, u / 0.70);
          liftStage.position.y = 1.65 + liftK * 5.25; // Sube hasta Y = 6.90 m (fondo del Big Bag a Y = 5.48 m, arriba de todo!)
          teleMast.position.y = liftK * 3.15;
          const turnK = Math.max(0, (u - 0.70) / 0.30);
          forkliftGroup.rotation.y = (Math.PI / 2) * (1 - turnK); // Gira en el aire limpio sin tocar nada!
          gateNorth.rotation.y = -turnK * 1.45;
          setPantographReach(0.08);
          bbPourStream.visible = false;
        } else if (p < 0.76) {
          // 3. Ya girado y con el Big Bag arriba en el aire, avanza un poco en el corredor y ESTIRA EL PANTÓGRAFO sobre la Mini-Tolva A!
          const u = (p - 0.42) / 0.34;
          stepEl.textContent = 'TOLVA A (3/4) — EXTENSIÓN DE PANTÓGRAFO Y DESCARGA EN MINI-TOLVA (H=90 cm)';
          msgEl.textContent = 'Con la carga ya arriba, estira el pantógrafo centrando el Big Bag sobre la Tolva A y descarga para ensacar.';
          forkliftGroup.rotation.y = 0;
          const advK = Math.min(1, u * 3.0);
          forkliftGroup.position.set(xTA, 0, 1.95 + advK * 0.65); // Queda en Z=2.60 (chasis a 1,25 m afuera del mueble!)
          setPantographReach(0.08 + advK * 0.65); // Uñas + pantógrafo llegan exacto a Z=4.75 (centro de Tolva A!)
          liftStage.position.y = 6.90;
          teleMast.position.y = 3.15;
          gateNorth.rotation.y = -1.45;
          bbPourStream.visible = (u > 0.22);
          const shrink = 1.0 - Math.max(0, u - 0.22) * 0.65;
          liftedBagBody.scale.set(shrink, 0.75 + 0.25 * shrink, shrink);
        } else {
          // 4. Primero recoge el pantógrafo y retrocede al corredor, gira en el aire y LUEGO baja el mástil!
          const u = (p - 0.76) / 0.24;
          stepEl.textContent = 'TOLVA A (4/4) — RETIRO LIMPIO AFUERA DEL MUEBLE Y DESCENSO';
          msgEl.textContent = 'Retrae el pantógrafo al corredor antes de bajar las uñas, evitando cualquier roce con el mueble.';
          bbPourStream.visible = false;
          const retK = Math.min(1, u * 2.8);
          setPantographReach(0.73 - retK * 0.65);
          forkliftGroup.position.set(xTA, 0, 2.60 - retK * 0.65);
          const downK = Math.max(0, (u - 0.38) / 0.62);
          forkliftGroup.rotation.y = downK * (Math.PI / 2);
          liftStage.position.y = 6.90 - downK * 5.25;
          teleMast.position.y = 3.15 * (1 - downK);
          gateNorth.rotation.y = -1.45 * (1 - downK);
        }
      }
    }

    // =========================================================================
    // MODOS DE PLANTA, CÁMARAS Y RENDER LOOP
    // =========================================================================
    let currentMode = 'novamix';
    function setPlantMode(mode) {
      currentMode = mode;
      document.getElementById('m-novamix').className = 'mbtn' + (mode === 'novamix' ? ' active-grn' : '');
      document.getElementById('m-bb').className = 'mbtn' + (mode === 'bb_only' ? ' active-grn' : '');
      document.getElementById('m-full').className = 'mbtn' + (mode === 'full' ? ' active' : '');
      document.getElementById('rm-novamix').className = 'rbtn mode' + (mode === 'novamix' ? ' active' : '');
      document.getElementById('rm-bb').className = 'rbtn mode' + (mode === 'bb_only' ? ' active' : '');
      document.getElementById('rm-full').className = 'rbtn mode' + (mode === 'full' ? ' active-blue' : '');

      groups.novamixBB.visible = (mode === 'novamix');
      groups.enesvalBB.visible = (mode !== 'novamix');
      groups.enesvalBBOpt.visible = (mode !== 'novamix');
      groups.enesvalSacos.visible = (mode === 'full');
      groups.novamixSacos.visible = (mode !== 'full');

      rightRackMaterials.forEach(mat => {
        mat.color.setHex(mode === 'full' ? 0xdc2626 : 0xea580c);
      });
      updateLabelVis();
    }
    setPlantMode('novamix');

    function isObjVisible(obj) {
      let p = obj;
      while (p) {
        if (p.visible === false) return false;
        p = p.parent;
      }
      return true;
    }

    function updateLabelVis() {
      const showEq = document.getElementById('chk-lbl-eq').checked;
      const showRk = document.getElementById('chk-lbl-rk').checked;
      labels3D.forEach(item => {
        const grpOk = isObjVisible(item.refObj);
        const typeOk = (item.type === 'rack') ? showRk : showEq;
        item.div.dataset.enabled = (grpOk && typeOk) ? '1' : '0';
        if (!grpOk || !typeOk) item.div.style.display = 'none';
      });
    }

    function toggleGroup(name, val) {
      groups[name].visible = val;
      updateLabelVis();
    }

    let camAnim = null;
    function animateCamera(toPos, toTgt) {
      camAnim = {
        fromPos: camera.position.clone(),
        toPos: new THREE.Vector3(...toPos),
        fromTgt: controls.target.clone(),
        toTgt: new THREE.Vector3(...toTgt),
        t: 0
      };
    }

    function focusKey(key) {
      camera.up.set(0, 1, 0);
      const d = focusMap[key];
      if (!d) return;
      document.getElementById('insp-title').textContent = d.title;
      document.getElementById('insp-price').textContent = d.price;
      document.getElementById('insp-desc').textContent = d.desc;
      animateCamera(d.camPos, d.tgtPos);
    }

    function setView(v, btn) {
      document.querySelectorAll('.cam-btns .btn').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
      if (v === 'iso') {
        camera.up.set(0, 1, 0);
        animateCamera([14.0, 22.0, 23.0], [18.5, 2.2, 5.2]);
      } else if (v === 'top') {
        camera.up.set(0, 0, -1);
        animateCamera([15.5, 36.0, 5.01], [15.5, 0, 5.0]);
      } else if (v === 'torre_norte') {
        camera.up.set(0, 1, 0);
        animateCamera([17.4, 6.6, 2.05], [23.4, 4.5, 4.8]);
      } else {
        focusKey(v);
      }
    }

    const raycaster = new THREE.Raycaster();
    const mouse = new THREE.Vector2();
    let downPt = { x: 0, y: 0 };
    renderer.domElement.addEventListener('pointerdown', e => { downPt = { x: e.clientX, y: e.clientY }; });
    renderer.domElement.addEventListener('pointerup', e => {
      if (Math.hypot(e.clientX - downPt.x, e.clientY - downPt.y) > 5) return;
      mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
      mouse.y = -(e.clientY / window.innerHeight) * 2 + 1;
      raycaster.setFromCamera(mouse, camera);
      const hits = raycaster.intersectObjects(clickables, false).filter(h => isObjVisible(h.object));
      if (hits.length > 0 && hits[0].object.userData.key) {
        focusKey(hits[0].object.userData.key);
      }
    });

    window.addEventListener('resize', () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    });

    let animOn = true;
    let tClock = 0;
    const tmpV = new THREE.Vector3();

    function renderLoop() {
      requestAnimationFrame(renderLoop);
      const dt = 0.016;
      tClock += dt;

      if (camAnim) {
        camAnim.t += 0.055;
        const k = Math.min(1, camAnim.t);
        const e = 1 - Math.pow(1 - k, 3);
        camera.position.lerpVectors(camAnim.fromPos, camAnim.toPos, e);
        controls.target.lerpVectors(camAnim.fromTgt, camAnim.toTgt, e);
        if (k >= 1) camAnim = null;
      }

      if (simMode) {
        updateSimulations(dt);
      }

      if (animOn) {
        if (groups.enesvalSacos.visible) {
          turnTable.rotation.y += 0.022;
          filmCarriage.position.y = 1.35 + Math.sin(tClock * 1.5) * 0.72;
          palCar.position.x = px + Math.sin(tClock * 2.0) * 0.45;
          animSacks.forEach((s, i) => {
            const u = (tClock * 0.32 + i * 0.25) % 1;
            const x = 15.4 - u * 3.4;
            s.position.x = x;
            s.position.y = 0.78 + (15.4 - x) * 0.50;
            s.rotation.z = -0.48;
          });
        }
        if (groups.novamixSacos.visible) {
          simOutSacks.forEach((ms, i) => {
            const u = (tClock * 0.40 + i * 0.33) % 1;
            ms.position.x = 20.8 - u * 2.7;
          });
        }
      }

      controls.update();
      renderer.render(scene, camera);

      const w = window.innerWidth, h = window.innerHeight;
      const tbEl = document.getElementById('topbar');
      const topY = (tbEl.style.display === 'none') ? 44 : (tbEl.offsetHeight + 14);
      const leftOpen = document.getElementById('panel-left').style.display !== 'none';
      const rightOpen = document.getElementById('panel-right').style.display !== 'none';
      labels3D.forEach(item => {
        if (item.div.dataset.enabled === '0') { item.div.style.display = 'none'; return; }
        tmpV.copy(item.pos).project(camera);
        if (tmpV.z > 1) { item.div.style.display = 'none'; return; }
        const sx = (tmpV.x * 0.5 + 0.5) * w;
        const sy = (-tmpV.y * 0.5 + 0.5) * h;
        if ((leftOpen && sx < 282) || (rightOpen && sx > w - 330) || sy < topY || sy > h - 20) {
          item.div.style.display = 'none';
        } else {
          item.div.style.display = 'block';
          item.div.style.left = sx + 'px';
          item.div.style.top = sy + 'px';
        }
      });
    }
    syncTopOffset();
    updateLabelVis();
    renderLoop();
  </script>
</body>
</html>
'''

final_html = new_html.replace('__THREE_JS__', three_js).replace('__ORBIT_JS__', orbit_js)
out_path = base / 'Visor_CAD_3D_ENESVAL_NOVAMIX.html'
out_path.write_text(final_html, encoding='utf-8')
print('Wrote v4 CAD viewer:', out_path.stat().st_size, 'bytes')

for d in [
    pathlib.Path(r'G:\Mi unidad\Entrega_Final_Traslado_Planta_NOVAMIX'),
    pathlib.Path(r'C:\Users\ALEJANDRO OCHOA\Downloads\Entrega_Final_Traslado_Planta_NOVAMIX')
]:
    if d.exists():
        shutil.copy2(out_path, d / out_path.name)
        print('Updated:', d / out_path.name)

# Generate 2 verification screenshots in capturas_verificacion/
chrome = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
cap_dir = base / 'capturas_verificacion'
cap_dir.mkdir(exist_ok=True)

t_iso = cap_dir / '_tmp_iso.html'
t_iso.write_text(final_html.replace('renderLoop();', "renderLoop();"), encoding='utf-8')
shot_iso = cap_dir / 'cad_v5_iso.png'

t_clean = cap_dir / '_tmp_clean.html'
t_clean.write_text(final_html.replace('renderLoop();', "minimizeAllPanels(); renderLoop();"), encoding='utf-8')
shot_clean = cap_dir / 'cad_v5_clean.png'

if pathlib.Path(chrome).exists():
    subprocess.run([chrome, '--headless=new', '--enable-webgl', '--use-gl=angle', '--use-angle=swiftshader', '--window-size=1520,880', '--virtual-time-budget=2500', f'--screenshot={shot_iso}', t_iso.as_uri()], check=True)
    subprocess.run([chrome, '--headless=new', '--enable-webgl', '--use-gl=angle', '--use-angle=swiftshader', '--window-size=1520,880', '--virtual-time-budget=2500', f'--screenshot={shot_clean}', t_clean.as_uri()], check=True)
    print('Screenshots ready:', shot_iso.stat().st_size, shot_clean.stat().st_size)

for tmp in (t_iso, t_clean):
    if tmp.exists():
        tmp.unlink()
