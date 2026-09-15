/* The little fox's journey is staged as layered paper: the background stays quiet,
   while every story-changing object is a registered foreground object. */
import * as THREE from "three";
import * as P from "../../src/props.js";
import { Diorama, art, backCard, figure } from "../../src/scenes.js";

const { lerp, clamp } = P;

function targetPoint(d, target) {
  if (target instanceof THREE.Vector3) return target.clone();
  if (Array.isArray(target)) return new THREE.Vector3(...target);
  if (!target) return null;
  const entry = d.objects[target];
  if (entry) {
    const world = entry.anchor ? entry.anchor() : entry.object.getWorldPosition(new THREE.Vector3());
    return d.group.worldToLocal(world.clone());
  }
  d.missingTargets = [...new Set([...(d.missingTargets || []), target])];
  console.warn(`[xiao-li-chooses-mama] missing scene target: ${target}`);
  return null;
}

function runStorySequence(d, hero, sequence) {
  let enterAt = 120;
  const afterNarration = [];
  for (const step of sequence || []) {
    const run = () => {
      const fn = hero && hero[step.action];
      const argument = step.action === "react" && step.state ? step.state : step.target;
      if (typeof fn === "function") fn.call(hero, argument, step.durationMs || 700);
      else console.warn(`[xiao-li-chooses-mama] missing hero action: ${step.action}`);
    };
    if (step.trigger === "after-narration") {
      afterNarration.push({ run, wait: step.durationMs || 700 });
    } else {
      d.after(enterAt, run);
      enterAt += Math.max(180, step.durationMs || 500);
    }
  }
  let afterAt = 160;
  d.onNarrationEnd(() => {
    for (const step of afterNarration) {
      d.after(afterAt, step.run);
      afterAt += Math.max(220, step.wait);
    }
  });
  d.storySequenceExecuted = true;
}

function paperHero(d, position, { scale = 0.88, width = 0.28, name = "xiaoli", label = "Xiaoli", turn = 0 } = {}) {
  const source = art(d, "xiaoli");
  if (!source) return null;
  const group = new THREE.Group();
  group.position.copy(position);
  group.scale.setScalar(scale);
  group.rotation.y = turn;
  const root = d.add(group, {
    pop: "rise",
    delay: 0.18,
    name,
    label,
    radius: 0.2,
    anchor: () => root.localToWorld(new THREE.Vector3(0, 0.25, 0)),
    onHover: (on) => { state.attentionTarget = on ? 1 : 0; if (on) card.bounce(); },
    onTap: () => { react("happy"); d.ctx.sound.chime(4, 0.3); },
  });
  const card = P.makeCard(source, { width, paperNormal: d.ctx.textures.paperNormal });
  group.add(card.group);
  const base = root.position.clone();
  const state = {
    offset: new THREE.Vector3(),
    target: new THREE.Vector3(),
    velocity: new THREE.Vector3(),
    phase: Math.random() * 6,
    wave: 0,
    sleep: false,
    attention: 0,
    attentionTarget: 0,
    tilt: 0,
    nuzzle: 0,
    travel: null,
  };
  const moveTo = (target) => {
    const point = targetPoint(d, target);
    if (!point) return;
    state.travel = null;
    state.target.copy(point).sub(base);
  };
  // Looking must not also move the hero into the object being watched.  The
  // story can request a separate moveTo when the plot really changes place.
  const lookAt = () => { state.attentionTarget = 1; state.wave = 0.7; card.bounce(); };
  const watch = () => { state.attentionTarget = 1; state.wave = 0.35; card.bounce(); };
  const wave = () => { state.wave = 1; card.bounce(); };
  const hop = (target) => { if (target) moveTo(target); state.velocity.y += 0.42; state.wave = 0.9; card.bounce(); };
  const hold = (target) => {
    const targetAction = target && d.objects[target]?.actions?.hold;
    if (typeof targetAction === "function") { targetAction(); return; }
    if (target) moveTo(target);
    state.nuzzle = 1;
    state.wave = 0.7;
    card.bounce();
  };
  const choose = (target) => {
    if (target) {
      moveTo(target);
      d.objects[target]?.actions?.choose?.();
    }
    state.velocity.y += 0.28;
    state.wave = 1;
    card.bounce();
    d.ctx.sound.glow();
  };
  const reach = () => { state.tilt = 1; state.wave = 0.8; card.bounce(); };
  const slide = (target, durationMs = 1400) => {
    const entry = target && d.objects[target];
    const path = entry && entry.motionPath;
    if (path && path.length > 1) {
      const start = root.position.clone();
      const points = [start, ...path.slice(1).map((point) => point.clone())];
      state.travel = { curve: new THREE.CatmullRomCurve3(points), elapsed: 0, duration: Math.max(0.4, durationMs / 1000) };
      state.target.set(0, 0, 0);
    } else if (target) moveTo(target);
    else state.target.y -= 0.22;
    state.tilt = 0.8;
    state.velocity.y -= 0.16;
    d.ctx.sound.whoosh(false);
  };
  const sleep = () => { state.sleep = true; state.target.set(0, -0.03, 0); };
  const wake = () => { state.sleep = false; state.target.set(0, 0, 0); card.bounce(); };
  const react = (type = "happy") => {
    if (type === "unsure") { state.target.x -= 0.045; state.velocity.y += 0.08; state.tilt = -0.45; d.ctx.sound.puff(); return; }
    if (type === "happy") { hop(); d.ctx.sound.chime(5, 0.3); return; }
    wave();
  };
  d.action(name, "look", lookAt);
  d.action(name, "watch", watch);
  d.action(name, "listen", () => { state.attentionTarget = 1; state.wave = 0.55; card.bounce(); });
  d.action(name, "choose", choose);
  d.action(name, "hold", hold);
  d.action(name, "slide", slide);
  d.action(name, "reach", reach);
  d.action(name, "sleep", sleep);
  d.action(name, "wave", wave);
  d.action(name, "react", react);
  d.updaters.push((dt, t) => {
    state.attention = lerp(state.attention, state.attentionTarget, Math.min(1, dt * 4));
    if (state.travel) {
      state.travel.elapsed = Math.min(state.travel.duration, state.travel.elapsed + dt);
      const progress = state.travel.elapsed / state.travel.duration;
      const point = state.travel.curve.getPoint(progress);
      state.offset.copy(point).sub(base);
      state.velocity.set(0, 0, 0);
      if (progress >= 1) state.travel = null;
    } else {
      state.velocity.addScaledVector(state.target.clone().sub(state.offset), 15 * dt);
      state.velocity.multiplyScalar(Math.max(0, 1 - dt * 6.5));
      state.offset.addScaledVector(state.velocity, dt);
    }
    root.position.copy(base).add(state.offset);
    const breath = state.sleep ? Math.sin(t * 1.1 + state.phase) * 0.009 : Math.sin(t * 2.15 + state.phase) * 0.015;
    card.group.scale.set(1 + breath * 0.3, 1 + breath, 1);
    card.group.rotation.y = (state.attention - 0.5) * 0.1;
    state.nuzzle = Math.max(0, state.nuzzle - dt * 1.4);
    card.group.rotation.z = Math.sin(t * 0.8 + state.phase) * 0.014 + state.wave * 0.035 + state.tilt * 0.045 + state.nuzzle * 0.025;
    state.wave = Math.max(0, state.wave - dt * 2.3);
    state.tilt = lerp(state.tilt, 0, Math.min(1, dt * 4));
    card.update(dt, t);
  });
  return { root, group, card, state, moveTo, lookAt, watch, wave, hop, jump: hop, hold, choose, reach, slide, sleep, wake, react, idle: wake };
}

