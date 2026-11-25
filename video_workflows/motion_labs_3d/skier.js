/* Canvas 2D cels in the Blender camera's delivery-resolution coordinates. */
const canvas = document.createElement("canvas");
const ink = canvas.getContext("2d");
const outline = "#192530";

function midpoint(a, b, amount = 0.5) {
  return [a[0] + (b[0] - a[0]) * amount, a[1] + (b[1] - a[1]) * amount];
}

function paintPath(path, color, stroke, width) {
  ink.beginPath();
  for (const [op, ...values] of path) {
    if (op === "M") ink.moveTo(...values);
    if (op === "L") ink.lineTo(...values);
    if (op === "Q") ink.quadraticCurveTo(...values);
    if (op === "C") ink.bezierCurveTo(...values);
    if (op === "Z") ink.closePath();
  }
  if (color) {
    ink.fillStyle = color;
    ink.fill();
  }
  if (stroke) {
    ink.strokeStyle = stroke;
    ink.lineWidth = width;
    ink.stroke();
  }
}

function segment(a, b, c, width, fill, shade) {
  ink.lineJoin = "round";
  ink.lineCap = "round";
  paintPath([["M", ...a], ["Q", ...midpoint(a, b, .72), ...b], ["Q", ...midpoint(b, c, .62), ...c]],
    null, outline, width * 1.16);
  paintPath([["M", ...a], ["Q", ...midpoint(a, b, .72), ...b], ["Q", ...midpoint(b, c, .62), ...c]],
    null, fill, width);
  const gleam = (p, f) => [p[0] - width * .17, p[1] - width * f];
  paintPath([["M", ...gleam(midpoint(a,b,.18),.19)], ["Q", ...gleam(b,.15), ...gleam(midpoint(b,c,.87),.15)]],
    null, shade, width * .22);
}

function ellipse(x, y, rx, ry, color, stroke = outline, w = 1) {
  ink.beginPath();
  ink.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  ink.fillStyle = color;
  ink.fill();
  if (stroke) { ink.strokeStyle = stroke; ink.lineWidth = w; ink.stroke(); }
}

