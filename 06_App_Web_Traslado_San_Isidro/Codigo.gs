const SPREADSHEET_ID = '1yaxKM6Mrl4vAkGXfEQhN9oru9jH5Z2T_TqdHlaidca0';
const ID_LOGO_EMPRESA = '1ixjqZR1oFypPeq_YNy3YYXEsszIruJmr';
const VERSION_GLOBAL = 'v2.2.0';
const FECHA_VERSION = '23-nov-2026';
const CACHE_LOGO_KEY = 'NOVAMIX_LOGO_B64_TRASLADO';

function doGet() {
  return HtmlService.createHtmlOutputFromFile('Index')
    .setTitle('Novamix Project · Traslado San Isidro a Cota')
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL)
    .addMetaTag('viewport', 'width=device-width, initial-scale=1, viewport-fit=cover');
}

function getLibro_() {
  return SpreadsheetApp.openById(SPREADSHEET_ID);
}

function getLogoBase64() {
  var cache = null;
  try {
    cache = CacheService.getScriptCache();
    if (cache) {
      var guardado = cache.get(CACHE_LOGO_KEY);
      if (guardado) return String(guardado);
    }
  } catch (e) {}

  try {
    var archivo = DriveApp.getFileById(ID_LOGO_EMPRESA);
    var blob = archivo.getBlob();
    var tipo = String(blob.getContentType() || 'image/png');
    if (tipo.indexOf('image') !== 0) tipo = 'image/png';
    var b64 = 'data:' + tipo + ';base64,' + Utilities.base64Encode(blob.getBytes());
    if (cache && b64.length < 95000) {
      try { cache.put(CACHE_LOGO_KEY, b64, 21600); } catch (e2) {}
    }
    return b64;
  } catch (err) {
    return '';
  }
}

function leerTabla_(nombreHoja) {
  var hoja = getLibro_().getSheetByName(nombreHoja);
  if (!hoja) return [];
  var datos = hoja.getDataRange().getValues();
  if (datos.length < 2) return [];
  var headers = datos[0].map(function(h) { return String(h).trim(); });
  var filas = [];
  for (var i = 1; i < datos.length; i++) {
    var fila = datos[i];
    if (fila.every(function(c) { return c === '' || c === null; })) continue;
    var obj = { _row: i + 1 };
    headers.forEach(function(h, idx) {
      var val = fila[idx];
      if (val instanceof Date) {
        val = Utilities.formatDate(val, 'America/Bogota', 'yyyy-MM-dd');
      }
      obj[h] = val;
    });
    filas.push(obj);
  }
  return filas;
}

function diasEntre_(f1, f2) {
  var d1 = new Date(f1 + 'T12:00:00');
  var d2 = new Date(f2 + 'T12:00:00');
  var diff = Math.round((d2.getTime() - d1.getTime()) / 86400000) + 1;
  return diff > 0 ? diff : 1;
}

function sumarDias_(fStr, dias) {
  var d = new Date(fStr + 'T12:00:00');
  d.setDate(d.getDate() + dias);
  return Utilities.formatDate(d, 'America/Bogota', 'yyyy-MM-dd');
}

function calcularPctPlanificadoHoy_(iniStr, finStr, hoyMs) {
  var ini = new Date(iniStr + 'T00:00:00').getTime();
  var fin = new Date(finStr + 'T23:59:59').getTime();
  if (isNaN(ini) || isNaN(fin) || fin <= ini) return 0;
  if (hoyMs <= ini) return 0;
  if (hoyMs >= fin) return 100;
  return Math.round(((hoyMs - ini) / (fin - ini)) * 100);
}

/**
 * Propaga dependencias Fin-a-Inicio (FS) estilo MS Project:
 * Si una tarea tiene Predecesora(s) y su fecha de inicio es anterior o igual
 * al fin más tardío de sus predecesoras (o si forzarCascada=true), ajusta
 * su Inicio al día siguiente de la predecesora manteniendo su duración.
 */