function livingCard(d, id, { name = id, label = name, width = 0.16, x = 0, y = 0, z = 0.05, delay = 0.25, radius = width * 0.7, onTap } = {}) {
  const card = figure(d, id, { width, x, y, z, delay, name, label, radius, onTap });
  if (!card) return null;
  // figure() puts the card inside a pop-up pivot and moves the inner card to
  // the pivot origin. Animate that pivot here; applying `y` to the inner card
  // again sends living characters above the visible page.
  const popRoot = card.group.parent || card.group;
  // Relationship lines and handoff anchors follow the visible card, including
  // its gentle idle sway, instead of the wrapper pivot's guessed position.
  if (d.objects[name]) d.objects[name].anchor = () => card.worldPoint(0.5, 0.52, 0.08);
  const phase = Math.random() * 6;
  d.updaters.push((dt, t) => {
    popRoot.position.y = y + Math.sin(t * 1.15 + phase) * 0.012;
    card.group.rotation.z = Math.sin(t * 0.75 + phase) * 0.016;
  });
  return card;
}

function localLivingCard(d, id, { parent, name = id, label = name, width = 0.16, x = 0, y = 0, z = 0.05, radius = width * 0.7, onTap } = {}) {
  const source = art(d, id);
  if (!source) return null;
  const card = P.makeCard(source, { width, paperNormal: d.ctx.textures.paperNormal });
  card.group.position.set(x, y, z);
  parent.add(card.group);
  d.register(name, card.group, {
    label,
    radius,
    onTap: () => { card.bounce(); onTap?.(); },
  });
  const phase = Math.random() * 6;
  d.updaters.push((dt, t) => {
    card.group.position.y = y + Math.sin(t * 1.15 + phase) * 0.012;
    card.group.rotation.z = Math.sin(t * 0.75 + phase) * 0.016;
    card.update(dt, t);
  });
  return card;
}

function namedFriend(d, id, options = {}) {
  const card = livingCard(d, id, options);
  if (!card) return null;
  const name = options.name || id;
  d.action(name, "wave", () => { card.bounce(); d.ctx.sound.chime(4, 0.28); });
  d.action(name, "explain", () => { card.bounce(); d.ctx.sound.chime(5, 0.28); });
  d.action(name, "tie", () => { card.bounce(); d.ctx.sound.glow(); });
  d.action(name, "hold", () => { card.bounce(); d.ctx.sound.chime(6, 0.25); });
  d.action(name, "build", () => { card.bounce(); d.ctx.sound.pop(1.0); });
  d.action(name, "clear", () => { card.bounce(); d.ctx.sound.puff(); });
  d.action(name, "listen", () => { card.bounce(); d.ctx.sound.chime(3, 0.28); });
  d.action(name, "point", () => { card.bounce(); d.ctx.sound.chime(5, 0.28); });
  d.action(name, "lead", () => { card.bounce(); d.ctx.sound.whoosh(true); });
  return card;
}

function sceneCard(d, id, { x = 0, y = 0, z = 0.1, width = 0.18, delay = 0.28, name = id, label = id, radius = width * 0.7, onTap, useSceneCard = true } = {}) {
  const source = useSceneCard ? (d.ctx.sceneCards?.[id] || art(d, id)) : art(d, id);
  if (!source) {
    d.missingAssets = [...new Set([...(d.missingAssets || []), id])];
    return null;
  }
  const card = P.makeCard(source, { width, paperNormal: d.ctx.textures.paperNormal });
  card.group.position.set(x, y, z);
  d.add(card.group, {
    pop: "rise",
    delay,
    name,
    label,
    radius,
    onTap: () => { card.bounce(); onTap?.(); },
  });
  d.updaters.push((dt, t) => card.update(dt, t));
  return card;
}

function localSceneCard(d, id, { parent, x = 0, y = 0, z = 0, width = 0.18, useSceneCard = false, update = true } = {}) {
  const source = useSceneCard ? (d.ctx.sceneCards?.[id] || art(d, id)) : art(d, id);
  if (!source) {
    d.missingAssets = [...new Set([...(d.missingAssets || []), id])];
    return null;
  }
  const card = P.makeCard(source, { width, paperNormal: d.ctx.textures.paperNormal });
  card.group.position.set(x, y, z);
  parent.add(card.group);
  if (update) d.updaters.push((dt, t) => card.update(dt, t));
  return card;
}

function addStarHouse(d, { x = -0.3, y = 0.26, z = 0.03 } = {}) {
  const card = sceneCard(d, "star-house", { x, y, z, width: 0.48, name: "star-house", label: "star house", radius: 0.25 });
  if (!card) return null;
  const glow = card.glow(0.5, 0.55, 0xffd47a, 0.22, 0.08);
  d.action("star-house", "glow", () => { glow.material.opacity = 0.32; d.sceneMood?.warm(0.08); card.bounce(); d.ctx.sound.sparkle(); d.after(500, () => { glow.material.opacity = 0.08; }); });
  return card.group;
}

function addCloudPlatform(d, { x = -0.02, y = 0.1, z = 0.12 } = {}) {
  const card = sceneCard(d, "cloud-platform", { x, y, z, width: 0.82, name: "platform", label: "cloud platform", radius: 0.33, delay: 0.2 });
  if (!card) return null;
  d.objects.platform.anchor = () => card.worldPoint(0.5, 0.98, 0.04);
  const lift = () => { card.bounce(); d.sceneMood?.pulse(0.06); d.ctx.sound.puff(); };
  d.action("platform", "float", lift);
  d.action("platform", "bounce", lift);
  return card.group;
}

function addNameStar(d, { x = -0.05, y = 0.38, z = 0.2, hero = null } = {}) {
  const card = sceneCard(d, "name-star", { x, y, z, width: 0.105, name: "badge", label: "name star", radius: 0.09, useSceneCard: false });
  if (!card) return null;
  const nameByLanguage = { en: "XIAOLI", zh: "小栗", ja: "小栗", fr: "XIAOLI", es: "XIAOLI" };
  const canvas = document.createElement("canvas");
  canvas.width = 320;
  canvas.height = 120;
  const context = canvas.getContext("2d");
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.font = "700 58px 'Noto Sans SC', 'Arial Rounded MT Bold', sans-serif";
  context.textAlign = "center";
  context.textBaseline = "middle";
  context.lineJoin = "round";
  const nameText = nameByLanguage[d.ctx.story?.lang || "en"] || "XIAOLI";
  context.lineWidth = 10;
  context.strokeStyle = "rgba(255,247,214,0.95)";
  context.strokeText(nameText, canvas.width / 2, canvas.height / 2 + 2);
  context.fillStyle = "#2e3d6d";
  context.fillText(nameText, canvas.width / 2, canvas.height / 2);
  const nameTexture = new THREE.CanvasTexture(canvas);
  nameTexture.colorSpace = THREE.SRGBColorSpace;
  const nameSprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: nameTexture, transparent: true, depthTest: true, depthWrite: false }));
  nameSprite.scale.set(0.084, 0.032, 1);
  nameSprite.position.set(0, card.height * 0.54, 0.035);
  card.group.add(nameSprite);
  const glow = card.glow(0.55, 0.55, 0xffe19a, 0.18, 0.04);
  const badgeRoot = d.objects.badge.root;
  const held = { active: false, target: new THREE.Vector3() };
  const twinkle = () => { glow.material.opacity = 0.34; card.bounce(); d.after(460, () => { glow.material.opacity = 0.04; }); };
  const hold = () => {
    if (hero?.card) held.target.copy(d.group.worldToLocal(hero.card.worldPoint(0.58, 0.3, 0.14).clone()));
    held.active = true;
    twinkle();
    d.sceneMood?.pulse(0.08);
    d.ctx.sound.chime(6, 0.32);
  };
  d.objects.badge.onTap = hold;
  d.action("badge", "hold", hold);
  d.action("badge", "glow", () => { twinkle(); d.sceneMood?.warm(0.1); d.ctx.sound.glow(); });
  d.updaters.push((dt) => {
    if (held.active) badgeRoot.position.lerp(held.target, Math.min(1, dt * 8));
  });
  return card.group;
}

