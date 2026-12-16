import { createRequire } from 'node:module';
import { mkdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

// Reuse the workspace's installed Three.js only. All shapes below are original.
const workspaceThree = createRequire(new URL('../../taipei101_track_a/package.json', import.meta.url));
const THREE = workspaceThree('three');
const addon = async (path) => import(pathToFileURL(workspaceThree.resolve(`three/addons/${path}`)).href);
const { GLTFExporter } = await addon('exporters/GLTFExporter.js');
const { mergeGeometries } = await addon('utils/BufferGeometryUtils.js');
globalThis.FileReader = class {
  async readAsArrayBuffer(blob) {
    this.result = await blob.arrayBuffer();
    this.onloadend();
  }
};

const dir = fileURLToPath(new URL('./assets/', import.meta.url));
await mkdir(dir, { recursive: true });
const batches = new Map();
const model = (part, shape) => {
  if (!batches.has(part)) batches.set(part, []);
  const plain = shape.index ? shape.toNonIndexed() : shape;
  plain.deleteAttribute('uv');
  batches.get(part).push(plain);
};
const box = (part, x, y, z, w, h, d) => model(part, new THREE.BoxGeometry(w, h, d).translate(x, y, z));
const tube = (part, x, y, z, r, d, axis = 'z') => {
  const geometry = new THREE.CylinderGeometry(r, r, d, 24);
  if (axis === 'z') geometry.rotateX(Math.PI / 2);
  model(part, geometry.translate(x, y, z));
};
const beam = (part, start, end, radius) => {
  const a = new THREE.Vector3(...start);
  const b = new THREE.Vector3(...end);
  const axis = b.clone().sub(a);
  const shape = new THREE.CylinderGeometry(radius, radius, axis.length(), 10);
  shape.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), axis.normalize()));
  model(part, shape.translate(...a.add(b).multiplyScalar(.5)));
};
const profile = (part, points, z, width, bevel = 0) => {
  const shape = new THREE.Shape();
  shape.moveTo(...points[0]);
  for (const point of points.slice(1)) shape.lineTo(...point);
  shape.closePath();
  model(part, new THREE.ExtrudeGeometry(shape, { depth: width, bevelEnabled: Boolean(bevel), bevelSize: bevel,
    bevelThickness: bevel, bevelSegments: 1, steps: 1 }).translate(0, 0, z - width / 2));
};

// Warehouse floor, doorway and shelving recede behind the work bay.
box('concrete', 1, -.065, 12, 48, .13, 56);
box('walls', 1, 2.4, -5.6, 18, 4.8, .18);
box('walls', 9, 2.4, -.7, .18, 4.8, 10);
box('door', 3.5, 1.61, -5.48, 3.1, 3.22, .1);
for (let row = 0; row < 9; row++) box('joints', 3.5, .14 + row * .35, -5.425, 3.04, .015, .012);
for (const x of [-6, -3.6, -1.2, 1.2, 5.5, 7.9]) {
  for (const z of [-3.1, -4.1]) box('racks', x, 1.55, z, .075, 3.1, .08);
}
for (const [x, length] of [[-2.4, 7.28], [6.7, 2.48]]) {
  for (const y of [.27, 1.2, 2.14, 3.06]) {
    box('beams', x, y, -3.04, length, .09, .052);
    box('shelves', x, y + .047, -3.58, length, .04, 1.05);
  }
}
for (const [i, x] of [-5.51,-4.6,-3.45,-2.45,-1.35,-.2,.7,6,6.8,7.55].entries()) {
  for (const [j, y] of [.32, 1.25, 2.19].entries()) {
    const h = .36 + ((i * 7 + j * 3) % 5) * .07;
    const w = .53 + ((i + j) % 3) * .09;
    box((i + j) % 3 === 0 ? 'crate' : 'carton', x, y + h / 2, -3.58, w, h, .58);
    box('tape', x, y + h * .68, -3.282, w * .55, .042, .012);
  }
}
for (const x of [-3, .5, 4, 7.5]) {
  box('fixtures', x, 3.47, -1.9, 1.4, .10, .3);
  box('daylight', x, 3.413, -1.9, 1.31, .012, .23);
}
for (const x of [-1.5, 2.08]) box('floor-lines', x, .002, .67, .038, .004, 1.63);
box('racks', 1.56, 1.4, 2.04, .16, 2.8, .18);
box('beams', 1.56, .21, 2.039, .18, .42, .202);

