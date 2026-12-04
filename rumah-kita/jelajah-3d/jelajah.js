import { canvasRenderer } from './canvas-renderer.js';
import { bounds, spawn, stops, mesh, buildWorld, canWalk } from './world.js';

const find = id => document.getElementById(id);
const canvas = find('world');
const map = find('map');
const panel = find('panel');
const marker = find('marker');
const interactButton = find('interact');
const storageKey = 'rumah-kita-jelajah-3d-v1';
const directionalKeys = new Set(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowLeft','ArrowDown','ArrowRight']);
const keys = new Set();
const heldPointers = new Map();
const player = { ...spawn, heading: 0, pace: 0 };
let yaw = 0;
let nearby;
let visits = new Set();

function readProgress() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey));
    if (!saved) return;
    if (Array.isArray(saved.visits)) visits = new Set(saved.visits.filter(id => stops.some(stop => stop.id === id)));
    if (Number.isFinite(saved.x) && Number.isFinite(saved.z) && canWalk(saved.x, saved.z, blockers)) {
      player.x = saved.x;
      player.z = saved.z;
    }
  } catch {
    // Browsers can block local storage in private or embedded contexts.
  }
}

function saveProgress() {
  try {
    localStorage.setItem(storageKey, JSON.stringify({ x: player.x, z: player.z, visits: [...visits] }));
  } catch {
    // Keep the current play session usable when storage is unavailable.
  }
}

const world = mesh();
const blockers = buildWorld(world);
readProgress();

const sky = [.77,.85,.78];
const vertexSource = `
  attribute vec3 position;
  attribute vec3 tone;
  uniform vec3 origin, eye, right, up, forward;
  uniform vec2 scale, rotation;
  varying highp vec3 surface;
  varying mediump vec3 tint;
  varying mediump float depth;
  void main() {
    vec3 p = origin + vec3(position.x * rotation.x + position.z * rotation.y,
                           position.y, -position.x * rotation.y + position.z * rotation.x);
    vec3 offset = p - eye;
    depth = dot(offset, forward);
    gl_Position = vec4(dot(offset, right) * scale.x, dot(offset, up) * scale.y,
                       depth * 1.00167 - .2402, depth);
    tint = tone;
    surface = p;
  }
`;
const fragmentSource = `
  precision mediump float;
  varying highp vec3 surface;
  varying mediump vec3 tint;
  varying mediump float depth;
  uniform vec3 haze;
  void main() {
    highp vec3 pixel = floor(surface * 17.0);
    highp float grain = fract(sin(dot(pixel, vec3(12.9898, 78.233, 47.11))) * 43758.5453);
    vec3 paint = clamp(tint + (grain - .5) * .055, 0.0, 1.0);
    gl_FragColor = vec4(mix(paint, haze, smoothstep(19.0, 93.0, depth) * .76), 1.0);
  }
`;