function addCloudGate(d, { x = 0.2, y = 0.4, z = 0.02 } = {}) {
  const card = sceneCard(d, "p2-cloud-gate", { x, y, z, width: 0.3, name: "gate", label: "cloud gate", radius: 0.22, delay: 0.3, useSceneCard: false });
  if (!card) return null;
  const glow = card.glow(0.5, 0.55, 0xffe2a0, 0.28, 0.12);
  const setOpen = (open) => {
    glow.material.opacity = open ? 0.48 : 0.12;
    card.material.emissive.setHex(open ? 0x3d2b12 : 0x000000);
    if (open) d.sceneMood?.warm(0.14);
  };
  d.action("gate", "open", () => { setOpen(true); d.ctx.sound.whoosh(true); d.after(700, () => setOpen(false)); });
  d.objects.gate.onTap = () => { setOpen(true); d.ctx.sound.whoosh(true); d.after(600, () => setOpen(false)); };
  return card.group;
}

/* Page objects below intentionally bypass words/cards. The story loader keeps
   semantic word cards in sceneCards for reading practice, but those square
   cards are not valid scene art. Missing page assets are recorded instead of
   silently falling back to a word card. */
function pageAssetCard(d, assetId, options = {}) {
  return sceneCard(d, assetId, { ...options, useSceneCard: false });
}

function addPageHome(d, id, assetId, { x = 0, y = 0.42, z = 0.04, width = 0.25, signal = "plain", label = "home", delay = 0.34 } = {}) {
  const card = pageAssetCard(d, assetId, { x, y, z, width, name: id, label, radius: 0.16, delay });
  if (!card) return { group: null, pulse() {}, setGlow() {} };
  const warm = signal === "fox";
  const glow = card.glow(0.5, 0.53, warm ? 0xffd47a : 0xbac8ff, 0.28, warm ? 0.12 : 0.06);
  const state = { level: warm ? 0.62 : 0.42, target: warm ? 0.62 : 0.42, pulse: 0 };
  const pulse = () => { state.target = 1; state.pulse = 1; card.bounce(); d.ctx.sound.chime(warm ? 5 : 4, 0.28); };
  const setGlow = (value) => { state.target = clamp(value, 0.08, 1); state.pulse = value > 0.8 ? 1 : 0; };
  d.objects[id].onTap = pulse;
  // Approach the lower-left threshold, not the visual centre of the home.
  d.objects[id].anchor = () => card.worldPoint(0.02, 0.28, 0.14);
  d.action(id, "listen", () => { pulse(); d.sceneMood?.pulse(warm ? 0.12 : 0.05); });
  d.action(id, "reveal", () => { pulse(); d.ctx.sound.glow(); });
  d.action(id, "choose", () => { setGlow(1); d.ctx.sound.sparkle(); });
  d.action(id, "dim", () => setGlow(0.16));
  d.updaters.push((dt, t) => {
    state.level = lerp(state.level, state.target, Math.min(1, dt * 4));
    state.pulse = Math.max(0, state.pulse - dt * 2.2);
    glow.material.opacity = clamp(state.level * 0.16 + Math.sin(state.pulse * Math.PI) * 0.18, 0.03, 0.65);
    card.material.emissive.setRGB(state.level * 0.08, state.level * 0.07, warm ? state.level * 0.03 : 0);
    card.group.rotation.z = Math.sin(t * 0.65 + x * 2) * 0.008;
  });
  return { card, group: card.group, pulse, setGlow };
}

function addSignalWindow(d, id, { x, y = 0.4, z = 0.03, signal = "plain", brightness = 0.55, visual = true } = {}) {
  const assetId = signal === "bells" ? "window-b" : signal === "fox" ? "window-c" : "window-a";
  const label = id.replace("candidate-window-", "window ");
  const card = visual ? sceneCard(d, assetId, { x, y, z, width: 0.24, name: id, label, radius: 0.15, delay: 0.34 }) : null;
  let group = card?.group;
  if (!group) {
    group = new THREE.Group();
    group.position.set(x, y, z);
    const hit = new THREE.Mesh(new THREE.PlaneGeometry(0.22, 0.24), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false }));
    hit.position.y = 0.11;
    group.add(hit);
    d.add(group, { pop: null, name: id, label, radius: 0.15, onTap: () => { d.ctx.sound.chime(signal === "bells" ? 4 : 5, 0.28); } });
  }
  const glow = card?.glow(0.5, 0.52, signal === "fox" ? 0xffd47a : 0xbac8ff, 0.22, brightness * 0.16);
  const state = { glow: brightness, target: brightness, pulse: 0 };
  const onTap = () => { state.target = 1; state.pulse = 1; d.ctx.sound.chime(signal === "bells" ? 4 : 5, 0.28); };
  if (d.objects[id]) d.objects[id].onTap = onTap;
  d.updaters.push((dt, t) => {
    state.glow = lerp(state.glow, state.target, Math.min(1, dt * 4));
    state.pulse = Math.max(0, state.pulse - dt * 2.2);
    if (glow) glow.material.opacity = clamp(state.glow * 0.16 + Math.sin(state.pulse * Math.PI) * 0.18, 0.04, 0.65);
    if (card) card.material.emissive.setRGB(state.glow * 0.08, state.glow * 0.07, state.glow * 0.03);
    group.rotation.z = Math.sin(t * 0.65 + x * 2) * 0.012;
  });
  const api = {
    group,
    setGlow(value) { state.target = clamp(value, 0.08, 1); state.pulse = value > 0.8 ? 1 : 0; },
    pulse() { state.pulse = 1; state.target = 1; },
  };
  d.action(id, "listen", () => { api.pulse(); d.sceneMood?.pulse(signal === "fox" ? 0.12 : 0.05); d.ctx.sound.chime(signal === "bells" ? 4 : 5, 0.28); });
  d.action(id, "reveal", () => { api.pulse(); d.ctx.sound.glow(); });
  d.action(id, "choose", () => { api.setGlow(1); d.ctx.sound.sparkle(); });
  d.action(id, "dim", () => { api.setGlow(0.16); });
  if (signal === "fox") {
    d.register("tail", group, { label: "fox tail clue", radius: 0.08, anchor: () => group.getWorldPosition(new THREE.Vector3()) });
    d.action("tail", "reveal", () => { api.pulse(); d.ctx.sound.glow(); });
  }
  return api;
}

function addCandidateWindows(d, { y = 0.44, z = 0.04, visual = true } = {}) {
  // Keep the three candidate identities equally legible until the child makes
  // the choice. The fox home is not pre-selected by a brighter default glow.
  const a = addSignalWindow(d, "candidate-window-a", { x: -0.18, y, z, signal: "spoon", brightness: 0.46, visual });
  const b = addSignalWindow(d, "candidate-window-b", { x: 0.08, y, z, signal: "bells", brightness: 0.46, visual });
  const c = addSignalWindow(d, "candidate-window-c", { x: 0.34, y, z, signal: "fox", brightness: 0.46, visual });
  const chooseThird = () => {
    a.setGlow(0.12);
    b.setGlow(0.12);
    c.setGlow(1);
    d.sceneMood?.warm(0.16);
    d.ctx.sound.glow();
  };
  const holder = new THREE.Group();
  holder.position.set(0.08, y, z - 0.012);
  d.add(holder, { pop: null, name: "candidate-windows", label: "three little homes", radius: 0.42, onTap: () => { a.pulse(); b.pulse(); c.pulse(); } });
  d.register("windows", holder, { label: "three little homes", radius: 0.42 });
  d.register("window", a.group, { label: "window a", radius: 0.15 });
  d.action("windows", "reveal", () => { a.pulse(); b.pulse(); c.pulse(); });
  d.action("window", "listen", () => a.pulse());
  d.action("candidate-windows", "choose-third", chooseThird);
  d.action("candidate-window-c", "choose", chooseThird);
  return { a, b, c, chooseThird };
}