// The front lower board crosses both fork openings. The witness stripe belongs to its near edge.
for (const x of [.06, .58, 1.09]) {
  box('wood-base', x, .018, -.085, .12, .036, .85);
  box('wood-base-skirt', x, .018, .425, .12, .036, .17);
}
for (const x of [.065, .58, 1.085]) for (const z of [-.455, 0, .455]) {
  box(z > 0 ? 'wood-blocks-near' : 'wood-blocks', x, .112, z, .125, .152, .105);
}
for (const z of [-.43,-.27,-.09,.09,.27,.43]) box('wood-deck', .57, .204, z, 1.14, .032, .137);
box('witness', .015, .037, .306, .030, .0026, .064);
box('witness', -.0015, .026, .306, .003, .022, .064);
box('witness', .015, .026, .342, .030, .022, .004);
box('witness-skirt', .015, .037, .423, .030, .003, .166);
box('witness-skirt', -.0015, .024, .423, .003, .026, .166);
box('witness-skirt', .016, .024, .512, .033, .026, .004);
for (const [x, z, w, h, d] of [[.30,-.28,.46,.40,.34],[.80,-.28,.47,.40,.34],[.30,.15,.46,.40,.38],
                             [.80,.15,.47,.40,.38],[.48,-.19,.50,.33,.45],[.83,-.12,.18,.33,.42]]) {
  const lower = d === .45 || d === .42 ? .62 : .22;
  box('load', x, lower + h / 2, z, w, h, d);
  box('load-tape', x, lower + h + .002, z, .061, .004, d);
  box('load-tape', x, lower + h - .04, z + d / 2 + .002, .061, .08, .004);
}

// Original electric walkie silhouette and the two independently readable fork rollers.
profile('jack', [[-1.86,.252],[-1.86,.46],[-1.74,.61],[-1.32,.61],[-1.20,.52],[-1.14,.252]], 0, .70, .012);
box('jack-dark', -1.50, .217, 0, .70, .076, .66);
box('jack-dark', -1.56, .634, 0, .35, .024, .57);
beam('jack-dark', [-1.64,.642,0],[-1.91,1.03,0], .022);
beam('jack-dark', [-1.91,1.02,-.116],[-1.91,1.02,.116], .021);
beam('jack-dark', [-1.91,1.02,-.11],[-1.94,1.16,-.106], .019);
beam('jack-dark', [-1.91,1.02,.11],[-1.94,1.16,.106], .019);
beam('jack', [-1.94,1.16,-.105],[-1.94,1.16,.105], .024);
tube('jack-wheel', -1.68, .089, 0, .089, .115);
tube('jack-wheel', -1.30, .060, .29, .060, .065);
tube('jack-wheel', -1.30, .060, -.29, .060, .065);
box('jack-trim', -1.51, .447, .362, .25, .019, .005);
for (const z of [-.255, .255]) {
  const suffix = z < 0 ? '-far' : '';
  profile(`fork${suffix}`, [[-1.30,.139],[-.16,.139],[-.082,.093],[-.014,.084],[-.018,.115],[-.20,.164],[-1.30,.164]], z, .178);
  profile(`flat-tip${suffix}`, [[-.095,.087],[-.043,.023],[-.008,.023],[-.008,.084],[-.018,.111],[-.069,.111]], z, .178);
  profile('skirt', [[-.63,.140],[-.41,.061],[-.21,.061],[-.12,.092],[-.12,.138]], z+.086, .009);
  box(`fork-link${suffix}`, -.255, .112, z-.067, .072, .055, .012);
}
tube('roller', 0, 0, 0, .040, .134);
tube('roller-cap', 0, 0, .069, .022, .009);
box('roller-cap', .014, .020, .073, .024, .008, .006);
tube('load-wheel', 0, 0, 0, .063, .123);
tube('wheel-hub', 0, 0, .062, .028, .01);
box('wheel-hub', .022, .022, .068, .028, .009, .005);

for (const [name, shapes] of batches) {
  const shape = mergeGeometries(shapes);
  if (!shape || !shape.attributes.position.count) throw new Error(`Empty model ${name}`);
  const mesh = new THREE.Mesh(shape, new THREE.MeshStandardMaterial({ color: 0xffffff }));
  const glb = await new GLTFExporter().parseAsync(mesh, { binary: true });
  await writeFile(join(dir, `${name}.glb`), Buffer.from(glb));
}
console.log(`${batches.size} original Three.js mesh groups`);
