// A page left open costs money. After a while without any gesture, it stops talking to the server: the text and the
// pictures stay readable, and "Resume" loads the page again at the same step. The server closes the line a little later.
(() => {
  window.__resume = "__PLACE__";
  const words = __WORDS__;
  if (window.__pause) { window.__pause.words = words; return; }
  const state = window.__pause = { words, last: Date.now(), paused: false };
  for (const gesture of ["pointerdown", "pointermove", "keydown", "wheel", "touchstart"])
    addEventListener(gesture, () => { state.last = Date.now(); }, { capture: true, passive: true });
  const check = () => {
    if (state.paused || Date.now() - state.last < __IDLE_MS__) return;
    state.paused = true;
    const Silent = function () { const s = new EventTarget(); s.readyState = 0; s.send = s.close = () => {}; return s; };
    window.WebSocket = Object.assign(Silent, { CONNECTING: 0, OPEN: 1, CLOSING: 2, CLOSED: 3 });
    const bar = document.createElement("div");
    bar.id = "pause-bar";
    bar.setAttribute("role", "status");
    bar.style.cssText = "position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:2147483647;display:flex;gap:16px;align-items:center;max-width:calc(100vw - 32px);box-sizing:border-box;background:#17193A;color:#FFFFFF;border-radius:20px;padding:14px 16px 14px 22px;font:500 1rem/1.35 'Instrument Sans',sans-serif;box-shadow:0 18px 40px -12px rgba(16,25,79,.6)";
    const text = document.createElement("span"), button = document.createElement("button");
    text.textContent = state.words.text;
    button.textContent = state.words.button;
    button.style.cssText = "flex:none;border:0;border-radius:999px;background:#FFFFFF;color:#17193A;font:700 1rem 'Instrument Sans',sans-serif;padding:11px 20px;cursor:pointer";
    button.onclick = () => {
      if (window.__resume) document.cookie = `reprise=${window.__resume}; path=/; max-age=60; samesite=lax`;
      location.reload();
    };
    bar.append(text, button);
    document.body.append(bar);
  };
  setInterval(check, Math.min(15000, __IDLE_MS__ / 4));
})();