function addCloudBoat(d, { x = -0.06, y = 0.22, z = 0.12 } = {}) {
  const card = pageAssetCard(d, "p3-cloud-boat", { x, y, z, width: 0.28, name: "boat", label: "cloud boat", radius: 0.2, delay: 0.24 });
  if (!card) return null;
  const carrier = d.objects.boat.root;
  const seat = card.point(0.5, 0.84, 0.08);
  const state = { target: carrier.position.clone(), velocity: new THREE.Vector3(), pulse: 0 };
  const float = () => { card.bounce(); state.pulse = 1; d.sceneMood?.pulse(0.08); d.ctx.sound.whoosh(true); };
  const sailTo = (target) => {
    const point = targetPoint(d, target);
    if (!point) return;
    state.target.copy(point).sub(seat);
    state.pulse = 1;
  };
  d.objects.boat.anchor = () => card.worldPoint(0.5, 0.84, 0.08);
  d.objects.boat.onTap = float;
  d.action("boat", "float", float);
  d.action("boat", "sail", () => sailTo("candidate-window-a"));
  d.updaters.push((dt, t) => {
    const bob = Math.sin(t * 1.8) * 0.009 + Math.sin(state.pulse * Math.PI) * 0.015;
    const desired = state.target.clone();
    desired.y += bob;
    state.velocity.addScaledVector(desired.sub(carrier.position), 12 * dt);
    state.velocity.multiplyScalar(Math.max(0, 1 - dt * 5.5));
    carrier.position.addScaledVector(state.velocity, dt);
    carrier.rotation.z = Math.sin(t * 1.4) * 0.018;
    state.pulse = Math.max(0, state.pulse - dt * 2.4);
  });
  return { card, group: card.group, root: carrier, seat, float, sailTo };
}

/* Keep Xiaoli on the boat's deck after boarding. The hero remains a normal
   paper hero for idle/look/react, while this binding replaces moveTo only
   once aboard so boat and passenger share one stable trajectory. */
function bindHeroToCloudBoat(d, hero, boat) {
  if (!hero || !boat) return null;
  let boarding = false;
  let aboard = false;
  const originalMoveTo = hero.moveTo;
  const originalHop = hero.hop;
  const board = () => {
    if (boarding || aboard) return;
    boarding = true;
    const deck = d.group.worldToLocal(boat.card.worldPoint(0.5, 0.84, 0.1).clone());
    originalMoveTo(deck);
    hero.state.velocity.y += 0.2;
    d.after(650, () => {
      boarding = false;
      aboard = true;
    });
  };
  hero.hop = (target) => {
    if (target === "boat") { board(); return; }
    return originalHop(target);
  };
  hero.jump = hero.hop;
  hero.moveTo = (target) => {
    if (aboard && target !== "boat") { boat.sailTo(target); return; }
    return originalMoveTo(target);
  };
  d.updaters.push(() => {
    if (!aboard) return;
    const deck = boat.card.worldPoint(0.5, 0.84, 0.1);
    hero.root.position.copy(d.group.worldToLocal(deck.clone()));
  });
  return { board, isAboard: () => aboard };
}

function addSignalObject(d, id, type, { x = 0, y = 0.3, z = 0.14 } = {}) {
  const assetId = type === "spoon" ? "p4-spoon" : type === "bells" ? "p5-bells" : "p5-cloud-blocker";
  const card = pageAssetCard(d, assetId, { x, y, z, width: 0.18, name: id, label: id, radius: 0.12, delay: 0.38 });
  if (!card) return null;
  const contact = type === "spoon" ? card.glow(0.6, 0.38, 0xffd47a, 0.12, 0.04) : null;
  const state = { impact: 0, target: 0 };
  const chime = () => { card.bounce(); state.target = 1; d.ctx.sound.chime(4, 0.3); };
  d.objects[id].onTap = chime;
  d.action(id, "chime", () => { chime(); d.sceneMood?.pulse(0.05); });
  d.action(id, "warm", () => { state.target = 0.6; card.bounce(); d.ctx.sound.glow(); });
  d.action(id, "puff", () => { state.target = 0.8; card.bounce(); d.ctx.sound.puff(); });
  d.updaters.push((dt, t) => {
    state.impact = lerp(state.impact, state.target, Math.min(1, dt * 8));
    state.target = Math.max(0, state.target - dt * 2.4);
    if (type === "spoon") {
      // The raster contains the spoon-and-bowl contact; the small strike
      // rotation keeps that contact visible instead of replacing it with a
      // detached icon bounce.
      card.group.rotation.z = -0.12 * Math.sin(state.impact * Math.PI);
      if (contact) contact.material.opacity = Math.sin(state.impact * Math.PI) * 0.26;
    } else if (type === "bells") {
      // One shared pivot and one fixed initial direction make repeated taps
      // damp back to rest without drift or a left/right flip.
      card.group.rotation.z = -0.18 * Math.sin(state.impact * Math.PI) + Math.sin(t * 1.7) * 0.006;
    }
  });
  return card.group;
}

function addCloudSteps(d, { x = 0.08, y = 0.18, z = 0.12 } = {}) {
  const group = new THREE.Group();
  const steps = [];
  [-0.12, 0, 0.12].forEach((offset, index) => {
    // Use the approved transparent cloud-platform raster directly (its art
    // manifest ID is cloud-platform and its file is cloud-platform-page1.webp).
    // Do not fall back through ctx.sceneCards to words/cards/cloud.webp.
    const card = sceneCard(d, "cloud-platform", { x: offset, y: index * 0.11, z: 0, width: 0.13, name: `cloud-step-${index}`, label: "cloud step", radius: 0.08, delay: 0.42 + index * 0.06, useSceneCard: false });
    if (card) { card.group.parent?.remove(card.group); group.add(card.group); steps.push(card); }
  });
  group.position.set(x, y, z);
  d.add(group, { pop: "rise", delay: 0.42, name: "path", label: "cloud steps", radius: 0.22, onTap: () => build() });
  const state = { level: 0, target: 0 };
  function build() { state.target = 1; d.sceneMood?.warm(0.14); d.ctx.sound.puff(); }
  d.action("path", "build", build);
  d.updaters.push((dt, t) => {
    state.level = lerp(state.level, state.target, Math.min(1, dt * 3));
    steps.forEach((step, index) => {
      const stepLevel = clamp(state.level * 1.7 - index * 0.42, 0, 1);
      step.group.scale.setScalar(Math.max(0.001, stepLevel));
      step.update(dt, t);
    });
  });
  return group;
}

function addGoldenThread(d, { from = [-0.22, 0.82], to = [0.34, 0.16], tail = null, visible = 0.2 } = {}) {
  const group = new THREE.Group();
  const points = [new THREE.Vector3(from[0], from[1], 0.18), new THREE.Vector3((from[0] + to[0]) * 0.5, (from[1] + to[1]) * 0.5 + 0.08, 0.18), new THREE.Vector3(to[0], to[1], 0.18)];
  if (tail) points.push(new THREE.Vector3(tail[0], tail[1], 0.18));
  const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), new THREE.LineBasicMaterial({ color: 0xffd77a, transparent: true, opacity: visible }));
  group.add(line);
  d.add(group, { pop: "rise", delay: 0.32, name: "thread", label: "golden thread", radius: 0.11, onTap: () => tie() });
  const syncPath = () => {
    line.geometry.dispose();
    line.geometry = new THREE.BufferGeometry().setFromPoints(points);
    if (d.objects.thread) d.objects.thread.motionPath = points;
  };
  if (d.objects.thread) d.objects.thread.motionPath = points;
  const state = { level: visible, target: visible };
  function tie() { state.target = 0.94; d.sceneMood?.warm(0.2); d.ctx.sound.glow(); d.ctx.onMagic?.("thread"); }
  d.action("thread", "tie", tie);
  d.action("thread", "slide", () => { state.target = 0.94; d.ctx.sound.whoosh(false); });
  d.updaters.push((dt, t) => { state.level = lerp(state.level, state.target, Math.min(1, dt * 3)); line.material.opacity = state.level + Math.sin(t * 2) * 0.025; });
  return {
    group,
    points,
    setStart(point) {
      points[0].copy(point);
      points[1].set((points[0].x + points[2].x) * 0.5, (points[0].y + points[2].y) * 0.5 + 0.08, 0.18);
      syncPath();
    },
    setEnd(point) {
      points[2].copy(point);
      points[1].set((points[0].x + points[2].x) * 0.5, (points[0].y + points[2].y) * 0.5 + 0.08, 0.18);
      syncPath();
    },
  };
}

