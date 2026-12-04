// CPU projection for browsers that cannot create a WebGL context.
export function canvasRenderer(canvas, sky) {
  const ctx = canvas.getContext('2d', { alpha: false });
  if (!ctx) return null;
  const background = rgb(sky);
  const near = .15;
  let camera, width, height, layers, prior;
  let calls = [];

  function rgb(color) {
    return 'rgb(' + color.map(c => Math.max(0, Math.min(255, Math.round(c * 255)))).join(',') + ')';
  }

  function upload(data) {
    const triangles = [];
    for (let i = 0; i < data.length; i += 18) {
      const points = [data.slice(i,i+3),data.slice(i+6,i+9),data.slice(i+12,i+15)];
      const color = data.slice(i+3,i+6);
      triangles.push({ points, color, flat: points[0][1] === points[1][1] && points[1][1] === points[2][1] });
    }
    return triangles;
  }

  function start(next) {
    camera = next;
    width = canvas.width;
    height = canvas.height;
    calls = [];
  }

  function draw(model, x = 0, y = 0, z = 0, angle = 0) {
    calls.push({ model, x, y, z, angle });
  }

  function clip(points) {
    const result = [];
    for (let i=0; i<points.length; i++) {
      const a = points[i], b = points[(i+1)%points.length];
      const aInside = a[2]>=near, bInside = b[2]>=near;
      if (aInside) result.push(a);
      if (aInside!==bInside) {
        const t = (near-a[2])/(b[2]-a[2]);
        result.push([a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,near]);
      }
    }
    return result;
  }

  function finish() {
    const signature = [width,height,...camera.eye,...camera.forward];
    for (const call of calls) signature.push(call.model,call.x,call.y,call.z,call.angle);
    if (prior?.every((value,i) => value===signature[i])) return;
    prior = signature;
    layers = [];
    const { eye, right, up, forward, scale } = camera;
    for (const { model,x,y,z,angle } of calls) {
      const cos = Math.cos(angle), sin = Math.sin(angle);
      for (const { points,color,flat } of model) {
        const view = points.map(([px,py,pz]) => {
          const a = x+px*cos+pz*sin-eye[0];
          const b = y+py-eye[1];
          const c = z-px*sin+pz*cos-eye[2];
          return [
            a*right[0]+b*right[1]+c*right[2],
            a*up[0]+b*up[1]+c*up[2],
            a*forward[0]+b*forward[1]+c*forward[2]
          ];
        });
        if (view.every(p => p[2]<near) || view.every(p => p[2]>95)) continue;
        const clipped = view.every(p => p[2]>=near) ? view : clip(view);
        if (clipped.length<3) continue;
        const screen = clipped.map(p => [(.5+p[0]*scale[0]/p[2]*.5)*width,(.5-p[1]*scale[1]/p[2]*.5)*height]);
        if (screen.every(p=>p[0]<0) || screen.every(p=>p[0]>width) ||
            screen.every(p=>p[1]<0) || screen.every(p=>p[1]>height)) continue;
        const depth = clipped.reduce((sum,p)=>sum+p[2],0)/clipped.length;
        const elevation = points[0][1]+y;
        const order = flat && elevation<.057 ? 1000-elevation*1000 : depth;
        const fog = Math.max(0,Math.min(.73,(depth-20)/105));
        const paint = rgb(color.map((c,i) => c+(sky[i]-c)*fog));
        layers.push({ screen,order,paint });
      }
    }
    layers.sort((a,b)=>b.order-a.order);
    ctx.fillStyle = background;
    ctx.fillRect(0,0,width,height);
    for (const {screen,paint} of layers) {
      ctx.fillStyle = paint;
      ctx.strokeStyle = paint;
      ctx.lineWidth = .65;
      ctx.beginPath();
      ctx.moveTo(...screen[0]);
      for (const point of screen.slice(1)) ctx.lineTo(...point);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
  }

  return { upload,draw,start,finish };
}
