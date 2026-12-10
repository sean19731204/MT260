/* 文湖線模型車：程式產生的材質貼圖（不需要外部圖檔，file:// 也能用）。
 * 用法：window.WenhuTextures.apply(THREE, gltfScene) → 回傳 {setEnabled(bool)}
 * 依 glTF 材質名稱套用：
 *   - 細節貼圖（灰階）：乘上原本顏色，保留原配色，只增加質感與凹凸
 *   - 畫面貼圖：顯示器、目的地看板、海報顯示器的內容
 * 模型本身沒有 UV，這裡依表面法線做方塊投影（以公尺為單位，貼圖依 tile 尺寸重複）。
 */
(function () {
  'use strict';

  // ---------- 亂數與畫布工具 ----------
  function rng(seed) {
    let s = seed >>> 0;
    return function () { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  }
  function canvas(w, h) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; return c;
  }
  // 可平鋪的值雜訊（多層疊加）
  function fbm(size, octaves, seed) {
    const out = new Float32Array(size * size);
    let amp = 1, total = 0;
    for (let o = 0; o < octaves; o++) {
      const cells = 4 << o, r = rng(seed + o * 101), g = new Float32Array(cells * cells);
      for (let i = 0; i < g.length; i++) g[i] = r();
      for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
        const fx = x / size * cells, fy = y / size * cells;
        const x0 = Math.floor(fx), y0 = Math.floor(fy), tx = fx - x0, ty = fy - y0;
        const sx = tx * tx * (3 - 2 * tx), sy = ty * ty * (3 - 2 * ty);
        const a = g[(y0 % cells) * cells + x0 % cells], b = g[(y0 % cells) * cells + (x0 + 1) % cells];
        const c = g[((y0 + 1) % cells) * cells + x0 % cells], d = g[((y0 + 1) % cells) * cells + (x0 + 1) % cells];
        out[y * size + x] += amp * ((a * (1 - sx) + b * sx) * (1 - sy) + (c * (1 - sx) + d * sx) * sy);
      }
      total += amp; amp *= 0.5;
    }
    for (let i = 0; i < out.length; i++) out[i] /= total;
    return out;
  }
  function grayCanvas(size, fn) {
    const c = canvas(size, size), ctx = c.getContext('2d'), img = ctx.createImageData(size, size);
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      const v = Math.max(0, Math.min(255, Math.round(fn(x, y) * 255))), i = (y * size + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0); return c;
  }

  // ---------- 細節貼圖（灰階，乘上原色） ----------
  const S = 512;
  const GEN = {
    // 烤漆：極細的橘皮紋
    paint() { const n = fbm(S, 6, 11); return grayCanvas(S, (x, y) => 0.95 + 0.05 * n[y * S + x]); },
    // 金屬烤漆細微亮片（高頻隨機點，作為凹凸貼圖產生閃點）
    flake() { const r = rng(91); return grayCanvas(S, () => { const v = r(); return v > 0.93 ? 1 : 0.55 + 0.25 * v; }); },
    // 橡膠防滑紋：菱形凸點顆粒（欄杆包覆）
    grip() {
      const cell = 16, n = fbm(S, 4, 57);
      return grayCanvas(S, (x, y) => {
        const u = ((x + y) % cell) / cell - 0.5, v = ((x - y + S * 4) % cell) / cell - 0.5;
        const d = Math.abs(u) + Math.abs(v);                // 菱形距離
        return (d < 0.32 ? 1 : 0.8) * (0.94 + 0.06 * n[y * S + x]);
      });
    },
    // 黑色窗帶、面罩：細微光澤變化
    gloss() { const n = fbm(S, 5, 23); return grayCanvas(S, (x, y) => 0.9 + 0.1 * n[y * S + x]); },
    // 不鏽鋼髮絲紋（沿 u 方向的細線）
    brushed() {
      const r = rng(7), rows = new Float32Array(S);
      for (let y = 0; y < S; y++) rows[y] = r();
      const n = fbm(S, 3, 31);
      return grayCanvas(S, (x, y) => 0.78 + 0.14 * rows[y] + 0.08 * n[y * S + x]);
    },
    // 車頂、空調罩：霧面金屬帶少許髒污
    metal() { const n = fbm(S, 6, 41); return grayCanvas(S, (x, y) => 0.82 + 0.18 * n[y * S + x]); },
    // 車底設備：深色金屬，油污斑塊
    grime() { const n = fbm(S, 6, 53); return grayCanvas(S, (x, y) => 0.6 + 0.4 * Math.pow(n[y * S + x], 1.5)); },
    // 混凝土：斑駁＋氣孔
    concrete() {
      const n = fbm(S, 7, 61), r = rng(62), pits = new Uint8Array(S * S);
      for (let i = 0; i < 2600; i++) pits[Math.floor(r() * S * S)] = 1;
      return grayCanvas(S, (x, y) => (pits[y * S + x] ? 0.45 : 0.72 + 0.28 * n[y * S + x]));
    },
    // 防滑地板：灰色橡膠底＋白、黑顆粒
    floor() {
      const c = canvas(S, S), ctx = c.getContext('2d'), r = rng(71), n = fbm(S, 4, 72);
      const img = ctx.createImageData(S, S);
      for (let i = 0; i < S * S; i++) {
        const v = Math.round(255 * (0.86 + 0.08 * n[i]));
        img.data[i * 4] = img.data[i * 4 + 1] = img.data[i * 4 + 2] = v; img.data[i * 4 + 3] = 255;
      }
      ctx.putImageData(img, 0, 0);
      for (let i = 0; i < 9000; i++) {
        const t = r();
        ctx.fillStyle = t < 0.55 ? 'rgba(255,255,255,0.9)' : t < 0.85 ? 'rgba(40,44,48,0.85)' : 'rgba(140,150,160,0.9)';
        const s = 1 + r() * 2.2;
        ctx.fillRect(r() * S, r() * S, s, s);
      }
      return c;
    },
    // 座椅：玻璃纖維的細微紋理
    seat() { const n = fbm(S, 6, 81); return grayCanvas(S, (x, y) => 0.9 + 0.1 * n[y * S + x]); },
    // 室內壁板：美耐板細紋
    panel() {
      const n = fbm(S, 5, 91), r = rng(92), rows = new Float32Array(S);
      for (let y = 0; y < S; y++) rows[y] = r();
      return grayCanvas(S, (x, y) => 0.95 + 0.03 * n[y * S + x] + 0.02 * rows[y]);
    },
    // 輪胎：橡膠顆粒＋胎紋溝槽
    tire() {
      const n = fbm(S, 6, 101);
      return grayCanvas(S, (x, y) => {
        const groove = (y % 64) < 10 ? 0.35 : 1;
        return groove * (0.7 + 0.3 * n[y * S + x]);
      });
    },
    // 軌道步道：防滑格柵
    grating() {
      const n = fbm(S, 4, 111);
      return grayCanvas(S, (x, y) => ((x % 32) < 4 || (y % 32) < 4 ? 0.55 : 0.85 + 0.15 * n[y * S + x]));
    },
  };

  // ---------- 畫面貼圖（顯示器內容） ----------
  const FONT = '"Noto Sans TC","Microsoft JhengHei",system-ui,sans-serif';
  function ledSign(w, h, lines, color) {
    const c = canvas(w, h), ctx = c.getContext('2d');
    ctx.fillStyle = '#0a0a0a'; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = color; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    lines.forEach(([txt, size, yy]) => { ctx.font = `700 ${size}px ${FONT}`; ctx.fillText(txt, w / 2, yy * h); });
    // LED 點陣網格
    ctx.fillStyle = 'rgba(0,0,0,0.45)';
    for (let x = 0; x < w; x += 4) ctx.fillRect(x, 0, 1, h);
    for (let y = 0; y < h; y += 4) ctx.fillRect(0, y, w, 1);
    return c;
  }
  const SCREEN = {
    // 車內到站顯示器（1250×193，橫長）
    pis() {
      const c = canvas(1024, 160), ctx = c.getContext('2d');
      ctx.fillStyle = '#060606'; ctx.fillRect(0, 0, 1024, 160);
      ctx.fillStyle = '#b07a2a'; ctx.fillRect(0, 0, 150, 160);
      ctx.fillStyle = '#fff'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.font = `700 40px ${FONT}`; ctx.fillText('文湖線', 75, 62);
      ctx.font = `500 22px ${FONT}`; ctx.fillText('BR', 75, 108);
      ctx.textAlign = 'left'; ctx.fillStyle = '#ffb02e';
      ctx.font = `700 58px ${FONT}`; ctx.fillText('下一站　大直', 185, 62);
      ctx.font = `500 32px ${FONT}`; ctx.fillStyle = '#ffd27a'; ctx.fillText('Next Station: Dazhi', 190, 122);
      ctx.fillStyle = 'rgba(0,0,0,0.35)';
      for (let x = 150; x < 1024; x += 4) ctx.fillRect(x, 0, 1, 160);
      return c;
    },
    // 車頭目的地看板
    dest() { return ledSign(1024, 160, [['動物園　Taipei Zoo', 76, 0.52]], '#ffa726'); },
    // 海報顯示器（301×512，直式）
    poster() {
      // 未來車展示數位海報（粉紫漸層＋光點）
      const c = canvas(300, 512), ctx = c.getContext('2d');
      const g = ctx.createLinearGradient(0, 0, 300, 512);
      g.addColorStop(0, '#f05fb4'); g.addColorStop(0.5, '#c86ad8'); g.addColorStop(1, '#7fd0f0');
      ctx.fillStyle = g; ctx.fillRect(0, 0, 300, 512);
      let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
      for (let i = 0; i < 70; i++) {
        const r = 4 + rnd() * 22;
        ctx.fillStyle = `hsla(${180 + rnd() * 160},90%,${65 + rnd() * 25}%,${0.25 + rnd() * 0.45})`;
        ctx.beginPath(); ctx.arc(rnd() * 300, rnd() * 512, r, 0, 7); ctx.fill();
      }
      ctx.fillStyle = '#fff'; ctx.textAlign = 'left';
      ctx.shadowColor = 'rgba(80,0,80,0.6)'; ctx.shadowBlur = 8;
      ctx.font = `900 64px ${FONT}`; ctx.fillText('未來', 34, 170);
      ctx.fillText('車已到', 80, 260);
      ctx.shadowBlur = 0;
      ctx.font = `500 18px ${FONT}`; ctx.fillText('2026 未來車展示', 80, 300);
      ctx.fillStyle = 'rgba(255,255,255,0.85)'; ctx.fillRect(34, 330, 232, 3);
      return c;
    },
  };

  // 材質名稱 → 設定。tile：貼圖重複一次的實際尺寸（公尺）；bump：凹凸強度
  const DETAIL = {
    // 藍色腰帶（車頭 V 形與車身側面）：金屬藍烤漆＋亮片＋透明亮光漆
    blue_stripe: { gen: 'paint', tile: 1.2, bump: 0.2, rough: 0.24,
                   phys: { metalness: 0.7, clearcoat: 1.0, clearcoatRoughness: 0.04 },
                   flake: { tile: 0.18, bump: 0.3 } },
    // 白色金屬烤漆：金屬底漆＋亮片＋透明亮光漆（clearcoat）
    white_paint: { gen: 'paint', tile: 1.2, bump: 0.25, rough: 0.3, color: 0xf6f8fb,
                   phys: { metalness: 0.32, clearcoat: 1.0, clearcoatRoughness: 0.04 },
                   flake: { tile: 0.18, bump: 0.35 } },
    black_band: { gen: 'gloss', tile: 1.5, bump: 0.2 },
    roof: { gen: 'metal', tile: 1.0, bump: 0.8, rough: 0.6 },
    door: { gen: 'brushed', tile: 0.8, bump: 0.3 },
    win_frame: { gen: 'brushed', tile: 0.6, bump: 0.2 },
    steel: { gen: 'brushed', tile: 0.5, bump: 0.3 },
    int_pole: { gen: 'grip', tile: 0.08, bump: 1.2, rough: 0.82 },        // RAL 1018 鋅黃橡膠防滑包覆
    int_steel_trim: { gen: 'brushed', tile: 0.3, bump: 0.2, rough: 0.25 },
    int_sill: { gen: 'brushed', tile: 0.4, bump: 0.3 },
    coupler_metal: { gen: 'grime', tile: 0.5, bump: 0.8 },
    underframe: { gen: 'grime', tile: 1.0, bump: 0.8 },
    bogie_frame: { gen: 'grime', tile: 0.8, bump: 0.8 },
    chassis_skirt: { gen: 'grime', tile: 1.2, bump: 0.5 },
    power_cover: { gen: 'grime', tile: 1.0, bump: 0.5 },
    wheel_rim: { gen: 'metal', tile: 0.4, bump: 0.5 },
    tire: { gen: 'tire', tile: 0.6, bump: 2.0, rough: 0.95 },
    concrete: { gen: 'concrete', tile: 2.0, bump: 1.5, rough: 0.95 },
    track_way: { gen: 'concrete', tile: 1.6, bump: 1.2, rough: 0.9 },
    rail_clamp: { gen: 'grime', tile: 0.4, bump: 0.6 },
    int_floor: { gen: 'floor', tile: 0.6, bump: 0.6, rough: 0.85, color: 0x9aa1a8 },
    int_wall: { gen: 'panel', tile: 1.0, bump: 0.15 },
    int_seat: { gen: 'seat', tile: 0.5, bump: 0.3, rough: 0.35 },
    int_seat_priority: { gen: 'seat', tile: 0.5, bump: 0.3, rough: 0.35 },
    int_seat_base: { gen: 'brushed', tile: 0.5, bump: 0.2 },
    int_ext_box: { gen: 'brushed', tile: 0.3, bump: 0.2 },
    int_disp_frame: { gen: 'brushed', tile: 0.4, bump: 0.2 },
    int_pis_frame: { gen: 'panel', tile: 0.6, bump: 0.15 },
    int_door_panel: { gen: 'brushed', tile: 0.6, bump: 0.25 },
    int_door_board: { gen: 'gloss', tile: 1.2, bump: 0.1 },
    int_ac: { gen: 'panel', tile: 0.5, bump: 0.15 },
    int_alarm: { gen: 'gloss', tile: 0.3, bump: 0.1 },
  };
  // 畫面：hint 為畫面朝向（glTF 座標，Y 向上；車頭朝 -X）。'center' 表示朝向車廂中線
  const SCREENS = {
    int_pis_screen: { gen: 'pis', hint: 'center' },
    int_poster_screen: { gen: 'poster', hint: 'center' },
    dest_display: { gen: 'dest', hint: [-1, 0, 0] },
  };

  // ---------- UV 投影 ----------
  function boxUV(THREE, geo, tile) {
    const p = geo.attributes.position, n = geo.attributes.normal;
    if (!n) geo.computeVertexNormals();
    const nn = geo.attributes.normal, uv = new Float32Array(p.count * 2), k = 1 / tile;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const ax = Math.abs(nn.getX(i)), ay = Math.abs(nn.getY(i)), az = Math.abs(nn.getZ(i));
      let u, v;
      if (ax >= ay && ax >= az) { u = z; v = y; }       // 朝車頭／車尾的面
      else if (az >= ay) { u = x; v = y; }               // 車側面（沿車長方向）
      else { u = x; v = z; }                             // 頂面、地板
      uv[i * 2] = u * k; uv[i * 2 + 1] = v * k;
    }
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  }
  // 平面投影：讓畫面文字從正面看是正的（不鏡像）
  function planarUV(THREE, geo, hintDir) {
    const p = geo.attributes.position, idx = geo.index;
    const tri = idx ? idx.count / 3 : p.count / 3;
    const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
    const face = [];
    const e1 = new THREE.Vector3(), e2 = new THREE.Vector3(), fn = new THREE.Vector3(), acc = new THREE.Vector3();
    for (let t = 0; t < tri; t++) {
      const i0 = idx ? idx.getX(t * 3) : t * 3, i1 = idx ? idx.getX(t * 3 + 1) : t * 3 + 1, i2 = idx ? idx.getX(t * 3 + 2) : t * 3 + 2;
      a.fromBufferAttribute(p, i0); b.fromBufferAttribute(p, i1); c.fromBufferAttribute(p, i2);
      fn.crossVectors(e1.subVectors(b, a), e2.subVectors(c, a));   // 長度 = 2 × 面積
      if (fn.lengthSq() === 0) continue;
      if (fn.clone().normalize().dot(hintDir) > 0.3) { acc.add(fn); face.push(i0, i1, i2); }
    }
    const nrm = acc.lengthSq() > 0 ? acc.normalize() : hintDir.clone();
    const up0 = new THREE.Vector3(0, 1, 0);
    const right = new THREE.Vector3().crossVectors(nrm.clone().negate(), up0);
    if (right.lengthSq() < 1e-6) right.set(1, 0, 0);
    right.normalize();
    const up = new THREE.Vector3().crossVectors(nrm, right).normalize();
    let u0 = Infinity, u1 = -Infinity, v0 = Infinity, v1 = -Infinity;
    const us = new Float32Array(p.count), vs = new Float32Array(p.count), q = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) {
      q.fromBufferAttribute(p, i); us[i] = q.dot(right); vs[i] = q.dot(up);
    }
    // 只以「朝外的螢幕面」頂點決定範圍，避免背板、側邊把畫面擠偏
    for (const i of (face.length ? face : us.keys())) {
      u0 = Math.min(u0, us[i]); u1 = Math.max(u1, us[i]); v0 = Math.min(v0, vs[i]); v1 = Math.max(v1, vs[i]);
    }
    const uv = new Float32Array(p.count * 2);
    for (let i = 0; i < p.count; i++) { uv[i * 2] = (us[i] - u0) / (u1 - u0 || 1); uv[i * 2 + 1] = (vs[i] - v0) / (v1 - v0 || 1); }
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  }

  function apply(THREE, root) {
    const texCache = {}, matCache = new Map(), swaps = [];
    function tex(kind, name, repeat) {
      const key = kind + ':' + name;
      if (!texCache[key]) {
        const c = (kind === 'd' ? GEN : SCREEN)[name]();
        const t = new THREE.CanvasTexture(c);
        t.wrapS = t.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
        t.anisotropy = 8; t.colorSpace = THREE.SRGBColorSpace;
        texCache[key] = t;
      }
      return texCache[key];
    }
    function bumpTex(name) {
      const key = 'b:' + name;
      if (!texCache[key]) { const t = tex('d', name, true).clone(); t.colorSpace = THREE.NoColorSpace; t.needsUpdate = true; texCache[key] = t; }
      return texCache[key];
    }
    root.updateMatrixWorld(true);
    root.traverse(o => {
      if (!o.isMesh || !o.material) return;
      const m0 = o.material, name = m0.name, d = DETAIL[name], s = SCREENS[name];
      if (!d && !s) return;
      o.geometry = o.geometry.clone();
      if (d) boxUV(THREE, o.geometry, d.tile);
      else {
        let hint;
        if (s.hint === 'center') {
          const ctr = new THREE.Box3().setFromObject(o).getCenter(new THREE.Vector3());
          hint = new THREE.Vector3(0, -0.2, ctr.z > 0 ? -1 : 1).normalize();
        } else hint = new THREE.Vector3(...s.hint);
        planarUV(THREE, o.geometry, hint);
      }
      let m1 = matCache.get(m0);
      if (!m1) {
        m1 = m0.clone();
        if (d && d.phys) {
          // 轉成物理材質以支援透明亮光漆
          const p = new THREE.MeshPhysicalMaterial({ name: m0.name, color: m0.color.clone(),
            metalness: d.phys.metalness, roughness: m0.roughness,
            clearcoat: d.phys.clearcoat, clearcoatRoughness: d.phys.clearcoatRoughness,
            emissive: m0.emissive ? m0.emissive.clone() : undefined, emissiveIntensity: m0.emissiveIntensity,
            envMapIntensity: 1.3 });
          m1.dispose(); m1 = p;
        }
        if (d) {
          m1.map = tex('d', d.gen, true);
          m1.bumpMap = bumpTex(d.gen); m1.bumpScale = d.bump;
          if (d.flake) {
            // 亮片使用較細的重複尺度：另做一份貼圖並調整 repeat
            const ft = bumpTex('flake').clone(); ft.needsUpdate = true;
            ft.repeat.set(d.tile / d.flake.tile, d.tile / d.flake.tile);
            m1.bumpMap = ft; m1.bumpScale = d.flake.bump;
            m1.roughnessMap = ft;
          }
          if (d.rough !== undefined) m1.roughness = d.rough;
          if (d.color !== undefined) m1.color.setHex(d.color);
        } else {
          const t = tex('s', s.gen, false);
          m1.map = t; m1.emissiveMap = t; m1.emissive = new THREE.Color(1, 1, 1);
          m1.emissiveIntensity = 0.9; m1.color.setRGB(0.15, 0.15, 0.15); m1.roughness = 0.4; m1.metalness = 0;
        }
        m1.needsUpdate = true;
        matCache.set(m0, m1);
      }
      swaps.push([o, m0, m1]);
      o.material = m1;
    });
    const halos = addGlow(THREE, root);
    return {
      count: swaps.length,
      setEnabled(on) { swaps.forEach(([o, m0, m1]) => { o.material = on ? m1 : m0; }); halos.forEach(h => { h.visible = on; }); },
    };
  }

  // 晴天天空環境貼圖（取代灰色攝影棚光）：上藍下灰的漸層、太陽與幾朵雲，供玻璃與烤漆反射
  function skyEnvironment(THREE, renderer) {
    const sc = new THREE.Scene();
    const sky = new THREE.Mesh(new THREE.SphereGeometry(50, 48, 24), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `varying vec3 vP;
        void main(){
          float h = vP.y;
          vec3 zen = vec3(0.10,0.32,0.85), hor = vec3(0.80,0.88,0.98), gnd = vec3(0.34,0.36,0.40);
          vec3 c = h > 0.0 ? mix(hor, zen, pow(h, 0.55)) : mix(hor * 0.85, gnd, pow(-h, 0.4));
          gl_FragColor = vec4(c * 1.15, 1.0);
        }`,
    }));
    sc.add(sky);
    const sun = new THREE.Mesh(new THREE.SphereGeometry(2.2, 16, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(1, 0.96, 0.88).multiplyScalar(30) }));
    sun.position.set(-6, 9, 7).normalize().multiplyScalar(45); sc.add(sun);
    const cloudMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1, 1, 1).multiplyScalar(1.6) });
    [[20, 9, -35, 9], [-28, 7, -30, 7], [35, 12, 18, 8], [-38, 10, 20, 10], [5, 14, 40, 7], [-12, 6, -42, 6]].forEach(([x, y, z, r]) => {
      const c = new THREE.Mesh(new THREE.SphereGeometry(r, 16, 8), cloudMat);
      c.position.set(x, y, z); c.scale.set(1.6, 0.45, 1.0); c.lookAt(0, y, 0); sc.add(c);
    });
    const pm = new THREE.PMREMGenerator(renderer);
    const tex = pm.fromScene(sc, 0.02).texture;
    pm.dispose();
    return tex;
  }

  // 大燈光暈（加法混合的柔光圖片，放在每顆燈的正前方）
  function addGlow(THREE, root) {
    const c = canvas(128, 128), ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.18, 'rgba(235,245,255,0.75)');
    g.addColorStop(0.45, 'rgba(170,205,255,0.22)'); g.addColorStop(1, 'rgba(120,170,255,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, 128, 128);
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
    const mat = new THREE.SpriteMaterial({ map: tex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, toneMapped: false });
    const halos = [];
    root.updateMatrixWorld(true);
    const lamps = [];
    root.traverse(o => { if (o.isMesh && o.material && o.material.name === 'lamp') lamps.push(o); });
    lamps.forEach(o => {
      const b = new THREE.Box3().setFromObject(o), ctr = b.getCenter(new THREE.Vector3());
      const sp = new THREE.Sprite(mat);
      sp.position.set(b.min.x - 0.16, ctr.y, ctr.z);
      sp.scale.set(0.36, 0.36, 1);
      sp.renderOrder = 10;
      root.add(sp); halos.push(sp);
    });
    return halos;
  }

  window.WenhuTextures = { apply, skyEnvironment, addGlow };

})();
