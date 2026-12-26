import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { GLTFExporter } from "three/addons/exporters/GLTFExporter.js";

const PLINTH_H = 0.42;

// Cached procedural PBR canvas textures
const texCache = new Map();

function cachedTex(key, drawFn, repeatX = 1, repeatY = 1) {
  let base = texCache.get(key);
  if (!base) {
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 512;
    const ctx = canvas.getContext("2d");
    drawFn(ctx, 512, 512);
    base = new THREE.CanvasTexture(canvas);
    base.wrapS = THREE.RepeatWrapping;
    base.wrapT = THREE.RepeatWrapping;
    base.colorSpace = THREE.SRGBColorSpace;
    base.anisotropy = 4;
    texCache.set(key, base);
  }
  const clone = base.clone();
  clone.needsUpdate = true;
  clone.repeat.set(repeatX, repeatY);
  return clone;
}

function makeBrickTex(colorHex, kL, kH, tikis, skin, repeatX, repeatY) {
  const key = `wall-${skin}-${colorHex}-${Math.round(kL)}-${Math.round(kH)}-${Math.round(tikis)}`;
  return cachedTex(key, (ctx, W, H) => {
    const baseCol = new THREE.Color(colorHex || "#b8643a");
    if (skin === "wood") {
      ctx.fillStyle = "#c9a06c";
      ctx.fillRect(0, 0, W, H);
      const planks = 12;
      const ph = H / planks;
      for (let i = 0; i < planks; i++) {
        const shade = 0.92 + ((i * 37) % 15) * 0.01;
        const c = new THREE.Color("#c89d66").multiplyScalar(shade);
        ctx.fillStyle = "#" + c.getHexString();
        ctx.fillRect(0, i * ph, W, ph - 2);
        ctx.fillStyle = "rgba(60,35,15,0.28)";
        ctx.fillRect(0, (i + 1) * ph - 2, W, 2);
        // subtle wood grain
        ctx.strokeStyle = "rgba(85,50,20,0.08)";
        for (let g = 0; g < 6; g++) {
          ctx.beginPath();
          ctx.moveTo(0, i * ph + (g + 0.5) * (ph / 6));
          ctx.lineTo(W, i * ph + (g + 0.5) * (ph / 6));
          ctx.stroke();
        }
      }
      return;
    }

    if (skin === "plaster") {
      ctx.fillStyle = "#ece6dc";
      ctx.fillRect(0, 0, W, H);
      for (let i = 0; i < 4500; i++) {
        const x = (i * 197) % W;
        const y = (i * 313) % H;
        const a = (i % 2 === 0) ? "rgba(255,255,255,0.16)" : "rgba(120,105,88,0.08)";
        ctx.fillStyle = a;
        ctx.fillRect(x, y, 3, 3);
      }
      return;
    }

    // Brick or Block masonry
    const isBlock = skin === "block";
    ctx.fillStyle = isBlock ? "#c4c1b8" : "#cfc7ba"; // mortar
    ctx.fillRect(0, 0, W, H);

    const cols = isBlock ? 4 : Math.max(4, Math.min(10, Math.round(1600 / Math.max(120, kL))));
    const rows = isBlock ? 8 : Math.max(6, Math.min(20, Math.round(1600 / Math.max(55, kH))));
    const bw = W / cols;
    const bh = H / rows;
    const gap = Math.max(2, Math.min(5, (tikis || 10) * 0.28));

    for (let r = 0; r < rows; r++) {
      const offset = (r % 2) * (bw * 0.5);
      for (let c = -1; c <= cols; c++) {
        const seed = (r * 73 + c * 41 + 100) % 23;
        const factor = 0.88 + (seed / 23) * 0.22;
        const col = baseCol.clone().multiplyScalar(factor);
        ctx.fillStyle = "#" + col.getHexString();
        const x = c * bw + offset + gap * 0.5;
        const y = r * bh + gap * 0.5;
        ctx.fillRect(x, y, bw - gap, bh - gap);
        ctx.fillStyle = "rgba(255,255,255,0.07)";
        ctx.fillRect(x, y, bw - gap, 2);
      }
    }
  }, repeatX, repeatY);
}

function makeRoofTex(style, repeatX, repeatY) {
  return cachedTex(`roof-${style}`, (ctx, W, H) => {
    if (style === "flat") {
      ctx.fillStyle = "#b8b4ac";
      ctx.fillRect(0, 0, W, H);
      for (let i = 0; i < 3500; i++) {
        ctx.fillStyle = i % 2 ? "rgba(255,255,255,0.12)" : "rgba(60,60,60,0.09)";
        ctx.fillRect((i * 131) % W, (i * 257) % H, 3, 3);
      }
      return;
    }
    if (style === "low") {
      // Standing-seam dark architectural metal
      ctx.fillStyle = "#3b424c";
      ctx.fillRect(0, 0, W, H);
      const ribs = 16;
      const rw = W / ribs;
      for (let i = 0; i < ribs; i++) {
        ctx.fillStyle = "rgba(255,255,255,0.12)";
        ctx.fillRect(i * rw, 0, 3, H);
        ctx.fillStyle = "rgba(0,0,0,0.28)";
        ctx.fillRect(i * rw + 3, 0, 3, H);
      }
      return;
    }
    if (style === "shingle") {
      ctx.fillStyle = "#3c3b3d";
      ctx.fillRect(0, 0, W, H);
      const rows = 14, cols = 8;
      const rw = W / cols, rh = H / rows;
      for (let r = 0; r < rows; r++) {
        const off = (r % 2) * (rw * 0.5);
        for (let c = -1; c <= cols; c++) {
          const v = 54 + ((r * 29 + c * 17 + 100) % 24);
          ctx.fillStyle = `rgb(${v},${v},${v + 3})`;
          ctx.fillRect(c * rw + off + 1, r * rh + 1, rw - 2, rh - 2);
        }
      }
      return;
    }
    // Clay tiles ("tile" or "steep")
    const base = style === "steep" ? "#7e3325" : "#a8442a";
    ctx.fillStyle = base;
    ctx.fillRect(0, 0, W, H);
    const cols = 12, rows = 10;
    const tw = W / cols, th = H / rows;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const g = ctx.createLinearGradient(c * tw, 0, (c + 1) * tw, 0);
        const shade = ((r * 19 + c * 31) % 10) * 0.015;
        const c1 = new THREE.Color(base).multiplyScalar(0.84 + shade);
        const c2 = new THREE.Color(base).multiplyScalar(1.12 + shade);
        g.addColorStop(0, "#" + c1.getHexString());
        g.addColorStop(0.5, "#" + c2.getHexString());
        g.addColorStop(1, "#" + c1.getHexString());
        ctx.fillStyle = g;
        ctx.fillRect(c * tw, r * th, tw, th - 3);
        ctx.fillStyle = "rgba(0,0,0,0.28)";
        ctx.fillRect(c * tw, (r + 1) * th - 3, tw, 3);
      }
    }
  }, repeatX, repeatY);
}