function recalcularDependenciasGantt_(forzarCascada) {
  var hoja = getLibro_().getSheetByName('Gantt_Sprints');
  if (!hoja) return;
  var datos = hoja.getDataRange().getValues();
  if (datos.length < 2) return;
  var headers = datos[0].map(function(h) { return String(h).trim(); });

  var cId = headers.indexOf('ID');
  var cIni = headers.indexOf('Fecha_Inicio');
  var cFin = headers.indexOf('Fecha_Fin');
  var cPred = headers.indexOf('Predecesora');
  if (cId < 0 || cIni < 0 || cFin < 0 || cPred < 0) return;

  var mapa = {};
  for (var i = 1; i < datos.length; i++) {
    var id = String(datos[i][cId]).trim();
    if (!id) continue;
    var ini = datos[i][cIni] instanceof Date
      ? Utilities.formatDate(datos[i][cIni], 'America/Bogota', 'yyyy-MM-dd')
      : String(datos[i][cIni]);
    var fin = datos[i][cFin] instanceof Date
      ? Utilities.formatDate(datos[i][cFin], 'America/Bogota', 'yyyy-MM-dd')
      : String(datos[i][cFin]);
    mapa[id] = {
      fila: i + 1,
      ini: ini,
      fin: fin,
      dur: diasEntre_(ini, fin),
      preds: String(datos[i][cPred] || '').split(',').map(function(s) { return s.trim(); }).filter(Boolean)
    };
  }

  // Hasta 4 pasadas para resolver cadenas de dependencias
  for (var p = 0; p < 4; p++) {
    Object.keys(mapa).forEach(function(id) {
      var item = mapa[id];
      if (!item.preds.length) return;
      var maxFinPred = '';
      item.preds.forEach(function(pid) {
        if (mapa[pid] && mapa[pid].fin > maxFinPred) {
          maxFinPred = mapa[pid].fin;
        }
      });
      if (maxFinPred) {
        var nuevoIniSugerido = sumarDias_(maxFinPred, 1);
        if (forzarCascada || item.ini <= maxFinPred) {
          item.ini = nuevoIniSugerido;
          item.fin = sumarDias_(nuevoIniSugerido, item.dur - 1);
        }
      }
    });
  }

  Object.keys(mapa).forEach(function(id) {
    var item = mapa[id];
    hoja.getRange(item.fila, cIni + 1).setValue(item.ini);
    hoja.getRange(item.fila, cFin + 1).setValue(item.fin);
  });
}