function addStarTicketHandoff(d, { giver, hero, x = 0.16, y = 0.49, z = 0.22 } = {}) {
  const card = sceneCard(d, "p8-star-ticket-cutout", {
    x,
    y,
    z,
    width: 0.14,
    name: "ticket",
    label: "star ticket",
    radius: 0.1,
    delay: 0.4,
    useSceneCard: false,
    onTap: () => handoff(),
  });
  if (!card) return null;
  const ticketRoot = d.objects.ticket.root;
  const state = { progress: 0, target: 0, pulse: 0 };
  const local = (world) => d.group.worldToLocal(world.clone());
  const giverPoint = () => giver?.worldPoint?.(0.66, 0.5, 0.08) || new THREE.Vector3(x, y, z);
  const heroPoint = () => hero?.card?.worldPoint?.(0.58, 0.34, 0.08) || new THREE.Vector3(x, y, z);
  function handoff() {
    if (state.target >= 1) { card.bounce(); return; }
    state.target = 1;
    state.pulse = 1;
    d.sceneMood?.pulse(0.08);
    d.ctx.sound.chime(6, 0.3);
  }
  d.objects.ticket.onTap = handoff;
  d.action("ticket", "hold", handoff);
  d.updaters.push((dt, t) => {
    state.progress = lerp(state.progress, state.target, Math.min(1, dt * 4.5));
    state.pulse = Math.max(0, state.pulse - dt * 1.8);
    const start = local(giverPoint());
    const end = local(heroPoint());
    const point = start.lerp(end, state.progress);
    point.y += Math.sin(state.progress * Math.PI) * 0.045;
    ticketRoot.position.copy(point);
    ticketRoot.rotation.z = -0.12 + state.progress * 0.12;
    card.group.rotation.z = Math.sin(t * 1.5) * 0.018 + state.pulse * 0.025;
  });
  return { group: card.group, handoff, state };
}

function addCloudBlocker(d, { x = 0.24, y = 0.59, z = 0.14 } = {}) {
  const card = pageAssetCard(d, "p5-cloud-blocker", { x, y, z, width: 0.34, name: "clouds", label: "cloud blocker", radius: 0.2, delay: 0.36 });
  if (!card) return { group: null, clear() {} };
  const state = { progress: 0, target: 0 };
  function clear() { state.target = 1; d.sceneMood?.warm(0.14); d.ctx.sound.puff(); card.bounce(); }
  d.objects.clouds.onTap = clear;
  d.action("clouds", "puff", clear);
  d.objects.clouds.anchor = () => card.worldPoint(0.5, 0.52, 0.08);
  // This is an intentional foreground veil, so it must remain in front of
  // both homes while its own alpha reveals the third one; depth testing would
  // make the paper page swallow the transparent cloud in the expanded view.
  card.mesh.renderOrder = 8;
  card.material.depthTest = false;
  card.material.depthWrite = false;
  d.updaters.push((dt) => {
    state.progress = lerp(state.progress, state.target, Math.min(1, dt * 3.2));
    // sceneCard's pop pivot already owns the initial x/y; animate only the
    // inner card so the veil does not receive the starting position twice.
    card.group.position.x = state.progress * 0.34;
    card.group.position.y = state.progress * 0.08;
    card.material.opacity = 0.96 * (1 - state.progress);
    card.group.scale.setScalar(1 - state.progress * 0.08);
    card.group.visible = state.progress < 0.995;
  });
  return { group: card.group, clear };
}

function mamaFigure(d, artId, { name = "mama", label = "Mama", x = 0.29, y = 0.07, z = 0.16, width = 0.24, delay = 0.34, hidden = false, parent = null } = {}) {
  const card = parent
    ? localLivingCard(d, artId, { parent, name, label, x, y, z, width, radius: 0.2, onTap: () => d.ctx.sound.chime(5, 0.3) })
    : livingCard(d, artId, { name, label, x, y, z, width, delay, radius: 0.2, onTap: () => d.ctx.sound.chime(5, 0.3) });
  if (!card) return null;
  if (hidden) card.group.visible = false;
  d.action(name, "reveal", () => { card.group.visible = true; card.bounce(); d.sceneMood?.warm(0.16); d.ctx.sound.glow(); });
  d.action(name, "open", () => { card.bounce(); d.ctx.sound.chime(5, 0.3); });
  d.action(name, "hold", () => { card.bounce(); d.ctx.sound.glow(); });
  d.action(name, "choose", () => { card.bounce(); d.ctx.sound.sparkle(); });
  return card;
}

function addMamaHugComposite(d, { x = 0.08, y = 0.03, z = 0.28, width = 0.48 } = {}) {
  const card = sceneCard(d, "p10-mama-hug-composite", {
    x,
    y,
    z,
    width,
    name: "mama-holding",
    label: "Mama holding Xiaoli",
    radius: 0.32,
    delay: 0.28,
    useSceneCard: false,
  });
  if (!card) return null;
  const state = { warm: 0, target: 0 };
  const warm = () => {
    state.target = 1;
    card.bounce();
    d.sceneMood?.warm(0.18);
    d.ctx.sound.glow();
  };
  const hold = () => {
    warm();
    d.ctx.onMagic?.("home");
  };
  const mamaAnchor = () => card.worldPoint(0.54, 0.78, 0.12);
  const xiaoliAnchor = () => card.worldPoint(0.62, 0.56, 0.14);
  d.register("mama", card.group, { label: "Mama", radius: 0.28, root: d.objects["mama-holding"].root, anchor: mamaAnchor });
  d.register("xiaoli", card.group, { label: "Xiaoli", radius: 0.2, root: d.objects["mama-holding"].root, anchor: xiaoliAnchor });
  d.hotspot(card, "blanket", [0.14, 0.18, 0.72, 0.42], { label: "yellow blanket", radius: 0.22, onTap: warm, glow: 0xffd66f });
  d.action("mama", "hold", hold);
  d.action("xiaoli", "nuzzle", hold);
  d.action("blanket", "warm", warm);
  d.updaters.push((dt) => {
    state.warm = lerp(state.warm, state.target, Math.min(1, dt * 2.4));
    card.material.emissive.setRGB(state.warm * 0.1, state.warm * 0.06, state.warm * 0.015);
  });
  return { card, warm, hold, mamaAnchor, xiaoliAnchor };
}

