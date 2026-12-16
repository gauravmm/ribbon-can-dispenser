(async function replay() {
  const root = document.querySelector("#replay");
  const get = id => root.querySelector("#" + id);
  const canvas = root.querySelector("canvas");
  const fallback = document.querySelector("#fallback");
  const seek = get("seek"), play = get("play"), trial = get("trial");
  const cans = get("cans"), parts = get("parts");
  let active = true, visible = false, frame, last;
  let playing = !matchMedia("(prefers-reduced-motion: reduce)").matches;
  function useVideo() {
    active = false;
    cancelAnimationFrame(frame);
    root.hidden = true;
    fallback.hidden = false;
    if (document.fullscreenElement === root) document.exitFullscreen();
  }
  canvas.addEventListener("webglcontextlost", useVideo);
  try {
    const viewer = await window.createViewer(canvas);
    // Leave the video alone if someone started it while the model loaded.
    if (!active || fallback.querySelector("video").played.length) return;
    const {duration, segments} = viewer;
    for (const {start, label} of segments) trial.add(new Option(label, start));
    seek.max = duration;
    parts.value = "ghost";
    let time = 0;
    function draw() {
      viewer.render(time, cans.value, parts.value);
      seek.value = time;
      trial.selectedIndex = segments.findLastIndex(s => time >= s.start);
      get("clock").textContent = time.toFixed(1) + " / " + duration.toFixed(1) + "s";
    }
    function tick(now) {
      if (last !== undefined) time = (time + (now - last) * get("speed").value / 1000) % duration;
      last = now;
      draw();
      frame = requestAnimationFrame(tick);
    }
    function schedule() {
      cancelAnimationFrame(frame);
      last = undefined;
      play.textContent = playing ? "Pause" : "Play";
      if (active && visible && playing && !document.hidden) frame = requestAnimationFrame(tick);
    }
    function toggle() {
      playing = !playing;
      schedule();
    }
    play.onclick = toggle;
    canvas.addEventListener("keydown", event => {
      if (event.code === "Space") {
        event.preventDefault();
        if (!event.repeat) toggle();
      }
    });
    seek.oninput = () => {
      playing = false;
      schedule();
      time = seek.valueAsNumber;
      draw();
    };
    trial.onchange = () => {
      time = Number(trial.value);
      schedule();
      draw();
    };
    parts.onchange = cans.onchange = draw;
    get("reset").onclick = () => { viewer.reset(); draw(); };
    const expand = get("expand");
    expand.hidden = !document.fullscreenEnabled;
    expand.onclick = () => document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen();
    document.addEventListener("fullscreenchange", () => {
      expand.textContent = document.fullscreenElement ? "Exit fullscreen" : "Fullscreen";
    });
    fallback.hidden = true;
    root.hidden = false;
    draw();
    schedule();
    document.addEventListener("visibilitychange", schedule);
    new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      schedule();
    }).observe(root);
  } catch (error) {
    useVideo();
    console.warn("3D replay unavailable. Using the recorded video.", error);
  }
})();
