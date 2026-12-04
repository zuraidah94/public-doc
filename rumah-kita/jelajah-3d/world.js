// World coordinates use X for east, Y for height and Z for south.
export const bounds = { left: -54, right: 54, north: -54, south: 39 };
export const spawn = { x: 0, z: 15 };
export const stops = [
  { id: 'rumah', name: 'Rumah Kita', x: -9, z: 18, action: 'Buat kerja sekolah',
    painting: 'g1-pr.webp', alt: 'Lukisan ruang kerja sekolah Rumah Kita',
    text: 'Buka buku latihan di meja kayu. Satu muka surat siap sebelum keluar berjalan-jalan.' },
  { id: 'kebun', name: 'Kebun Komuniti', x: -29, z: -5, action: 'Siram sayur',
    painting: 'kebun.webp', alt: 'Lukisan kebun Rumah Kita',
    text: 'Mak Cik Salmah menunjukkan batas yang baru ditanam. Kamu membantu menyiram sayur dan mengambil segenggam daun pandan untuk dibawa pulang.' },
  { id: 'sekolah', name: 'Sekolah Harmoni', x: 26, z: 0, action: 'Sapa Cikgu Farah',
    text: 'Cikgu Farah sedang menyusun buku. Dia mengajak kamu singgah ke sudut bacaan dan bercerita tentang kampung.' },
  { id: 'pasar', name: 'Pasar Malam', x: 0, z: -25, action: 'Sembang dengan Pak Din',
    painting: 'g2-pasar.webp', alt: 'Lukisan suasana pasar dari Rumah Kita',
    text: 'Di bawah lampu gerai, Pak Din sedang menjual kuih. Dia berkongsi cerita tentang pasar malam pertama di Taman Harmoni.' },
  { id: 'sungai', name: 'Tebing Sungai', x: 11, z: -48, action: 'Catat suasana sungai',
    text: 'Dari seberang jambatan, kamu nampak bumbung rumah dan cahaya gerai. Kamu melakar pemandangan itu dalam jurnal.' }
];

export function mesh() {
  const data = [];
  const colorCache = new Map();
  function triangle(a, b, c, tint, light = 1) {
    let rgb = colorCache.get(tint);
    if (!rgb) {
      const packed = Number.parseInt(tint, 16);
      rgb = [packed >> 16, (packed >> 8) & 255, packed & 255].map(channel => channel / 255);
      colorCache.set(tint, rgb);
    }
    for (const vertex of [a, b, c]) data.push(...vertex, ...rgb.map(channel => channel * light));
  }
  function quad(a, b, c, d, tint, light) {
    triangle(a, b, c, tint, light);
    triangle(a, c, d, tint, light);
  }
  function box(x, y, z, w, h, d, tint) {
    const a = [x-w/2,y,z-d/2], b = [x+w/2,y,z-d/2], c = [x+w/2,y,z+d/2], e = [x-w/2,y,z+d/2];
    const lift = p => [p[0],p[1]+h,p[2]];
    quad(lift(a),lift(b),lift(c),lift(e),tint,1.05);
    quad(a,b,lift(b),lift(a),tint,.71);
    quad(b,c,lift(c),lift(b),tint,.8);
    quad(c,e,lift(e),lift(c),tint,.92);
    quad(e,a,lift(a),lift(e),tint,.98);
  }
  function round(x, y, z, w, h, d, tint, points = 9, topFraction = .52) {
    for (let i = 0; i < points; i++) {
      const ring = (at, scale, height) => {
        const angle = at * Math.PI * 2 / points;
        return [x+Math.cos(angle)*w*scale, y+height, z+Math.sin(angle)*d*scale];
      };
      const a = ring(i, 1, 0), b = ring(i+1, 1, 0);
      const c = ring(i+1,topFraction,h), e = ring(i,topFraction,h);
      quad(a,b,c,e,tint,.91+.12*Math.sin(i*6.28/points));
      triangle(e,c,[x,y+h,z],tint,1.08);
    }
  }
  function roof(x, y, z, w, h, d, tint) {
    const a = [x-w/2,y,z-d/2], b = [x+w/2,y,z-d/2], c = [x+w/2,y,z+d/2], e = [x-w/2,y,z+d/2];
    const peakA = [x-w/2,y+h,z], peakB = [x+w/2,y+h,z];
    quad(a,b,peakB,peakA,tint,.82);
    quad(e,c,peakB,peakA,tint,1.03);
    triangle(a,e,peakA,tint,.93);
    triangle(b,c,peakB,tint,.75);
  }
  return { data, box, round, roof, triangle };
}