function renderCharacter(width, height, scale, pose) {
  const h=pose.head, s=pose.shoulder, hip=pose.hip;
  const unit = Math.max(12, Math.hypot(h[0] - s[0], h[1] - s[1]) / .212);
  const left = Math.max(0, Math.floor(Math.min(...Object.values(pose).map(p=>p[0])) - .43 * unit));
  const top = Math.max(0, Math.floor(h[1] - .20 * unit));
  const right = Math.min(width, Math.ceil(Math.max(...Object.values(pose).map(p=>p[0])) + .46 * unit));
  const bottom = Math.min(height, Math.ceil(Math.max(...Object.values(pose).map(p=>p[1])) + .22 * unit));
  canvas.width = Math.max(1,right-left);
  canvas.height = Math.max(1,bottom-top);
  ink.translate(-left,-top);
  const at = (p,x,y) => [p[0]+x*unit,p[1]+y*unit];
  const line = Math.max(.85,.011*unit);
  const across = [pose.kneeRight[0] - pose.kneeLeft[0], pose.kneeRight[1] - pose.kneeLeft[1]];
  const separation = Math.max(1, Math.hypot(...across));
  const legs = [
    [-1, pose.kneeLeft, pose.bootLeft, "#303947", "#506275"],
    [1, pose.kneeRight, pose.bootRight, "#3b4856", "#60768a"],
  ].sort((a,b) => b[2][2] - a[2][2]);
  for (const [side, knee, boot, color, shade] of legs) {
    const thigh = at(hip,side*.085*across[0]/separation,.025+side*.085*across[1]/separation);
    segment(thigh,knee,at(boot,0,-.035),.104*unit,color,shade);
    paintPath([
      ["M",...at(boot,-.065,-.047)],["Q",...at(boot,-.017,-.074),...at(boot,.058,-.042)],
      ["L",...at(boot,.110,-.010)],["Q",...at(boot,.132,.049),...at(boot,.061,.053)],
      ["L",...at(boot,-.062,.048)],["Q",...at(boot,-.087,.012),...at(boot,-.065,-.047)],["Z"],
    ],"#28343d",outline,line);
    paintPath([["M",...at(boot,-.038,.011)],["L",...at(boot,.042,.016)]],null,"#a6b6b2",line*.8);
  }
  const backElbow=midpoint(at(s,-.21,.035),at(hip,-.24,-.11),.58);
  segment(at(s,-.16,.026),backElbow,at(hip,-.23,-.072),.089*unit,"#32696f","#54a3a5");
  ellipse(...at(hip,-.23,-.062),.043*unit,.042*unit,"#303e43",outline,line);
  paintPath([
    ["M",...at(s,-.069,-.046)],["Q",...at(s,-.19,-.023),...at(s,-.206,.073)],
    ["L",...at(hip,-.161,-.047)],["Q",...at(hip,-.121,.049),...at(hip,.154,.041)],
    ["Q",...at(hip,.191,.009),...at(hip,.176,-.077)],["L",...at(s,.184,.072)],
    ["Q",...at(s,.176,.001),...at(s,.062,-.038)],["Z"],
  ],"#438c90",outline,line);
  paintPath([
    ["M",...at(s,-.124,-.003)],["Q",...at(s,-.079,.113),...at(hip,-.152,-.046)],
    ["Q",...at(hip,-.104,-.023),...at(hip,-.088,-.083)],
    ["Q",...at(s,-.062,.094),...at(s,-.124,-.003)],["Z"],
  ],"#34747a",null,0);
  paintPath([["M",...at(s,.015,-.011)],["Q",...at(s,.035,.17),...at(hip,.062,-.028)]],
    null,"#244c54",line);
  paintPath([["M",...at(s,.050,.096)],["L",...at(s,.080,.094)]],null,"#d8d8a5",line*1.6);
  paintPath([["M",...at(hip,.085,-.109)],["L",...at(hip,.153,-.135)]],null,"#28545a",line);
  const frontElbow=midpoint(at(s,.166,.07),pose.hand,.56);
  frontElbow[0]+=.081*unit;
  segment(at(s,.156,.055),frontElbow,pose.hand,.104*unit,"#4b9798","#77b3af");
  ellipse(...pose.hand,.041*unit,.035*unit,"#263740",outline,line);
  paintPath([["M",...at(pose.hand,-.015,-.008)],["Q",...at(pose.hand,.019,-.011),...at(pose.hand,.029,.011)]],
    null,"#687980",line*.83);
  paintPath([
    ["M",...at(s,-.063,.012)],["L",...at(pose.chin,-.063,-.02)],
    ["L",...at(pose.chin,.062,-.003)],["L",...at(s,.072,.008)],["Z"],
  ],"#355e63",outline,line);
  paintPath([
    ["M",...at(h,-.104,.015)],["Q",...at(h,-.079,-.092),...at(h,.030,-.082)],
    ["Q",...at(h,.113,-.047),...at(h,.110,.014)],["L",...at(h,.129,.044)],
    ["Q",...at(h,.123,.060),...at(h,.099,.055)],["Q",...at(h,.091,.115),...at(h,.018,.123)],
    ["Q",...at(h,-.083,.126),...at(h,-.104,.015)],["Z"],
  ],"#c89477",outline,line);
  paintPath([
    ["M",...at(h,-.122,.041)],["Q",...at(h,-.139,-.076),...at(h,-.055,-.127)],
    ["Q",...at(h,.070,-.160),...at(h,.109,-.083)],["Q",...at(h,.148,-.030),...at(h,.115,-.016)],
    ["L",...at(h,-.003,-.010)],["Q",...at(h,-.076,-.015),...at(h,-.079,.058)],["Z"],
  ],"#344855",outline,line);
  paintPath([["M",...at(h,-.102,-.065)],["Q",...at(h,-.055,-.132),...at(h,.054,-.112)]],
    null,"#7e969b",line*1.3);
  paintPath([
    ["M",...at(h,-.047,-.006)],["Q",...at(h,.023,-.038),...at(h,.111,-.012)],
    ["L",...at(h,.117,.026)],["Q",...at(h,.094,.052),...at(h,.038,.039)],
    ["Q",...at(h,-.024,.047),...at(h,-.047,-.006)],["Z"],
  ],"#d5a35a","#26323a",line*1.24);
  paintPath([["M",...at(h,-.013,.015)],["Q",...at(h,.039,-.012),...at(h,.091,.005)]],
    null,"#ffe2a0",line*1.42);
  paintPath([["M",...at(h,.054,.086)],["Q",...at(h,.081,.095),...at(h,.097,.083)]],
    null,"#754e45",line*.8);
  return [left,top,canvas.toDataURL("image/png").split(",")[1]];
}
