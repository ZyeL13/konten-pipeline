// Deterministic character animation evaluator (JS mirror of evaluate.py).
// Contract: no clock reads, seeded blink only, frame-rate independent,
// state axes separate: body / expression / mouth / blink / gesture.
const BODY_POSES = {idle:"berdiri",walking:"jalan",running:"lari",
  sitting:"duduk-bosan",crossing:"silang",scratching:"garuk-kepala",
  celebrating:"jempol",disappointed:"duduk-capek",turning:"samping"};
const EXPRESSIONS = {neutral:"wajah-netral",angry:"wajah-marah",
  surprised:"wajah-kaget",smug:"wajah-senyum",tired:"wajah-capek",sad:"wajah-tunduk"};
const MOUTH = {closed:"hook-closed",half:"hook-half",wide:"hook-wide",o:"hook-o"};
const GESTURES = {open_palm:"hook",pointing:"nunjuk",explaining:"hook",
  questioning:"skeptis",shrugging:"hook",annoyed:"tegas",concluding:"jempol",
  thinking:"mikir",surprised:"kaget",tired:"capek"};
const VISEME = {a:"wide",e:"half",i:"half",o:"o",u:"o",
  m:"closed",b:"closed",p:"closed",sil:"closed"};

function blinkAt(t, seed) {
  const cycle = Math.floor(t / 2.7);
  const frac = t - cycle * 2.7;
  const jitter = (((seed * 2654435761 + cycle * 40503) % 1000) + 1000) % 1000 / 1000;
  const start = 2.2 + jitter * 0.45;
  return start <= frac && frac <= start + 0.12;
}

function evaluate(t, inputs, seed) {
  const inp = inputs || {};
  seed = seed === undefined ? 1 : seed;
  const body = inp.body || "idle";
  let x = 0, y = 0, scaleY = 1, rot = 0, flip = false;
  if (body === "walking" || body === "running") {
    const f = body === "running" ? 9 : 6;
    y -= Math.abs(Math.sin(t * f)) * (body === "running" ? 22 : 12);
    rot = 0.03 * Math.sin(t * f) * 180 / Math.PI;
    x += Math.sin(t * 0.55) * 190;
    flip = Math.cos(t * 0.55) < 0;
    scaleY = 1 + 0.02 * Math.sin(t * f * 2);
  } else if (body === "celebrating") {
    y -= Math.abs(Math.sin(t * 5)) * 26;
    rot = 0.04 * Math.sin(t * 5) * 180 / Math.PI;
  } else if (body === "scratching") {
    rot = 0.03 * Math.sin(t * 5) * 180 / Math.PI;
    scaleY = 1 + 0.012 * Math.sin(t * 2.2);
  } else {
    scaleY = 1 + 0.012 * Math.sin(t * 2.2) + 0.004 * Math.sin(t * 3.71);
    x += 4 * Math.sin(t * 0.9) + 1.6 * Math.sin(t * 2.357);
    rot = (0.01 * Math.sin(t * 1.3) + 0.004 * Math.sin(t * 3.403)) * 180 / Math.PI;
  }
  if (inp.gesture in GESTURES && !inp.talking) {
    const start = inp.gesture_start === undefined ? 0 : inp.gesture_start;
    const dur = inp.gesture_dur === undefined ? 2 : inp.gesture_dur;
    const local = t - start;
    const entry = Math.min(1, Math.max(0, local / 0.25));
    const exit = Math.min(1, Math.max(0, (dur - local) / 0.25));
    const env = Math.min(entry, exit);
    const ease = env * env * (3 - 2 * env);
    const prof = {explaining:[5,1.7,4,2.3,0],questioning:[3,1.1,2,1.9,-2],
      shrugging:[2,2.6,10,2.6,2.5],pointing:[6,2.1,3,2.9,0],
      annoyed:[1.5,0.8,1,1.4,0],concluding:[3,1.3,5,2.0,0]}[inp.gesture] || [3,1.3,3,2.0,0];
    const sway = prof[0]*Math.sin(t*prof[1]) + 0.4*prof[0]*Math.sin(t*prof[1]*2.618);
    const bob = prof[2]*Math.abs(Math.sin(t*prof[3]));
    const item = {asset: "avatar-pack/" + GESTURES[inp.gesture],
      x: x + sway*ease, y: y - 14*ease - bob*ease, scale_y: scaleY,
      rotation_deg: rot + prof[4]*ease, flip,
      alpha: ease, gesture_env: ease};
    if (local < 0 || local > dur) return evaluate(t, {body: "idle"}, seed);
    if (inp.prev_gesture in GESTURES &&
        GESTURES[inp.prev_gesture] !== GESTURES[inp.gesture] &&
        local >= 0 && local < 0.3) {
      const k = local / 0.3;
      const old = evaluate(t, {gesture: inp.prev_gesture,
        gesture_start: start - dur, gesture_dur: dur + 0.3}, seed)[0];
      old.alpha = 1 - k; old.gesture_env = 1 - k;
      item.alpha = k;
      return [old, item];
    }
    return [item];
  }
  if (inp.talking) {
    const amp = inp.amplitude || 0;
    let mouth;
    if (inp.phoneme in VISEME) mouth = VISEME[inp.phoneme];
    else if (amp < 0.04) mouth = "closed";
    else if (amp < 0.24) mouth = "half";
    else mouth = "wide";
    const asset = (blinkAt(t, seed) && mouth !== "wide") ? "hook-blink" : MOUTH[mouth];
    return [{asset: "avatar-pack/" + asset, x, y, scale_y: scaleY,
             rotation_deg: rot, flip, mouth}];
  }
  let asset = BODY_POSES[body] || "berdiri";
  if (body === "turning" && Math.floor(t * 1.4) % 3 === 1) asset = "belakang";
  if (inp.gesture === "pointing") { asset = "nunjuk-kamera"; x += 8 * Math.sin(t * 3); }
  if (inp.expression in EXPRESSIONS && body === "idle") asset = EXPRESSIONS[inp.expression];
  return [{asset: "sprite-pack/" + asset, x, y, scale_y: scaleY,
           rotation_deg: rot, flip}];
}
if (typeof module !== "undefined") module.exports = {evaluate};