function addMamaWindow(d, { x = 0.28, y = 0.22, z = 0.24, width = 0.78 } = {}) {
  const assembly = new THREE.Group();
  assembly.position.set(x, y, z);
  d.add(assembly, { pop: "rise", delay: 0.24 });
  const room = localSceneCard(d, "window-room", { parent: assembly, width, update: false });
  if (room) {
    room.mesh.renderOrder = 1;
    room.material.depthTest = false;
    room.material.depthWrite = false;
    room.material.opacity = 0.78;
  }
  const card = localSceneCard(d, "mama-window", { parent: assembly, width, update: false });
  if (!card) return null;
  const glow = card.glow(0.5, 0.5, 0xffd47a, 0.46, 0.025);
  const light = new THREE.PointLight(0xffc56e, 0.05, 0.9, 1.8);
  light.position.copy(card.point(0.5, 0.48, 0.12));
  card.group.add(light);
  card.mesh.renderOrder = 4;
  card.material.depthTest = false;
  card.material.depthWrite = false;
  const state = { level: 0.08, target: 0.08, pulse: 0 };
  const warm = (amount = 0.18) => {
    state.target = Math.min(1, state.target + amount);
    state.pulse = 1;
    d.sceneMood?.warm(amount * 0.3);
  };
  const listen = () => { warm(0.28); card.bounce(); d.ctx.sound.chime(5, 0.3); };
  d.register("mama-window", card.group, { label: "warm home window", radius: 0.3, onTap: listen, root: assembly });
  d.register("candidate-window-c", card.group, { label: "third home window", radius: 0.3, onTap: listen, root: assembly });
  d.action("mama-window", "listen", listen);
  d.action("mama-window", "reveal", () => warm(0.36));
  d.action("candidate-window-c", "listen", listen);
  d.action("candidate-window-c", "reveal", () => warm(0.36));
  d.updaters.push((dt) => {
    state.level = lerp(state.level, state.target, Math.min(1, dt * 2.8));
    state.pulse = Math.max(0, state.pulse - dt * 1.8);
    const flare = Math.sin(state.pulse * Math.PI) * 0.22;
    if (room) room.material.opacity = 0.72 + state.level * 0.16;
    glow.material.opacity = 0.02 + state.level * 0.1 + flare * 0.4;
    card.material.emissive.setRGB(state.level * 0.12, state.level * 0.07, state.level * 0.02);
    light.intensity = 0.04 + state.level * 0.28 + flare * 0.16;
  });
  return { card, warm, listen, assembly };
}

function clipMamaToWindowPanes(mama, window) {
  if (!mama?.material || !window?.card) return;
  const frame = window.card;
  const panes = [
    [0.182, 0.358, 0.481, 0.535],
    [0.535, 0.358, 0.835, 0.535],
    [0.182, 0.145, 0.481, 0.319],
    [0.535, 0.145, 0.835, 0.319],
  ].map(([left, bottom, right, top]) => new THREE.Vector4(
    (left - 0.5) * frame.width,
    bottom * frame.height,
    (right - 0.5) * frame.width,
    top * frame.height,
  ));
  const material = mama.material;
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uMamaCardWidth = { value: mama.width };
    shader.uniforms.uMamaCardHeight = { value: mama.height };
    shader.uniforms.uMamaCardX = { value: mama.group.position.x };
    shader.uniforms.uMamaCardY = { value: mama.group.position.y };
    panes.forEach((pane, index) => { shader.uniforms[`uMamaPane${index}`] = { value: pane }; });
    const declarations = `
      uniform float uMamaCardWidth;
      uniform float uMamaCardHeight;
      uniform float uMamaCardX;
      uniform float uMamaCardY;
      uniform vec4 uMamaPane0;
      uniform vec4 uMamaPane1;
      uniform vec4 uMamaPane2;
      uniform vec4 uMamaPane3;
    `;
    shader.fragmentShader = shader.fragmentShader.replace("void main() {", `${declarations}\nvoid main() {`);
    const paneClip = `
      vec2 mamaAssemblyPoint = vec2(
        (vMapUv.x - 0.5) * uMamaCardWidth + uMamaCardX,
        vMapUv.y * uMamaCardHeight + uMamaCardY
      );
      bool insideMamaPane =
        (mamaAssemblyPoint.x >= uMamaPane0.x && mamaAssemblyPoint.x <= uMamaPane0.z && mamaAssemblyPoint.y >= uMamaPane0.y && mamaAssemblyPoint.y <= uMamaPane0.w) ||
        (mamaAssemblyPoint.x >= uMamaPane1.x && mamaAssemblyPoint.x <= uMamaPane1.z && mamaAssemblyPoint.y >= uMamaPane1.y && mamaAssemblyPoint.y <= uMamaPane1.w) ||
        (mamaAssemblyPoint.x >= uMamaPane2.x && mamaAssemblyPoint.x <= uMamaPane2.z && mamaAssemblyPoint.y >= uMamaPane2.y && mamaAssemblyPoint.y <= uMamaPane2.w) ||
        (mamaAssemblyPoint.x >= uMamaPane3.x && mamaAssemblyPoint.x <= uMamaPane3.z && mamaAssemblyPoint.y >= uMamaPane3.y && mamaAssemblyPoint.y <= uMamaPane3.w);
      if (!insideMamaPane) discard;
    `;
    shader.fragmentShader = shader.fragmentShader.replace("#include <alphatest_fragment>", `${paneClip}\n#include <alphatest_fragment>`);
  };
  material.needsUpdate = true;
  mama.mesh.castShadow = false;
}

function addMamaWindowClues(d, mama, window) {
  if (!mama) return null;
  const revealState = { level: 0, target: 0 };
  mama.group.visible = false;
  mama.group.scale.setScalar(0.001);
  const reveal = () => {
    mama.group.visible = true;
    revealState.target = 1;
    mama.bounce();
    window?.warm(0.24);
    d.sceneMood?.warm(0.05);
    d.ctx.sound.glow();
  };
  const warmBlanket = () => {
    reveal();
    window?.warm(0.18);
    d.ctx.sound.glow();
  };
  if (d.objects.mama) d.objects.mama.onTap = reveal;
  d.action("mama", "reveal", reveal);
  d.hotspot(mama, "tail", [0.02, 0.08, 0.38, 0.52], { label: "fox tail clue", radius: 0.14, onTap: reveal, glow: 0xffd47a });
  d.hotspot(mama, "blanket", [0.25, 0.25, 0.56, 0.38], { label: "yellow blanket", radius: 0.15, onTap: warmBlanket, glow: 0xffd47a });
  d.action("tail", "reveal", reveal);
  d.action("blanket", "warm", warmBlanket);
  mama.mesh.renderOrder = 3;
  mama.material.depthTest = false;
  mama.material.depthWrite = false;
  clipMamaToWindowPanes(mama, window);
  d.updaters.push((dt) => {
    revealState.level = lerp(revealState.level, revealState.target, Math.min(1, dt * 3.4));
    mama.group.scale.setScalar(Math.max(0.001, revealState.level));
  });
  return { reveal, warmBlanket };
}

function addSceneMood(d, id) {
  const presets = {
    "sky-nursery": [0xffd47a, 0.025], "window-map": [0xffd47a, 0.03], "cloud-boat": [0xa998e8, 0.035],
    "first-window": [0x6878a8, 0.035], "second-window": [0x6f6b9e, 0.045], "third-window": [0xffc96d, 0.025],
    "choice-board": [0xffd47a, 0.04], "golden-path": [0xffd47a, 0.065], "descent": [0xffa87d, 0.055], "homecoming": [0xffd995, 0.085],
  };
  const [color, base] = presets[id] || [0xffd47a, 0.035];
  const wash = new THREE.Mesh(new THREE.PlaneGeometry(1.32, 1.08), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: base, depthWrite: false }));
  wash.position.set(0, 0.28, -0.52);
  d.group.add(wash);
  const state = { level: base, target: base, pulse: 0 };
  d.updaters.push((dt, t) => {
    state.level = lerp(state.level, state.target, Math.min(1, dt * 2.4));
    state.pulse = Math.max(0, state.pulse - dt * 1.8);
    wash.material.opacity = state.level + Math.sin(state.pulse * Math.PI) * 0.035;
  });
  d.sceneMood = {
    warm(amount = 0.16) { state.target = Math.min(0.2, base + amount); state.pulse = 1; },
    shadow(amount = 0.04) { state.target = Math.max(0.01, base - amount); },
    pulse(amount = 0.06) { state.pulse = 1; state.target = Math.min(0.18, base + amount); },
  };
  return d.sceneMood;
}

function common(d, id) {
  const card = backCard(d, id, { width: 1.16, z: -0.56, name: "sky", label: "sky" });
  addSceneMood(d, id);
  return card;
}

