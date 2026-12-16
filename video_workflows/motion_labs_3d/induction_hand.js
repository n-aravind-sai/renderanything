/* Delivery-resolution Canvas cels for the approved hand poses. */
function renderCharacter(width, height, density, pose) {
  const [wx, wy] = pose.wrist;
  const [fx, fy] = pose.tip;
  const dx = fx - wx;
  const dy = fy - wy;
  const length = Math.max(2, Math.hypot(dx, dy));
  const side = dx < 0 ? -1 : 1;
  const acrossX = -dy * side;
  const acrossY = dx * side;
  const point = (u, v) => [wx + u * dx + v * acrossX, wy + u * dy + v * acrossY];
  const edges = [point(-1.66,-.47),point(-1.66,.52),point(1.13,-.47),point(1.13,.52)];
  const left = Math.max(0, Math.floor(Math.min(...edges.map(p => p[0])) - 4));
  const top = Math.max(0, Math.floor(Math.min(...edges.map(p => p[1])) - 4));
  const right = Math.min(width, Math.ceil(Math.max(...edges.map(p => p[0])) + 4));
  const bottom = Math.min(height, Math.ceil(Math.max(...edges.map(p => p[1])) + 4));
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, right - left);
  canvas.height = Math.max(1, bottom - top);
  if (right <= left || bottom <= top) return [0,0,canvas.toDataURL().split(',')[1]];
  const c = canvas.getContext('2d');
  c.setTransform(dx,dy,acrossX,acrossY,wx-left,wy-top);
  c.lineJoin = 'round';
  c.lineCap = 'round';
  const grad = (y0, y1, stops) => {
    const g = c.createLinearGradient(0,y0,0,y1);
    for (const [loc,color] of stops) g.addColorStop(loc,color);
    return g;
  };
  const cloth = grad(-.27,.30,[[0,'#52706e'],[.42,'#334e51'],[1,'#253b43']]);
  const skin = grad(-.24,.24,pose.glove
    ? [[0,'#75808d'],[.43,'#4b5967'],[.80,'#303b46'],[1,'#202934']]
    : [[0,'#f3c2a5'],[.43,'#d9a086'],[.80,'#bb795f'],[1,'#9f6658']]);
  const skinLight = grad(-.19,.14,pose.glove ? [[0,'#727e89'],[1,'#364553']] : [[0,'#f6cab2'],[1,'#ce947b']]);
  const line = Math.max(.011, Math.min(.020, 2.8 / length));
  const paint = (shape, fill, stroke, weight=line) => {
    const p = new Path2D(shape);
    if (fill) { c.fillStyle=fill; c.fill(p); }
    if (stroke) { c.strokeStyle=stroke; c.lineWidth=weight; c.stroke(p); }
  };
  paint('M -1.61 -.28 Q -.75 -.25 -.25 -.208 Q -.075 -.21 .087 -.143 L .079 .146 Q -.10 .20 -.30 .194 Q -.71 .235 -1.61 .31 Z',
        cloth,'#1e3039');
  paint('M -.755 -.190 Q -.58 -.158 -.24 -.152 M -.79 .125 Q -.40 .17 -.23 .134',
        null,'#638480',line*.70);
  paint('M -.18 -.194 Q -.053 -.174 .095 -.137 L .086 .149 Q -.039 .206 -.19 .192 Z',
        '#2d484b','#233940');
  paint('M -.113 -.143 L -.112 .150 M -.054 -.135 L -.053 .148 M .007 -.118 L .006 .132',
        null,'#698685',line*.57);
  const edge=pose.glove ? '#1d2731' : '#674945';
  const seam=(bare) => pose.glove ? '#8593a0' : bare;
  if (pose.kind === 'hover') {
    paint('M .027 -.115 Q .191 -.142 .305 -.153 Q .394 -.185 .480 -.184 L .835 -.162 Q .894 -.158 .911 -.123 Q .918 -.086 .856 -.076 L .507 -.063 L .934 -.050 Q 1.008 -.040 1.004 -.001 Q .999 .043 .924 .049 L .507 .037 L .849 .071 Q .912 .087 .901 .121 Q .893 .156 .830 .147 L .475 .115 L .728 .145 Q .782 .161 .767 .195 Q .750 .227 .682 .209 L .426 .167 Q .362 .225 .307 .214 Q .226 .200 .167 .151 L .028 .119 Z',skin,edge);
    paint('M .119 .100 Q .251 .107 .344 .229 Q .385 .260 .425 .225 Q .440 .201 .416 .168 L .313 .052 Q .278 .015 .205 .018',skinLight,edge,line*.86);
    paint('M .355 -.088 Q .415 -.107 .476 -.096 M .357 .019 Q .417 .046 .469 .043 M .783 -.133 Q .830 -.140 .858 -.129 M .875 .011 Q .923 -.003 .955 .013',
          null,seam('#a87566'),line*.57);
    paint('M .297 -.140 Q .383 -.162 .480 -.157 L .791 -.141',null,seam('#f4c1a5'),line*.65);
  } else if (pose.kind === 'press') {
    paint('M .023 -.116 Q .174 -.160 .287 -.155 Q .412 -.166 .513 -.108 L .837 -.070 Q .938 -.061 .988 -.037 Q 1.035 .011 .977 .030 Q .950 .047 .891 .040 L .533 .026 Q .508 .145 .408 .174 Q .240 .206 .138 .160 L .020 .117 Z',
          skin,edge);
    paint('M .234 .034 Q .302 .111 .376 .119 Q .413 .125 .463 .076 Q .461 .156 .401 .172 Q .324 .190 .265 .137',
          skinLight,edge,line*.92);
    paint('M .778 -.043 Q .859 -.039 .881 -.027 M .952 -.021 Q .975 -.015 .983 .005',
          null,seam('#9d6f60'),line*.68);
  } else {
    paint('M .024 -.118 Q .167 -.155 .307 -.147 Q .419 -.185 .547 -.177 Q .665 -.182 .739 -.168 L .931 -.122 Q .991 -.107 .998 -.069 Q .999 -.032 .942 -.038 L .744 -.069 Q .671 -.08 .596 -.051 L .486 .022 Q .485 .089 .455 .141 Q .379 .214 .280 .192 L .026 .123 Z',skin,edge);
    paint('M .220 .068 Q .284 .145 .391 .193 Q .461 .225 .543 .205 L .754 .174 L .942 .118 Q .992 .102 .982 .071 Q .972 .038 .927 .052 L .752 .075 L .556 .084 Q .510 .086 .478 .052',skinLight,edge,line*.94);
    paint('M .344 .019 Q .404 .042 .453 .100 M .854 -.110 Q .928 -.098 .959 -.084 M .885 .090 Q .931 .073 .958 .073',
          null,seam('#aa786b'),line*.67);
  }
  return [left,top,canvas.toDataURL('image/png').split(',')[1]];
}
