// Live three.js port of the project site's v17 replay (studies/lineage/viewer.js),
// drawn with a long-lens perspective camera instead of the site's orthographic one.
// Every frame is rendered synchronously from useCurrentFrame, so headless renders
// are deterministic. Coordinates are assembly millimetres with Z up.
import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import * as T from "three";
import { sourcePath } from "../config";

type Pose = number[] | null;
type MotionClip = { id: string; cans: [number, number, number][]; frames: Pose[][] };
type Motion = { fps: number; clips: MotionClip[] };

export type ReplaySpec = {
  clip: number;
  inFrame: number;
  rate: number;
  fov: number;
  yawFrom: number;
  yawTo: number;
  pitch: number;
  distance: number;
  target: number[];
  viewShiftX: number;
  holderOpacity: number;
  edgeOpacity: number;
};

type World = {
  renderer: T.WebGLRenderer;
  scene: T.Scene;
  camera: T.PerspectiveCamera;
  cans: T.Object3D[];
  clip: MotionClip;
  motionFps: number;
};

const load = async (id: string) => {
  const res = await fetch(staticFile(sourcePath(id)));
  if (!res.ok) throw new Error(`Cannot load ${id}: ${res.status}`);
  return res;
};

/** Decodes the packed Uint16 mesh format written by studies/hero_data.py. */
const decodeMesh = (binary: ArrayBuffer) => {
  const packed = new Uint16Array(binary);
  const end = 1 + packed[0] * 3;
  const points = Float32Array.from(packed.subarray(1, end), (v) => v / 125 - 80);
  const mesh = new T.BufferGeometry();
  mesh.setAttribute("position", new T.BufferAttribute(points, 3));
  mesh.setIndex(new T.BufferAttribute(packed.subarray(end), 1));
  return mesh;
};

/** Turned can with shoulders, lids and a pull tab, as on the site. */
const canFactory = () => {
  const enamel = new T.MeshPhongMaterial({ color: 0x36bdba, shininess: 44, specular: 0x184847 });
  const alloy = new T.MeshPhongMaterial({ color: 0xb9e0df, shininess: 65, specular: 0x999999 });
  const tab = new T.MeshPhongMaterial({ color: 0x15545a });
  const templates = new Map<string, T.Group>();
  return ([radius, length, inset]: [number, number, number]) => {
    const key = [radius, length, inset].join();
    if (!templates.has(key)) {
      const object = new T.Group();
      const half = length / 2;
      const neck = radius * 0.91;
      const shoulder = half - Math.max(3, inset);
      const lathe = (profile: number[][], material: T.Material) =>
        object.add(new T.Mesh(new T.LatheGeometry(profile.map(([r, y]) => new T.Vector2(r, y)), 56), material));
      lathe(
        [[neck, -half + 1], [radius - 0.5, -shoulder - 0.5], [radius, -shoulder],
          [radius, shoulder], [radius - 0.5, shoulder + 0.5], [neck, half - 1]],
        enamel,
      );
      const lid = [[neck, half - 1], [neck, half - 0.5], [neck - 0.5, half], [neck - 1.4, half],
        [neck - 2, half - 2.1], [neck - 3.3, half - 2.1], [neck - 4, half - 1.5], [neck - 5, half - 1.5], [0, half - 1.5]];
      lathe(lid, alloy);
      lathe(lid.map(([r, y]) => [r, -y]).reverse(), alloy);
      const pull = new T.Mesh(new T.TorusGeometry(4.8, 1.4, 8, 24), tab);
      pull.scale.y = 1.28;
      pull.rotation.x = Math.PI / 2;
      pull.position.set(0, -half + 1.41, 6.5);
      const rivet = new T.Mesh(new T.CylinderGeometry(1.9, 1.9, 1.4, 20), alloy);
      rivet.position.set(0, -half + 0.8, 0);
      object.add(pull, rivet);
      templates.set(key, object);
    }
    return templates.get(key)!.clone();
  };
};