function homecoming(ctx, sleeping = false) {
  const d = new Diorama(ctx);
  common(d, "homecoming");
  // P10 is a completed embrace asset: both faces, hands and the yellow
  // blanket contact must be readable in the first frame. Do not render a
  // standing Mama plus a separate hero over an empty blanket.
  const hug = addMamaHugComposite(d, { x: 0.08, y: 0.03, z: 0.28, width: 0.48 });
  const star = P.makeStar(0.04, { lit: true });
  star.group.position.set(0.4, 0.57, -0.1);
  d.add(star.group, { pop: "rise", delay: 0.5, name: "home-star", label: "home star", radius: 0.1, onTap: () => { star.twinkle(); d.ctx.sound.sparkle(); } });
  d.updaters.push((dt, t) => star.update(dt, t));
  d.action("home-star", "twinkle", () => { star.twinkle(); d.ctx.sound.sparkle(); });
  if (hug) {
    d.action("mama", "hold", hug.hold);
    d.action("mama", "open", hug.hold);
    d.onNarrationEnd(() => {
      d.after(180, hug.hold);
      d.after(650, () => d.objects["home-star"]?.actions?.twinkle?.());
    });
  }
  // The composite has no separate hero controller; its registered hold/warm
  // callbacks are scheduled from the real narration-end event above. The
  // callback wiring, not a boolean marker, is the executable P10 evidence.
  if (sleeping) d.every(2.7, () => d.ctx.sound.chime(6, 0.14));
  return d;
}

