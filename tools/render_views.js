// 以 three.js 從固定視角出圖，供驗收比對 refs/。
// 用法：node tools/render_views.js [out/wenhu.glb] [renders/]
// 需要：npm install（package.json 已列出 three、playwright），並執行過 npx playwright install chromium
const {chromium} = require('playwright');
const fs = require('fs'), path = require('path');

const ROOT = path.resolve(__dirname, '..');
const GLB = path.resolve(process.argv[2] || path.join(ROOT, 'out/wenhu.glb'));
const OUT = path.resolve(process.argv[3] || path.join(ROOT, 'renders'));
const THREE_DIR = path.join(ROOT, 'node_modules/three');

// 相機：[位置 x,y,z, 目標 x,y,z]，glTF 座標（公尺、Y 向上），車頭朝 -X
const VIEWS = {
  front34:      {cam: '-8.5,2.4,6.5,1.5,1.2,0'},                                 // 對照 refs/效果圖.jpg
  front:        {cam: '-14,1.4,0,0,1.4,0'},                                      // 對照 refs/車頭外觀圖.jpg 正視
  side:         {cam: '0.5,1.4,-14,0.5,1.4,0'},                                  // 對照 refs/車頭外觀圖.jpg 側視
  full_side:    {cam: '5.8,1.3,-32,5.8,1.3,0'},                                  // 對照 refs/P2_立面圖B.jpg
  top:          {cam: '-0.8,14,0.01,-0.8,0,0'},                                  // 對照車頭外觀圖平面
  logo:         {cam: '-5.5,1.1,0,0,1.05,0'},                                    // 標誌特寫，對照 refs/logo.png
  interior:     {cam: '1.0,1.55,0.0,10.0,1.35,0.0', fov: 65, inside: 1},         // 車廂內部透視，對照 refs/P3–P6
  interior_cut: {cam: '6.5,1.5,-26,6.5,1.45,0', fov: 28, inside: 1, clipz: 1},   // 車廂縱向中剖，對照 refs/P3_立面圖A.jpg
};

const PAGE = `<!DOCTYPE html><html><head><style>html,body{margin:0;background:#dfe9f5}</style>
<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script></head>
<body><script type="module">
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
const p=new URLSearchParams(location.search);
const r=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});r.setSize(1600,1000);document.body.appendChild(r.domElement);
r.toneMapping=THREE.NeutralToneMapping;r.outputColorSpace=THREE.SRGBColorSpace;
const s=new THREE.Scene();s.background=new THREE.Color(0xdfe9f5);
s.environment=new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(),0.04).texture;
s.add(new THREE.HemisphereLight(0xffffff,0x667788,0.9));const d=new THREE.DirectionalLight(0xffffff,1.6);d.position.set(-6,9,7);s.add(d);
if(p.get('inside')==='1'){
  for(const lx of [2.0,6.5,11.0]){const pl=new THREE.PointLight(0xffffff,2.2,12);pl.position.set(lx,2.25,0);s.add(pl);}
}
if(p.get('clipz')==='1')r.clippingPlanes=[new THREE.Plane(new THREE.Vector3(0,0,1),0.01)];
const c=new THREE.PerspectiveCamera(Number(p.get('fov')||30),1.6,0.1,300);
const [px,py,pz,tx,ty,tz]=p.get('cam').split(',').map(Number);c.position.set(px,py,pz);c.lookAt(tx,ty,tz);
new GLTFLoader().load('/model.glb',g=>{s.add(g.scene);r.render(s,c);document.title='done';},undefined,e=>{document.title='err '+e;});
</script></body></html>`;

async function launchBrowser() {
  const attempts = [{}, {channel: 'chrome'}, {channel: 'msedge'}];
  let lastErr;
  for (const opts of attempts) {
    try {
      const b = await chromium.launch(opts);
      console.log('browser:', opts.channel || 'playwright-chromium');
      return b;
    } catch (err) {
      lastErr = err;
    }
  }
  throw lastErr;
}

(async () => {
  fs.mkdirSync(OUT, {recursive: true});
  const b = await launchBrowser();
  const pg = await b.newPage({viewport: {width: 1600, height: 1000}});
  await pg.route('http://render.local/**', route => {
    const u = new URL(route.request().url());
    if (u.pathname === '/') return route.fulfill({status: 200, contentType: 'text/html', body: PAGE});
    if (u.pathname === '/model.glb') return route.fulfill({status: 200, contentType: 'model/gltf-binary', body: fs.readFileSync(GLB)});
    if (u.pathname.startsWith('/three/')) {
      const f = path.join(THREE_DIR, u.pathname.slice('/three/'.length));
      return route.fulfill({status: 200, contentType: 'text/javascript', body: fs.readFileSync(f)});
    }
    route.fulfill({status: 404, body: ''});
  });
  for (const [name, cfg] of Object.entries(VIEWS)) {
    const qs = new URLSearchParams({cam: cfg.cam});
    if (cfg.fov) qs.set('fov', String(cfg.fov));
    if (cfg.inside) qs.set('inside', String(cfg.inside));
    if (cfg.clipz) qs.set('clipz', String(cfg.clipz));
    await pg.goto(`http://render.local/?${qs.toString()}`);
    await pg.waitForFunction(() => document.title.length > 0, {timeout: 90000});
    const file = path.join(OUT, `view_${name}.png`);
    await pg.screenshot({path: file});
    console.log(await pg.title(), file);
  }
  await b.close();
})();