function obtenerDatosProyecto() {
  var ganttRaw = leerTabla_('Gantt_Sprints');
  var ordenes = leerTabla_('Ordenes_Proyecto');
  var costos = leerTabla_('Costos_Materiales');
  var novedades = leerTabla_('Novedades_Riesgos');

  var hoyStr = Utilities.formatDate(new Date(), 'America/Bogota', 'yyyy-MM-dd');
  var hoyMs = new Date(hoyStr + 'T12:00:00').getTime();

  var mapaTareas = {};
  ganttRaw.forEach(function(t) {
    mapaTareas[String(t.ID)] = t;
  });

  var bacTareas = 0;
  var pvTotal = 0;
  var evTotal = 0;

  var gantt = ganttRaw.map(function(t, idx) {
    var ini = String(t.Fecha_Inicio || '2026-11-23');
    var fin = String(t.Fecha_Fin || '2026-12-04');
    var dur = diasEntre_(ini, fin);
    var av = Math.max(0, Math.min(100, Number(t.Avance_Pct) || 0));
    var pctPlan = calcularPctPlanificadoHoy_(ini, fin, hoyMs);
    var bac = Number(t.Presupuesto_BAC) || 0;
    var pv = Math.round(bac * (pctPlan / 100));
    var ev = Math.round(bac * (av / 100));

    var preds = String(t.Predecesora || '').split(',').map(function(s) { return s.trim(); }).filter(Boolean);
    var bloqueadaPor = [];
    preds.forEach(function(pid) {
      var pt = mapaTareas[pid];
      if (pt && Number(pt.Avance_Pct || 0) < 100 && String(pt.Estado) !== 'Completada') {
        bloqueadaPor.push(pid);
      }
    });

    bacTareas += bac;
    pvTotal += pv;
    evTotal += ev;

    return {
      ID: String(t.ID || ('T-0' + (idx + 1))),
      EDT: String(t.EDT || ((idx + 1) + '.0')),
      Sprint: String(t.Sprint || 'Sprint 1'),
      Tarea: String(t.Tarea || ''),
      Responsable: String(t.Responsable || 'Alejandro'),
      Fecha_Inicio: ini,
      Fecha_Fin: fin,
      Duracion_Dias: dur,
      Predecesora: preds.join(','),
      Bloqueada_Por: bloqueadaPor,
      Critica: String(t.Critica || 'SI'),
      Presupuesto_BAC: bac,
      Pct_Plan: pctPlan,
      Avance_Pct: av,
      PV: pv,
      EV: ev,
      Estado: String(t.Estado || 'Por iniciar'),
      Notas: String(t.Notas || '')
    };
  });

  var totalTareas = gantt.length;
  var completadas = gantt.filter(function(t) { return t.Estado === 'Completada' || t.Avance_Pct >= 100; }).length;
  var enCurso = gantt.filter(function(t) { return t.Estado === 'En curso' || (t.Avance_Pct > 0 && t.Avance_Pct < 100); }).length;

  var presupuestoCostos = costos.reduce(function(acc, c) { return acc + (Number(c.Presupuestado_COP) || 0); }, 0);
  var acTotal = costos.reduce(function(acc, c) { return acc + (Number(c.Real_COP) || 0); }, 0);
  var bacTotal = Math.max(bacTareas, presupuestoCostos);

  var avanceFisico = bacTareas > 0
    ? Math.round((evTotal / bacTareas) * 100)
    : (totalTareas ? Math.round(gantt.reduce(function(a, t) { return a + t.Avance_Pct; }, 0) / totalTareas) : 0);

  var avancePlanificado = bacTareas > 0
    ? Math.round((pvTotal / bacTareas) * 100)
    : (totalTareas ? Math.round(gantt.reduce(function(a, t) { return a + t.Pct_Plan; }, 0) / totalTareas) : 0);

  var spi = pvTotal > 0 ? Number((evTotal / pvTotal).toFixed(2)) : 1.00;
  var cpi = acTotal > 0 ? Number((evTotal / acTotal).toFixed(2)) : 1.00;
  var sv = evTotal - pvTotal;
  var cv = evTotal - acTotal;
  var eac = cpi > 0 ? Math.round(bacTotal / cpi) : bacTotal;
  var etc = Math.max(0, eac - acTotal);
  var vac = bacTotal - eac;
  var tcpi = (bacTotal - acTotal) > 0 ? Number(((bacTotal - evTotal) / (bacTotal - acTotal)).toFixed(2)) : 1.00;

  var ordenesAbiertas = ordenes.filter(function(o) {
    return ['Abierta', 'En Progreso'].indexOf(String(o.Estado)) !== -1;
  }).length;
  var reutilizados = costos.filter(function(c) {
    return String(c.Origen).indexOf('Reutilizado') !== -1;
  }).length;
  var novedadesAbiertas = novedades.filter(function(n) { return String(n.Estado) === 'Abierto'; }).length;

  return {
    version: VERSION_GLOBAL,
    fechaVersion: FECHA_VERSION,
    hoy: hoyStr,
    spreadsheetUrl: 'https://docs.google.com/spreadsheets/d/' + SPREADSHEET_ID + '/edit',
    evm: {
      BAC: bacTotal,
      PV: pvTotal,
      EV: evTotal,
      AC: acTotal,
      SPI: spi,
      CPI: cpi,
      SV: sv,
      CV: cv,
      EAC: eac,
      ETC: etc,
      VAC: vac,
      TCPI: tcpi,
      avanceFisico: avanceFisico,
      avancePlanificado: avancePlanificado
    },
    kpis: {
      avancePromedio: avanceFisico,
      avancePlanificado: avancePlanificado,
      completadas: completadas,
      enCurso: enCurso,
      totalTareas: totalTareas,
      ordenesAbiertas: ordenesAbiertas,
      totalOrdenes: ordenes.length,
      presupuestoTotal: bacTotal,
      costoRealTotal: acTotal,
      desviacion: acTotal - bacTotal,
      cpi: cpi,
      spi: spi,
      reutilizados: reutilizados,
      novedadesAbiertas: novedadesAbiertas
    },
    gantt: gantt,
    ordenes: ordenes.slice().reverse(),
    costos: costos.slice().reverse(),
    novedades: novedades.slice().reverse()
  };
}