function renderer(gl) {
  const program = gl.createProgram();
  for (const [kind, source] of [[gl.VERTEX_SHADER, vertexSource], [gl.FRAGMENT_SHADER, fragmentSource]]) {
    const shader = gl.createShader(kind);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.enable(gl.DEPTH_TEST);
  const pos = gl.getAttribLocation(program, 'position');
  const tone = gl.getAttribLocation(program, 'tone');
  gl.enableVertexAttribArray(pos);
  gl.enableVertexAttribArray(tone);
  const uniforms = Object.fromEntries(['origin','eye','right','up','forward','scale','rotation','haze']
    .map(name => [name, gl.getUniformLocation(program, name)]));
  gl.clearColor(...sky, 1);
  gl.uniform3fv(uniforms.haze, sky);

  function upload(data) {
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    return { buffer, count: data.length / 6 };
  }

  function draw(model, x=0, y=0, z=0, angle=0) {
    gl.uniform3f(uniforms.origin, x, y, z);
    gl.uniform2f(uniforms.rotation, Math.cos(angle), Math.sin(angle));
    gl.bindBuffer(gl.ARRAY_BUFFER, model.buffer);
    gl.vertexAttribPointer(pos, 3, gl.FLOAT, false, 24, 0);
    gl.vertexAttribPointer(tone, 3, gl.FLOAT, false, 24, 12);
    gl.drawArrays(gl.TRIANGLES, 0, model.count);
  }

  function start(camera) {
    gl.viewport(0,0,canvas.width,canvas.height);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    for (const name of ['eye','right','up','forward']) gl.uniform3fv(uniforms[name], camera[name]);
    gl.uniform2fv(uniforms.scale, camera.scale);
  }
  return { upload, draw, start };
}

function avatar(frame) {
  const model = mesh();
  model.round(0,.72,0,.29,.53,.19,'cd7956',10,.89);
  model.round(0,1.22,0,.25,.35,.225,'bd805e',10,.78);
  model.round(0,1.45,.025,.263,.20,.24,'43352e',10,.82);
  model.box(0,1.40,.174,.43,.16,.13,'43352e');
  model.box(0,.82,.197,.24,.28,.1,'e6bb70');
  for (const side of [-1,1]) {
    const step = frame * side * .16;
    model.box(side*.115,.09+Math.max(0,step)*.55,step,.19,.67,.23,'4d5b6a');
    model.box(side*.115,Math.max(0,step)*.55,step-.047,.204,.115,.33,'73523e');
    model.box(side*.327,.72,-step,.142,.38,.145,'cd7956');
    model.box(side*.327,.57,-step,.131,.17,.135,'bd805e');
  }
  return model.data;
}

const viewAngle = .49;
const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
function groundHeight(x,z) {
  if (x>6.5 && x<11.5 && z> -44.5 && z< -35.5) return .235;
  if (x> -14 && x< -4 && z>15.5 && z<24.5) return .15;
  return .053;
}

function cameraFor(playerHeight) {
  const sine = Math.sin(yaw), cosine = Math.cos(yaw);
  const slope = Math.sin(viewAngle), level = Math.cos(viewAngle);
  const forward = [sine*level,-slope,-cosine*level];
  const up = [sine*slope,level,-cosine*slope];
  const right = [cosine,0,sine];
  const ratio = canvas.width / canvas.height;
  const zoom = ratio < .85 ? 9.8 : 8.3;
  const eye = [player.x-forward[0]*zoom,playerHeight + 1.62-forward[1]*zoom,player.z-forward[2]*zoom];
  return { forward, up, right, eye, scale: [1.62/ratio,1.62] };
}

function resize(software) {
  const dpr = Math.min(devicePixelRatio || 1, 1.5);
  const limit = software
    ? Math.min(.9, 980/canvas.clientWidth, 740/canvas.clientHeight)
    : Math.min(dpr, 1600/canvas.clientWidth, 1100/canvas.clientHeight);
  const width = Math.max(1, Math.round(canvas.clientWidth*limit));
  const height = Math.max(1, Math.round(canvas.clientHeight*limit));
  if (width !== canvas.width || height !== canvas.height) {
    canvas.width = width;
    canvas.height = height;
  }
}

function updateMarker(camera, stop, time) {
  const target = [stop.x-camera.eye[0],2.25+Math.sin(time*.003)*.14-camera.eye[1],stop.z-camera.eye[2]];
  const depth = dot(target,camera.forward);
  const x = dot(target,camera.right)*camera.scale[0]/depth;
  const y = dot(target,camera.up)*camera.scale[1]/depth;
  marker.hidden = depth<.12 || Math.abs(x)>.96 || Math.abs(y)>.92;
  if (marker.hidden) return;
  marker.style.left = (50+x*50)+'vw';
  marker.style.top = (1-y)*canvas.clientHeight/2+'px';
}

const ctx = map.getContext('2d');
function drawMap() {
  const x = value => (value-bounds.left)/(bounds.right-bounds.left)*map.width;
  const z = value => (value-bounds.north)/(bounds.south-bounds.north)*map.height;
  function region(x1,z1,x2,z2,color) {
    ctx.fillStyle = color;
    ctx.fillRect(x(x1),z(z1),x(x2)-x(x1),z(z2)-z(z1));
  }
  region(bounds.left,bounds.north,bounds.right,bounds.south,'#6f9066');
  region(bounds.left,-44,bounds.right,-36,'#467e7b');
  region(6.5,-44,11.5,-36,'#bca279');
  region(-3.4,-36,3.4,36,'#bca279');
  region(-43.5,.25,43.5,5.75,'#bca279');
  region(-10.55,3.5,-7.45,22.5,'#bca279');
  region(-1.5,-35.25,10.5,-30.75,'#bca279');
  region(6.55,-50,11.45,-35.6,'#bca279');
  for (const stop of stops) {
    const px = x(stop.x), pz = z(stop.z);
    ctx.fillStyle = visits.has(stop.id) ? '#274e41' : '#ffe3a1';
    ctx.strokeStyle = '#fff2cb';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.arc(px,pz,7,0,Math.PI*2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#fff5da';
    ctx.font = 'bold 15px system-ui';
    ctx.fillText(stop.name.split(' ')[0],px+10,pz+5);
  }
  ctx.save();
  ctx.translate(x(player.x),z(player.z));
  ctx.rotate(player.heading);
  ctx.fillStyle = '#fbf7de';
  ctx.strokeStyle = '#263f35';
  ctx.lineWidth = 2.8;
  ctx.beginPath();
  ctx.moveTo(0,-10);
  ctx.lineTo(7,6);
  ctx.lineTo(0,3);
  ctx.lineTo(-7,6);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.restore();
}

function nearestStop() {
  let closest = stops[0], distance = Infinity;
  for (const stop of stops) {
    const gap = Math.hypot(player.x-stop.x,player.z-stop.z);
    if (gap<distance) {
      distance = gap;
      closest = stop;
    }
  }
  return { closest, distance };
}

function showPanel(title, text, stop) {
  if (panel.open) return;
  keys.clear();
  heldPointers.clear();
  find('panel-title').textContent = title;
  find('panel-text').textContent = text;
  const painting = find('painting');
  painting.hidden = !stop?.painting;
  if (stop?.painting) {
    painting.alt = stop.alt;
    painting.src = '../edisi-lukisan-tangan-hf/img/diorama/'+stop.painting;
  } else {
    painting.removeAttribute('src');
  }
  find('entries').hidden = Boolean(stop);
  panel.showModal();
}

function showJournal() {
  const entries = find('entries');
  entries.replaceChildren();
  for (const stop of stops) {
    const row = document.createElement('li');
    row.textContent = stop.name;
    const status = document.createElement('small');
    status.textContent = visits.has(stop.id) ? 'Sudah dicatat' : 'Belum dicatat';
    row.append(status);
    entries.append(row);
  }
  showPanel('Jurnal Harmoni', visits.size === stops.length
    ? 'Semua lokasi sudah dicatat. Kamu boleh terus berjalan-jalan di Taman Harmoni.'
    : 'Terokai lima lokasi di Taman Harmoni dan cuba aktiviti di setiap tempat. Titik emas pada peta menandakan lokasi yang belum dicatat. Seret pemandangan untuk memutar kamera.');
}

function interact() {
  if (panel.open || !nearby) return;
  const stop = nearby;
  visits.add(stop.id);
  find('count').textContent = visits.size+'/'+stops.length;
  saveProgress();
  showPanel(stop.name, stop.text, stop);
}

function input() {
  addEventListener('keydown', event => {
    if (panel.open || event.altKey || event.ctrlKey || event.metaKey) return;
    if (directionalKeys.has(event.code)) {
      event.preventDefault();
      keys.add(event.code);
    }
    if (event.code === 'KeyE' && !event.repeat) interact();
  });
  addEventListener('keyup', event => keys.delete(event.code));
  function clearInputs() {
    keys.clear();
    heldPointers.clear();
    dragPointer = null;
  }
  addEventListener('blur', clearInputs);
  addEventListener('pagehide', saveProgress);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      clearInputs();
      saveProgress();
    }
  });

  let dragPointer, previousX;
  canvas.addEventListener('pointerdown', event => {
    if (dragPointer != null || event.button!==0) return;
    dragPointer = event.pointerId;
    previousX = event.clientX;
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('pointermove', event => {
    if (dragPointer !== event.pointerId) return;
    yaw -= (event.clientX-previousX)*.008;
    previousX = event.clientX;
  });
  canvas.addEventListener('lostpointercapture', event => {
    if (dragPointer === event.pointerId) dragPointer = null;
  });

  for (const button of document.querySelectorAll('[data-move]')) {
    button.addEventListener('pointerdown', event => {
      if (event.button!==0) return;
      button.setPointerCapture(event.pointerId);
      heldPointers.set(event.pointerId,button.dataset.move);
    });
    button.addEventListener('lostpointercapture', event => heldPointers.delete(event.pointerId));
  }
  find('journal').addEventListener('click', showJournal);
  interactButton.addEventListener('click', interact);
}

function move(dt) {
  const active = code => keys.has(code) || [...heldPointers.values()].includes(code);
  const lateral = Number(active('KeyD') || active('ArrowRight'))-Number(active('KeyA') || active('ArrowLeft'));
  const forward = Number(active('KeyW') || active('ArrowUp'))-Number(active('KeyS') || active('ArrowDown'));
  if (!lateral && !forward) {
    player.pace = 0;
    return;
  }
  const distance = 6.4*dt/Math.hypot(lateral,forward);
  const dx = Math.cos(yaw)*lateral+Math.sin(yaw)*forward;
  const dz = Math.sin(yaw)*lateral-Math.cos(yaw)*forward;
  const x = player.x+dx*distance, z = player.z+dz*distance;
  const oldX = player.x, oldZ = player.z;
  if (canWalk(x,player.z,blockers)) player.x = x;
  if (canWalk(player.x,z,blockers)) player.z = z;
  player.heading = Math.atan2(dx,-dz);
  player.pace = (oldX!==player.x || oldZ!==player.z) ? player.pace+dt : 0;
}

function fail(message) {
  if (message) find('error-text').textContent = message;
  find('error').hidden = false;
  for (const selector of ['.map','.controls','#journal','#marker']) document.querySelector(selector).hidden = true;
}

function start() {
  const gl = canvas.getContext('webgl', { alpha:false, antialias:true });
  const view = gl ? renderer(gl) : canvasRenderer(canvas, sky);
  if (!view) {
    fail('Paparan 3D tidak tersedia pada pelayar ini.');
    return;
  }
  const landscape = view.upload(world.data);
  const poses = [0,-.55,-1,0,1,.55].map(frame => view.upload(avatar(frame)));
  const shadowMesh = mesh();
  shadowMesh.round(0,0,0,.36,.006,.25,'827852',12,1);
  const shadow = view.upload(shadowMesh.data);
  input();
  find('count').textContent = visits.size+'/'+stops.length;
  let previous = performance.now(), mapTime = -Infinity, saveTime = previous;
  let stopped = false;
  canvas.addEventListener('webglcontextlost', event => {
    event.preventDefault();
    stopped = true;
    saveProgress();
    fail('Paparan 3D terhenti. Muat semula halaman untuk menyambung jelajah.');
  });
  function frame(time) {
    if (stopped) return;
    const dt = Math.min(.085,(time-previous)/1000);
    previous = time;
    move(dt);
    const { closest, distance } = nearestStop();
    const candidate = distance<2.45 ? closest : undefined;
    if (candidate!==nearby) {
      nearby = candidate;
      interactButton.hidden = !nearby;
      interactButton.textContent = nearby?.action || '';
    }
    resize(!gl);
    const height = groundHeight(player.x,player.z);
    const camera = cameraFor(height);
    view.start(camera);
    view.draw(landscape);
    view.draw(shadow,player.x,height+.005,player.z);
    view.draw(poses[Math.floor(player.pace*13)%poses.length],player.x,height,player.z,-player.heading);
    view.finish?.();
    updateMarker(camera,nearby || closest,time);
    if (time-mapTime>95) {
      drawMap();
      find('location').textContent = distance < 10 ? closest.name : 'Taman Harmoni';
      mapTime = time;
    }
    if (time-saveTime>4000) {
      saveProgress();
      saveTime = time;
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
try {
  start();
} catch (error) {
  console.error(error);
  fail('Paparan WebGL gagal dimulakan. Muat semula halaman atau cuba pelayar lain.');
}