function makeParquetTex(repeatX, repeatY) {
  return cachedTex("parquet", (ctx, W, H) => {
    ctx.fillStyle = "#c59b6d";
    ctx.fillRect(0, 0, W, H);
    const rows = 16, cols = 4;
    const pw = W / cols, ph = H / rows;
    for (let r = 0; r < rows; r++) {
      const off = (r % 2) * (pw * 0.5);
      for (let c = -1; c <= cols; c++) {
        const shade = 0.88 + (((r * 23 + c * 47 + 100) % 19) / 19) * 0.2;
        const col = new THREE.Color("#c99d6a").multiplyScalar(shade);
        ctx.fillStyle = "#" + col.getHexString();
        ctx.fillRect(c * pw + off + 1, r * ph + 1, pw - 2, ph - 2);
      }
    }
  }, repeatX, repeatY);
}

function makePlinthTex(repeatX, repeatY) {
  return cachedTex("plinth", (ctx, W, H) => {
    ctx.fillStyle = "#7c7770";
    ctx.fillRect(0, 0, W, H);
    const rows = 6, cols = 4;
    const sw = W / cols, sh = H / rows;
    for (let r = 0; r < rows; r++) {
      const off = (r % 2) * (sw * 0.45);
      for (let c = -1; c <= cols; c++) {
        const v = 104 + ((r * 37 + c * 23 + 100) % 34);
        ctx.fillStyle = `rgb(${v},${v - 2},${v - 6})`;
        ctx.fillRect(c * sw + off + 2, r * sh + 2, sw - 4, sh - 4);
      }
    }
  }, repeatX, repeatY);
}

function makeGrassTex(isSnow, repeatX, repeatY) {
  return cachedTex(isSnow ? "snow-ground" : "grass-ground", (ctx, W, H) => {
    ctx.fillStyle = isSnow ? "#e6eef5" : "#567d46";
    ctx.fillRect(0, 0, W, H);
    for (let i = 0; i < 6000; i++) {
      const x = (i * 193) % W;
      const y = (i * 277) % H;
      ctx.fillStyle = isSnow
        ? (i % 2 ? "rgba(255,255,255,0.45)" : "rgba(185,205,225,0.22)")
        : (i % 2 ? "rgba(120,165,82,0.22)" : "rgba(48,76,34,0.2)");
      ctx.fillRect(x, y, 3, 3);
    }
  }, repeatX, repeatY);
}

function makeSkyTexture(skyId) {
  const canvas = document.createElement("canvas");
  canvas.width = 64;
  canvas.height = 512;
  const ctx = canvas.getContext("2d");
  const g = ctx.createLinearGradient(0, 0, 0, 512);
  if (skyId === "night") {
    g.addColorStop(0, "#070c1a");
    g.addColorStop(0.55, "#111c36");
    g.addColorStop(1, "#1c2a48");
  } else if (skyId === "dusk") {
    g.addColorStop(0, "#24345c");
    g.addColorStop(0.45, "#874e63");
    g.addColorStop(0.78, "#e68e53");
    g.addColorStop(1, "#f6c896");
  } else if (skyId === "sun") {
    g.addColorStop(0, "#1d63b8");
    g.addColorStop(0.55, "#6cb4ee");
    g.addColorStop(1, "#fff1d0");
  } else if (skyId === "snow") {
    g.addColorStop(0, "#7c8ea3");
    g.addColorStop(0.6, "#c2d0de");
    g.addColorStop(1, "#e8eff5");
  } else {
    // day
    g.addColorStop(0, "#2d76c4");
    g.addColorStop(0.55, "#82bee8");
    g.addColorStop(1, "#e6f2fa");
  }
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 64, 512);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function disposeGroup(group) {
  group.traverse((obj) => {
    if (obj.geometry) obj.geometry.dispose();
    if (obj.material) {
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      for (const m of mats) {
        if (m.map && !texCache.has(m.map)) m.map.dispose();
        m.dispose();
      }
    }
  });
  group.clear();
}

export class House3DEngine {
  constructor(mountEl) {
    this.mountEl = mountEl;
    this.cutaway = false;
    this.showYard = true;
    this.autoSpin = false;
    this.lastState = null;
    this.cameraInitialized = false;

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(42, 1, 0.1, 300);
    this.camera.position.set(14, 10, 15);

    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      preserveDrawingBuffer: true,
      powerPreference: "high-performance",
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.08;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    mountEl.innerHTML = "";
    mountEl.appendChild(this.renderer.domElement);

    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.envRT = pmrem.fromScene(new RoomEnvironment(), 0.04);
    this.scene.environment = this.envRT.texture;
    this.scene.environmentIntensity = 0.45;
    pmrem.dispose();

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    this.controls.maxPolarAngle = Math.PI * 0.485;
    this.controls.minDistance = 4;
    this.controls.maxDistance = 65;
    this.controls.target.set(0, 1.8, 0);

    // Lighting rig
    this.hemiLight = new THREE.HemisphereLight(0xdceeff, 0x6b6052, 0.75);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(0xfff5e4, 2.2);
    this.sunLight.position.set(18, 24, 16);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(2048, 2048);
    this.sunLight.shadow.camera.near = 2;
    this.sunLight.shadow.camera.far = 85;
    this.sunLight.shadow.camera.left = -24;
    this.sunLight.shadow.camera.right = 24;
    this.sunLight.shadow.camera.top = 24;
    this.sunLight.shadow.camera.bottom = -24;
    this.sunLight.shadow.bias = -0.0004;
    this.scene.add(this.sunLight);

    this.fillLight = new THREE.DirectionalLight(0x9ec5f8, 0.45);
    this.fillLight.position.set(-16, 12, -14);
    this.scene.add(this.fillLight);

    this.houseRoot = new THREE.Group();
    this.houseRoot.name = "NibrasHouse";
    this.scene.add(this.houseRoot);

    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(mountEl);
    this.resize();

    this.disposed = false;
    const tick = () => {
      if (this.disposed) return;
      this.rafId = requestAnimationFrame(tick);
      this.controls.autoRotate = this.autoSpin;
      this.controls.autoRotateSpeed = 1.4;
      this.controls.update();
      this.renderer.render(this.scene, this.camera);
    };
    tick();
  }