export function buildWorld(model) {
  const { box, round, roof } = model;
  const blockers = [];
  function solid(x,y,z,w,h,d,tint) {
    box(x,y,z,w,h,d,tint);
    blockers.push({ x, z, w, d });
  }
  let seed = 231;
  function random() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  function tree(x,z,size) {
    if (x > bounds.left && x < bounds.right) solid(x,0,z,.38*size,2.2*size,.38*size,'89624a');
    else box(x,0,z,.38*size,2.2*size,.38*size,'89624a');
    for (const [dx,dy,dz,s,c] of [[0,1.7,0,1.5,'567e56'],[-.85,2.2,.15,1.12,'719258'],[.77,2.48,-.38,1.05,'7b9b59'],[0,3.1,.12,.95,'92a662']]) {
      round(x+dx*size,dy*size,z+dz*size,s*size,1.6*size,s*.85*size,c,7,.35);
    }
  }
  function lamp(x,z) {
    box(x,0,z,.13,2.9,.13,'584c42');
    box(x,2.72,z,.35,.32,.35,'ffdd86');
    roof(x,3.04,z,.48,.16,.48,'724f43');
  }
  function wallHouse(x,z,w,d,tint) {
    solid(x,0,z,w,3.1,d,tint);
    roof(x,3.1,z,w+.7,1.6,d+1,'984e40');
    box(x,0,z+d/2+.02,1.08,2.05,.09,'6c5042');
    for (const offset of [-w*.3,w*.3]) {
      box(x+offset,1.36,z+d/2+.035,1.26,1.18,.11,'f8db95');
      box(x+offset,1.47,z+d/2+.11,1,.94,.04,'567c78');
      box(x+offset,1.46,z+d/2+.14,.07,.98,.04,'f8db95');
    }
  }
  function person(x,z,shirt) {
    blockers.push({ x, z, w:.52, d:.45 });
    round(x,.94,z,.37,.62,.24,shirt,9,.85);
    round(x,1.56,z,.24,.37,.22,'bd8059',9,.74);
    round(x,1.83,z,.25,.18,.23,'41342f');
    for (const offset of [-.15,.15]) box(x+offset,0,z,.2,.94,.22,'49465f');
  }

  // The river cuts across the northern edge. Both banks connect at the bridge.
  box(0,-.28,-4,152,.28,133,'91aa71');
  for (const [x,z,width,height,tint] of [[-36,-75,36,11,'799276'],[22,-82,36,13,'7e9a81'],[55,-77,25,8,'73957b'],[-5,-69,19,6,'89a57d']]) {
    round(x,-2,z,width,height,14,tint,10,.44);
  }
  box(0,-.01,-40,145,.035,8,'599893');
  for (let i = 0; i < 62; i++) {
    box(random()*130-65,.029,-43.45+random()*6.9,.45+random()*2,.01,.07,'86b8a9');
  }
  box(9,.07,-40,5,.14,9,'9a7257');
  for (let i = 0; i < 22; i++) box(9,.212,-44.4+i*.42,4.9,.025,.055,'b78c63');
  for (const x of [6.5,11.5]) {
    solid(x,.25,-40,.16,.68,8.6,'75503c');
    for (let i = 0; i < 5; i++) box(x,.15,-44+i*2,.24,1.05,.24,'75503c');
  }

  // Continuous walking routes between familiar HF locations.
  box(0,0,0,6.8,.035,72,'cfb58a');
  box(0,0,3,87,.046,5.5,'c4ac83');
  box(-9,0,13,3.1,.052,19,'d4be92');
  box(4.5,0,-33,12,.053,4.5,'cfb58a');
  box(9,0,-47,4.9,.049,6,'cfb58a');
  for (let i = 0; i < 85; i++) {
    const x = random()*6-3, z = random()*68-34;
    box(x,.04,z,.14+random()*.46,.012,.08+random()*.2,'dac59e');
  }

  // Cutaway family home. The front and walking space inside are open.
  box(-9,.01,20,10,.13,9,'ad7b58');
  for (let i = 0; i < 15; i++) box(-9,.143,15.7+i*.59,9.98,.009,.04,'855e49');
  solid(-9,.13,24.6,10,3.15,.24,'dfb182');
  solid(-14,.13,20,.24,2.55,9,'e7bd89');
  solid(-4,.13,20,.24,.85,9,'d5aa7a');
  roof(-9,3.24,24.6,10.55,.55,1.05,'a3503f');
  box(-10.5,1.55,24.43,2.25,1.25,.07,'f2d7a0');
  box(-10.5,1.68,24.38,1.96,1,.07,'689381');
  solid(-10.8,.15,18,1.7,.81,1,'694f45');
  box(-10.75,.97,18,.62,.037,.46,'f8e8c4');
  box(-10.75,1.01,18,.035,.016,.45,'a17b61');
  solid(-11.1,.15,18.95,.68,.42,.62,'a38359');
  solid(-7,.15,22.5,2,.47,1.1,'a96a58');
  box(-7,.55,22.92,2,.55,.24,'b87961');
  box(-8.2,.15,20,2.6,.025,2.1,'c39955');

  // Kebun, school and market are visible from the roads.
  box(-31,.01,-8,15,.04,15,'afa177');
  for (let row = 0; row < 4; row++) {
    for (const z of [-11,-7]) {
      const x = -36+row*3.3;
      solid(x,.045,z,1.8,.29,2.7,'835e48');
      for (let i = 0; i < 4; i++) round(x,.32,z-1+i*.65,.28,.35,.28,'638650',6,.32);
    }
  }
  person(-30,-5.9,'ae6f81');
  wallHouse(26,-5,15,6,'e3bb84');
  box(26,.01,-.5,12,.045,4,'d8c59d');
  person(26,-1.1,'786b95');
  for (const side of [-1,1]) {
    for (let i = 0; i < 4; i++) {
      const x = side*5.8, z = -17-i*4.5;
      const colors = ['bc6752','65885a','cc9864','667c90'];
      solid(x,0,z,2.6,.9,2.6,'89624c');
      for (const offset of [-1.3,1.3]) box(x+offset,0,z,.12,2.84,.12,'624b41');
      roof(x,2.8,z,3.65,.67,3.55,colors[i]);
      for (let j = 0; j < 4; j++) {
        const tx = x-1.14+j*.76;
        box(tx,2.59,z+1.76,.4,.21,.08,'f6dba0');
        round(tx,.92,z+.63,.25,.18,.25,j%2 ? '8b9f59':'d99558',7,.76);
      }
    }
  }
  person(1.3,-25.8,'c37754');
  for (let i = 0; i < 11; i++) {
    const x = -8+i*1.6;
    round(x,3.15+Math.abs(x)*.052,-23,.11,.16,.11,'ffdd86',6,.8);
    const next = x+1.6;
    if (i<10) model.triangle([x,3.24+Math.abs(x)*.052,-23],[next,3.24+Math.abs(next)*.052,-23],[next,3.28+Math.abs(next)*.052,-23],'625045');
  }

  wallHouse(-21,15,8,6,'cf936f');
  wallHouse(17,21,9,7,'d2a980');
  wallHouse(21,-20,8,6,'c7916c');
  wallHouse(-24,-22,8,6,'c3b480');
  for (const [x,z] of [[-3.8,10],[3.8,11],[-3.8,-9],[3.8,-12],[-9,-24],[9,-24],[14,-33],[4,-48],[14,-47],[35,3],[-37,3]]) lamp(x,z);

  for (let i = 0; i < 150; i++) {
    const x = random()*140-70, z = random()*104-61;
    const border = Math.abs(x)>46 || z>31 || z< -51;
    const grove = (x>31 || x< -39) && Math.abs(z-3)>6;
    if ((border || grove) && Math.abs(z+40)>5 && !(z< -48 && Math.abs(x-9)<5)) tree(x,z,.63+random()*.86);
  }
  for (const [x,z] of [[-17,22],[4,20],[-16,9],[-18,-10],[14,-11],[36,-6],[42,10],[18,-50],[-5,-47],[-15,-34],[27,-32],[-26,26]]) tree(x,z,1.1);
  for (let i = 0; i < 590; i++) {
    const x = random()*110-55, z = random()*91-53;
    if (Math.abs(x)<8 || Math.abs(z-3)<4 || Math.abs(z+40)<6) continue;
    const low = .07+random()*.16;
    model.triangle([x,.021,z],[x+.11,.021,z+.06],[x+.042,low,z+.025],i%9 ? '779760':'ecc180');
  }
  for (const [x,z] of [[-6,13],[4.2,16],[-4,-3],[5,-4],[-12,9],[10,8],[-7,-13],[9,-19],[18,5],[-24,5],[15,-46]]) {
    for (let i=0; i<5; i++) {
      round(x+i*.24,0,z+random()*.65,.34+random()*.18,.3+random()*.28,.34,i%2?'8aa065':'6e905d',7,.45);
    }
    for (let i=0; i<6; i++) {
      round(x+i*.22,.31+random()*.22,z+.21,.07,.08,.07,i%2?'e2bd78':'ce9576',5,.62);
    }
  }
  solid(15,.06,-49,2.4,.55,.6,'a78559');
  return blockers;
}

export function canWalk(x,z,blockers) {
  const radius = .29;
  if (x < bounds.left || x > bounds.right || z < bounds.north || z > bounds.south) return false;
  if (z > -44-radius && z < -36+radius && (x < 6.8 || x > 11.2)) return false;
  return !blockers.some(b => Math.abs(x-b.x)<b.w/2+radius && Math.abs(z-b.z)<b.d/2+radius);
}
