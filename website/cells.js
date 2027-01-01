// The stream of blood cells behind the home page. Each cell is the same mesh, drawn once per
// instance; sixteen of them carry an app icon in the dimple and open that app when clicked.
(() => {
  const canvas = document.querySelector('.stream canvas');
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' });
  if (!gl) return;
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const label = document.querySelector('.stream .tag');
  const BACK = [0.043, 0.035, 0.035];
  const COUNT = 150, APPS = CELLS.length, EYE = 9, LENS = 1 / Math.tan(0.3);

  // Outline of a real red cell (Evans and Fung, 1972), spun around its axis.
  const RINGS = 20, SIDES = 40, points = [], index = [];
  const height = r => 0.58 * Math.sqrt(Math.max(0, 1 - r * r)) * (0.207 + 2.003 * r * r - 1.123 * r ** 4);
  const outline = [];
  for (let i = 0; i <= RINGS * 2; i++) {
    const t = i / RINGS * Math.PI / 2, r = Math.sin(t);
    outline.push([i === RINGS * 2 ? 0 : r, i < RINGS ? height(r) : -height(r)]);
  }
  outline.forEach(([r, h], i) => {
    const [r0, h0] = outline[Math.max(0, i - 1)], [r1, h1] = outline[Math.min(outline.length - 1, i + 1)];
    let nr = h0 - h1, nh = r1 - r0;
    if (i === 0) [nr, nh] = [0, 1];
    if (i === outline.length - 1) [nr, nh] = [0, -1];
    const size = Math.hypot(nr, nh);
    for (let j = 0; j <= SIDES; j++) {
      const a = j / SIDES * Math.PI * 2;
      points.push(r * Math.cos(a), r * Math.sin(a), h, nr / size * Math.cos(a), nr / size * Math.sin(a), nh / size);
    }
  });
  for (let i = 0; i < RINGS * 2; i++) for (let j = 0; j < SIDES; j++) {
    const a = i * (SIDES + 1) + j, b = a + SIDES + 1;
    index.push(a, b, a + 1, a + 1, b, b + 1);
  }

  function program(vertex, fragment) {
    const p = gl.createProgram();
    for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, '#version 300 es\nprecision highp float;' + source);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    return { p, at: n => gl.getUniformLocation(p, n) };
  }

  const solid = program(`
    layout(location=0) in vec3 point; layout(location=1) in vec3 normal;
    layout(location=2) in vec4 place; layout(location=3) in vec4 turn; layout(location=4) in vec3 look;
    uniform vec2 lens; uniform float eye;
    out vec3 n, w, q; flat out vec3 kind;
    vec3 spin(vec3 v) { return v + 2. * cross(turn.xyz, cross(turn.xyz, v) + turn.w * v); }
    void main() {
      // Soft bodies: every cell is bent a little differently.
      vec3 p = point; p.z += .10 * sin(p.x * 1.7 + look.y * 6.) * sin(p.y * 1.3 + look.y * 11.);
      q = p; n = spin(normal); w = spin(p) * place.w + place.xyz; kind = look;
      float d = eye - w.z;
      gl_Position = vec4(w.xy * lens, d * 1.01 - .5, d);
    }`, `
    in vec3 n, w, q; flat in vec3 kind; uniform float eye; uniform vec3 back; uniform sampler2D icons; uniform float lit;
    out vec4 color;
    float hash(vec3 p) { p = fract(p * .3183 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
    float noise(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f);
      return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
                 mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z); }
    float box(vec3 r, vec3 dir, vec2 size, float soft) { // a rectangular studio light seen in the reflection
      vec3 s = normalize(cross(dir, vec3(0,1,.01))), t = cross(s, dir); float f = dot(r, dir);
      vec2 a = abs(vec2(dot(r, s), dot(r, t)) / max(f, .001)) - size;
      return f < 0. ? 0. : 1. - smoothstep(0., soft, max(a.x, a.y)); }
    void main() {
      vec3 at = q * 5. + kind.y * 40.; float e = .12;
      vec3 grain = vec3(noise(at + vec3(e,0,0)) - noise(at - vec3(e,0,0)), noise(at + vec3(0,e,0)) - noise(at - vec3(0,e,0)), noise(at + vec3(0,0,e)) - noise(at - vec3(0,0,e)));
      float pore = noise(q * 46. + kind.y * 90.) * .6 + noise(q * 95.) * .4;
      vec3 N = normalize(n - grain * .10 + (pore - .5) * .07), V = normalize(vec3(0,0,eye) - w), R = reflect(-V, N);
      vec3 key = normalize(vec3(-.45, .8, .55)), rim = normalize(vec3(.75, .25, -.6));
      float facing = max(dot(N, V), 0.), edge = pow(1. - facing, 3.);
      float thick = smoothstep(.15, .85, length(q.xy)); // the dimple is thinner and lets more light through
      vec3 flesh = mix(vec3(.43, .010, .018), vec3(.29, .004, .012), thick) * (.82 + .36 * pore);
      float soft = clamp((dot(N, key) + .45) / 1.45, 0., 1.);
      vec3 c = flesh * (.05 + 1.3 * soft * soft);
      c += vec3(.80, .045, .035) * pow(clamp(dot(V, -normalize(rim + N * .35)), 0., 1.), 3.) * .34;  // light through the body
      c += vec3(1., .10, .08) * edge * max(dot(N, rim) + .35, 0.) * .6;
      c *= mix(.16, 1., kind.z); // cells deep in the stream sit in the shadow of the others
      if (kind.x >= 0. && q.z > 0.) {
        vec2 u = vec2(q.x, -q.y) / 1.04 + .5; vec2 d = abs(u - .5) - .36; float shape = length(max(d, 0.)) - .13;
        float on = 1. - smoothstep(-.006, .006, shape);
        vec2 cell = vec2(mod(kind.x, 4.), floor(kind.x / 4.));
        vec3 icon = texture(icons, (cell + clamp(u, .01, .99)) / 4.).rgb; icon *= icon;
        float glow = lit == kind.x ? 1.25 : 1.;
        c = mix(c * (1. - .45 * smoothstep(.07, .0, shape)), icon * (.55 + .7 * soft) * glow, on);
      }
      float fresnel = (.022 + .32 * edge) * mix(.2, 1., kind.z) * (.7 + .6 * pore);
      c += fresnel * (box(R, key, vec2(.34, .12), .42) * 5.5 * vec3(1., .93, .9) + box(R, normalize(vec3(.95, .1, .2)), vec2(.05, .7), .34) * 1.9 * vec3(1., .72, .66));
      float far = clamp((eye - w.z - 8.6) / 11., 0., 1.);
      c = mix(c, vec3(.045, .003, .005), far * .85);
      c = c / (1. + c * .35); c = pow(c, vec3(1. / 2.2));
      c = mix(c, back, smoothstep(.72, 1., far));
      float blur = clamp(abs(1. / (eye - w.z) - 1. / 8.6) * 11. - .12, 0., 1.);
      color = vec4(c, blur);
    }`);

  const lens = program(`void main() { gl_Position = vec4(vec2[3](vec2(-1,-1), vec2(3,-1), vec2(-1,3))[gl_VertexID], 0, 1); }`, `
    uniform sampler2D view; uniform vec2 size; uniform float reach; out vec4 color;
    void main() {
      vec2 uv = gl_FragCoord.xy / size; vec4 here = texture(view, uv); vec3 sum = here.rgb; float total = 1.;
      float turn = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) * 6.283;
      for (int i = 1; i < 64; i++) {
        float r = sqrt(float(i) / 64.) , a = float(i) * 2.39996 + turn;
        vec4 s = texture(view, uv + vec2(cos(a), sin(a)) * r * reach / size);
        float k = smoothstep(r - .12, r + .12, s.a); // a sample only reaches as far as its own blur
        sum += s.rgb * k; total += k;
      }
      color = vec4(sum / total, 1);
    }`);

  const mesh = gl.createVertexArray();
  gl.bindVertexArray(mesh);
  const attribute = (buffer, data, use, list, stride, divisor) => {
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer); gl.bufferData(gl.ARRAY_BUFFER, data, use);
    for (const [slot, size, offset] of list) {
      gl.enableVertexAttribArray(slot); gl.vertexAttribPointer(slot, size, gl.FLOAT, false, stride * 4, offset * 4); gl.vertexAttribDivisor(slot, divisor);
    }
  };
  attribute(gl.createBuffer(), new Float32Array(points), gl.STATIC_DRAW, [[0, 3, 0], [1, 3, 3]], 6, 0);
  const rows = new Float32Array(COUNT * 11), live = gl.createBuffer();
  attribute(live, rows, gl.DYNAMIC_DRAW, [[2, 4, 0], [3, 4, 4], [4, 3, 8]], 11, 1);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(index), gl.STATIC_DRAW);

  const icons = gl.createTexture(), atlas = new Image();
  gl.bindTexture(gl.TEXTURE_2D, icons);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([20, 12, 12, 255]));

  // The vessel: a curve the cells follow, with room around it.
  const wide = [[9.5, 4.4, -13], [6.2, 2.9, -7], [3.5, 1.1, -2.2], [2.5, -.9, -.4], [.4, -2.25, .3], [-3, -2.95, .8], [-7.5, -3.5, 1.8]];
  const tall = [[5.5, -1.1, -13], [3, -1.35, -6], [1.3, -1.7, -2.4], [-.1, -2.1, -1], [-1.5, -2.5, 0], [-3.6, -2.9, 1]];
  let path = wide, room = 1.45, ratio = 1;
  const spline = s => {
    const f = Math.min(Math.max(s, 0), .9999) * (path.length - 1), i = Math.floor(f), t = f - i;
    const a = path[Math.max(0, i - 1)], b = path[i], c = path[i + 1], d = path[Math.min(path.length - 1, i + 2)];
    return [0, 1, 2].map(k => .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t * t * t));
  };
  let track = [], length = 1;
  const unit = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); };
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  function survey() {
    track = []; length = 0;
    for (let i = 0; i <= 200; i++) {
      const p = spline(i / 200);
      if (i) length += Math.hypot(...p.map((x, k) => x - track[i - 1].p[k]));
      track.push({ p, d: length });
    }
    track.forEach((t, i) => {
      const a = track[Math.max(0, i - 1)].p, b = track[Math.min(200, i + 1)].p;
      t.t = unit(b.map((x, k) => x - a[k])); t.u = unit(cross(t.t, [0, 1, 0])); t.v = cross(t.u, t.t);
    });
  }
  const along = d => { // distance to frame, by bisection
    let lo = 0, hi = 200;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; track[m].d > d ? hi = m : lo = m; }
    return [track[lo], track[hi], Math.min(1, Math.max(0, (d - track[lo].d) / (track[hi].d - track[lo].d)))];
  };

  let hot = -1; // app whose cell is under the pointer
  let seed = 7; const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const cells = Array.from({ length: COUNT }, (_, i) => {
    const a = random() * 6.283, r = Math.sqrt(random()), app = i < APPS ? i : -1;
    return { app, d: app < 0 ? random() : .2 + .8 * ((i * 7) % APPS) / APPS, u: Math.cos(a) * r, v: Math.sin(a) * r, size: app < 0 ? .42 + random() * .14 : .6, look: random(),
      axis: unit([random() - .5, random() - .5, random() - .5]), angle: random() * 6.283, rate: (random() - .5) * .5, push: [0, 0], w: [0, 0, 0], shade: 1, reach: i % 11 === 5 ? 1.7 : .55 + .5 * random() };
  });
  const locate = c => {
    const [a, b, f] = along(c.d);
    for (let k = 0; k < 3; k++) c.w[k] = a.p[k] + (b.p[k] - a.p[k]) * f + a.u[k] * c.u + a.v[k] * c.v;
    c.frame = a;
    const lift = (a.u[2] * c.u + a.v[2] * c.v) / room, top = (a.u[1] * c.u + a.v[1] * c.v) / room;
    c.shade = Math.min(1, Math.max(0, .5 + .55 * lift + .4 * top));
    c.w[0] += c.push[0]; c.w[1] += c.push[1];
  };
  function surface(c, k) { // icon cells ride on the side of the stream that faces the reader
    const [a] = along(c.d), g = Math.hypot(a.u[2], a.v[2]) || 1, side = (c.look - .5) * 1.5;
    c.u += ((a.u[2] * Math.cos(side) - a.v[2] * Math.sin(side)) / g * room - c.u) * k;
    c.v += ((a.v[2] * Math.cos(side) + a.u[2] * Math.sin(side)) / g * room - c.v) * k;
  }
  function part() { // keep cells from passing through each other
    for (let i = 0; i < COUNT; i++) for (let j = i + 1; j < COUNT; j++) {
      const a = cells[i], b = cells[j], x = a.w[0] - b.w[0], y = a.w[1] - b.w[1], z = a.w[2] - b.w[2];
      const want = (a.size + b.size) * .86, far = x * x + y * y + z * z;
      if (far > want * want || far < 1e-6) continue;
      const l = Math.sqrt(far), m = (want - l) / l * .12, heavy = a.app < 0 === b.app < 0 ? .5 : a.app < 0 ? .85 : .15;
      for (const [c, k] of [[a, m * heavy * 2], [b, -m * (1 - heavy) * 2]]) {
        if (c.app >= 0 && c.app === hot) continue; // the cell under the pointer holds still
        const { t, u, v } = c.frame;
        c.d += (x * t[0] + y * t[1] + z * t[2]) * k; c.u += (x * u[0] + y * u[1] + z * u[2]) * k; c.v += (x * v[0] + y * v[1] + z * v[2]) * k;
      }
    }
    for (const c of cells) { const r = Math.hypot(c.u, c.v), m = room * (c.app < 0 ? c.reach : 1.02); if (r > m) { c.u *= m / r; c.v *= m / r; } }
  }

  const pointer = { x: 9, y: 9, on: false }; let clock = 0;
  function step(dt) {
    clock += dt;
    const beat = Math.pow(Math.max(0, Math.sin(clock * 2.9)), 6); // a resting pulse, about 55 a minute
    for (const c of cells) {
      const r = Math.hypot(c.u, c.v) / room;
      if (c.app < 0 || c.app !== hot) c.d += dt * (.24 + .3 * beat) * (1.25 - .7 * r * r);
      if (c.d > length) c.d -= length;
      c.angle += c.rate * dt * (1 + beat);
      if (c.app >= 0 && c.app !== hot) surface(c, dt * 1.5);
      locate(c);
      const s = LENS / (EYE - c.w[2]), x = c.w[0] * s / ratio - pointer.x, y = c.w[1] * s - pointer.y, l = Math.hypot(x * ratio, y);
      const force = pointer.on && c.app < 0 ? Math.max(0, .34 - l) * 2.2 / s : 0;
      c.push[0] += (x * ratio / (l || 1) * force - c.push[0]) * Math.min(1, dt * 4);
      c.push[1] += (y / (l || 1) * force - c.push[1]) * Math.min(1, dt * 4);
    }
    part();
  }

  let shot, sharp, size = [0, 0], detail = 1, frozen = false, frames = 0, spent = 0;
  const resting = () => frozen || still.matches;
  function fit() {
    const box = canvas.parentElement.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 1.75) * detail;
    const w = Math.round(box.width * dpr), h = Math.round(box.height * dpr);
    if (!w || (w === size[0] && h === size[1])) return;
    const old = length;
    canvas.width = w; canvas.height = h; size = [w, h]; ratio = w / h;
    path = ratio > 1.15 ? wide.map(p => [p[0] * Math.max(.8, ratio / 1.6), p[1], p[2]]) : tall.map(p => [p[0] * Math.max(.75, ratio / .5), p[1], p[2]]);
    room = ratio > 1.15 ? 1.45 : 1.05;
    survey();
    for (const c of cells) c.d = c.ready ? c.d / old * length : c.d * length;
    if (!cells[0].ready) { cells.forEach(c => { c.ready = true; c.u *= room; c.v *= room; }); for (let i = 0; i < 90; i++) { cells.forEach(c => { if (c.app >= 0) surface(c, .2); locate(c); }); part(); } }
    sharp = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, sharp);
    const samples = Math.min(4, gl.getParameter(gl.MAX_SAMPLES));
    for (const [format, slot] of [[gl.RGBA8, gl.COLOR_ATTACHMENT0], [gl.DEPTH_COMPONENT16, gl.DEPTH_ATTACHMENT]]) {
      const b = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, b);
      gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, format, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, slot, gl.RENDERBUFFER, b);
    }
    shot = { f: gl.createFramebuffer(), t: gl.createTexture() };
    gl.bindTexture(gl.TEXTURE_2D, shot.t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    gl.bindFramebuffer(gl.FRAMEBUFFER, shot.f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, shot.t, 0);
    if (resting()) requestAnimationFrame(draw);
  }

  const turnBy = (axis, angle) => { const s = Math.sin(angle / 2); return [axis[0] * s, axis[1] * s, axis[2] * s, Math.cos(angle / 2)]; };
  function draw() {
    cells.forEach((c, i) => {
      // Cells with an icon only sway, so the icon keeps facing the reader.
      const turn = c.app < 0 ? turnBy(c.axis, c.angle) : turnBy(unit([Math.sin(c.angle * 2 + c.look * 9), Math.cos(c.angle * 2.6 + 2), .25 * Math.sin(c.angle)]), .42);
      rows.set([...c.w, c.size * (c.app >= 0 && c.app === hot ? 1.06 : 1), ...turn, c.app, c.look, c.shade], i * 11);
    });
    gl.bindFramebuffer(gl.FRAMEBUFFER, sharp); gl.viewport(0, 0, ...size);
    gl.clearColor(...BACK, .0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE);
    gl.useProgram(solid.p); gl.bindVertexArray(mesh); gl.bindBuffer(gl.ARRAY_BUFFER, live); gl.bufferSubData(gl.ARRAY_BUFFER, 0, rows);
    gl.uniform2f(solid.at('lens'), LENS / ratio, LENS); gl.uniform1f(solid.at('eye'), EYE); gl.uniform3f(solid.at('back'), ...BACK); gl.uniform1f(solid.at('lit'), hot);
    gl.bindTexture(gl.TEXTURE_2D, icons); gl.drawElementsInstanced(gl.TRIANGLES, index.length, gl.UNSIGNED_SHORT, 0, COUNT);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, sharp); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, shot.f);
    gl.blitFramebuffer(0, 0, ...size, 0, 0, ...size, gl.COLOR_BUFFER_BIT, gl.NEAREST);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
    gl.useProgram(lens.p); gl.bindTexture(gl.TEXTURE_2D, shot.t); gl.uniform2f(lens.at('size'), ...size); gl.uniform1f(lens.at('reach'), size[1] * .03);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    canvas.classList.add('ready');
  }

  function pick() {
    let best = -1, near = -99;
    if (pointer.on) for (const c of cells) if (c.app >= 0) {
      const s = LENS / (EYE - c.w[2]), x = c.w[0] * s / ratio - pointer.x, y = c.w[1] * s - pointer.y;
      if (Math.hypot(x * ratio, y) < c.size * s * .92 && c.w[2] > near && c.w[2] > -5) { near = c.w[2]; best = c.app; }
    }
    if (best !== hot) {
      hot = best; canvas.style.cursor = hot < 0 ? '' : 'pointer'; label.classList.toggle('on', hot >= 0);
      if (hot >= 0) { label.firstElementChild.textContent = CELLS[hot][1]; label.lastElementChild.textContent = CELLS[hot][2]; }
    }
    if (hot >= 0) {
      const c = cells[hot], s = LENS / (EYE - c.w[2]), b = canvas.getBoundingClientRect();
      const x = Math.min(b.width - 110, Math.max(110, (c.w[0] * s / ratio + 1) / 2 * b.width));
      label.style.transform = `translate(${x}px, ${(1 - (c.w[1] + c.size * 1.1) * s) / 2 * b.height}px) translate(-50%, -100%)`;
    }
  }
  const move = e => { const b = canvas.getBoundingClientRect(); pointer.x = (e.clientX - b.left) / b.width * 2 - 1; pointer.y = 1 - (e.clientY - b.top) / b.height * 2; pointer.on = e.target === canvas; if (resting()) { const old = hot; pick(); if (hot !== old) draw(); } };
  addEventListener('pointermove', move, { passive: true });
  document.documentElement.addEventListener('pointerleave', () => pointer.on = false);
  canvas.addEventListener('click', e => { move(e); pick(); if (hot >= 0) location.href = `apps/${CELLS[hot][0]}.html`; });

  let seen = true, last = 0, running = false;
  function frame(now) {
    running = seen && !document.hidden && !resting();
    if (!running) return;
    // Slow graphics get a smaller picture first, and a still one if that is not enough.
    spent += now - last;
    if (++frames === 10) {
      if (spent > 450 && detail === 1) { detail = .6; fit(); } else if (spent > 700) { frozen = true; running = false; detail = 1; fit(); return; }
      frames = spent = 0;
    }
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    step(dt); pick(); draw(); requestAnimationFrame(frame);
  }
  const wake = () => { if (!running && !resting()) { frames = spent = 0; last = performance.now(); running = true; requestAnimationFrame(frame); } };
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; if (seen) wake(); }).observe(canvas);
  document.addEventListener('visibilitychange', wake);
  still.addEventListener('change', () => still.matches ? draw() : wake());
  new ResizeObserver(fit).observe(canvas.parentElement);
  atlas.onload = () => {
    gl.bindTexture(gl.TEXTURE_2D, icons); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, atlas);
    gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    if (still.matches && shot) draw();
  };
  atlas.src = ATLAS;
  fit(); if (still.matches) { step(0); draw(); } else wake();
})();