  resize() {
    const w = Math.max(100, this.mountEl.clientWidth);
    const h = Math.max(100, this.mountEl.clientHeight);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h, false);
  }

  zoom(factor) {
    const dir = new THREE.Vector3().subVectors(this.camera.position, this.controls.target);
    const len = THREE.MathUtils.clamp(dir.length() * factor, this.controls.minDistance, this.controls.maxDistance);
    dir.setLength(len);
    this.camera.position.copy(this.controls.target).add(dir);
    this.controls.update();
  }

  resetCamera(topDown = false) {
    const L = this.lastState?.L || 10;
    const W = this.lastState?.W || 6;
    const H = this.lastState?.H || 3;
    const span = Math.max(L, W, 6);
    this.controls.target.set(0, PLINTH_H + H * 0.45, 0);
    if (topDown) {
      this.camera.position.set(span * 0.85, span * 1.35, span * 0.95);
    } else {
      this.camera.position.set(span * 1.15, span * 0.78 + H * 0.4, span * 1.28);
    }
    this.controls.update();
  }

  setCutaway(on) {
    this.cutaway = !!on;
    if (this.lastState) this.update(this.lastState);
    if (this.cutaway) this.resetCamera(true);
  }

  setShowYard(on) {
    this.showYard = !!on;
    if (this.lastState) this.update(this.lastState);
  }

  setAutoSpin(on) {
    this.autoSpin = !!on;
  }

  applySky(skyId) {
    const bg = makeSkyTexture(skyId);
    if (this.scene.background && this.scene.background.dispose) {
      this.scene.background.dispose();
    }
    this.scene.background = bg;

    if (skyId === "night") {
      this.scene.fog = new THREE.FogExp2(0x0f182e, 0.014);
      this.sunLight.color.setHex(0x8bb4f0);
      this.sunLight.intensity = 0.55;
      this.sunLight.position.set(-14, 22, -12);
      this.hemiLight.color.setHex(0x283e68);
      this.hemiLight.groundColor.setHex(0x161a24);
      this.hemiLight.intensity = 0.55;
      this.fillLight.intensity = 0.25;
      this.scene.environmentIntensity = 0.16;
      this.renderer.toneMappingExposure = 1.05;
    } else if (skyId === "dusk") {
      this.scene.fog = new THREE.FogExp2(0xc48063, 0.011);
      this.sunLight.color.setHex(0xff9c55);
      this.sunLight.intensity = 2.0;
      this.sunLight.position.set(26, 9, 14);
      this.hemiLight.color.setHex(0xf2a777);
      this.hemiLight.groundColor.setHex(0x473832);
      this.hemiLight.intensity = 0.72;
      this.fillLight.intensity = 0.35;
      this.scene.environmentIntensity = 0.38;
      this.renderer.toneMappingExposure = 1.08;
    } else if (skyId === "sun") {
      this.scene.fog = new THREE.FogExp2(0xdcebf7, 0.008);
      this.sunLight.color.setHex(0xfff1cc);
      this.sunLight.intensity = 2.6;
      this.sunLight.position.set(20, 26, 16);
      this.hemiLight.color.setHex(0xd4ecff);
      this.hemiLight.groundColor.setHex(0x8c7b65);
      this.hemiLight.intensity = 0.85;
      this.fillLight.intensity = 0.5;
      this.scene.environmentIntensity = 0.52;
      this.renderer.toneMappingExposure = 1.1;
    } else if (skyId === "snow") {
      this.scene.fog = new THREE.FogExp2(0xdce5ee, 0.012);
      this.sunLight.color.setHex(0xf0f6ff);
      this.sunLight.intensity = 1.45;
      this.sunLight.position.set(14, 22, 16);
      this.hemiLight.color.setHex(0xe8f0f8);
      this.hemiLight.groundColor.setHex(0xb8c4d0);
      this.hemiLight.intensity = 0.95;
      this.fillLight.intensity = 0.5;
      this.scene.environmentIntensity = 0.55;
      this.renderer.toneMappingExposure = 1.02;
    } else {
      // day
      this.scene.fog = new THREE.FogExp2(0xdce9f4, 0.0085);
      this.sunLight.color.setHex(0xfff8eb);
      this.sunLight.intensity = 2.25;
      this.sunLight.position.set(18, 25, 16);
      this.hemiLight.color.setHex(0xdbeeff);
      this.hemiLight.groundColor.setHex(0x706658);
      this.hemiLight.intensity = 0.78;
      this.fillLight.intensity = 0.45;
      this.scene.environmentIntensity = 0.48;
      this.renderer.toneMappingExposure = 1.08;
    }
  }

  buildWallSegment({
    length,
    height,
    thickness,
    item,
    isExterior,
    wallMat,
    frameMat,
    glassMat,
    woodMat,
    doorEntranceMat,
    sillMat,
    lintelMat,
    stage,
    glowMat,
    isLit,
  }) {
    const g = new THREE.Group();
    const addBox = (w, h, d, x, y, z, mat, cast = true) => {
      if (w <= 0.005 || h <= 0.005 || d <= 0.005) return null;
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
      mesh.position.set(x, y, z);
      mesh.castShadow = cast;
      mesh.receiveShadow = true;
      g.add(mesh);
      return mesh;
    };

    if (!item || length < 0.55) {
      addBox(length, height, thickness, 0, height / 2, 0, wallMat);
      return g;
    }

    const isDoor = item.type === "door";
    const ow = THREE.MathUtils.clamp(item.width || (isDoor ? 0.9 : 1.2), 0.35, Math.max(0.4, length - 0.24));
    const oh = THREE.MathUtils.clamp(
      item.height || (isDoor ? 2.1 : 1.2),
      0.4,
      Math.max(0.45, height - 0.14),
    );
    const sillY = isDoor
      ? 0
      : oh >= height - 0.45
        ? 0.16
        : THREE.MathUtils.clamp((height - oh) * 0.42, 0.3, 0.95);
    const topY = Math.min(height - 0.08, sillY + oh);
    const actualH = Math.max(0.35, topY - sillY);

    const off = item.offset != null ? item.offset : 0.5;
    const minC = -length / 2 + ow / 2 + 0.1;
    const maxC = length / 2 - ow / 2 - 0.1;
    const cx = THREE.MathUtils.clamp(-length / 2 + off * length, minC, maxC);
    const x0 = cx - ow / 2;
    const x1 = cx + ow / 2;

    // Left jamb wall
    const leftW = x0 - -length / 2;
    addBox(leftW, height, thickness, -length / 2 + leftW / 2, height / 2, 0, wallMat);

    // Right jamb wall
    const rightW = length / 2 - x1;
    addBox(rightW, height, thickness, x1 + rightW / 2, height / 2, 0, wallMat);

    // Header above opening
    const headH = height - topY;
    addBox(ow, headH, thickness, cx, topY + headH / 2, 0, wallMat);

    // Sill wall below window
    if (sillY > 0.01) {
      addBox(ow, sillY, thickness, cx, sillY / 2, 0, wallMat);
    }

    // Concrete lintel visible at stage 2 (raw masonry)
    if (stage === 2 && headH > 0.08) {
      addBox(Math.min(length, ow + 0.28), 0.12, thickness + 0.015, cx, topY + 0.06, 0, lintelMat);
    }

    // Frames, glass, doors at stage >= 3
    if (stage >= 3) {
      const fT = 0.055;
      const fD = thickness * 0.65;
      if (!isDoor) {
        // Window frame (4 bars)
        addBox(ow, fT, fD, cx, topY - fT / 2, 0, frameMat);
        addBox(ow, fT, fD, cx, sillY + fT / 2, 0, frameMat);
        addBox(fT, actualH, fD, x0 + fT / 2, sillY + actualH / 2, 0, frameMat);
        addBox(fT, actualH, fD, x1 - fT / 2, sillY + actualH / 2, 0, frameMat);
        // Center mullion for wider windows
        if (ow >= 1.1) {
          addBox(fT * 0.7, actualH - fT * 2, fD * 0.8, cx, sillY + actualH / 2, 0, frameMat);
        }
        // Glass pane
        addBox(ow - fT * 1.6, actualH - fT * 1.6, 0.025, cx, sillY + actualH / 2, 0, glassMat, false);
        // Warm glow behind exterior windows at dusk/night
        if (isExterior && isLit) {
          addBox(ow - fT * 2, actualH - fT * 2, 0.01, cx, sillY + actualH / 2, -0.025, glowMat, false);
        }
        // Stone exterior sill
        if (isExterior) {
          addBox(ow + 0.12, 0.055, thickness + 0.12, cx, sillY + 0.01, 0.035, sillMat);
        }
      } else {
        // Door frame
        const dfMat = item.isEntrance ? frameMat : woodMat;
        addBox(ow, fT, thickness + 0.03, cx, topY - fT / 2, 0, dfMat);
        addBox(fT, actualH, thickness + 0.03, x0 + fT / 2, actualH / 2, 0, dfMat);
        addBox(fT, actualH, thickness + 0.03, x1 - fT / 2, actualH / 2, 0, dfMat);

        if (item.isEntrance) {
          // Architectural entrance door
          const leafW = ow - fT * 2;
          const leafH = actualH - fT;
          addBox(leafW, leafH, 0.06, cx, leafH / 2, 0.02, doorEntranceMat);
          // Vertical frosted glass inset
          if (leafW > 0.65) {
            addBox(0.14, leafH * 0.72, 0.07, cx + leafW * 0.22, leafH * 0.52, 0.02, isLit ? glowMat : glassMat, false);
          }
          // Vertical brushed steel pull handle
          const handleMat = new THREE.MeshStandardMaterial({ color: 0xd8c39e, metalness: 0.85, roughness: 0.25 });
          addBox(0.025, 0.65, 0.08, cx - leafW * 0.3, leafH * 0.5, 0.065, handleMat);
          // Exterior stone entrance steps (2 risers)
          if (isExterior) {
            const stepW = ow + 0.65;
            addBox(stepW, PLINTH_H * 0.52, 0.55, cx, -PLINTH_H * 0.26, thickness / 2 + 0.27, sillMat);
            addBox(stepW + 0.24, PLINTH_H * 0.48, 0.85, cx, -PLINTH_H * 0.76, thickness / 2 + 0.42, sillMat);
            // Architectural porch sconce above/beside door
            const sconceMat = isLit
              ? new THREE.MeshStandardMaterial({ color: 0xffe0a3, emissive: 0xffb347, emissiveIntensity: 2.2 })
              : frameMat;
            addBox(0.1, 0.24, 0.09, x1 + 0.16, Math.min(height - 0.25, topY - 0.15), thickness / 2 + 0.045, sconceMat, false);
          }
        } else {
          // Interior or secondary oak door leaf (slightly ajar for cutaway clarity)
          const leafW = ow - fT * 2;
          const leafH = actualH - fT;
          const pivot = new THREE.Group();
          pivot.position.set(x0 + fT, 0, 0);
          pivot.rotation.y = isExterior ? 0 : 0.32;
          const leaf = new THREE.Mesh(new THREE.BoxGeometry(leafW, leafH, 0.045), woodMat);
          leaf.position.set(leafW / 2, leafH / 2, 0);
          leaf.castShadow = true;
          leaf.receiveShadow = true;
          pivot.add(leaf);
          const knobMat = new THREE.MeshStandardMaterial({ color: 0xd4af37, metalness: 0.8, roughness: 0.3 });
          const knob = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.025, 0.1), knobMat);
          knob.position.set(leafW - 0.12, leafH * 0.48, 0);
          pivot.add(knob);
          g.add(pivot);
        }
      }
    }

    return g;
  }

  buildHipRoofGeometry(w, d, h) {
    const hw = w / 2;
    const hd = d / 2;
    const ridgeHalf = Math.max(0.05, Math.abs(hw - hd));
    const alongX = w >= d;

    const r0 = alongX ? [-ridgeHalf, h, 0] : [0, h, -ridgeHalf];
    const r1 = alongX ? [ridgeHalf, h, 0] : [0, h, ridgeHalf];
    const cNW = [-hw, 0, -hd];
    const cNE = [hw, 0, -hd];
    const cSE = [hw, 0, hd];
    const cSW = [-hw, 0, hd];

    const positions = [];
    const uvs = [];
    const pushTri = (a, b, c) => {
      positions.push(...a, ...b, ...c);
      uvs.push(a[0] * 0.35, a[2] * 0.35, b[0] * 0.35, b[2] * 0.35, c[0] * 0.35, c[2] * 0.35);
    };

    if (alongX) {
      // North slope
      pushTri(cNW, r0, r1);
      pushTri(cNW, r1, cNE);
      // South slope
      pushTri(cSE, r1, r0);
      pushTri(cSE, r0, cSW);
      // West hip
      pushTri(cSW, r0, cNW);
      // East hip
      pushTri(cNE, r1, cSE);
    } else {
      // West slope
      pushTri(cSW, cNW, r0);
      pushTri(cSW, r0, r1);
      // East slope
      pushTri(cNE, cSE, r1);
      pushTri(cNE, r1, r0);
      // North hip
      pushTri(cNW, cNE, r0);
      // South hip
      pushTri(cSE, cSW, r1);
    }

    const geom = new THREE.BufferGeometry();
    geom.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
    geom.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
    geom.computeVertexNormals();
    return geom;
  }

  buildGableRoof(group, L, W, H, pitchH, overhang, roofMat, fasciaMat, gableWallMat) {
    const baseY = PLINTH_H + H;
    const alongX = L >= W;
    const span = alongX ? W : L;
    const run = alongX ? L : W;
    const halfSpan = span / 2 + overhang;
    const slopeLen = Math.hypot(halfSpan, pitchH);
    const angle = Math.atan2(pitchH, halfSpan);
    const roofLen = run + overhang * 2;

    const buildSlope = (side) => {
      const slab = new THREE.Mesh(new THREE.BoxGeometry(alongX ? roofLen : slopeLen, 0.14, alongX ? slopeLen : roofLen), roofMat);
      if (alongX) {
        slab.rotation.x = side * angle;
        slab.position.set(0, baseY + pitchH / 2 + 0.04, side * (halfSpan / 2));
      } else {
        slab.rotation.z = -side * angle;
        slab.position.set(side * (halfSpan / 2), baseY + pitchH / 2 + 0.04, 0);
      }
      slab.castShadow = true;
      slab.receiveShadow = true;
      group.add(slab);
    };
    buildSlope(1);
    buildSlope(-1);

    // Ridge beam cap
    const ridge = new THREE.Mesh(
      new THREE.BoxGeometry(alongX ? roofLen + 0.04 : 0.22, 0.16, alongX ? 0.22 : roofLen + 0.04),
      fasciaMat,
    );
    ridge.position.set(0, baseY + pitchH + 0.08, 0);
    ridge.castShadow = true;
    group.add(ridge);

    // Gable triangular end walls
    const shape = new THREE.Shape();
    shape.moveTo(-span / 2, 0);
    shape.lineTo(span / 2, 0);
    shape.lineTo(0, pitchH);
    shape.closePath();
    const gableGeom = new THREE.ExtrudeGeometry(shape, { depth: 0.24, bevelEnabled: false });
    gableGeom.translate(0, 0, -0.12);

    for (const s of [-1, 1]) {
      const gMesh = new THREE.Mesh(gableGeom, gableWallMat);
      if (alongX) {
        gMesh.rotation.y = Math.PI / 2;
        gMesh.position.set(s * (L / 2 - 0.12), baseY, 0);
      } else {
        gMesh.position.set(0, baseY, s * (W / 2 - 0.12));
      }
      gMesh.castShadow = true;
      gMesh.receiveShadow = true;
      group.add(gMesh);
    }
  }

  addTree(group, x, z, scale = 1, isSnow = false) {
    const t = new THREE.Group();
    t.position.set(x, 0, z);
    const trunk = new THREE.Mesh(
      new THREE.CylinderGeometry(0.11 * scale, 0.16 * scale, 1.4 * scale, 8),
      new THREE.MeshStandardMaterial({ color: 0x5c4033, roughness: 0.9 }),
    );
    trunk.position.y = 0.7 * scale;
    trunk.castShadow = true;
    t.add(trunk);

    const leafCols = isSnow ? [0xdce7f0, 0xc7d9e6, 0xe8f1f8] : [0x3d6b35, 0x4b7f3e, 0x5c9149];
    const blobs = [
      [0, 1.85, 0, 0.95],
      [0.42, 1.55, 0.3, 0.68],
      [-0.45, 1.6, -0.25, 0.72],
      [0.1, 2.35, -0.1, 0.65],
    ];
    blobs.forEach(([bx, by, bz, r], i) => {
      const crown = new THREE.Mesh(
        new THREE.DodecahedronGeometry(r * scale, 1),
        new THREE.MeshStandardMaterial({ color: leafCols[i % leafCols.length], roughness: 0.85 }),
      );
      crown.position.set(bx * scale, by * scale, bz * scale);
      crown.castShadow = true;
      crown.receiveShadow = true;
      t.add(crown);
    });
    group.add(t);
  }

  update(state) {
    this.lastState = state;
    const { L, W, H, wallMm, kL, kH, tikis, stage, skyId, form, unitColor, plan } = state;
    this.applySky(skyId || "day");

    disposeGroup(this.houseRoot);
    if (L <= 0.2 || W <= 0.2 || H <= 0.2) return;

    const isSnow = skyId === "snow";
    const isNight = skyId === "night";
    const isDusk = skyId === "dusk";
    const isLit = isNight || isDusk;
    const wallT = THREE.MathUtils.clamp((wallMm || 250) / 1000, 0.12, 0.55);
    const partT = Math.max(0.11, wallT * 0.55);
    const skin = stage >= 4 && form.skin !== "wood" ? "plaster" : form.skin;

    // Materials
    const grassTex = makeGrassTex(isSnow, 16, 16);
    const groundMat = new THREE.MeshStandardMaterial({ map: grassTex, roughness: 0.95 });
    const plinthTex = makePlinthTex(Math.max(2, L / 1.5), 1);
    const plinthMat = new THREE.MeshStandardMaterial({ map: plinthTex, roughness: 0.88 });
    const concreteMat = new THREE.MeshStandardMaterial({ color: 0xbcb8b0, roughness: 0.9 });
    const extTex = makeBrickTex(unitColor, kL, kH, tikis, skin, Math.max(2, L / 2.2), Math.max(1.5, H / 1.8));
    const extWallMat = new THREE.MeshStandardMaterial({ map: extTex, roughness: skin === "plaster" ? 0.78 : 0.88 });
    const intWallMat = new THREE.MeshStandardMaterial({
      color: stage >= 4 ? 0xf3eee6 : 0xc8c0b4,
      roughness: 0.85,
    });
    const frameMat = new THREE.MeshStandardMaterial({ color: 0x262a30, metalness: 0.55, roughness: 0.35 });
    const glassMat = new THREE.MeshPhysicalMaterial({
      color: isLit ? 0xffdfb0 : 0x9ec8e0,
      metalness: 0.1,
      roughness: 0.08,
      transmission: isLit ? 0.3 : 0.55,
      transparent: true,
      opacity: isLit ? 0.88 : 0.65,
      reflectivity: 0.9,
    });
    const glowMat = new THREE.MeshStandardMaterial({
      color: 0xffdf9e,
      emissive: 0xffae42,
      emissiveIntensity: isNight ? 1.8 : 0.9,
      roughness: 0.4,
    });
    const woodMat = new THREE.MeshStandardMaterial({ color: 0x9c6b43, roughness: 0.68 });
    const doorEntranceMat = new THREE.MeshStandardMaterial({ color: 0x3a2a20, roughness: 0.45, metalness: 0.15 });
    const sillMat = new THREE.MeshStandardMaterial({ color: 0xd9d4ca, roughness: 0.75 });
    const fasciaMat = new THREE.MeshStandardMaterial({ color: 0xf4f1ea, roughness: 0.6 });
    const ledMat = new THREE.MeshStandardMaterial({
      color: 0xfff0c8,
      emissive: 0xffc66d,
      emissiveIntensity: isNight ? 3.2 : isDusk ? 1.8 : 0.25,
    });

    // 1. Ground plane (always visible)
    const lotSpan = Math.max(L, W) + 26;
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(lotSpan * 2, lotSpan * 2), groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    this.houseRoot.add(ground);

    // 2. Stage >= 1: Foundation plinth + slab
    const plinth = new THREE.Mesh(new THREE.BoxGeometry(L + 0.24, PLINTH_H, W + 0.24), plinthMat);
    plinth.position.set(0, PLINTH_H / 2, 0);
    plinth.castShadow = true;
    plinth.receiveShadow = true;
    this.houseRoot.add(plinth);

    const floorMat = stage >= 4
      ? new THREE.MeshStandardMaterial({ map: makeParquetTex(L / 2, W / 2), roughness: 0.55 })
      : concreteMat;
    const floorSlab = new THREE.Mesh(new THREE.BoxGeometry(L - 0.04, 0.06, W - 0.04), floorMat);
    floorSlab.position.set(0, PLINTH_H + 0.03, 0);
    floorSlab.receiveShadow = true;
    this.houseRoot.add(floorSlab);

    // 3. Stage >= 2: Exterior walls with 100% exact openings from plan.items
    if (stage >= 2) {
      const wallDefs = [
        { id: "ext-N", len: L, x: 0, z: -W / 2 + wallT / 2, ry: Math.PI },
        { id: "ext-S", len: L, x: 0, z: W / 2 - wallT / 2, ry: 0 },
        { id: "ext-W", len: W - wallT * 2, x: -L / 2 + wallT / 2, z: 0, ry: -Math.PI / 2 },
        { id: "ext-E", len: W - wallT * 2, x: L / 2 - wallT / 2, z: 0, ry: Math.PI / 2 },
      ];
      for (const wd of wallDefs) {
        const item = plan.items?.[wd.id] || null;
        // For ext-N (rotated 180 deg) and ext-W (rotated -90 deg), mirror offset so it matches SVG 0..1 direction
        const mappedItem = item
          ? {
              ...item,
              offset: wd.id === "ext-N" || wd.id === "ext-E" ? 1 - (item.offset ?? 0.5) : (item.offset ?? 0.5),
            }
          : null;
        const wallMesh = this.buildWallSegment({
          length: wd.len,
          height: H,
          thickness: wallT,
          item: mappedItem,
          isExterior: true,
          wallMat: extWallMat,
          frameMat,
          glassMat,
          woodMat,
          doorEntranceMat,
          sillMat,
          lintelMat: concreteMat,
          stage,
          glowMat,
          isLit,
        });
        wallMesh.position.set(wd.x, PLINTH_H, wd.z);
        wallMesh.rotation.y = wd.ry;
        this.houseRoot.add(wallMesh);
      }
    }

    // 4. Stage >= 3: Interior partition walls at EXACT rowFracs / colFracsPerRow
    if (stage >= 3 && plan?.rowFracs?.length > 1) {
      const rows = plan.rowFracs.length - 1;
      const innerL = Math.max(0.2, L - wallT * 2);
      const innerW = Math.max(0.2, W - wallT * 2);

      // Horizontal dividers (rowdiv-j)
      for (let j = 1; j < rows; j++) {
        const id = `rowdiv-${j}`;
        const z = -W / 2 + plan.rowFracs[j] * W;
        const wGroup = this.buildWallSegment({
          length: innerL,
          height: H - 0.04,
          thickness: partT,
          item: plan.items?.[id] || null,
          isExterior: false,
          wallMat: intWallMat,
          frameMat,
          glassMat,
          woodMat,
          doorEntranceMat,
          sillMat,
          lintelMat: concreteMat,
          stage,
          glowMat,
          isLit,
        });
        wGroup.position.set(0, PLINTH_H, z);
        this.houseRoot.add(wGroup);
      }

      // Vertical dividers per row (coldiv-r-c)
      for (let r = 0; r < rows; r++) {
        const z0 = -W / 2 + plan.rowFracs[r] * W + (r === 0 ? wallT : 0);
        const z1 = -W / 2 + plan.rowFracs[r + 1] * W - (r === rows - 1 ? wallT : 0);
        const segLen = Math.max(0.2, z1 - z0);
        const zMid = (z0 + z1) / 2;
        const cf = plan.colFracsPerRow?.[r] || [0, 1];
        for (let c = 1; c < cf.length - 1; c++) {
          const id = `coldiv-${r}-${c}`;
          const x = -L / 2 + cf[c] * L;
          const item = plan.items?.[id] || null;
          const mapped = item ? { ...item, offset: 1 - (item.offset ?? 0.5) } : null;
          const wGroup = this.buildWallSegment({
            length: segLen,
            height: H - 0.04,
            thickness: partT,
            item: mapped,
            isExterior: false,
            wallMat: intWallMat,
            frameMat,
            glassMat,
            woodMat,
            doorEntranceMat,
            sillMat,
            lintelMat: concreteMat,
            stage,
            glowMat,
            isLit,
          });
          wGroup.position.set(x, PLINTH_H, zMid);
          wGroup.rotation.y = Math.PI / 2;
          this.houseRoot.add(wGroup);
        }
      }

      // Warm interior point light so rooms glow warmly in cutaway & night mode
      const roomLight = new THREE.PointLight(0xffcf88, isNight ? 8.5 : isDusk ? 4.0 : 0.8, Math.max(L, W) * 1.6, 1.4);
      roomLight.position.set(0, PLINTH_H + H * 0.72, 0);
      this.houseRoot.add(roomLight);
    }

    // 5. Stage >= 4: Minimal architectural interior furniture scaled to each room
    if (stage >= 4 && plan?.rowFracs?.length > 1) {
      const rows = plan.rowFracs.length - 1;
      let roomIdx = 0;
      const sofaMat = new THREE.MeshStandardMaterial({ color: 0x5c6670, roughness: 0.85 });
      const rugMat = new THREE.MeshStandardMaterial({ color: 0xd9cfc1, roughness: 0.95 });
      const bedMat = new THREE.MeshStandardMaterial({ color: 0xe8e4dc, roughness: 0.8 });
      for (let r = 0; r < rows; r++) {
        const z0 = -W / 2 + plan.rowFracs[r] * W + 0.35;
        const z1 = -W / 2 + plan.rowFracs[r + 1] * W - 0.35;
        const cf = plan.colFracsPerRow?.[r] || [0, 1];
        for (let c = 0; c < cf.length - 1; c++) {
          const x0 = -L / 2 + cf[c] * L + 0.35;
          const x1 = -L / 2 + cf[c + 1] * L - 0.35;
          const rw = x1 - x0;
          const rd = z1 - z0;
          const rx = (x0 + x1) / 2;
          const rz = (z0 + z1) / 2;
          if (rw > 1.6 && rd > 1.6) {
            if (roomIdx === 0) {
              // Living room rug + sofa + coffee table
              const rug = new THREE.Mesh(new THREE.BoxGeometry(Math.min(2.6, rw * 0.6), 0.02, Math.min(1.8, rd * 0.55)), rugMat);
              rug.position.set(rx, PLINTH_H + 0.07, rz);
              this.houseRoot.add(rug);
              const sofa = new THREE.Mesh(new THREE.BoxGeometry(Math.min(2.0, rw * 0.55), 0.55, 0.8), sofaMat);
              sofa.position.set(rx, PLINTH_H + 0.35, rz - Math.min(0.5, rd * 0.18));
              sofa.castShadow = true;
              this.houseRoot.add(sofa);
              const table = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.36, 0.55), woodMat);
              table.position.set(rx, PLINTH_H + 0.24, rz + 0.28);
              table.castShadow = true;
              this.houseRoot.add(table);
            } else if (roomIdx % 2 === 1) {
              // Bedroom bed
              const bed = new THREE.Mesh(new THREE.BoxGeometry(Math.min(1.6, rw * 0.55), 0.45, Math.min(2.0, rd * 0.62)), bedMat);
              bed.position.set(rx, PLINTH_H + 0.29, rz);
              bed.castShadow = true;
              this.houseRoot.add(bed);
              const head = new THREE.Mesh(new THREE.BoxGeometry(Math.min(1.65, rw * 0.57), 0.85, 0.12), woodMat);
              head.position.set(rx, PLINTH_H + 0.49, rz - Math.min(1.0, rd * 0.31));
              this.houseRoot.add(head);
            } else {
              // Dining / study table
              const dTable = new THREE.Mesh(new THREE.BoxGeometry(Math.min(1.5, rw * 0.5), 0.74, Math.min(0.95, rd * 0.42)), woodMat);
              dTable.position.set(rx, PLINTH_H + 0.43, rz);
              dTable.castShadow = true;
              this.houseRoot.add(dTable);
            }
          }
          roomIdx++;
        }
      }
    }

    // 6. Stage === 5 && !cutaway: Full Architectural Roof tailored to form.roof
    if (stage >= 5 && !this.cutaway) {
      const roofStyle = form.roof || "tile";
      const roofTex = makeRoofTex(roofStyle, Math.max(2, L / 2.2), Math.max(2, W / 2.2));
      const roofMat = new THREE.MeshStandardMaterial({
        map: roofTex,
        roughness: roofStyle === "low" ? 0.35 : 0.78,
        metalness: roofStyle === "low" ? 0.45 : 0.05,
        color: isSnow ? 0xeef4fa : 0xffffff,
      });

      const roofGroup = new THREE.Group();
      const baseY = PLINTH_H + H;

      if (roofStyle === "flat") {
        // Modern flat roof + parapet + glass roof terrace railing
        const slab = new THREE.Mesh(new THREE.BoxGeometry(L + 0.5, 0.24, W + 0.5), fasciaMat);
        slab.position.set(0, baseY + 0.12, 0);
        slab.castShadow = true;
        slab.receiveShadow = true;
        roofGroup.add(slab);

        const gravel = new THREE.Mesh(new THREE.BoxGeometry(L - 0.1, 0.05, W - 0.1), roofMat);
        gravel.position.set(0, baseY + 0.26, 0);
        roofGroup.add(gravel);

        // Parapet walls
        const pH = 0.58, pT = 0.2;
        const pN = new THREE.Mesh(new THREE.BoxGeometry(L + 0.1, pH, pT), extWallMat);
        pN.position.set(0, baseY + 0.24 + pH / 2, -W / 2 + pT / 2);
        const pS = pN.clone();
        pS.position.z = W / 2 - pT / 2;
        const pW = new THREE.Mesh(new THREE.BoxGeometry(pT, pH, W + 0.1), extWallMat);
        pW.position.set(-L / 2 + pT / 2, baseY + 0.24 + pH / 2, 0);
        const pE = pW.clone();
        pE.position.x = L / 2 - pT / 2;
        [pN, pS, pW, pE].forEach((m) => { m.castShadow = true; roofGroup.add(m); });

        // Coping stone + front glass balustrade accent
        const glassRail = new THREE.Mesh(new THREE.BoxGeometry(L * 0.6, 0.45, 0.04), glassMat);
        glassRail.position.set(0, baseY + 0.24 + pH + 0.22, W / 2 - 0.08);
        roofGroup.add(glassRail);
      } else if (roofStyle === "steep" || roofStyle === "shingle") {
        const pitchH = roofStyle === "steep" ? Math.min(L, W) * 0.44 : Math.min(L, W) * 0.28;
        this.buildGableRoof(roofGroup, L, W, H, pitchH, 0.55, roofMat, fasciaMat, extWallMat);
      } else {
        // Hipped roof ("tile" or "low")
        const overhang = roofStyle === "low" ? 0.72 : 0.55;
        const pitchH = roofStyle === "low" ? Math.min(L, W) * 0.16 : Math.min(L, W) * 0.27;
        const soffit = new THREE.Mesh(new THREE.BoxGeometry(L + overhang * 2, 0.14, W + overhang * 2), fasciaMat);
        soffit.position.set(0, baseY + 0.04, 0);
        soffit.castShadow = true;
        roofGroup.add(soffit);

        const hipGeom = this.buildHipRoofGeometry(L + overhang * 2, W + overhang * 2, pitchH);
        const hipMesh = new THREE.Mesh(hipGeom, roofMat);
        hipMesh.position.set(0, baseY + 0.11, 0);
        hipMesh.castShadow = true;
        hipMesh.receiveShadow = true;
        roofGroup.add(hipMesh);
      }

      // Brick chimney on pitched roofs
      if (roofStyle !== "flat") {
        const chim = new THREE.Mesh(new THREE.BoxGeometry(0.62, 1.85, 0.62), extWallMat);
        chim.position.set(L * 0.22, baseY + Math.min(L, W) * 0.22 + 0.5, -W * 0.18);
        chim.castShadow = true;
        roofGroup.add(chim);
        const cap = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.1, 0.76), frameMat);
        cap.position.set(chim.position.x, chim.position.y + 0.96, chim.position.z);
        roofGroup.add(cap);
      }

      // Recessed warm 2700K eave LED downlights around perimeter
      const eaveZ = W / 2 + 0.34;
      const eaveCount = Math.max(3, Math.round(L / 2.6));
      for (let i = 0; i < eaveCount; i++) {
        const lx = -L / 2 + (i + 0.5) * (L / eaveCount);
        for (const sz of [-eaveZ, eaveZ]) {
          const led = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.03, 10), ledMat);
          led.position.set(lx, baseY - 0.02, sz);
          roofGroup.add(led);
        }
      }

      this.houseRoot.add(roofGroup);
    }

    // 7. 2027 Yard Upgrades (Pool, Wooden Terrace, Pergola, Walkway, Trees) when showYard && stage >= 5
    if (this.showYard && stage >= 5) {
      const yard = new THREE.Group();

      // Stepping-stone walkway in front of South wall
      for (let i = 0; i < 5; i++) {
        const stone = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.05, 0.65), sillMat);
        stone.position.set(0, 0.025, W / 2 + 1.55 + i * 0.95);
        stone.receiveShadow = true;
        yard.add(stone);
      }

      // Wooden terrace deck + slatted pergola on East side
      const deckW = 3.2;
      const deckD = Math.min(W * 0.85, 5.2);
      const deckX = L / 2 + deckW / 2 + 0.12;
      const deck = new THREE.Mesh(new THREE.BoxGeometry(deckW, 0.18, deckD), woodMat);
      deck.position.set(deckX, 0.09, 0);
      deck.receiveShadow = true;
      deck.castShadow = true;
      yard.add(deck);

      // Pergola posts & beams
      const pergH = Math.min(H, 2.85);
      const postMat = frameMat;
      for (const pz of [-deckD / 2 + 0.15, deckD / 2 - 0.15]) {
        const post = new THREE.Mesh(new THREE.BoxGeometry(0.12, pergH, 0.12), postMat);
        post.position.set(deckX + deckW / 2 - 0.15, pergH / 2 + 0.18, pz);
        post.castShadow = true;
        yard.add(post);
      }
      const beam = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.16, deckD), postMat);
      beam.position.set(deckX + deckW / 2 - 0.15, pergH + 0.18, 0);
      yard.add(beam);

      const slats = Math.max(5, Math.round(deckD / 0.45));
      for (let i = 0; i < slats; i++) {
        const sz = -deckD / 2 + (i + 0.5) * (deckD / slats);
        const slat = new THREE.Mesh(new THREE.BoxGeometry(deckW, 0.08, 0.07), woodMat);
        slat.position.set(deckX, pergH + 0.24, sz);
        slat.castShadow = true;
        yard.add(slat);
      }

      // Frameless glass terrace balustrade along South edge of deck
      const deckGlass = new THREE.Mesh(new THREE.BoxGeometry(deckW - 0.2, 0.95, 0.03), glassMat);
      deckGlass.position.set(deckX, 0.18 + 0.48, deckD / 2 - 0.08);
      yard.add(deckGlass);

      // Crystal turquoise swimming pool to the North-East / East of terrace
      const poolW = 4.6;
      const poolD = 2.8;
      const poolX = deckX + deckW / 2 + poolW / 2 + 1.0;
      const poolZ = -0.3;
      const coping = new THREE.Mesh(new THREE.BoxGeometry(poolW + 0.55, 0.12, poolD + 0.55), sillMat);
      coping.position.set(poolX, 0.06, poolZ);
      coping.receiveShadow = true;
      yard.add(coping);

      const waterMat = new THREE.MeshPhysicalMaterial({
        color: isNight ? 0x16a6c9 : 0x22b8cf,
        emissive: isNight ? 0x0b5e78 : 0x000000,
        emissiveIntensity: isNight ? 0.95 : 0,
        roughness: 0.08,
        metalness: 0.1,
        reflectivity: 0.95,
      });
      const water = new THREE.Mesh(new THREE.BoxGeometry(poolW, 0.13, poolD), waterMat);
      water.position.set(poolX, 0.065, poolZ);
      yard.add(water);

      // 2 poolside lounge chairs
      for (const lz of [-0.7, 0.7]) {
        const chair = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.26, 0.55), fasciaMat);
        chair.position.set(poolX, 0.2, poolZ + poolD / 2 + 0.78 + lz * 0.0);
        chair.position.x = poolX + lz * 1.3;
        chair.castShadow = true;
        yard.add(chair);
      }

      // Trees framing the property
      const tx = L / 2 + 4.2;
      const tz = W / 2 + 3.6;
      this.addTree(yard, -tx, -tz * 0.8, 1.15, isSnow);
      this.addTree(yard, -tx - 1.5, tz * 0.65, 0.92, isSnow);
      this.addTree(yard, poolX + 2.8, -tz * 0.9, 1.1, isSnow);
      this.addTree(yard, -L * 0.35, -tz - 1.8, 1.0, isSnow);

      this.houseRoot.add(yard);
    }

    if (!this.cameraInitialized) {
      this.cameraInitialized = true;
      this.resetCamera(false);
    }
  }

  capturePNG(filename = "nibras-house.png") {
    this.renderer.render(this.scene, this.camera);
    const dataUrl = this.renderer.domElement.toDataURL("image/png");
    const a = document.createElement("a");
    a.href = dataUrl;
    a.download = filename;
    a.click();
  }

  exportGLB(filename = "nibras-house.glb") {
    return new Promise((resolve, reject) => {
      const exporter = new GLTFExporter();
      exporter.parse(
        this.houseRoot,
        (result) => {
          const blob = new Blob([result], { type: "model/gltf-binary" });
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = filename;
          a.click();
          setTimeout(() => URL.revokeObjectURL(url), 4000);
          resolve();
        },
        (err) => reject(err),
        { binary: true },
      );
    });
  }

  dispose() {
    this.disposed = true;
    cancelAnimationFrame(this.rafId);
    this.resizeObserver.disconnect();
    this.controls.dispose();
    disposeGroup(this.houseRoot);
    this.envRT.dispose();
    this.renderer.dispose();
  }
}
