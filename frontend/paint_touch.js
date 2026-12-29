// Runs in the page itself (st.html with JavaScript). Two things: a small splash of thick paint wherever
// the background is clicked or tapped (never while scrolling), and the position of the mouse sent to the running-paint scene, which lets clicks
// through and so cannot see the mouse by itself. window.paintColours is set by each page,
// and window.paintSplash is false where the learner is following a tutorial.
(() => {
  const VERSION = 4;
  if (window.paintTouch === VERSION) return;   // Streamlit runs this again at every update
  window.paintTouch = VERSION;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const scenes = () => document.querySelectorAll('[class*="st-key-drips_"] iframe');

  const tell = (e, down) => scenes().forEach(f => {
    const r = f.getBoundingClientRect();
    f.contentWindow.postMessage({ paint: "mouse", x: e.clientX - r.left, y: e.clientY - r.top, down }, "*");
  });
  if (!still) addEventListener("pointermove", e => tell(e, false), { passive: true });

  // The long drips would hide the choices of the materials panel: they shorten while it is open.
  setInterval(() => {
    const open = !!document.querySelector('.st-key-drop details[open]');
    scenes().forEach(f => f.contentWindow.postMessage({ paint: "short", on: open }, "*"));
  }, 300);

  // ------------------------------------------------------------------ splashes
  if (still) return;
  // Each splash is a set of rounded, tapering strokes melted into one another, lit like the running paint.
  const LIFE = 2800, FADE = 700, W = 400, H = 520, CX = W / 2, CY = 180, MAX = 48;
  const SIZE = .2;   // drawn large, shown small: a splash is about 50 px wide
  const dpr = Math.min(devicePixelRatio || 1, 2), sharp = Math.min(dpr, 1.5);
  const canvas = document.createElement("canvas"), scene = document.createElement("canvas");
  Object.assign(scene, { width: W * sharp, height: H * sharp });
  const gl = scene.getContext("webgl", { alpha: true, premultipliedAlpha: true, antialias: false });
  if (!gl) return;
  const FRAG = `
precision highp float;
uniform float sharp; uniform vec3 colour; uniform vec4 line[${MAX}]; uniform vec2 size[${MAX}];
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float height(vec2 p) {
  float d = 1e3;
  for (int i = 0; i < ${MAX}; i++) {
    float a = size[i].x, b = size[i].y;
    if (a + b <= 0.) continue;
    vec2 v = line[i].zw - line[i].xy, w = p - line[i].xy;
    float t = clamp(dot(w, v) / max(dot(v, v), .001), 0., 1.);
    float e = length(w - v * t) - mix(a, b, t * t * (3. - 2. * t));
    float k = max(0., 9. - abs(d - e)) / 9.;           // neighbours melt together
    d = min(d, e) - k * k * 2.25;
  }
  float q = clamp(-d / 21., 0., 1.);
  return 23. * sqrt(1. - (1. - q) * (1. - q));
}
void main() {
  vec2 p = vec2(gl_FragCoord.x, ${H}. * sharp - gl_FragCoord.y) / sharp;
  float h = height(p);
  if (h <= 0.) { gl_FragColor = vec4(0.); return; }
  float gx = height(p + vec2(1., 0.)) - h, gy = height(p + vec2(0., 1.)) - h;
  vec3 n = normalize(vec3(-gx, -gy, .85)), l = normalize(vec3(-.45, -.75, .8)), v = vec3(0., 0., 1.);
  vec3 base = colour * (.93 + .13 * noise(p * .09));
  float dif = max(0., dot(n, l)), rim = pow(1. - n.z, 3.);
  vec3 hv = normalize(l + v), h2 = normalize(normalize(vec3(.8, -.2, .6)) + v);
  float gloss = pow(max(0., dot(n, hv)), 140.), soft = pow(max(0., dot(n, hv)), 18.), side = pow(max(0., dot(n, h2)), 60.);
  vec3 paint = base * (.5 + .62 * dif) + base * base * .16;
  paint = mix(paint, base * .42, rim * .55) + vec3(1., .98, .94) * (.85 * gloss + .1 * soft + .22 * side);
  float a = smoothstep(0., 4., h);
  gl_FragColor = vec4(min(paint, 1.) * a, a);
}`;
  const part = (type, code) => { const o = gl.createShader(type); gl.shaderSource(o, code); gl.compileShader(o);
    if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(o)); return o; };
  const program = gl.createProgram();
  gl.attachShader(program, part(gl.VERTEX_SHADER, "attribute vec2 a; void main() { gl_Position = vec4(a, 0., 1.); }"));
  gl.attachShader(program, part(gl.FRAGMENT_SHADER, FRAG));
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return;
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const corner = gl.getAttribLocation(program, "a");
  gl.enableVertexAttribArray(corner); gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0);
  gl.viewport(0, 0, scene.width, scene.height);
  const at = Object.fromEntries(["sharp", "colour", "line", "size"].map(n => [n, gl.getUniformLocation(program, n)]));

  canvas.setAttribute("aria-hidden", "true");
  canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:1000000";
  document.body.append(canvas);
  const ctx = canvas.getContext("2d");
  const R = (a, b) => a + Math.random() * (b - a);
  const out = x => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);
  let splashes = [], running = false, lastColour = "";

  function makeSplash(x, y) {
    const pale = c => [1, 3, 5].every(i => parseInt(c.slice(i, i + 2), 16) > 215);   // lost on this background
    const given = window.paintColours || [], strong = given.filter(c => !pale(c));
    const all = strong.length ? strong : ["#2236B0"], others = all.filter(c => c !== lastColour);
    const colour = lastColour = (others.length ? others : all)[Math.floor(Math.random() * (others.length || all.length))];
    const k = 1, lean = R(0, 6.28), count = Math.round(R(8, 11));
    // Paint is thrown harder on one side (lean), never evenly like the rays of a star.
    const force = a => .62 + .55 * Math.pow(.5 + .5 * Math.cos(a - lean), 2);
    const heart = Array.from({ length: 6 }, (_, i) => { const a = i * 1.047 + R(-.3, .3); return { x: Math.cos(a) * R(12, 25) * k, y: Math.sin(a) * R(10, 21) * k, r: R(20, 31) * k }; });
    const arms = Array.from({ length: count }, (_, i) => {
      const a = lean + (i + R(-.42, .42)) / count * 6.28, long = Math.random() < .4;
      return { a, turn: R(-.12, .12), d: (long ? R(80, 145) : R(48, 72)) * k * force(a), root: R(13, 21) * k, thin: R(3.2, 5.6) * k, bead: (long ? R(6, 11) : R(9, 15)) * k };
    });
    const drops = Array.from({ length: Math.round(R(8, 13)) }, () => { const a = Math.random() < .6 ? lean + R(-.8, .8) : R(0, 6.28);
      return { a, d: R(75, 168) * k * force(a), r: (1.8 + Math.pow(Math.random(), 2.2) * 9) * k, stretch: R(0, 9) * k, t: R(0, .1) }; });
    const runs = Array.from({ length: 3 }, (_, i) => ({ x: (i - 1) * 24 * k + R(-6, 6), r: R(6.5, 10.5) * k, l: R(50, 215) * k, v: R(.7, 1.4) }));
    return { x, y, colour: [1, 3, 5].map(i => parseInt(colour.slice(i, i + 2), 16) / 255), k, heart, arms, drops, runs, born: performance.now() };
  }

  const lines = new Float32Array(MAX * 4), sizes = new Float32Array(MAX * 2);
  function render(s, t) {
    const grow = out(t / 170), fly = out(t / 280);
    let n = 0;
    const stroke = (x0, y0, x1, y1, a, b) => { if (n < MAX) { lines.set([CX + x0, CY + y0, CX + x1, CY + y1], n * 4); sizes.set([a, b], n * 2); n++; } };
    sizes.fill(0);
    for (const h of s.heart) stroke(0, 0, h.x * grow, h.y * grow, h.r * grow * .8, h.r * grow);
    for (const a of s.arms) {
      const c = Math.cos(a.a), v = Math.sin(a.a), d = a.d * fly, e = a.a + a.turn, m = d * .56;
      const mx = c * m, my = v * m, ex = Math.cos(e) * d, ey = Math.sin(e) * d;
      stroke(c * 14 * s.k, v * 14 * s.k, mx, my, a.root * grow, a.thin * grow); stroke(mx, my, ex, ey, a.thin * grow, a.bead * grow);
    }
    for (const d of s.drops) {
      const f = out((t / 1000 - d.t) / .32); if (f <= 0) continue;
      const c = Math.cos(d.a), v = Math.sin(d.a), l = d.d * f, r = d.r * Math.min(1, f * 1.5), y = 12 * f * f;
      stroke(c * (l - d.stretch), v * (l - d.stretch) + y, c * l, v * l + y, r * .55, r);
    }
    for (const r of s.runs) {                                        // then gravity: the paint runs down
      const l = r.l * (1 - Math.exp(-Math.max(0, t - 190) / 1000 * r.v * 1.6)), y = 20 * s.k;
      stroke(r.x, y, r.x, y + l * .6, r.r * 1.7 * grow, r.r * .72 * grow); stroke(r.x, y + l * .6, r.x, y + l, r.r * .72 * grow, r.r * 1.25 * grow);
    }
    gl.uniform1f(at.sharp, sharp); gl.uniform3fv(at.colour, s.colour); gl.uniform4fv(at.line, lines); gl.uniform2fv(at.size, sizes);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  function frame(now) {
    if (canvas.width !== Math.round(innerWidth * dpr) || canvas.height !== Math.round(innerHeight * dpr)) { canvas.width = Math.round(innerWidth * dpr); canvas.height = Math.round(innerHeight * dpr); }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, innerWidth, innerHeight);
    splashes = splashes.filter(s => now - s.born < LIFE);
    for (const s of splashes) {
      const t = Math.max(0, now - s.born);
      render(s, t);
      ctx.globalAlpha = Math.min(1, (LIFE - t) / FADE);
      ctx.shadowColor = "rgba(23,25,58,.35)"; ctx.shadowOffsetX = dpr; ctx.shadowOffsetY = 2 * dpr; ctx.shadowBlur = 3 * dpr; ctx.imageSmoothingQuality = "high";
      ctx.drawImage(scene, s.x - CX * SIZE, s.y - CY * SIZE, W * SIZE, H * SIZE);
      ctx.shadowColor = "transparent"; ctx.globalAlpha = 1;
    }
    running = splashes.length > 0;
    if (running) requestAnimationFrame(frame);
  }

  // Only the bare background splashes: never a control, a card, a picture, the side panel or a word.
  const BUSY = 'button, a, input, textarea, select, summary, label, img, svg, iframe, video, [role], [tabindex="0"], [data-testid="stFileUploader"], '
    + '[data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stImage"], [data-baseweb], .card, .st-key-drop, .st-key-canvas, [class*="st-key-plan_"], .l-mix, .l-demo';
  function onBackground(e) {
    const el = e.target;
    if (!(el instanceof Element)) return true;
    for (let n = el; n && !n.matches('.stApp, .stMain, body'); n = n.parentElement) if (n.matches(BUSY)) return false;
    for (const node of el.childNodes) {
      if (node.nodeType !== 3 || !node.data.trim()) continue;
      const range = document.createRange(); range.selectNodeContents(node);
      for (const b of range.getClientRects()) if (e.clientX > b.left - 6 && e.clientX < b.right + 6 && e.clientY > b.top && e.clientY < b.bottom) return false;
    }
    return true;
  }

  // A real click or tap: short, in place, one finger, and the page is not scrolling.
  let press = null, scrolled = -1e9;
  const quiet = { capture: true, passive: true };
  addEventListener("scroll", () => { press = null; scrolled = performance.now(); }, quiet);
  addEventListener("pointercancel", () => { press = null; }, quiet);   // the finger started a scroll or a zoom
  addEventListener("pointerdown", e => {
    const now = performance.now();              // a finger that stops a moving page is not a tap either
    press = e.isPrimary && !e.button && now - scrolled > 200 ? { x: e.clientX, y: e.clientY, at: now } : null;
  }, quiet);
  addEventListener("pointerup", e => {
    const p = press; press = null;
    if (!p || !e.isPrimary || performance.now() - p.at > 500 || Math.hypot(e.clientX - p.x, e.clientY - p.y) > 8) return;
    tell(e, true);
    if (window.paintSplash === false || !onBackground(e)) return;
    splashes.push(makeSplash(e.clientX, e.clientY));
    if (splashes.length > 7) splashes.shift();
    if (!running) { running = true; requestAnimationFrame(frame); }
  }, quiet);
})();