function guardarTareaProject(payload) {
  var hoja = getLibro_().getSheetByName('Gantt_Sprints');
  var datos = hoja.getDataRange().getValues();
  var headers = datos[0].map(function(h) { return String(h).trim(); });

  function idx(col) { return headers.indexOf(col); }

  if (payload.id) {
    var colId = idx('ID');
    for (var i = 1; i < datos.length; i++) {
      if (String(datos[i][colId]) === String(payload.id)) {
        var f = i + 1;
        var av = Math.max(0, Math.min(100, Number(payload.avance) || 0));
        var est = av >= 100 ? 'Completada' : (av > 0 ? 'En curso' : (payload.estado || 'Por iniciar'));
        if (idx('Tarea') >= 0 && payload.tarea) hoja.getRange(f, idx('Tarea') + 1).setValue(payload.tarea);
        if (idx('Sprint') >= 0 && payload.sprint) hoja.getRange(f, idx('Sprint') + 1).setValue(payload.sprint);
        if (idx('Responsable') >= 0 && payload.responsable) hoja.getRange(f, idx('Responsable') + 1).setValue(payload.responsable);
        if (idx('Fecha_Inicio') >= 0 && payload.inicio) hoja.getRange(f, idx('Fecha_Inicio') + 1).setValue(payload.inicio);
        if (idx('Fecha_Fin') >= 0 && payload.fin) hoja.getRange(f, idx('Fecha_Fin') + 1).setValue(payload.fin);
        if (idx('Avance_Pct') >= 0) hoja.getRange(f, idx('Avance_Pct') + 1).setValue(av);
        if (idx('Estado') >= 0) hoja.getRange(f, idx('Estado') + 1).setValue(est);
        if (idx('EDT') >= 0 && payload.edt !== undefined) hoja.getRange(f, idx('EDT') + 1).setValue(payload.edt);
        if (idx('Predecesora') >= 0 && payload.predecesora !== undefined) hoja.getRange(f, idx('Predecesora') + 1).setValue(payload.predecesora);
        if (idx('Presupuesto_BAC') >= 0 && payload.bac !== undefined) hoja.getRange(f, idx('Presupuesto_BAC') + 1).setValue(Number(payload.bac) || 0);
        if (idx('Critica') >= 0 && payload.critica !== undefined) hoja.getRange(f, idx('Critica') + 1).setValue(payload.critica);
        if (idx('Notas') >= 0 && payload.notas !== undefined) hoja.getRange(f, idx('Notas') + 1).setValue(payload.notas);

        if (payload.autoProgramar) {
          recalcularDependenciasGantt_(false);
        }
        return obtenerDatosProyecto();
      }
    }
  }

  var nuevoNum = hoja.getLastRow();
  var nuevoId = 'T-' + String(nuevoNum).padStart(2, '0');
  hoja.appendRow([
    nuevoId,
    payload.sprint || 'Sprint 1 (Fin Nov)',
    payload.tarea || 'Nueva actividad',
    payload.responsable || 'Alejandro',
    payload.inicio || '2026-11-23',
    payload.fin || '2026-12-04',
    Number(payload.avance) || 0,
    payload.estado || 'Por iniciar',
    payload.notas || '',
    payload.edt || (nuevoNum + '.1'),
    payload.predecesora || '',
    Number(payload.bac) || 0,
    payload.critica || 'SI'
  ]);
  if (payload.autoProgramar) {
    recalcularDependenciasGantt_(false);
  }
  return obtenerDatosProyecto();
}

