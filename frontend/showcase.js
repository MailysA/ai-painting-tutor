// Landing page: plays the tutorial shown in .l-demo, one step after the other. The visitor can stop it, pick a step or change example.
(() => {
  const demos = [...document.querySelectorAll(".l-demo")], choices = [...document.querySelectorAll(".l-choose button")];
  if (!demos.length || demos[0].dataset.ready) return;
  choices.forEach((b, i) => b.addEventListener("click", () => {
    choices.forEach((x, n) => { x.classList.toggle("on", n === i); x.setAttribute("aria-pressed", n === i); });
    demos.forEach((d, n) => d.classList.toggle("off", n !== i));   // a hidden example is out of sight: it waits
  }));
  demos.forEach(demo => {
  demo.dataset.ready = "1";
  const all = s => [...demo.querySelectorAll(s)];
  const pictures = all(".l-stage img"), texts = all(".l-step"), tabs = all(".l-strip button"), play = demo.querySelector(".l-play");
  let now = 0, playing = !matchMedia("(prefers-reduced-motion: reduce)").matches, seen = false, since = performance.now();
  function show(i) {
    now = i; since = performance.now();
    [pictures, texts].forEach(list => list.forEach((e, n) => e.classList.toggle("on", n === i)));
    tabs.forEach((b, n) => { b.classList.toggle("on", n === i); b.classList.toggle("past", n < i); b.setAttribute("aria-current", n === i ? "step" : "false"); });
    const strip = demo.querySelector(".l-strip"), b = tabs[i];
    strip.scrollTo({ left: b.offsetLeft - strip.clientWidth / 2 + b.clientWidth / 2, behavior: "smooth" });
  }
  function setPlaying(on) { playing = on; since = performance.now(); play.textContent = on ? play.dataset.stop : play.dataset.play; }
  tabs.forEach((b, i) => b.addEventListener("click", () => { setPlaying(false); show(i); }));
  play.addEventListener("click", () => { if (!playing && now === tabs.length - 1) show(0); setPlaying(!playing); });
  new IntersectionObserver(e => { seen = e[0].isIntersecting; since = performance.now(); }, { threshold: .35 }).observe(demo);
  setPlaying(playing);
  const timer = setInterval(() => {
    if (!demo.isConnected) return clearInterval(timer);
    const last = now === tabs.length - 1;
    if (playing && seen && performance.now() - since > (last ? 6000 : 2600)) show(last ? 0 : now + 1);   // longer on the finished canvas
  }, 200);
  });
})();