const builders = {
  "sky-nursery": (ctx) => {
    const d = new Diorama(ctx);
    common(d, "sky-nursery");
    addCloudPlatform(d, { x: -0.03, y: 0.14, z: 0.12 });
    addStarHouse(d, { x: -0.29, y: 0.38, z: 0.2 });
    const hero = paperHero(d, new THREE.Vector3(0.01, 0.42, 0.34), { scale: 0.9, width: 0.3 });
    addNameStar(d, { x: 0.13, y: 0.39, z: 0.46, hero });
    if (hero) runStorySequence(d, hero, [{ action: "lookAt", target: "star-house", trigger: "on-enter", durationMs: 700 }, { action: "moveTo", target: "platform", trigger: "after-narration", durationMs: 850 }, { action: "hold", target: "badge", trigger: "after-narration", durationMs: 650 }]);
    return d;
  },

  "window-map": (ctx) => {
    const d = new Diorama(ctx);
    common(d, "window-map");
    addCloudGate(d, { x: -0.22, y: 0.3, z: 0.18 });
    // The three homes are painted directly into window-map.jpg; keep only invisible hit zones here.
    const windows = addCandidateWindows(d, { y: 0.25, z: 0.04, visual: false });
    const moonwan = namedFriend(d, "moonwan", { name: "moonwan", label: "Moonwan", width: 0.18, x: 0.36, y: 0.31, z: 0.1, delay: 0.28, radius: 0.14 });
    const hero = paperHero(d, new THREE.Vector3(-0.3, 0.18, 0.28));
    addNameStar(d, { x: -0.17, y: 0.27, z: 0.42, hero });
    d.action("gate", "open", () => { windows.a.pulse(); windows.b.pulse(); windows.c.pulse(); });
    if (moonwan) d.action("moonwan", "explain", () => { moonwan.bounce(); d.objects.gate?.actions?.open?.(); d.objects.windows?.actions?.reveal?.(); });
    if (hero) runStorySequence(d, hero, [{ action: "lookAt", target: "candidate-windows", trigger: "on-enter", durationMs: 900 }, { action: "hold", target: "badge", trigger: "after-narration", durationMs: 500 }]);
    return d;
  },

  "cloud-boat": (ctx) => {
    const d = new Diorama(ctx);
    common(d, "cloud-boat");
    const boat = addCloudBoat(d, { x: -0.08, y: 0.22, z: 0.14 });
    const tuantuan = namedFriend(d, "tuantuan", { name: "tuantuan", label: "Tuantuan", width: 0.22, x: 0.3, y: 0.35, z: 0.08, delay: 0.28, radius: 0.17, onTap: () => boat?.float() });
    addPageHome(d, "candidate-window-a", "p3-home-a", { x: 0.3, y: 0.35, z: 0.16, width: 0.25, label: "first home" });
    const hero = paperHero(d, new THREE.Vector3(-0.12, 0.3, 0.29), { scale: 0.8 });
    bindHeroToCloudBoat(d, hero, boat);
    if (hero) runStorySequence(d, hero, [{ action: "hop", target: "boat", trigger: "on-enter", durationMs: 700 }, { action: "moveTo", target: "candidate-window-a", trigger: "after-narration", durationMs: 1100 }]);
    if (tuantuan) d.action("tuantuan", "build", () => { tuantuan.bounce(); boat?.float(); d.ctx.sound.pop(1.0); });
    return d;
  },

  "first-window": (ctx) => {
    const d = new Diorama(ctx);
    common(d, "first-window");
    const firstHome = addPageHome(d, "candidate-window-a", "p3-home-a", { x: 0.25, y: 0.34, z: 0.16, width: 0.28, label: "first home" });
    addSignalObject(d, "spoon", "spoon", { x: 0.04, y: 0.2, z: 0.2 });
    const jiujiu = namedFriend(d, "jiujiu", { name: "jiujiu", label: "Jiujiu", width: 0.17, x: 0.31, y: 0.38, z: 0.03, delay: 0.32, radius: 0.13 });
    const hero = paperHero(d, new THREE.Vector3(-0.3, 0.18, 0.28));
    d.action("candidate-window-a", "listen", () => firstHome.pulse());
    if (jiujiu) d.action("jiujiu", "listen", () => { jiujiu.bounce(); firstHome.setGlow(0.3); });
    if (hero) runStorySequence(d, hero, [{ action: "lookAt", target: "candidate-window-a", trigger: "on-enter", durationMs: 700 }, { action: "react", target: "unsure", trigger: "after-narration", durationMs: 550 }]);
    return d;
  },

  "second-window": (ctx) => {
    const d = new Diorama(ctx);
    common(d, "second-window");
    const secondHome = addPageHome(d, "candidate-window-b", "p5-home-b", { x: -0.18, y: 0.35, z: 0.16, width: 0.26, label: "second home" });
    addPageHome(d, "candidate-window-c", "p5-home-c", { x: 0.29, y: 0.35, z: 0.17, width: 0.27, signal: "fox", label: "third home" });
    addSignalObject(d, "bells", "bells", { x: 0.02, y: 0.22, z: 0.2 });
    const blocker = addCloudBlocker(d, { x: 0.34, y: 0.34, z: 0.24 });
    const tuantuan = namedFriend(d, "tuantuan", { name: "tuantuan", label: "Tuantuan", width: 0.21, x: -0.31, y: 0.58, z: 0.05, delay: 0.3, radius: 0.16 });
    const hero = paperHero(d, new THREE.Vector3(-0.08, 0.18, 0.28));
    d.action("candidate-window-b", "listen", () => secondHome.pulse());
    if (tuantuan) d.action("tuantuan", "clear", () => { tuantuan.bounce(); blocker.clear(); });
    if (hero) runStorySequence(d, hero, [{ action: "lookAt", target: "candidate-window-b", trigger: "on-enter", durationMs: 850 }, { action: "moveTo", target: "candidate-window-c", trigger: "after-narration", durationMs: 950 }]);
    return d;
  },

  "third-window": (ctx) => {
    const d = new Diorama(ctx);
    common(d, "third-window");
    const window = addMamaWindow(d, { x: 0.22, y: 0.22, z: 0.2, width: 0.78 });
    const mama = mamaFigure(d, "mama", { parent: window?.assembly || null, x: 0.1, y: -0.17, z: 0.006, width: 0.6, name: "mama", label: "Mama", hidden: true });
    const clues = addMamaWindowClues(d, mama, window);
    const jiujiu = namedFriend(d, "jiujiu", { name: "jiujiu", label: "Jiujiu", width: 0.15, x: -0.3, y: 0.4, z: 0.26, delay: 0.34, radius: 0.12 });
    const support = sceneCard(d, "cloud-platform", { x: -0.32, y: 0.01, z: 0.27, width: 0.5, name: "p6-cloud-support", label: "soft cloud support", radius: 0.2, delay: 0.2, useSceneCard: false });
    if (support) support.mesh.renderOrder = 4;
    const hero = paperHero(d, new THREE.Vector3(-0.32, 0.2, 0.34), { scale: 0.92, width: 0.42, turn: -0.14 });
    if (hero) hero.card.mesh.renderOrder = 5;
    addNameStar(d, { x: -0.02, y: 0.34, z: 0.44, hero });
    if (jiujiu) d.action("jiujiu", "point", () => { jiujiu.bounce(); window?.warm(0.12); d.ctx.sound.chime(5, 0.28); });
    if (hero) runStorySequence(d, hero, [{ action: "lookAt", target: "mama", trigger: "on-enter", durationMs: 800 }, { action: "reach", target: "badge", trigger: "after-narration", durationMs: 700 }]);
    return d;
  },

  "choice-board": (ctx) => {
    const d = new Diorama(ctx);
    common(d, "choice-board");
    // choice-board.webp is an open cloud-and-stars stage with no baked homes.
    // The three identities below are real transparent page assets, not square
    // vocabulary cards and not a second copy of the window-map background.
    const firstHome = addPageHome(d, "candidate-window-a", "p3-home-a", { x: -0.34, y: 0.33, z: 0.08, width: 0.25, label: "first home" });
    const secondHome = addPageHome(d, "candidate-window-b", "p5-home-b", { x: 0, y: 0.33, z: 0.09, width: 0.24, label: "second home" });
    const thirdHome = addPageHome(d, "candidate-window-c", "p5-home-c", { x: 0.34, y: 0.33, z: 0.1, width: 0.25, signal: "fox", label: "third home" });
    firstHome.setGlow(0.44);
    secondHome.setGlow(0.44);
    thirdHome.setGlow(0.46);

    // The clue props are displayed beside their homes and only answer through
    // the corresponding spoon/bells semantic actions or a direct tap.
    const spoon = addSignalObject(d, "spoon", "spoon", { x: -0.25, y: 0.56, z: 0.22 });
    const bells = addSignalObject(d, "bells", "bells", { x: 0.08, y: 0.56, z: 0.22 });
    spoon?.scale.setScalar(0.48);
    bells?.scale.setScalar(0.46);

    const moonwan = namedFriend(d, "moonwan", { name: "moonwan", label: "Moonwan", width: 0.17, x: -0.38, y: 0.73, z: 0.12, delay: 0.34, radius: 0.14 });
    const hero = paperHero(d, new THREE.Vector3(-0.06, 0.13, 0.36), { scale: 0.8, width: 0.24, turn: -0.08 });
    const badge = addNameStar(d, { x: -0.06, y: 0.31, z: 0.44, hero });

    // candidate-window-c is a light-column anchor, not the house centre. The
    // thread begins at the name star, passes through that light, and continues
    // below the cloud edge toward page 8; it never targets Moonwan's origin.
    if (thirdHome?.card) {
      d.objects["candidate-window-c"].anchor = () => thirdHome.card.worldPoint(0.5, 0.58, 0.16);
    }
    const thread = addGoldenThread(d, { visible: 0.035, tail: [0.34, -0.12] });
    if (badge && thread) thread.setStart(targetPoint(d, "badge"));
    if (thirdHome && thread) thread.setEnd(targetPoint(d, "candidate-window-c"));

    const chooseThird = () => {
      firstHome.setGlow(0.16);
      secondHome.setGlow(0.16);
      thirdHome.setGlow(1);
      hero?.reach();
      d.sceneMood?.warm(0.15);
      d.ctx.sound.glow();
    };
    d.action("candidate-window-c", "reveal", () => { thirdHome.pulse(); d.sceneMood?.warm(0.1); });
    d.action("candidate-window-c", "choose", chooseThird);

    let threadTied = false;
    const tieThread = d.objects.thread?.actions?.tie;
    const tieOnce = () => {
      if (threadTied) return;
      threadTied = true;
      tieThread?.();
    };
    if (moonwan) d.action("moonwan", "tie", () => { moonwan.bounce(); tieOnce(); });
    d.action("thread", "tie", tieOnce);
    if (hero) runStorySequence(d, hero, [
      { action: "lookAt", target: "candidate-window-c", trigger: "on-enter", durationMs: 850 },
      { action: "hold", target: "badge", trigger: "after-narration", durationMs: 600 },
      { action: "reach", target: null, trigger: "after-narration", durationMs: 700 },
    ]);
    return d;
  },

  "golden-path": (ctx) => {
    const d = new Diorama(ctx);
    common(d, "golden-path");
    const thread = addGoldenThread(d, { from: [-0.28, 0.88], to: [0.36, 0.18], visible: 0.86 });
    addCloudSteps(d, { x: -0.01, y: 0.14, z: 0.14 });
    const moonwan = namedFriend(d, "moonwan", { name: "moonwan", label: "Moonwan", width: 0.18, x: 0.18, y: 0.5, z: 0.12, delay: 0.3, radius: 0.14 });
    const tuantuan = namedFriend(d, "tuantuan", { name: "tuantuan", label: "Tuantuan", width: 0.21, x: -0.32, y: 0.30, z: 0.08, delay: 0.27, radius: 0.16 });
    const hero = paperHero(d, new THREE.Vector3(-0.13, 0.36, 0.3), { scale: 0.8 });
    addStarTicketHandoff(d, { giver: moonwan, hero, x: 0.1, y: 0.48, z: 0.24 });
    if (hero && thread) thread.setStart(targetPoint(d, "xiaoli"));
    if (thread) thread.setEnd(targetPoint(d, "path"));
    if (moonwan) d.action("moonwan", "hold", () => { moonwan.bounce(); d.objects.ticket?.actions?.hold?.(); });
    if (tuantuan) d.action("tuantuan", "build", () => { tuantuan.bounce(); d.objects.path?.actions?.build?.(); });
    if (hero) runStorySequence(d, hero, [
      { action: "lookAt", target: "path", trigger: "on-enter", durationMs: 650 },
      { action: "hold", target: "ticket", trigger: "after-narration", durationMs: 700 },
      { action: "moveTo", target: "path", trigger: "after-narration", durationMs: 950 },
    ]);
    return d;
  },

  "descent": (ctx) => {
    const d = new Diorama(ctx);
    common(d, "descent");
    const thread = addGoldenThread(d, { from: [-0.14, 0.91], to: [0.32, 0.18], visible: 0.9 });
    const mama = mamaFigure(d, "mama-open", { x: 0.32, y: 0.13, z: 0.17, width: 0.26, name: "mama", label: "Mama" });
    const jiujiu = namedFriend(d, "jiujiu", { name: "jiujiu", label: "Jiujiu", width: 0.17, x: -0.34, y: 0.38, z: 0.03, delay: 0.28, radius: 0.13 });
    const hero = paperHero(d, new THREE.Vector3(-0.14, 0.91, 0.27), { scale: 0.8 });
    if (hero && thread) thread.setStart(targetPoint(d, "xiaoli"));
    if (mama && thread) thread.setEnd(targetPoint(d, "mama"));
    if (mama) d.action("mama", "open", () => { mama.bounce(); d.sceneMood?.warm(0.1); });
    if (jiujiu) d.action("jiujiu", "lead", () => jiujiu.bounce());
    d.onNarrationEnd(() => d.after(120, () => d.objects.mama?.actions?.open?.()));
    if (hero) runStorySequence(d, hero, [{ action: "slide", target: "thread", trigger: "on-enter", durationMs: 1500 }, { action: "lookAt", target: "mama", trigger: "after-narration", durationMs: 700 }]);
    return d;
  },

  "homecoming": (ctx) => homecoming(ctx, false),
  end: (ctx) => homecoming(ctx, true),
};

export default builders;