function guardarAvanceRapidoTarea(payload) {
  var hoja = getLibro_().getSheetByName('Gantt_Sprints');
  var datos = hoja.getDataRange().getValues();
  var headers = datos[0].map(function(h) { return String(h).trim(); });
  var colId = headers.indexOf('ID');
  var colAv = headers.indexOf('Avance_Pct');
  var colEst = headers.indexOf('Estado');

  for (var i = 1; i < datos.length; i++) {
    if (String(datos[i][colId]) === String(payload.id)) {
      var av = Math.max(0, Math.min(100, Number(payload.avance) || 0));
      var est = av >= 100 ? 'Completada' : (av > 0 ? 'En curso' : 'Por iniciar');
      hoja.getRange(i + 1, colAv + 1).setValue(av);
      hoja.getRange(i + 1, colEst + 1).setValue(est);
      return obtenerDatosProyecto();
    }
  }
  throw new Error('No se encontró la tarea ' + payload.id);
}

function reprogramarTodoPorDependencias() {
  recalcularDependenciasGantt_(true);
  return obtenerDatosProyecto();
}

function eliminarRegistroPorId_(nombreHoja, columnaId, valorId) {
  var hoja = getLibro_().getSheetByName(nombreHoja);
  if (!hoja) throw new Error('No existe la pestaña ' + nombreHoja);
  var datos = hoja.getDataRange().getValues();
  if (datos.length < 2) throw new Error('No hay registros para eliminar');
  var headers = datos[0].map(function(h) { return String(h).trim(); });
  var colId = headers.indexOf(columnaId);
  if (colId < 0) colId = 0;

  for (var i = datos.length - 1; i >= 1; i--) {
    if (String(datos[i][colId]).trim() === String(valorId).trim()) {
      hoja.deleteRow(i + 1);
      return obtenerDatosProyecto();
    }
  }
  throw new Error('No se encontró el registro ' + valorId);
}

function eliminarTareaProject(id) {
  return eliminarRegistroPorId_('Gantt_Sprints', 'ID', id);
}

function eliminarOrden(id) {
  return eliminarRegistroPorId_('Ordenes_Proyecto', 'ID_Orden', id);
}

function eliminarCosto(id) {
  return eliminarRegistroPorId_('Costos_Materiales', 'ID_Item', id);
}

function eliminarNovedad(id) {
  return eliminarRegistroPorId_('Novedades_Riesgos', 'ID_Novedad', id);
}

function registrarOrden(payload) {
  var hoja = getLibro_().getSheetByName('Ordenes_Proyecto');
  var hoy = Utilities.formatDate(new Date(), 'America/Bogota', 'yyyy-MM-dd');
  var num = Math.floor(100 + Math.random() * 900);
  var id = 'OT-' + String(hoja.getLastRow()).padStart(2, '0') + '-' + String(num).slice(-2);
  hoja.appendRow([
    id,
    payload.fecha || hoy,
    payload.sprintTarea || '',
    payload.frente || '',
    payload.descripcion || '',
    payload.responsable || 'Alejandro',
    payload.estado || 'Abierta',
    payload.observaciones || ''
  ]);
  return { id: id, datos: obtenerDatosProyecto() };
}

function cambiarEstadoOrden(payload) {
  var hoja = getLibro_().getSheetByName('Ordenes_Proyecto');
  var datos = hoja.getDataRange().getValues();
  var headers = datos[0].map(function(h) { return String(h).trim(); });
  var colId = headers.indexOf('ID_Orden');
  var colEstado = headers.indexOf('Estado');

  for (var i = 1; i < datos.length; i++) {
    if (String(datos[i][colId]) === String(payload.id)) {
      hoja.getRange(i + 1, colEstado + 1).setValue(String(payload.estado));
      return obtenerDatosProyecto();
    }
  }
  throw new Error('No se encontró la orden ' + payload.id);
}

