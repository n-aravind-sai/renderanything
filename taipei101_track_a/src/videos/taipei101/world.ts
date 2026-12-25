// 3D world for Taipei 101 Track A: stepped pagoda skyscraper with flexing tiers, open cutaway damper bay
// (728-ton gold sphere + 4 steel suspension cables + 8 hydraulic viscous dampers), Taipei city blocks,
// skateboard balance prop, observation deck guardrail, procedural painted textures & two-tone cel shader.
import * as THREE from "three";
import { towerGlassTex, goldDamperTex, plazaStoneTex, cityBlockTex, deckWoodTex, rep } from "./textures";
import { LIGHTS, LOOK, LightPreset } from "./lights";
import { TONE, CHAR, twoTone, untone } from "./shade";
import { NOINK } from "./ink";
import { Pool, Actor, Fx, stageCast, Stage } from "./cast";
import { camAt, SHOTS, towerState } from "./story";

const SKY_VERT = /* glsl */ `varying vec3 vDir; void main(){ vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const SKY_FRAG = /* glsl */ `
uniform vec3 uSkyC[5]; uniform float uSkyE[5];
varying vec3 vDir;
void main() {
  float el = degrees(asin(clamp(vDir.y, -1.0, 1.0)));
  vec3 c = uSkyC[0];
  for (int i = 0; i < 4; i++) c = mix(c, uSkyC[i + 1], smoothstep(uSkyE[i], uSkyE[i + 1], el));
  gl_FragColor = vec4(c, 1.0);
}`;

const lam = (color: THREE.ColorRepresentation, map: THREE.Texture | null = null, liftK = 1) =>
  twoTone(new THREE.MeshLambertMaterial({ color, map }), liftK);

const cableBetween = (a: THREE.Vector3, b: THREE.Vector3, r = 0.08) => {
  const len = Math.max(0.01, a.distanceTo(b));
  const m = new THREE.Matrix4();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize());
  m.compose(a.clone().add(b).multiplyScalar(0.5), q, new THREE.Vector3(r, len, r));
  return m;
};

export class Taipei101World {
  root = new THREE.Group();
  private sun: THREE.DirectionalLight;
  private skyMat: THREE.ShaderMaterial;
  private skyMesh: THREE.Mesh;
  private tierGroups: THREE.Group[] = [];
  private damperBayGroup: THREE.Group;
  private goldBall: THREE.Mesh;
  private cables: THREE.Mesh[] = [];
  private pistons: THREE.Mesh[] = [];
  private skateboardGroup: THREE.Group;
  private pool = new Pool();
  private actors: Actor[] = [];
  private fxs: Fx[] = [];
  private lastLight: "day" | "golden" = "day";

  constructor() {
    // 1. Directional Sun + Ambient/Hemi
    this.sun = new THREE.DirectionalLight("#fff3e0", 2.8);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.camera.near = 5;
    this.sun.shadow.camera.far = 260;
    const sc = 75;
    this.sun.shadow.camera.left = -sc;
    this.sun.shadow.camera.right = sc;
    this.sun.shadow.camera.top = sc;
    this.sun.shadow.camera.bottom = -sc;
    this.root.add(this.sun);
    this.root.add(this.sun.target);

    // 2. Sky Dome (on NOINK layer so InkPass doesn't outline it)
    const skyCols = LOOK.day.sky.c.map((c) => untone(c));
    this.skyMat = new THREE.ShaderMaterial({
      vertexShader: SKY_VERT,
      fragmentShader: SKY_FRAG,
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      uniforms: {
        uSkyC: { value: skyCols },
        uSkyE: { value: LOOK.day.sky.e },
      },
    });
    this.skyMesh = new THREE.Mesh(new THREE.SphereGeometry(500, 32, 20), this.skyMat);
    this.skyMesh.layers.set(NOINK);
    this.root.add(this.skyMesh);

    // 3. Plaza Ground & Taipei City Surroundings
    const plazaMat = lam("#ffffff", rep(plazaStoneTex(), 18, 18));
    const ground = new THREE.Mesh(new THREE.BoxGeometry(240, 2, 240), plazaMat);
    ground.position.set(0, -1, 0);
    ground.receiveShadow = true;
    this.root.add(ground);

    // City blocks around Taipei 101
    const cityConfigs: [number, number, number, number, number, string, string][] = [
      [-28, -22, 16, 22, 14, "#d6cbb8", "#6d5f4e"],
      [28, -24, 15, 28, 15, "#c5d1d8", "#4e5c69"],
      [-34, 12, 14, 18, 16, "#dec3a6", "#7a5b44"],
      [32, 10, 16, 20, 14, "#d0d4c8", "#576150"],
      [-55, -50, 22, 34, 20, "#bfc8d4", "#475569"],
      [54, -46, 24, 30, 18, "#d4c3b4", "#6e5c4d"],
      [0, -48, 20, 25, 18, "#cad3d9", "#4f5c66"],
    ];
    cityConfigs.forEach(([x, z, w, h, d, col, trim], idx) => {
      const m = lam("#ffffff", rep(cityBlockTex(`city_${idx}`, col, trim), 2, Math.max(2, Math.round(h / 8))));
      const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
      b.position.set(x, h / 2, z);
      b.castShadow = true;
      b.receiveShadow = true;
      this.root.add(b);
    });

    // Stylized trees along the plaza edges
    const trunkMat = lam("#7a4f33");
    const leafMat = lam("#5ca348");
    const treePositions: [number, number][] = [
      [-14, 14], [-15, 22], [14, 15], [15, 23], [-19, -4], [19, -5],
    ];
    for (const [tx, tz] of treePositions) {
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.38, 2.2, 8), trunkMat);
      trunk.position.set(tx, 1.1, tz);
      trunk.castShadow = true;
      this.root.add(trunk);
      const canopy = new THREE.Mesh(new THREE.IcosahedronGeometry(1.7, 1), leafMat);
      canopy.position.set(tx, 3.0, tz);
      canopy.castShadow = true;
      this.root.add(canopy);
    }

    // 4. Taipei 101 Stepped Pagoda Tiers (flexing hierarchically!)
    const glassMat = lam("#ffffff", rep(towerGlassTex(), 2, 2));
    const trimMat = lam("#2a4046");
    const goldMat = twoTone(new THREE.MeshPhongMaterial({ color: "#e8b339", specular: "#fff2c2", shininess: 45 }));

    // Base plinth (tiers 0..4, y = 0..48 m)
    const baseGroup = new THREE.Group();
    this.root.add(baseGroup);
    this.tierGroups.push(baseGroup);

    const plinth = new THREE.Mesh(new THREE.BoxGeometry(15.5, 14, 15.5), glassMat);
    plinth.position.y = 7;
    plinth.castShadow = true;
    plinth.receiveShadow = true;
    baseGroup.add(plinth);

    // 5 lower flared pagoda segments (each 6.8 m tall, from y=14 to y=48)
    for (let i = 0; i < 5; i++) {
      const tg = new THREE.Group();
      tg.position.y = 14 + i * 6.8;
      const wBot = 12.6 - i * 0.25;
      const wTop = 14.0 - i * 0.25;
      const segGeo = new THREE.CylinderGeometry(wTop * 0.707, wBot * 0.707, 7.1, 4);
      segGeo.rotateY(Math.PI / 4);
      const seg = new THREE.Mesh(segGeo, glassMat);
      seg.position.y = 3.35;
      seg.castShadow = true;
      seg.receiveShadow = true;
      tg.add(seg);

      // Gold ruyi coin medallion on front face
      const coin = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.1, 0.35, 16), goldMat);
      coin.rotation.x = Math.PI / 2;
      coin.position.set(0, 3.4, wTop * 0.5 + 0.15);
      tg.add(coin);

      this.tierGroups[this.tierGroups.length - 1].add(tg);
      // Convert local y inside previous tier
      if (i > 0) tg.position.y = 6.8;
      this.tierGroups.push(tg);
    }

    // 5. Cutaway Damper Observation Bay (y = 48..64 m, open front for clear viewing!)
    this.damperBayGroup = new THREE.Group();
    this.damperBayGroup.position.y = 6.8;
    this.tierGroups[this.tierGroups.length - 1].add(this.damperBayGroup);
    this.tierGroups.push(this.damperBayGroup);

    // Observation deck structural collar + wooden floor at local y = 2.05 (world y ≈ 50.05)
    const deckCollar = new THREE.Mesh(new THREE.BoxGeometry(12.6, 2.2, 12.6), trimMat);
    deckCollar.position.y = 0.8;
    deckCollar.castShadow = true;
    deckCollar.receiveShadow = true;
    this.damperBayGroup.add(deckCollar);

    const deckFloorMat = lam("#ffffff", rep(deckWoodTex(), 4, 4));
    const deckFloor = new THREE.Mesh(new THREE.BoxGeometry(12.2, 0.35, 12.2), deckFloorMat);
    deckFloor.position.y = 1.9;
    deckFloor.receiveShadow = true;
    this.damperBayGroup.add(deckFloor);

    // Back wall + side structural columns (front Z+ is open cutaway!)
    const backWall = new THREE.Mesh(new THREE.BoxGeometry(12.2, 13.5, 1.2), trimMat);
    backWall.position.set(0, 8.6, -5.6);
    backWall.castShadow = true;
    backWall.receiveShadow = true;
    this.damperBayGroup.add(backWall);

    for (const cx of [-5.5, 5.5]) {
      for (const cz of [-5.2, 5.2]) {
        const col = new THREE.Mesh(new THREE.BoxGeometry(1.0, 14.0, 1.0), trimMat);
        col.position.set(cx, 8.8, cz);
        col.castShadow = true;
        this.damperBayGroup.add(col);
      }
    }

    // Upper ceiling ring framing the suspension collar
    const ceiling = new THREE.Mesh(new THREE.BoxGeometry(13.0, 1.4, 13.0), trimMat);
    ceiling.position.y = 15.6;
    ceiling.castShadow = true;
    this.damperBayGroup.add(ceiling);

    // Low observation deck guardrail along the front edge
    const railMat = lam("#4a5568");
    const rail = new THREE.Mesh(new THREE.BoxGeometry(11.4, 0.1, 0.1), railMat);
    rail.position.set(0, 2.6, 5.75);
    this.damperBayGroup.add(rail);
    for (let rx = -4.8; rx <= 4.8; rx += 1.6) {
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.55, 8), railMat);
      post.position.set(rx, 2.33, 5.75);
      this.damperBayGroup.add(post);
    }

    // Upper spire crown (y = 16.3..34 local above bay)
    const spireTier = new THREE.Mesh(new THREE.CylinderGeometry(3.8, 5.8, 9, 4), glassMat);
    spireTier.rotation.y = Math.PI / 4;
    spireTier.position.y = 20.8;
    spireTier.castShadow = true;
    this.damperBayGroup.add(spireTier);

    const spire = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 1.2, 14, 8), goldMat);
    spire.position.y = 32;
    spire.castShadow = true;
    this.damperBayGroup.add(spire);

    // 6. The 728-Ton Golden Steel Damper Sphere + 4 Suspension Cables + 8 Hydraulic Pistons
    const sphereMat = twoTone(
      new THREE.MeshPhongMaterial({
        color: "#ffffff",
        map: rep(goldDamperTex(), 1, 1),
        specular: "#fff0b3",
        shininess: 65,
      }),
    );
    this.goldBall = new THREE.Mesh(new THREE.SphereGeometry(3.4, 32, 24), sphereMat);
    this.goldBall.castShadow = true;
    this.goldBall.receiveShadow = true;
    this.damperBayGroup.add(this.goldBall);

    // 4 steel suspension cables + 4 hydraulic damper pistons
    const cableMat = lam("#707a85");
    const pistonMat = lam("#d9534f");
    const unitCyl = new THREE.CylinderGeometry(1, 1, 1, 10);
    for (let i = 0; i < 4; i++) {
      const c = new THREE.Mesh(unitCyl, cableMat);
      c.castShadow = true;
      this.damperBayGroup.add(c);
      this.cables.push(c);

      const p = new THREE.Mesh(unitCyl, pistonMat);
      p.castShadow = true;
      this.damperBayGroup.add(p);
      this.pistons.push(p);
    }

    // 7. Skateboard Prop on Observation Deck (for Shot 3 balance analogy!)
    this.skateboardGroup = new THREE.Group();
    this.skateboardGroup.position.set(0, 2.28, 3.2);
    const deckMesh = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.14, 0.68), lam("#f25c3b"));
    deckMesh.castShadow = true;
    this.skateboardGroup.add(deckMesh);
    for (const wx of [-0.68, 0.68]) {
      for (const wz of [-0.26, 0.26]) {
        const wheel = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.12, 12), lam("#f1f5f9"));
        wheel.rotation.x = Math.PI / 2;
        wheel.position.set(wx, -0.12, wz);
        this.skateboardGroup.add(wheel);
      }
    }
    this.damperBayGroup.add(this.skateboardGroup);
  }

  update(shotId: number, f: number, cam: THREE.PerspectiveCamera, scene: THREE.Scene) {
    const s = SHOTS[shotId - 1];
    const phys = towerState(f);

    // 1. Lighting & Sky Mood
    const lightName = s.light;
    const preset: LightPreset = LIGHTS[lightName];
    const look = LOOK[lightName];

    if (lightName !== this.lastLight) {
      this.lastLight = lightName;
    }

    // Update sky + fog
    const skyCols = look.sky.c.map((c) => untone(c));
    this.skyMat.uniforms.uSkyC.value = skyCols;
    this.skyMat.uniforms.uSkyE.value = look.sky.e;
    scene.fog = new THREE.Fog(untone(preset.fog).getHex(), preset.fogNear, preset.fogFar);

    // Two-tone cel uniforms
    TONE.uLitCol.value.set(...preset.lit);
    TONE.uShadeCol.value.set(...preset.shade);
    TONE.uShadeLift.value.set(...preset.lift);
    TONE.uLambert.value = preset.lambert;
    TONE.uSideK.value = preset.sideK;
    TONE.uTerm.value = preset.term;
    TONE.uBounce.value.set(...look.bounce);
    TONE.uSat.value = look.sat;

    CHAR.uCharTint.value.set(...preset.charTint);
    CHAR.uCharShade.value = preset.charShade;
    CHAR.uGrad.value = preset.charGrad;
    CHAR.uBodyGrad.value = preset.bodyGrad;
    CHAR.uSideTint.value.set(...preset.sideTint);

    // 2. Camera Placement
    const c = camAt(shotId, f);
    cam.position.set(...c.pos);
    cam.fov = c.fov;
    cam.updateProjectionMatrix();
    const target = new THREE.Vector3(...c.look);
    cam.lookAt(target);
    if (c.roll) cam.rotateZ(c.roll);
    cam.updateMatrixWorld();

    // Camera-relative Sun (lights.ts contract)
    const fwd = target.clone().sub(cam.position).normalize();
    const right = new THREE.Vector3().crossVectors(fwd, new THREE.Vector3(0, 1, 0)).normalize();
    const azRad = (preset.az * Math.PI) / 180;
    const elRad = (preset.el * Math.PI) / 180;
    const horiz = new THREE.Vector3()
      .addScaledVector(fwd, Math.cos(azRad))
      .addScaledVector(right, Math.sin(azRad))
      .normalize();
    const sunDir = horiz.multiplyScalar(Math.cos(elRad)).add(new THREE.Vector3(0, Math.sin(elRad), 0)).normalize();
    this.sun.position.copy(target).addScaledVector(sunDir, 90);
    this.sun.target.position.copy(target);
    this.sun.target.updateMatrixWorld();
    this.sun.shadow.bias = preset.bias;
    this.sun.shadow.normalBias = preset.normalBias;

    // Keep sky centered on camera
    this.skyMesh.position.copy(cam.position);

    // 3. Tower Flex & Damper Pendulum Physics
    const flexAngle = phys.wind * 0.011; // subtle progressive bend per tier
    for (let i = 1; i < this.tierGroups.length; i++) {
      this.tierGroups[i].rotation.z = -flexAngle * (i === this.tierGroups.length - 1 ? 1.3 : 1.0);
    }
    this.root.updateMatrixWorld(true);
    const bayWorldMat = this.damperBayGroup.matrixWorld;

    // Gold sphere hangs from ceiling (y=15.0) at resting local y=8.0, swings along X
    const ballPos = new THREE.Vector3(phys.ballOffset * 0.9, 8.2 + 0.12 * phys.ballOffset * phys.ballOffset, 0);
    this.goldBall.position.copy(ballPos);

    const anchors: [number, number][] = [
      [-3.2, -3.2], [3.2, -3.2], [-3.2, 3.2], [3.2, 3.2],
    ];
    anchors.forEach(([ax, az], idx) => {
      // Cable from ceiling collar to sphere top rim
      const topPt = new THREE.Vector3(ax, 15.0, az);
      const ballTop = new THREE.Vector3(ballPos.x + ax * 0.45, ballPos.y + 2.6, ballPos.z + az * 0.45);
      this.cables[idx].matrixAutoUpdate = false;
      this.cables[idx].matrix.copy(cableBetween(topPt, ballTop, 0.14));

      // Viscous damper piston from floor ring to sphere underside
      const botPt = new THREE.Vector3(ax * 1.15, 2.3, az * 1.15);
      const ballBot = new THREE.Vector3(ballPos.x + ax * 0.55, ballPos.y - 2.3, ballPos.z + az * 0.55);
      this.pistons[idx].matrixAutoUpdate = false;
      this.pistons[idx].matrix.copy(cableBetween(botPt, ballBot, 0.22));
    });

    // Skateboard visibility & tilt in Shot 3
    this.skateboardGroup.visible = shotId === 3;
    if (shotId === 3) {
      this.skateboardGroup.position.x = phys.skateTilt * 2.2;
      this.skateboardGroup.rotation.z = phys.skateTilt * 0.35;
    }

    // 4. Sync 2D Bean-Head Cartoon Cast & Effects
    const stage: Stage = stageCast(shotId, f, cam.position, right, sunDir, bayWorldMat);
    while (this.actors.length < stage.places.length) this.actors.push(new Actor(this.root));
    while (this.fxs.length < stage.fx.length) this.fxs.push(new Fx(this.root));

    this.actors.forEach((a, i) => {
      if (i >= stage.places.length) {
        a.mesh.visible = false;
        return;
      }
      const p = stage.places[i];
      a.r = this.pool.req(p.key, p.size![0], p.size![1], p.size![2], p.draw);
      a.mesh.visible = true;
      a.mesh.position.set(p.x, p.y, p.z);
      a.mesh.scale.setScalar(p.scale ?? 1);
      a.mesh.rotation.y = Math.atan2(cam.position.x - p.x, cam.position.z - p.z);
      a.mesh.rotation.z = p.roll ?? 0;
    });

    this.fxs.forEach((fx, i) => {
      if (i >= stage.fx.length) {
        fx.mesh.visible = false;
        return;
      }
      const fp = stage.fx[i];
      fx.r = this.pool.req(fp.key, fp.cw, fp.ch, 1, fp.draw);
      fx.use(!!fp.soft);
      fx.mesh.visible = true;
      fx.mesh.position.set(fp.x, fp.y, fp.z);
      fx.mesh.scale.set(fp.w, fp.h, 1);
      if (fp.flat) {
        fx.mesh.rotation.set(-Math.PI / 2, 0, fp.rot ?? 0);
      } else {
        fx.mesh.rotation.set(0, Math.atan2(cam.position.x - fp.x, cam.position.z - fp.z), fp.rot ?? 0);
      }
    });

    this.pool.flush();
    this.actors.forEach((a) => {
      if (a.mesh.visible) a.bind();
    });
    this.fxs.forEach((fx) => {
      if (fx.mesh.visible) fx.bind();
    });

    return target;
  }
}