const build = (canvas: HTMLCanvasElement, spec: ReplaySpec, motion: Motion, meshes: ArrayBuffer[]): World => {
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(spec.fov, 16 / 9, 50, 5000);
  camera.up.set(0, 0, 1);

  const light = new T.DirectionalLight(0xfff6e2, 2.1);
  light.position.set(-4, -5, 8);
  const rim = new T.DirectionalLight(0xc0f8ff, 1.8);
  rim.position.set(3, 6, 3);
  const sky = new T.HemisphereLight(0xe7faff, 0x8babb0, 1.65);
  sky.position.set(0, 0, 1);
  scene.add(sky, light, rim);

  // Ghosted holder: translucent warm shell without depth writes, crisp edges on top.
  const shell = new T.MeshPhongMaterial({
    color: 0xffbc70, shininess: 28, transparent: true, opacity: spec.holderOpacity, depthWrite: false,
  });
  const pen = new T.LineBasicMaterial({ color: 0xffdea4, transparent: true, opacity: spec.edgeOpacity });
  for (const binary of meshes) {
    const mesh = decodeMesh(binary);
    const facets = mesh.toNonIndexed();
    facets.computeVertexNormals();
    const body = new T.Mesh(facets, shell);
    body.renderOrder = 1;
    const lines = new T.LineSegments(new T.EdgesGeometry(mesh, 30), pen);
    lines.renderOrder = 2;
    scene.add(body, lines);
  }

  const clip = motion.clips[spec.clip];
  const can = canFactory();
  const cans = clip.cans.map((c) => {
    const o = can(c);
    o.visible = false;
    scene.add(o);
    return o;
  });
  return { renderer, scene, camera, cans, clip, motionFps: motion.fps };
};

const draw = (w: World, spec: ReplaySpec, frame: number, durationInFrames: number, fps: number, width: number, height: number) => {
  const { renderer, scene, camera, cans, clip } = w;
  renderer.setSize(width, height, false);

  // Recorded motion: source frame advances at `rate` times real time, holding the last pose.
  const src = Math.min(clip.frames.length - 1, Math.floor(spec.inFrame + (frame / fps) * w.motionFps * spec.rate + 1e-6));
  const poses = clip.frames[Math.max(0, src)];
  cans.forEach((obj, j) => {
    const pose = poses[j];
    obj.visible = !!pose;
    if (pose) {
      obj.position.fromArray(pose);
      obj.quaternion.fromArray(pose, 3).normalize();
    }
  });

  // Slow orbit over the scene, eased at both ends.
  const t = Math.min(1, Math.max(0, frame / durationInFrames));
  const e = t * t * (3 - 2 * t);
  const yaw = spec.yawFrom + (spec.yawTo - spec.yawFrom) * e;
  const target = new T.Vector3().fromArray(spec.target);
  camera.position
    .set(Math.sin(yaw) * Math.cos(spec.pitch), -Math.cos(yaw) * Math.cos(spec.pitch), Math.sin(spec.pitch))
    .multiplyScalar(spec.distance)
    .add(target);
  camera.lookAt(target);
  camera.aspect = width / height;
  // Shift the image sideways without changing the perspective (keeps room for the text column).
  camera.setViewOffset(width, height, spec.viewShiftX * width, 0, width, height);
  camera.updateProjectionMatrix();
  renderer.render(scene, camera);
};

export const HeroReplay: React.FC<{ spec: ReplaySpec; width: number; height: number; durationInFrames: number }> = ({
  spec,
  width,
  height,
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const canvas = useRef<HTMLCanvasElement>(null);
  const world = useRef<World | null>(null);
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender("Loading 3D replay"));
  const released = useRef(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const [motion, front, turn] = await Promise.all([
        load("heroMotion").then((r) => r.json() as Promise<Motion>),
        load("heroFront").then((r) => r.arrayBuffer()),
        load("heroTurn").then((r) => r.arrayBuffer()),
      ]);
      if (cancelled || !canvas.current) return;
      world.current = build(canvas.current, spec, motion, [front, turn]);
      setReady(true);
    })();
    return () => {
      cancelled = true;
      world.current?.renderer.dispose();
    };
    // The spec is static per render; rebuilding on every frame would be wasteful.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useLayoutEffect(() => {
    if (!ready || !world.current) return;
    draw(world.current, spec, frame, durationInFrames, fps, width, height);
    world.current.renderer.getContext().finish();
    if (!released.current) {
      released.current = true;
      continueRender(handle);
    }
  }, [ready, frame, spec, durationInFrames, fps, width, height, handle]);

  return <canvas ref={canvas} width={width} height={height} style={{ width, height, display: "block" }} />;
};