function registrarCostoLote(payload) {
  var hoja = getLibro_().getSheetByName('Costos_Materiales');
  var hoy = Utilities.formatDate(new Date(), 'America/Bogota', 'yyyy-MM-dd');
  var items = payload.items || [];
  var creados = [];

  for (var i = 0; i < items.length; i++) {
    var it = items[i];
    var id = 'CST-' + String(hoja.getLastRow()).padStart(3, '0');
    hoja.appendRow([
      id,
      hoy,
      it.categoria || 'Materiales',
      it.descripcion || '',
      it.origen || 'Compra nueva',
      Number(it.presupuestado) || 0,
      Number(it.real) || 0,
      it.proveedor || payload.proveedorGeneral || '',
      it.estado || payload.estadoGeneral || 'Cotizado'
    ]);
    creados.push(id);
  }
  return { ids: creados, datos: obtenerDatosProyecto() };
}

function registrarNovedad(payload) {
  var hoja = getLibro_().getSheetByName('Novedades_Riesgos');
  var hoy = Utilities.formatDate(new Date(), 'America/Bogota', 'yyyy-MM-dd');
  var id = 'NOV-' + String(hoja.getLastRow()).padStart(2, '0');
  hoja.appendRow([
    id,
    hoy,
    payload.tipo || 'Novedad',
    payload.descripcion || '',
    payload.mitigacion || '',
    payload.estado || 'Abierto',
    payload.responsable || 'Alejandro'
  ]);
  return { id: id, datos: obtenerDatosProyecto() };
}

function cambiarEstadoNovedad(payload) {
  var hoja = getLibro_().getSheetByName('Novedades_Riesgos');
  var datos = hoja.getDataRange().getValues();
  var headers = datos[0].map(function(h) { return String(h).trim(); });
  var colId = headers.indexOf('ID_Novedad');
  var colEstado = headers.indexOf('Estado');

  for (var i = 1; i < datos.length; i++) {
    if (String(datos[i][colId]) === String(payload.id)) {
      hoja.getRange(i + 1, colEstado + 1).setValue(String(payload.estado));
      return obtenerDatosProyecto();
    }
  }
  throw new Error('No se encontró la novedad ' + payload.id);
}

function syncRepoData() {
  var sheet = getLibro_().getSheetByName('Repo_Changes');
  if (!sheet) {
    sheet = getLibro_().insertSheet('Repo_Changes');
    sheet.appendRow(['Path', 'Type', 'Size', 'SHA', 'URL']);
  }
  var repo = 'ingea8a/PROYECTO-BODEGA-AZUL';
  var paths = [
    '05_Cotizaciones_Renders_y_Fotos',
    '02_Presupuesto_y_EDT',
    '03_Presentaciones_y_Dossier'
  ];
  var token = PropertiesService.getScriptProperties().getProperty('GITHUB_TOKEN') || '';
  var results = [];
  paths.forEach(function(p) {
    var url = 'https://api.github.com/repos/' + repo + '/contents/' + p;
    var opts = { method: 'get', muteHttpExceptions: true };
    if (token) opts.headers = { Authorization: 'token ' + token };
    var response = UrlFetchApp.fetch(url, opts);
    if (response.getResponseCode() === 200) {
      var items = JSON.parse(response.getContentText());
      items.forEach(function(it) {
        results.push([it.path, it.type, it.size, it.sha, it.html_url]);
      });
    }
  });
  if (sheet.getLastRow() > 1) {
    sheet.getRange(2, 1, sheet.getLastRow() - 1, 5).clearContent();
  }
  if (results.length) {
    sheet.getRange(2, 1, results.length, 5).setValues(results);
  }
  return 'Repo sync completed, ' + results.length + ' items updated';
}

function onOpen() {
  SpreadsheetApp.getUi().createMenu('Proyecto Bodega Azul')
    .addItem('Sincronizar Repo', 'syncRepoData')
    .addItem('Crear Triggers Automáticos', 'initTriggers')
    .addToUi();
}
