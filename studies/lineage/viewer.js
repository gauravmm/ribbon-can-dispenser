// v17 replay. All coordinates are assembly millimetres with Z up.
const replayScriptURL = document.currentScript.src;
window.createViewer = async function createViewer(canvas) {
  async function read(name) {
    const response = await fetch(new URL("hero/" + name, replayScriptURL));
    if (!response.ok) throw new Error("Unavailable replay file " + name);
    return name.endsWith(".json") ? response.json() : response.arrayBuffer();
  }
  const [T, motion, front, turn] = await Promise.all([
    import("./vendor/three.module.min.js"),
    read("motion.json"), read("front.bin"), read("turn.bin")
  ]);
  const scene = new T.Scene();
  const camera = new T.OrthographicCamera(-1, 1, 1, -1, 10, 2000);
  camera.up.set(0, 0, 1);
  const renderer = new T.WebGLRenderer({canvas, antialias: true, alpha: true});
  const light = new T.DirectionalLight(0xfff6e2, 2.1);
  light.position.set(-4, -5, 8);
  const rim = new T.DirectionalLight(0xc0f8ff, 1.8);
  rim.position.set(3, 6, 3);
  const sky = new T.HemisphereLight(0xe7faff, 0x8babb0, 1.65);
  sky.position.set(0, 0, 1);
  scene.add(sky, light, rim);

  const rack = new T.Group();
  const shell = new T.MeshPhongMaterial({color: 0xffbc70, shininess: 28});
  const pen = new T.LineBasicMaterial({color: 0xffdea4, transparent: true});
  for (const binary of [front, turn]) {
    const packed = new Uint16Array(binary);
    const end = 1 + packed[0] * 3;
    const points = Float32Array.from(packed.subarray(1, end), v => v / 125 - 80);
    const mesh = new T.BufferGeometry();
    mesh.setAttribute("position", new T.BufferAttribute(points, 3));
    mesh.setIndex(new T.BufferAttribute(packed.subarray(end), 1));
    const facets = mesh.toNonIndexed();
    facets.computeVertexNormals();
    rack.add(new T.Mesh(facets, shell));
    const lines = new T.LineSegments(new T.EdgesGeometry(mesh, 30), pen);
    lines.renderOrder = 2;
    rack.add(lines);
  }
  scene.add(rack);

  // A turned can profile keeps the shoulder and rim visible from oblique views.
  const enamel = new T.MeshPhongMaterial({color: 0x36bdba, shininess: 44, specular: 0x184847});
  const alloy = new T.MeshPhongMaterial({color: 0xb9e0df, shininess: 65, specular: 0x999999});
  const tab = new T.MeshPhongMaterial({color: 0x15545a});
  const templates = new Map();
  function can([radius, length, inset]) {
    const key = [radius, length, inset].join();
    if (!templates.has(key)) {
      const object = new T.Group();
      const half = length / 2;
      // Decorative end details stay inside each recorded cylinder.
      const neck = radius * 0.91;
      const shoulder = half - Math.max(3, inset);
      function lathe(profile, material) {
        const geometry = new T.LatheGeometry(profile.map(([r, y]) => new T.Vector2(r, y)), 56);
        object.add(new T.Mesh(geometry, material));
      }
      lathe([[neck, -half+1], [radius-0.5, -shoulder-0.5], [radius, -shoulder],
        [radius, shoulder], [radius-0.5, shoulder+0.5], [neck, half-1]], enamel);
      const lid = [[neck, half-1], [neck, half-0.5], [neck-0.5, half],
        [neck-1.4, half], [neck-2, half-2.1], [neck-3.3, half-2.1],
        [neck-4, half-1.5], [neck-5, half-1.5], [0, half-1.5]];
      lathe(lid, alloy);
      lathe(lid.map(([r,y]) => [r,-y]).reverse(), alloy);
      const pull = new T.Mesh(new T.TorusGeometry(4.8, 1.4, 8, 24), tab);
      pull.scale.y = 1.28;
      pull.rotation.x = Math.PI/2;
      pull.position.set(0, -half+1.41, 6.5);
      const score = new T.Mesh(new T.TorusGeometry(7, 0.7, 6, 32), tab);
      score.scale.x = 1.18;
      score.rotation.x = Math.PI/2;
      score.position.set(0, -half+1.4, -8);
      const rivet = new T.Mesh(new T.CylinderGeometry(1.9,1.9,1.4,20), alloy);
      rivet.position.set(0,-half+0.8,0);
      object.add(pull, score, rivet);
      templates.set(key, object);
    }
    return templates.get(key).clone();
  }
  const labels = ["Load four onto five", "Remove one from thirteen", "Remove two from eight"];
  let frames = 0;
  const segments = motion.clips.map((clip, i) => {
    clip.objects = clip.cans.map(can);
    clip.objects.forEach(obj => { obj.visible = false; });
    scene.add(...clip.objects);
    const start = frames / motion.fps;
    frames += clip.frames.length;
    return {start, label: labels[i]};
  });
  const duration = frames / motion.fps;
  function mode(material, ghost, opacity) {
    if (material.transparent !== ghost) {
      material.transparent = ghost;
      material.depthWrite = !ghost;
      material.needsUpdate = true;
    }
    material.opacity = ghost ? opacity : 1;
  }

  let yaw, pitch, zoom;
  const target = new T.Vector3(209, 0, 81);
  function draw() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    if (canvas.width !== Math.floor(w * ratio) || canvas.height !== Math.floor(h * ratio)) {
      renderer.setSize(w * ratio, h * ratio, false);
    }
    const half = Math.max(245, 129 * w / h) / zoom;
    camera.left = -half;
    camera.right = half;
    camera.top = half * h / w;
    camera.bottom = -camera.top;
    camera.position.set(Math.sin(yaw)*Math.cos(pitch), -Math.cos(yaw)*Math.cos(pitch), Math.sin(pitch));
    camera.position.multiplyScalar(950).add(target);
    camera.lookAt(target);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
  }
  function reset() {
    yaw = -0.26;
    pitch = 0.21;
    zoom = 1;
    draw();
  }
  function render(time, cansMode, partMode) {
    rack.visible = partMode !== "hidden";
    mode(shell, partMode === "ghost", 0.26);
    pen.opacity = partMode === "ghost" ? 0.61 : 0.42;
    for (const mat of [enamel, alloy, tab]) mode(mat, cansMode === "ghost", 0.27);
    motion.clips.forEach((clip, i) => {
      const local = Math.floor((time - segments[i].start) * motion.fps + 1e-6);
      const frame = time >= duration && i === motion.clips.length - 1
        ? clip.frames.at(-1) : clip.frames[local];
      clip.objects.forEach((obj, j) => {
        const pose = frame?.[j];
        obj.visible = !!pose && cansMode !== "hidden";
        if (obj.visible) {
          obj.position.fromArray(pose);
          obj.quaternion.fromArray(pose, 3).normalize();
        }
      });
    });
    draw();
  }
  function move(dx, dy, factor) {
    yaw += dx;
    pitch = T.MathUtils.clamp(pitch + dy, -1.56, 1.56);
    zoom = T.MathUtils.clamp(zoom * factor, 0.48, 4);
    draw();
  }
  const pointers = new Map();
  const distance = () => {
    const [a,b] = pointers.values();
    return Math.max(1, Math.hypot(a.clientX-b.clientX, a.clientY-b.clientY));
  };
  canvas.style.touchAction = "none";
  canvas.addEventListener("pointerdown", e => {
    if (e.button !== 0) return;
    canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, e);
  });
  canvas.addEventListener("lostpointercapture", e => pointers.delete(e.pointerId));
  canvas.addEventListener("pointermove", e => {
    const prev = pointers.get(e.pointerId);
    if (!prev) return;
    const before = pointers.size === 2 && distance();
    pointers.set(e.pointerId, e);
    if (before) move(0, 0, distance()/before);
    else move((prev.clientX-e.clientX)*0.009, (e.clientY-prev.clientY)*0.009, 1);
  });
  canvas.addEventListener("wheel", e => {
    e.preventDefault();
    move(0, 0, Math.exp(-e.deltaY*(e.deltaMode ? 0.04 : 0.0015)));
  }, {passive: false});
  canvas.addEventListener("keydown", e => {
    const control = {ArrowLeft: [-0.12,0,1], ArrowRight: [0.12,0,1], ArrowUp: [0,0.12,1],
      ArrowDown: [0,-0.12,1], "+": [0,0,1.1], "=": [0,0,1.1], "-": [0,0,1/1.1]}[e.key];
    if (control) {
      e.preventDefault();
      move(...control);
    }
  });
  reset();
  new ResizeObserver(draw).observe(canvas);
  return {duration, segments, render, reset};
};
