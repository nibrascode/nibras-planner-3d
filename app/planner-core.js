import { plannerCopy, extraCopy } from "./copy.js";
import { House3DEngine } from "./three-house.js";

const wallUnits = [
  {
    id: "adi",
    country: "Azərbaycan",
    title: "Adi kərpic",
    local: "kərpic",
    l: 250,
    w: 120,
    h: 65,
    wall: 250,
  },
  {
    id: "birbucaq",
    country: "Azərbaycan",
    title: "Birbuçaqlı kərpic",
    local: "birbuçaqlı kərpic",
    l: 250,
    w: 120,
    h: 88,
    wall: 250,
  },
  {
    id: "ikiqat",
    country: "Azərbaycan",
    title: "İkiqat kərpic",
    local: "ikiqat kərpic",
    l: 250,
    w: 120,
    h: 138,
    wall: 250,
  },
  {
    id: "silikat",
    country: "Azərbaycan",
    title: "Silikat kərpic",
    local: "silikat",
    l: 250,
    w: 120,
    h: 65,
    wall: 250,
  },
  {
    id: "bos",
    country: "Azərbaycan",
    title: "Deşikli kərpic",
    local: "boş kərpic",
    l: 250,
    w: 120,
    h: 138,
    wall: 250,
  },
  {
    id: "qazbeton",
    country: "Azərbaycan",
    title: "Qazbeton blok",
    local: "qazbeton",
    l: 600,
    w: 200,
    h: 300,
    wall: 200,
  },
  {
    id: "tr-harman",
    country: "Türkiyə",
    title: "Harman kərpici",
    local: "tuğla",
    l: 190,
    w: 90,
    h: 50,
    wall: 190,
  },
  {
    id: "tr-delik",
    country: "Türkiyə",
    title: "Deşikli kərpic",
    local: "delikli tuğla",
    l: 190,
    w: 190,
    h: 135,
    wall: 190,
  },
  {
    id: "tr-bims",
    country: "Türkiyə",
    title: "Bims blok",
    local: "bims",
    l: 390,
    w: 190,
    h: 185,
    wall: 190,
  },
  {
    id: "tr-gaz",
    country: "Türkiyə",
    title: "Qazbeton",
    local: "gazbeton",
    l: 600,
    w: 250,
    h: 200,
    wall: 250,
  },
  {
    id: "de-nf",
    country: "Almaniya",
    title: "Normal kərpic",
    local: "Ziegel NF",
    l: 240,
    w: 115,
    h: 71,
    wall: 240,
  },
  {
    id: "de-df",
    country: "Almaniya",
    title: "Nazik kərpic",
    local: "Ziegel DF",
    l: 240,
    w: 115,
    h: 52,
    wall: 115,
  },
  {
    id: "uk",
    country: "Böyük Britaniya",
    title: "Standart kərpic",
    local: "brick",
    l: 215,
    w: 102.5,
    h: 65,
    wall: 215,
  },
  {
    id: "us-brick",
    country: "ABŞ",
    title: "Modul kərpic",
    local: "modular brick",
    l: 194,
    w: 92,
    h: 57,
    wall: 92,
  },
  {
    id: "us-cmu",
    country: "ABŞ",
    title: "Beton blok",
    local: "CMU",
    l: 390,
    w: 190,
    h: 190,
    wall: 190,
  },
  {
    id: "au",
    country: "Avstraliya",
    title: "Standart kərpic",
    local: "brick",
    l: 230,
    w: 110,
    h: 76,
    wall: 110,
  },
  {
    id: "in",
    country: "Hindistan",
    title: "Modul kərpic",
    local: "ईंट",
    l: 190,
    w: 90,
    h: 90,
    wall: 190,
  },
  {
    id: "cn",
    country: "Çin",
    title: "Standart kərpic",
    local: "砖",
    l: 240,
    w: 115,
    h: 53,
    wall: 240,
  },
  {
    id: "ir",
    country: "İran",
    title: "Sıxılmış kərpic",
    local: "آجر",
    l: 220,
    w: 110,
    h: 55,
    wall: 220,
  },
  {
    id: "eg",
    country: "Misir",
    title: "Qırmızı kərpic",
    local: "طوب",
    l: 250,
    w: 120,
    h: 60,
    wall: 120,
  },
  {
    id: "fr-brique",
    country: "Fransa",
    title: "Kərpic",
    local: "brique",
    l: 220,
    w: 105,
    h: 55,
    wall: 220,
  },
  {
    id: "fr-parpaing",
    country: "Fransa",
    title: "Beton blok",
    local: "parpaing",
    l: 500,
    w: 200,
    h: 200,
    wall: 200,
  },
  {
    id: "gulf",
    country: "BƏƏ və Körfəz",
    title: "Beton blok",
    local: "بلوك",
    l: 400,
    w: 200,
    h: 200,
    wall: 200,
  },
];

function unitById(id) {
  return wallUnits.find((unit) => unit.id === id);
}

