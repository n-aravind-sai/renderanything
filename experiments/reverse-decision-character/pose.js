import { Matrix4, Quaternion, Vector3 } from 'three';

export const UPPER = 0.62;
export const LOWER = 0.59;
export const DURATION = 3.8;
export const CONTACT = 1.65;
export const HOLD = 3.1;
export const HAND_LENGTH = 0.225;
export const WATCH_RADIUS = 0.142;
export const WATCH_LUG = 0.187;

const UP = new Vector3(0, 1, 0);
const restGrip = new Vector3(0.66, 1.64, 0.18);
const standGrip = new Vector3(0.98, 2.28, 0.65);
const holdGrip = new Vector3(1.01, 2.78, 0.75);
const standDirection = new Vector3(0.78, -0.20, 0.60).normalize();
const holdDirection = new Vector3(0.64, 0.46, 0.62).normalize();

function ease(t, a, b) {
  const x = Math.max(0, Math.min(1, (t - a) / (b - a)));
  return x * x * (3 - 2 * x);
}

export function elbowFor(shoulder, wrist, pole) {
  const line = wrist.clone().sub(shoulder);
  const length = line.length();
  if (length >= UPPER + LOWER || length <= Math.abs(UPPER - LOWER)) {
    throw new Error(`Wrist target outside the arm's range (${length.toFixed(3)})`);
  }
  line.divideScalar(length);
  const bendDirection = pole.clone().addScaledVector(line, -pole.dot(line)).normalize();
  const joint = (UPPER ** 2 - LOWER ** 2 + length ** 2) / (2 * length);
  const height = Math.sqrt(UPPER ** 2 - joint ** 2);
  return shoulder.clone().addScaledVector(line, joint).addScaledVector(bendDirection, height);
}

export function solveLimb(hip, target, bend, upper, lower) {
  const direction = target.clone().sub(hip).normalize();
  const length = Math.max(Math.abs(upper-lower)+.004, Math.min(upper+lower-.004, hip.distanceTo(target)));
  const end = hip.clone().addScaledVector(direction,length);
  const h = (upper*upper-lower*lower+length*length)/(2*length);
  const plane = bend.clone().addScaledVector(direction,-bend.dot(direction)).normalize();
  return { end, joint: hip.clone().addScaledVector(direction,h).addScaledVector(plane,Math.sqrt(upper*upper-h*h)) };
}

export function legRotation(from,to) {
  const along=to.clone().sub(from).normalize();
  const side=new Vector3(1,0,0).addScaledVector(along,-along.x).normalize();
  return new Quaternion().setFromRotationMatrix(new Matrix4().makeBasis(side,along,side.clone().cross(along)));
}

export function pickup(t) {
  const reach = ease(t, 0.48, CONTACT);
  const lift = ease(t, 1.82, HOLD);
  const pinch = ease(t, 1.45, CONTACT);
  const turn = ease(t, 0.08, 0.92);
  const react = ease(t, 2.95, 3.65);
  const posture = reach * (1 - lift);
  const shoulder = new Vector3(0.484 + 0.057 * posture, 3.02 - 0.07 * posture, 0.031 + 0.05 * posture);
  const watchLug = standGrip.clone().lerp(holdGrip, lift);
  const direction = new Vector3(0.07, -0.96, 0.27).normalize().lerp(standDirection, reach).lerp(holdDirection, lift).normalize();
  const contact = restGrip.clone().lerp(watchLug, reach);
  const wrist = contact.clone().addScaledVector(direction, -HAND_LENGTH);
  const elbow = elbowFor(shoulder, wrist, new Vector3(0.68, -0.91, -0.13));
  return {
    shoulder, elbow, wrist, contact, watchLug, direction, pinch, posture,
    headYaw: 0.10 + 0.45 * turn - 0.31 * react,
    headPitch: 0.24 * turn * (1 - lift) - 0.14 * react,
    rotation: new Quaternion().setFromUnitVectors(UP, direction),
  };
}

export function checkPickup() {
  for (let frame = 0; frame <= DURATION * 60; frame++) {
    const t = frame / 60;
    const p = pickup(t);
    if (Math.abs(p.shoulder.distanceTo(p.elbow) - UPPER) > 1e-8 ||
        Math.abs(p.elbow.distanceTo(p.wrist) - LOWER) > 1e-8) throw new Error('Arm lengths changed');
    const end = new Vector3(0, HAND_LENGTH, 0).applyQuaternion(p.rotation).add(p.wrist);
    if (end.distanceTo(p.contact) > 1e-8) throw new Error('Finger contact slipped');
    if (t >= CONTACT && end.distanceTo(p.watchLug) > 1e-8) throw new Error('Watch detached after the pinch');
  }
}