const buildForms = [
  {
    id: "az-brick",
    country: "Azərbaycan",
    title: "Kərpic hörgü",
    local: "kərpic ev",
    note: "Daşıyıcı kərpic divar, kirəmit dam.",
    unit: "adi",
    roof: "tile",
    skin: "brick",
  },
  {
    id: "az-qaz",
    country: "Azərbaycan",
    title: "Qazbeton",
    local: "qazbeton",
    note: "Blok divar, kirəmit dam.",
    unit: "qazbeton",
    roof: "tile",
    skin: "block",
  },
  {
    id: "tr-karkas",
    country: "Türkiyə",
    title: "Beton karkas",
    local: "betonarme",
    note: "Beton sütun, arası tuğla. Kirəmit dam.",
    unit: "tr-delik",
    roof: "tile",
    skin: "brick",
  },
  {
    id: "de-ziegel",
    country: "Almaniya",
    title: "Dik dam",
    local: "Ziegelhaus",
    note: "Kərpic hörgü, dik kirəmit dam.",
    unit: "de-nf",
    roof: "steep",
    skin: "brick",
  },
  {
    id: "uk-cavity",
    country: "Böyük Britaniya",
    title: "İkiqat divar",
    local: "cavity wall",
    note: "Çöldə kərpic, içəridə blok, arada boşluq.",
    unit: "uk",
    roof: "tile",
    skin: "brick",
  },
  {
    id: "us-wood",
    country: "ABŞ",
    title: "Taxta karkas",
    local: "wood frame",
    note: "Dirəklər 40 sm aralı. Üstü şingl dam.",
    unit: "us-brick",
    roof: "shingle",
    skin: "wood",
  },
  {
    id: "au-veneer",
    country: "Avstraliya",
    title: "Kərpic üzlük",
    local: "brick veneer",
    note: "İçəridə taxta, çöldə bir sıra kərpic.",
    unit: "au",
    roof: "tile",
    skin: "brick",
  },
  {
    id: "fr-parpaing",
    country: "Fransa",
    title: "Beton blok",
    local: "parpaing",
    note: "Blok hörülür, üstü suvaq. Kirəmit dam.",
    unit: "fr-parpaing",
    roof: "tile",
    skin: "plaster",
  },
  {
    id: "in-rcc",
    country: "Hindistan",
    title: "Beton karkas",
    local: "RCC",
    note: "Beton sütun, arası kərpic. Düz dam.",
    unit: "in",
    roof: "flat",
    skin: "brick",
  },
  {
    id: "eg-flat",
    country: "Misir",
    title: "Düz dam",
    local: "طوب",
    note: "Qırmızı kərpic, beton düz dam.",
    unit: "eg",
    roof: "flat",
    skin: "brick",
  },
  {
    id: "gulf-block",
    country: "BƏƏ və Körfəz",
    title: "Beton blok",
    local: "بلوك",
    note: "Blok divar, düz dam, alçaq parapet.",
    unit: "gulf",
    roof: "flat",
    skin: "block",
  },
  {
    id: "cn-brick",
    country: "Çin",
    title: "Kərpic-beton",
    local: "砖混",
    note: "Kərpic və beton. Az mailli dam.",
    unit: "cn",
    roof: "low",
    skin: "brick",
  },
  {
    id: "ir-brick",
    country: "İran",
    title: "Kərpic hörgü",
    local: "آجر",
    note: "Kərpic divar, az mailli dam.",
    unit: "ir",
    roof: "low",
    skin: "brick",
  },
];

function formById(id) {
  return buildForms.find((form) => form.id === id) || buildForms[0];
}

const stageDefs = [
  { name: "1. Təməl", short: "Təməl", blurb: "Yalnız beton əsas görünür.", parts: ["bottom"], keys: [] },
  { name: "2. Divar", short: "Divar", blurb: "Divarlar hörülür. Material xərci buradan başlayır.", parts: ["bottom", "walls"], keys: ["kerpic"] },
  { name: "3. Otaq", short: "Otaq", blurb: "Dam yoxdur. Otaqlar yuxarıdan görünür.", parts: ["bottom", "walls", "interior"], keys: ["kerpic"] },
  { name: "4. Suvaq", short: "Suvaq", blurb: "Divar suvanır, döşəmə hazırlanır. Dam hələ açıqdır.", parts: ["bottom", "walls", "interior"], keys: ["kerpic", "suvaq", "bitirme"] },
  { name: "5. Dam", short: "Dam", blurb: "Dam bağlanır. Aşağıdakı məbləğ tam smetadır.", parts: ["bottom", "walls", "roof", "interior"], keys: ["kerpic", "suvaq", "bitirme"] },
];

function must(id) {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Nibras Planner: #${id} tapılmadı`);
  return el;
}

export function mountPlanner(root, lang = "az", onSwitchLang = null) {
  const copy = plannerCopy(lang);
  const extra = extraCopy(lang);
  const cleanups = [];
  const on = (el, event, handler, options) => {
    if (!el) return;
    el.addEventListener(event, handler, options);
    cleanups.push(() => el.removeEventListener(event, handler, options));
  };

  const home = must("home");
  const project = must("project");
  const threeMount = must("threeMount");
  const engine = new House3DEngine(threeMount);

  const saveKey = "nibras-planner-v1";
  const stageCosts = { kerpic: 0, suvaq: 0, bitirme: 0 };

  const planState = {
    n: 0,
    cols: 1,
    rowFracs: [0, 1],
    colFracsPerRow: [[0, 1]],
    items: {},
    Lm: 10,
    Wm: 6,
    _wallGeom: {},
  };

  let weCurrentWall = null;
  let weType = "door";
  let openingsReady = false;
  let allowSave = false;

  const showContinue = () => {
    must("btnContinue").classList.toggle("hidden", !readSave());
  };

  const anaSehife = () => {
    project.classList.add("hidden");
    home.classList.remove("hidden");
    showContinue();
  };

  const yeniLayihe = () => {
    home.classList.add("hidden");
    project.classList.remove("hidden");
    allowSave = true;
    engine.resize();
    hesabla();
  };

  const devamEt = () => {
    const saved = readSave();
    if (!saved) return yeniLayihe();
    applySave(saved);
    refreshUnitNote();
    refreshFormNote();
    home.classList.add("hidden");
    project.classList.remove("hidden");
    allowSave = true;
    engine.resize();
    hesabla();
  };

  const togglePanel = (id) => {
    must(id).classList.toggle("open");
    if (id === "panel-3d") setTimeout(() => engine.resize(), 180);
  };

  const toggleMat = (id) => {
    must(id).parentElement?.classList.toggle("open");
  };

  const applyWallThickness = (mm) => {
    const sel = must("divarQalinliq");
    const opts = Array.from(sel.options).map((o) => o.value);
    const key = String(mm);
    if (opts.includes(key)) {
      sel.value = key;
      must("qalinliqFerdi").style.display = "none";
    } else {
      sel.value = "ferdi";
      const custom = must("qalinliqFerdi");
      custom.value = key;
      custom.style.display = "block";
    }
  };

  const refreshUnitNote = () => {
    const sel = must("kerpicSecim").value;
    const unit = unitById(sel);
    const note = must("unitNote");
    note.textContent = unit
      ? copy.unitNote(copy.country(unit.country), unit.local, unit.wall)
      : copy.customSizeHint;
  };

  const fillUnitSelect = () => {
    const sel = must("kerpicSecim");
    const prev = sel.value || "adi";
    sel.innerHTML = "";
    const byCountry = new Map();
    for (const unit of wallUnits) {
      const list = byCountry.get(unit.country) || [];
      list.push(unit);
      byCountry.set(unit.country, list);
    }
    for (const [country, list] of byCountry.entries()) {
      const grp = document.createElement("optgroup");
      grp.label = copy.country(country);
      for (const unit of list) {
        const opt = document.createElement("option");
        opt.value = unit.id;
        opt.textContent = `${copy.unitTitle(unit.id, unit.title)} (${unit.local}) · ${unit.L}×${unit.W}×${unit.H}`;
        grp.appendChild(opt);
      }
      sel.appendChild(grp);
    }
    const customOpt = document.createElement("option");
    customOpt.value = "ferdi";
    customOpt.textContent = copy.customUnit;
    sel.appendChild(customOpt);
    sel.value = prev;
  };

  const kerpicSecimDeyisdi = () => {
    const val = must("kerpicSecim").value;
    const unit = unitById(val);
    must("unitDims").classList.toggle("hidden", !!unit);
    if (unit) {
      must("kUzun").value = String(unit.L);
      must("kEn").value = String(unit.W);
      must("kHund").value = String(unit.H);
      must("tikis").value = String(unit.tikis);
      applyWallThickness(unit.wall);
    }
    refreshUnitNote();
    hesabla();
  };

  const refreshFormNote = () => {
    const form = formById(must("evForm").value);
    const note = must("formNote");
    note.textContent = `${copy.formNote(form.id, form.note)} (${copy.localName}: ${form.local})`;
    const priceLabel = root.querySelector('label[for="qKerpic"]');
    if (priceLabel) priceLabel.textContent = form.skin === "wood" ? copy.studPrice : copy.piecePrice;
  };

  const fillFormSelect = () => {
    const sel = must("evForm");
    const prev = sel.value || "az-brick";
    sel.innerHTML = "";
    for (const form of buildForms) {
      const opt = document.createElement("option");
      opt.value = form.id;
      opt.textContent = `${copy.country(form.country)} — ${copy.formTitle(form.id, form.title)}`;
      sel.appendChild(opt);
    }
    sel.value = prev;
    refreshFormNote();
  };

  const formaDeyisdi = () => {
    const form = formById(must("evForm").value);
    must("kerpicSecim").value = form.unit;
    kerpicSecimDeyisdi();
    refreshFormNote();
    hesabla();
  };

  const qalinliqDeyisdi = () => {
    const isCustom = must("divarQalinliq").value === "ferdi";
    must("qalinliqFerdi").style.display = isCustom ? "block" : "none";
    hesabla();
  };

  const resetPlanGrid = (n) => {
    const cols = Math.ceil(Math.sqrt(n));
    const fullRows = Math.floor(n / cols);
    const remainder = n - fullRows * cols;
    const rows = remainder > 0 ? fullRows + 1 : fullRows;
    planState.n = n;
    planState.cols = cols;
    planState.rowFracs = Array.from({ length: rows + 1 }, (_, i) => i / rows);
    planState.colFracsPerRow = [];
    for (let r = 0; r < rows; r++) {
      const isLast = r === rows - 1 && remainder > 0;
      const cells = isLast ? remainder : cols;
      planState.colFracsPerRow.push(Array.from({ length: cells + 1 }, (_, i) => i / cells));
    }
    const kept = {};
    for (const id of ["ext-N", "ext-S", "ext-E", "ext-W"]) {
      if (planState.items[id]) kept[id] = planState.items[id];
    }
    planState.items = kept;
    if (!openingsReady && Object.keys(kept).length === 0) {
      openingsReady = true;
      planState.items["ext-S"] = { type: "door", width: 0.9, height: 2.1, isEntrance: true, offset: 0.5 };
      planState.items["ext-N"] = { type: "window", width: 1.4, height: 1.2, isEntrance: false, offset: 0.5 };
      planState.items["ext-E"] = { type: "window", width: 1.2, height: 1.2, isEntrance: false, offset: 0.5 };
      planState.items["ext-W"] = { type: "window", width: 1.2, height: 1.2, isEntrance: false, offset: 0.5 };
    }
  };

  const currentWallMm = () => {
    const v = must("divarQalinliq").value;
    return v === "ferdi" ? parseFloat(must("qalinliqFerdi").value) || 250 : parseFloat(v);
  };

  const updateStageDisplay = () => {
    const stage = parseInt(must("stageSlider").value, 10) || 5;
    const def = stageDefs[stage - 1];
    if (!def) return;
    must("scene").dataset.stage = String(stage);
    const rail = must("stageRail");
    rail.dataset.stage = String(stage);
    rail.querySelectorAll("[data-stage]").forEach((btn) => {
      const n = parseInt(btn.dataset.stage || "0", 10);
      btn.classList.toggle("is-on", n <= stage);
      btn.classList.toggle("is-current", n === stage);
    });
    const text = copy.stages[stage - 1];
    const sum = def.keys.reduce((s, key) => s + (stageCosts[key] || 0), 0);
    must("fiveCostAmt").textContent = sum.toFixed(2);
    must("sceneBadge").textContent = `${stage}/5 · ${text.short}`;
    const note = stage <= 1 ? copy.noteFoundation : stage === 5 ? copy.noteRoof : "";
    must("stageLabel").innerHTML =
      `<b>${text.name}</b> — ${text.blurb}<br>${copy.upTo}: <b>${sum.toFixed(2)} AZN</b>` +
      (note ? `<span class="stage-note">${note}</span>` : "");
  };

  const wallTitle = (id) => copy.wall(id);

  const weRefreshTypeButtons = () => {
    must("we-door").classList.toggle("active", weType === "door");
    must("we-window").classList.toggle("active", weType === "window");
    must("weEntranceRow").classList.toggle("hidden", weType !== "door");
  };

  const weSetType = (t) => {
    weType = t;
    must("weWidth").value = t === "door" ? "0.9" : "1.2";
    must("weHeight").value = t === "door" ? "2.1" : "1.2";
    weRefreshTypeButtons();
  };

  const openWallEditor = (id) => {
    weCurrentWall = id;
    const item = planState.items[id];
    must("weTitle").textContent = wallTitle(id);
    if (item) {
      weType = item.type;
      must("weWidth").value = String(item.width);
      must("weHeight").value = String(item.height ?? (item.type === "door" ? 2.1 : 1.2));
      must("weEntrance").checked = !!item.isEntrance;
    } else {
      weType = id.startsWith("ext-") ? "window" : "door";
      must("weWidth").value = weType === "door" ? "0.9" : "1.2";
      must("weHeight").value = weType === "door" ? "2.1" : "1.2";
      must("weEntrance").checked = false;
    }
    weRefreshTypeButtons();
    must("wallEditor").classList.remove("hidden");
  };

  const weSave = () => {
    if (!weCurrentWall) return;
    const width = Math.max(0.3, parseFloat(must("weWidth").value) || 0.9);
    const height = Math.max(0.4, parseFloat(must("weHeight").value) || (weType === "door" ? 2.1 : 1.2));
    const isEntrance = weType === "door" && must("weEntrance").checked;
    if (isEntrance) {
      for (const item of Object.values(planState.items)) item.isEntrance = false;
    }
    const prev = planState.items[weCurrentWall];
    planState.items[weCurrentWall] = {
      type: weType,
      width,
      height,
      isEntrance,
      offset: prev?.offset != null ? prev.offset : 0.5,
    };
    weClose();
    hesabla();
  };

  const weDelete = () => {
    if (!weCurrentWall) return;
    delete planState.items[weCurrentWall];
    weClose();
    hesabla();
  };

  const weClose = () => {
    must("wallEditor").classList.add("hidden");
    weCurrentWall = null;
  };

  const renderFloorPlan = (L, W, roomCount, wallMm) => {
    const n = Math.max(1, Math.round(roomCount) || 1);
    if (n !== planState.n) resetPlanGrid(n);
    const Lm = Math.max(L, 0.1);
    const Wm = Math.max(W, 0.1);
    planState.Lm = Lm;
    planState.Wm = Wm;
    const SC = 100;
    const vbW = Lm * SC;
    const vbH = Wm * SC;
    const svg = must("planSvg");
    svg.setAttribute("viewBox", `0 0 ${vbW} ${vbH}`);
    const wallPx = Math.max(2, Math.min(vbW, vbH) * 0.03, ((wallMm || 250) / 1000) * SC * 0.4);
    const rows = planState.rowFracs.length - 1;
    let html = "";
    let roomNo = 1;
    for (let r = 0; r < rows; r++) {
      const y0 = planState.rowFracs[r] * vbH;
      const y1 = planState.rowFracs[r + 1] * vbH;
      const cf = planState.colFracsPerRow[r];
      for (let c = 0; c < cf.length - 1; c++) {
        const x0 = cf[c] * vbW;
        const x1 = cf[c + 1] * vbW;
        const areaM2 = ((x1 - x0) / SC) * ((y1 - y0) / SC);
        const fs = Math.min(x1 - x0, y1 - y0) * 0.15;
        html += `<text x="${(x0 + x1) / 2}" y="${(y0 + y1) / 2 - fs * 0.4}" text-anchor="middle" font-size="${fs}" fill="var(--text)" font-weight="600">${copy.room(roomNo)}</text>`;
        html += `<text x="${(x0 + x1) / 2}" y="${(y0 + y1) / 2 + fs * 0.9}" text-anchor="middle" font-size="${fs * 0.85}" fill="var(--muted)">${areaM2.toFixed(1)} m²</text>`;
        roomNo++;
      }
    }

    const wallGeom = {};
    const hits = [];
    const wallLine = (id, x0, y0, x1, y1, thick) => {
      wallGeom[id] = { x0, y0, x1, y1 };
      const item = planState.items[id];
      const nx = vbW / 2 - (x0 + x1) / 2;
      const ny = vbH / 2 - (y0 + y1) / 2;
      const nlen = Math.hypot(nx, ny) || 1;
      const ix = (nx / nlen) * Math.max(10, thick * 2.2);
      const iy = (ny / nlen) * Math.max(10, thick * 2.2);
      const hit = `<line data-drag-item="${id}" x1="${x0 + ix}" y1="${y0 + iy}" x2="${x1 + ix}" y2="${y1 + iy}" stroke="rgba(0,0,0,0.015)" stroke-width="${Math.max(22, thick * 6)}" stroke-linecap="round" style="cursor:grab;"/>`;
      if (!item) {
        hits.push(
          `<line data-wall="${id}" x1="${x0 + ix}" y1="${y0 + iy}" x2="${x1 + ix}" y2="${y1 + iy}" stroke="rgba(0,0,0,0.015)" stroke-width="${Math.max(22, thick * 6)}" stroke-linecap="round" style="cursor:pointer;"/>`,
        );
        return `<line data-wall="${id}" x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}" stroke="var(--accent)" stroke-width="${thick}" style="cursor:pointer;"/>`;
      }
      const len = Math.hypot(x1 - x0, y1 - y0) || 1;
      const gap = Math.max(6, item.width * SC);
      const minOff = Math.min(0.45, gap / 2 / len);
      const maxOff = 1 - minOff;
      const off = Math.max(minOff, Math.min(maxOff, item.offset != null ? item.offset : 0.5));
      item.offset = off;
      const midX = x0 + (x1 - x0) * off;
      const midY = y0 + (y1 - y0) * off;
      const ux = (x1 - x0) / len;
      const uy = (y1 - y0) / len;
      const gx0 = midX - ux * (gap / 2);
      const gy0 = midY - uy * (gap / 2);
      const gx1 = midX + ux * (gap / 2);
      const gy1 = midY + uy * (gap / 2);
      const color = item.type === "window" ? "#9fd0e8" : item.isEntrance ? "#4caf50" : "#f2d9a8";
      const icon = item.type === "window" ? "🪟" : item.isEntrance ? "🏠" : "🚪";
      hits.push(hit);
      return (
        `<line data-wall="${id}" x1="${x0}" y1="${y0}" x2="${gx0}" y2="${gy0}" stroke="var(--accent)" stroke-width="${thick}" style="cursor:pointer;"/>` +
        `<line data-wall="${id}" x1="${gx1}" y1="${gy1}" x2="${x1}" y2="${y1}" stroke="var(--accent)" stroke-width="${thick}" style="cursor:pointer;"/>` +
        `<line data-drag-item="${id}" x1="${gx0}" y1="${gy0}" x2="${gx1}" y2="${gy1}" stroke="${color}" stroke-width="${thick * 1.8}" stroke-linecap="round" style="cursor:grab;"/>` +
        `<text data-drag-item="${id}" x="${midX + ix}" y="${midY + iy}" text-anchor="middle" dominant-baseline="middle" font-size="${thick * 3.2}" style="cursor:grab;">${icon}</text>`
      );
    };

    html += wallLine("ext-N", 0, 0, vbW, 0, wallPx);
    html += wallLine("ext-S", 0, vbH, vbW, vbH, wallPx);
    html += wallLine("ext-W", 0, 0, 0, vbH, wallPx);
    html += wallLine("ext-E", vbW, 0, vbW, vbH, wallPx);
    for (let j = 1; j < rows; j++) {
      const y = planState.rowFracs[j] * vbH;
      html += wallLine(`rowdiv-${j}`, 0, y, vbW, y, wallPx * 0.6);
      html += `<line data-drag-row="1" data-idx="${j}" x1="0" y1="${y}" x2="${vbW}" y2="${y}" stroke="transparent" stroke-width="${wallPx * 3 + 10}" style="cursor:row-resize;"/>`;
    }
    for (let r = 0; r < rows; r++) {
      const y0v = planState.rowFracs[r] * vbH;
      const y1v = planState.rowFracs[r + 1] * vbH;
      const cf = planState.colFracsPerRow[r];
      for (let c = 1; c < cf.length - 1; c++) {
        const x = cf[c] * vbW;
        html += wallLine(`coldiv-${r}-${c}`, x, y0v, x, y1v, wallPx * 0.6);
        html += `<line data-drag-col="1" data-row="${r}" data-idx="${c}" x1="${x}" y1="${y0v}" x2="${x}" y2="${y1v}" stroke="transparent" stroke-width="${wallPx * 3 + 10}" style="cursor:col-resize;"/>`;
      }
    }
    html += hits.join("");
    svg.innerHTML = html;
    planState._wallGeom = wallGeom;

    const wallPointerDown = (event) => {
      event.stopPropagation();
      const id = event.currentTarget.dataset.wall;
      if (id) openWallEditor(id);
    };

    const dragPointerDown = (event) => {
      event.stopPropagation();
      const el = event.currentTarget;
      const isRow = el.dataset.dragRow === "1";
      const idx = parseInt(el.dataset.idx || "0", 10);
      const rowIdx = parseInt(el.dataset.row || "0", 10);
      const rect = svg.getBoundingClientRect();
      let moved = false;

      const onMove = (ev) => {
        moved = true;
        if (isRow) {
          const fracY = (ev.clientY - rect.top) / rect.height;
          const lo = planState.rowFracs[idx - 1] + 0.1;
          const hi = planState.rowFracs[idx + 1] - 0.1;
          planState.rowFracs[idx] = Math.max(lo, Math.min(hi, fracY));
        } else {
          const fracX = (ev.clientX - rect.left) / rect.width;
          const cf = planState.colFracsPerRow[rowIdx];
          const lo = cf[idx - 1] + 0.1;
          const hi = cf[idx + 1] - 0.1;
          cf[idx] = Math.max(lo, Math.min(hi, fracX));
        }
        hesabla();
      };
      const onUp = () => {
        window.removeEventListener("pointermove", onMove);
        window.removeEventListener("pointerup", onUp);
        if (!moved) {
          openWallEditor(isRow ? `rowdiv-${idx}` : `coldiv-${rowIdx}-${idx}`);
        }
      };
      window.addEventListener("pointermove", onMove);
      window.addEventListener("pointerup", onUp);
    };

    const itemDragPointerDown = (event) => {
      event.stopPropagation();
      let activeId = event.currentTarget.dataset.dragItem || "";
      if (!activeId || !planState.items[activeId]) return;
      const startX = event.clientX;
      const startY = event.clientY;
      let moved = false;

      const toSvg = (ev) => {
        const rect = svg.getBoundingClientRect();
        return [((ev.clientX - rect.left) / rect.width) * vbW, ((ev.clientY - rect.top) / rect.height) * vbH];
      };
      const project = (id, px, py) => {
        const wg = planState._wallGeom[id];
        const dx = wg.x1 - wg.x0;
        const dy = wg.y1 - wg.y0;
        const l2 = dx * dx + dy * dy || 1;
        const t = Math.max(0.08, Math.min(0.92, ((px - wg.x0) * dx + (py - wg.y0) * dy) / l2));
        const cx = wg.x0 + dx * t;
        const cy = wg.y0 + dy * t;
        return { t, dist: Math.hypot(px - cx, py - cy) };
      };
      const onMove = (ev) => {
        if (Math.hypot(ev.clientX - startX, ev.clientY - startY) < 4) return;
        moved = true;
        const [px, py] = toSvg(ev);
        let bestId = activeId;
        let best = project(activeId, px, py);
        for (const id of Object.keys(planState._wallGeom)) {
          if (id === activeId || planState.items[id]) continue;
          const p = project(id, px, py);
          if (p.dist + 18 < best.dist) {
            best = p;
            bestId = id;
          }
        }
        if (bestId !== activeId) {
          planState.items[bestId] = planState.items[activeId];
          delete planState.items[activeId];
          activeId = bestId;
        }
        planState.items[activeId].offset = best.t;
        hesabla();
      };
      const onUp = () => {
        window.removeEventListener("pointermove", onMove);
        window.removeEventListener("pointerup", onUp);
        if (!moved) openWallEditor(activeId);
      };
      window.addEventListener("pointermove", onMove);
      window.addEventListener("pointerup", onUp);
    };

    svg.querySelectorAll("[data-wall]").forEach((el) => el.addEventListener("pointerdown", wallPointerDown));
    svg.querySelectorAll("[data-drag-row], [data-drag-col]").forEach((el) => el.addEventListener("pointerdown", dragPointerDown));
    svg.querySelectorAll("[data-drag-item]").forEach((el) => el.addEventListener("pointerdown", itemDragPointerDown));
  };

  const sync3D = (L, W, H, divarQalinliq, kL, kH, tikis, otaqSayi) => {
    const empty = must("sceneEmpty");
    const valid = L > 0 && W > 0 && H > 0;
    empty.style.display = valid ? "none" : "flex";
    must("dimsLabel").innerHTML = copy.dims(L, W, H, Math.max(1, Math.round(otaqSayi) || 1));

    const skyId = must("skyId").value || "day";
    must("scene").dataset.sky = skyId;
    root.querySelectorAll("#skyPicks [data-sky]").forEach((btn) => {
      btn.classList.toggle("is-on", btn.dataset.sky === skyId);
    });

    const stage = parseInt(must("stageSlider").value, 10) || 5;
    const form = formById(must("evForm").value);
    const unit = unitById(must("kerpicSecim").value);

    engine.update({
      L,
      W,
      H,
      wallMm: divarQalinliq,
      kL,
      kH,
      tikis,
      stage,
      skyId,
      form,
      unitColor: unit?.color || "#b8643a",
      plan: planState,
    });
  };

  const hesabla = () => {
    const L = parseFloat(must("uzunluq").value) || 0;
    const W = parseFloat(must("en").value) || 0;
    const H = parseFloat(must("hund").value) || 0;
    const otaqSayi = Math.max(1, Math.min(12, parseFloat(must("otaqSayi").value) || 1));
    const wallArea = 2 * (L + W) * H;
    const floorArea = L * W;
    const lines = [];
    let total = 0;
    const kL = parseFloat(must("kUzun").value) || 1;
    const kW = parseFloat(must("kEn").value) || 1;
    const kH = parseFloat(must("kHund").value) || 1;
    const tikis = parseFloat(must("tikis").value) || 0;
    const qalinRaw = must("divarQalinliq").value;
    const divarQalinliq =
      qalinRaw === "ferdi"
        ? parseFloat(must("qalinliqFerdi").value) || kW
        : parseFloat(qalinRaw);

    // Render floor plan FIRST so planState.rowFracs / colFracsPerRow / items are always 100% up-to-date for 3D!
    renderFloorPlan(L, W, otaqSayi, divarQalinliq);
    sync3D(L, W, H, divarQalinliq, kL, kH, tikis, otaqSayi);

    let openingArea = 0;
    for (const [id, item] of Object.entries(planState.items)) {
      if (!id.startsWith("ext-")) continue;
      const h = Math.min(H, item.height ?? (item.type === "door" ? 2.1 : 1.2));
      openingArea += Math.max(0, item.width) * Math.max(0, h);
    }
    openingArea = Math.min(openingArea, wallArea);
    const netWall = Math.max(0, wallArea - openingArea);

    const layers = Math.max(1, Math.round(divarQalinliq / (kW + tikis)));
    const brickFace = (kL + tikis) * (kH + tikis);
    const brickCount = brickFace > 0 ? Math.ceil((netWall * 1e6 * layers) / brickFace) : 0;
    const brickPrice = parseFloat(must("qKerpic").value) || 0;
    stageCosts.suvaq = 0;
    stageCosts.bitirme = 0;

    if (must("c-kerpic").checked) {
      const form = formById(must("evForm").value);
      const unit = unitById(must("kerpicSecim").value);
      let brickCost = 0;
      if (form.skin === "wood") {
        const studs = Math.max(8, Math.ceil((2 * (L + W)) / 0.4));
        const boards = studs + Math.ceil((2 * (L + W)) / 2.4) * 3;
        brickCost = boards * brickPrice;
        lines.push([copy.studLine(boards.toLocaleString(copy.locale)), brickCost]);
      } else {
        const piece = unit ? unit.local : copy.element;
        brickCost = brickCount * brickPrice;
        lines.push([copy.pieceLine(piece, brickCount.toLocaleString(copy.locale), layers), brickCost]);
      }
      total += brickCost;
      stageCosts.kerpic = brickCost;
    } else stageCosts.kerpic = 0;

    if (must("c-sement").checked) {
      const qty = Math.ceil(netWall * (parseFloat(must("p-sement").value) || 0));
      const cost = qty * (parseFloat(must("q-sement").value) || 0);
      total += cost;
      lines.push([copy.cementLine(qty), cost]);
      stageCosts.suvaq = cost;
    }
    if (must("c-boya").checked) {
      const qty = Math.round(netWall * (parseFloat(must("p-boya").value) || 0) * 10) / 10;
      const cost = qty * (parseFloat(must("q-boya").value) || 0);
      total += cost;
      lines.push([copy.paintLine(qty), cost]);
      stageCosts.bitirme += cost;
    }
    if (must("c-kafel").checked) {
      const qty = Math.round(floorArea * (parseFloat(must("p-kafel").value) || 0) * 10) / 10;
      const cost = qty * (parseFloat(must("q-kafel").value) || 0);
      total += cost;
      lines.push([copy.floorLine(qty), cost]);
      stageCosts.bitirme += cost;
    }

    must("totalPrice").textContent = `${total.toFixed(2)} AZN`;
    must("estLines").innerHTML = lines
      .map(([name, cost]) => `<div class="line"><span>${name}</span><span>${cost.toFixed(2)} AZN</span></div>`)
      .join("");
    const chips = [
      copy.wallChip(netWall.toFixed(1)),
      copy.floorChip(floorArea.toFixed(1)),
      openingArea > 0 ? copy.openChip(openingArea.toFixed(1)) : copy.noOpen,
    ];
    must("qtyChips").innerHTML = chips.map((text) => `<span>${text}</span>`).join("");
    updateStageDisplay();
    refreshUnitNote();
    if (allowSave) persist();
  };

  const buildPayload = () => {
    const fields = {};
    project.querySelectorAll("input[id], select[id]").forEach((el) => {
      fields[el.id] = el.type === "checkbox" ? (el.checked ? "1" : "0") : el.value;
    });
    return {
      fields,
      plan: {
        n: planState.n,
        cols: planState.cols,
        rowFracs: planState.rowFracs,
        colFracsPerRow: planState.colFracsPerRow,
        items: planState.items,
      },
    };
  };

  const persist = () => {
    try {
      localStorage.setItem(saveKey, JSON.stringify(buildPayload()));
    } catch {
      /* private mode */
    }
  };

  const readSave = () => {
    try {
      const raw = localStorage.getItem(saveKey);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  };

  const applySave = (data) => {
    if (!data?.fields) return;
    for (const [id, value] of Object.entries(data.fields)) {
      const el = document.getElementById(id);
      if (!el || !project.contains(el)) continue;
      if (el.type === "checkbox") el.checked = value === "1";
      else el.value = value;
    }
    const plan = data.plan;
    if (plan) {
      planState.n = plan.n;
      planState.cols = plan.cols;
      planState.rowFracs = plan.rowFracs;
      planState.colFracsPerRow = plan.colFracsPerRow;
      planState.items = plan.items || {};
      openingsReady = true;
    }
  };

  const smetaText = () => {
    const title = copy.estimateTitle;
    const dims = must("dimsLabel").innerText.replace(/\s+/g, " ").trim();
    const chips = must("qtyChips").innerText.replace(/\s+/g, " ").trim();
    const lines = Array.from(must("estLines").querySelectorAll(".line")).map((el) =>
      el.textContent?.replace(/\s+/g, " ").trim(),
    );
    return [title, dims, chips, "", ...lines, "", must("totalPrice").textContent]
      .filter((line) => line !== undefined)
      .join("\n");
  };

  // Language switcher buttons
  root.querySelectorAll(".planner-langs [data-lang]").forEach((btn) => {
    on(btn, "click", () => {
      const next = btn.dataset.lang;
      if (next && next !== lang && onSwitchLang) {
        persist();
        onSwitchLang(next);
      }
    });
  });

  // Navigation & actions
  on(root.querySelector('[data-act="yeni"]'), "click", yeniLayihe);
  on(root.querySelector('[data-act="davam"]'), "click", devamEt);
  on(root.querySelector('[data-act="ana"]'), "click", anaSehife);
  on(root.querySelector('[data-act="print"]'), "click", () => window.print());
  on(root.querySelector('[data-act="copy"]'), "click", async (ev) => {
    const btn = ev.currentTarget;
    const prev = btn.textContent;
    try {
      await navigator.clipboard.writeText(smetaText());
      btn.textContent = copy.copied;
      setTimeout(() => { btn.textContent = prev; }, 1600);
    } catch {
      /* fallback */
    }
  });
  on(root.querySelector('[data-act="reset"]'), "click", () => {
    if (!window.confirm(extra.resetConfirm)) return;
    try { localStorage.removeItem(saveKey); } catch {}
    openingsReady = false;
    planState.n = 0;
    planState.items = {};
    must("uzunluq").value = "10";
    must("en").value = "6";
    must("hund").value = "3";
    must("otaqSayi").value = "3";
    must("evForm").value = "az-brick";
    must("skyId").value = "day";
    must("stageSlider").value = "5";
    engine.setCutaway(false);
    must("btnCutaway").classList.remove("is-on");
    must("btnCutaway").textContent = extra.cutawayBtn;
    formaDeyisdi();
    engine.resetCamera(false);
  });

  // Panels & size presets
  root.querySelectorAll("[data-panel]").forEach((el) => {
    const id = el.dataset.panel;
    if (id) on(el, "click", () => togglePanel(id));
  });
  root.querySelectorAll("[data-size]").forEach((btn) => {
    on(btn, "click", () => {
      const [l, w, h, rooms] = (btn.dataset.size || "").split(",");
      if (l) must("uzunluq").value = l;
      if (w) must("en").value = w;
      if (h) must("hund").value = h;
      if (rooms) must("otaqSayi").value = rooms;
      hesabla();
      engine.resetCamera(engine.cutaway);
    });
  });

  // 3D viewport controls
  on(root.querySelector('[data-act="zoom-in"]'), "click", () => engine.zoom(0.8));
  on(root.querySelector('[data-act="zoom-out"]'), "click", () => engine.zoom(1.25));
  on(root.querySelector('[data-act="cam-reset"]'), "click", () => engine.resetCamera(engine.cutaway));

  on(must("btnCutaway"), "click", () => {
    const next = !engine.cutaway;
    engine.setCutaway(next);
    must("btnCutaway").classList.toggle("is-on", next);
    must("btnCutaway").textContent = next ? extra.cutawayOn : extra.cutawayBtn;
  });
  on(must("btnYard"), "click", () => {
    const next = !engine.showYard;
    engine.setShowYard(next);
    must("btnYard").classList.toggle("is-on", next);
  });
  on(must("btnSpin"), "click", () => {
    const next = !engine.autoSpin;
    engine.setAutoSpin(next);
    must("btnSpin").classList.toggle("is-on", next);
  });

  // Export buttons (.glb, .png, Blender 4K JSON)
  on(root.querySelector('[data-act="export-glb"]'), "click", async (ev) => {
    const btn = ev.currentTarget;
    const prev = btn.textContent;
    btn.textContent = extra.exporting;
    try {
      const L = must("uzunluq").value || "10";
      const W = must("en").value || "6";
      await engine.exportGLB(`nibras-house-${L}x${W}m.glb`);
    } finally {
      btn.textContent = prev;
    }
  });
  on(root.querySelector('[data-act="export-png"]'), "click", () => {
    const L = must("uzunluq").value || "10";
    const W = must("en").value || "6";
    engine.capturePNG(`nibras-house-${L}x${W}m.png`);
  });
  on(root.querySelector('[data-act="export-json"]'), "click", () => {
    const payload = buildPayload();
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `nibras-planner-${payload.fields.uzunluq || 10}x${payload.fields.en || 6}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
  });

  // Sky selector
  root.querySelectorAll("#skyPicks [data-sky]").forEach((btn) => {
    on(btn, "pointerdown", (event) => event.stopPropagation());
    on(btn, "click", () => {
      must("skyId").value = btn.dataset.sky || "day";
      hesabla();
    });
  });

  // Stage rail & slider
  root.querySelectorAll("#stageRail [data-stage]").forEach((btn) => {
    on(btn, "click", () => {
      const slider = must("stageSlider");
      const next = btn.dataset.stage || "5";
      slider.value = next;
      if (next === "3" || next === "4") engine.resetCamera(true);
      else if (next === "5" && !engine.cutaway) engine.resetCamera(false);
      slider.dispatchEvent(new Event("input", { bubbles: true }));
    });
  });

  // Material accordions
  root.querySelectorAll("[data-mat]").forEach((el) => {
    const id = el.dataset.mat;
    if (id) on(el, "click", () => toggleMat(id));
  });
  root.querySelectorAll(".mat-chev").forEach((el) => {
    const id = el.id.replace(/^chev-/, "");
    if (id) on(el, "click", () => toggleMat(id));
  });

  on(must("kerpicSecim"), "change", kerpicSecimDeyisdi);
  on(must("divarQalinliq"), "change", qalinliqDeyisdi);
  on(must("evForm"), "change", formaDeyisdi);

  fillUnitSelect();
  fillFormSelect();

  on(root.querySelector('[data-act="we-door"]'), "click", () => weSetType("door"));
  on(root.querySelector('[data-act="we-window"]'), "click", () => weSetType("window"));
  on(root.querySelector('[data-act="we-save"]'), "click", weSave);
  on(root.querySelector('[data-act="we-del"]'), "click", weDelete);
  on(root.querySelector('[data-act="we-close"]'), "click", weClose);

  // Instant real-time sync on EVERY input and change event
  on(project, "input", hesabla);
  on(project, "change", hesabla);

  // Load saved project automatically if present, and open directly into the live 3D Planner workspace
  const saved = readSave();
  if (saved) applySave(saved);
  refreshUnitNote();
  refreshFormNote();
  showContinue();
  allowSave = true;
  hesabla();

  return () => {
    engine.dispose();
    cleanups.forEach((fn) => fn());
  };
}
