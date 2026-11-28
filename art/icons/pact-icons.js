// The match icons (Jakub's onboarding pass, 28 Nov; docs/PHASE2-SPEC.md 7.3): drawn, not emoji, in the UI's own style
// (Ui/Style: ink outline, brass, iron and parchment, light from the top left). Our own shapes, no copied art.
//   knot      peace (a gold knot)            chain     blockade (an iron chain across)
//   broken    Oathbreaker (a broken chain)   anchor    help this turn (private)
//   tower     fort (a stone tower)
// Run (Node.js, offline; sharp turns SVG into PNG):
//   NODE_PATH=<a folder with sharp>/node_modules node art/icons/pact-icons.js
// Writes art/icons/PactIcons.png (640 x 128, five 128 px cells in the order above: knot, broken, anchor, tower, chain)
// and art/icons/review.png (the icons large and at 24 px on the HUD's wood colour).

const fs = require('fs');
const path = require('path');
const sharp = require('sharp');

const OUT = __dirname;
const INK = '#1A120B';
const W = 7; // outline in a 128 cell
const C = {
  brass: '#D2A64A', brassLight: '#F0D38A', brassDark: '#8C6826',
  iron: '#6E7680', ironLight: '#A9B1BA', ironDark: '#3E444C',
  rust: '#B05C46', rustDark: '#7A3626',
  stone: '#9A9285', stoneLight: '#C9C1B2', stoneDark: '#5E574D',
  parchment: '#E9DDBF', wood: '#34261B',
};
const o = (w = W) => `stroke="${INK}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"`;
const shine = (d, op = 0.55) => `<path d="${d}" fill="#FFFFFF" opacity="${op}"/>`;
// A chain link: a rounded rectangle ring at (x, y), w x h, turned by deg, drawn as an outlined tube.
const link = (x, y, w, h, deg, fill, light) => {
  const r = h / 2;
  const d = `M${-w / 2 + r} ${-h / 2} H${w / 2 - r} A${r} ${r} 0 0 1 ${w / 2 - r} ${h / 2} H${-w / 2 + r} A${r} ${r} 0 0 1 ${-w / 2 + r} ${-h / 2} Z`;
  return `<g transform="translate(${x} ${y}) rotate(${deg})">` +
    `<path d="${d}" fill="none" stroke="${INK}" stroke-width="${12 + 2 * W}"/>` +
    `<path d="${d}" fill="none" stroke="${fill}" stroke-width="12"/>` +
    `<path d="M${-w / 2 + r} ${-h / 2 + 1} H${w / 2 - r}" fill="none" stroke="${light}" stroke-width="3" stroke-linecap="round"/>` +
    `</g>`;
};

const ICONS = {
  // Peace: two gold rings knotted together (a sailor's knot), with a little cord end.
  knot: () => `
    <path d="M64 92 C52 112 40 116 30 112" fill="none" stroke="${INK}" stroke-width="${10 + 2 * W}" stroke-linecap="round"/>
    <path d="M64 92 C52 112 40 116 30 112" fill="none" stroke="${C.brass}" stroke-width="10" stroke-linecap="round"/>
    <path d="M64 92 C76 112 88 116 98 112" fill="none" stroke="${INK}" stroke-width="${10 + 2 * W}" stroke-linecap="round"/>
    <path d="M64 92 C76 112 88 116 98 112" fill="none" stroke="${C.brass}" stroke-width="10" stroke-linecap="round"/>
    <ellipse cx="46" cy="56" rx="26" ry="30" fill="none" stroke="${INK}" stroke-width="${14 + 2 * W}"/>
    <ellipse cx="46" cy="56" rx="26" ry="30" fill="none" stroke="${C.brass}" stroke-width="14"/>
    <ellipse cx="82" cy="56" rx="26" ry="30" fill="none" stroke="${INK}" stroke-width="${14 + 2 * W}"/>
    <ellipse cx="82" cy="56" rx="26" ry="30" fill="none" stroke="${C.brass}" stroke-width="14"/>
    <path d="M60 30 A26 30 0 0 0 46 26" fill="none" stroke="${INK}" stroke-width="${14 + 2 * W}"/>
    <path d="M62 31 A26 30 0 0 0 46 26" fill="none" stroke="${C.brass}" stroke-width="14"/>
    <path d="M30 40 C34 32 40 28 46 28" fill="none" stroke="${C.brassLight}" stroke-width="4" stroke-linecap="round"/>
    <path d="M70 36 C74 30 80 28 86 28" fill="none" stroke="${C.brassLight}" stroke-width="4" stroke-linecap="round"/>
    <circle cx="64" cy="88" r="9" fill="${C.brassDark}" ${o(5)}/>`,

  // Oathbreaker: a chain snapped in the middle, the two halves pulled apart, a crack mark between.
  broken: () => `
    ${link(30, 78, 46, 26, -32, C.rust, '#E7A08C')}
    ${link(98, 50, 46, 26, -32, C.rust, '#E7A08C')}
    <path d="M52 52 L60 60 L54 64 L64 74" fill="none" stroke="${INK}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M72 50 L76 58" fill="none" stroke="${INK}" stroke-width="5" stroke-linecap="round"/>
    <path d="M70 78 L78 82" fill="none" stroke="${INK}" stroke-width="5" stroke-linecap="round"/>`,

  // Help this turn: an anchor (ring, stock, shank, curved arms with flukes).
  anchor: () => `
    <path d="M64 30 V104" stroke="${INK}" stroke-width="${12 + 2 * W}" stroke-linecap="round"/>
    <path d="M64 30 V104" stroke="${C.iron}" stroke-width="12" stroke-linecap="round"/>
    <path d="M26 74 C26 100 46 112 64 112 C82 112 102 100 102 74" fill="none" stroke="${INK}" stroke-width="${12 + 2 * W}" stroke-linecap="round"/>
    <path d="M26 74 C26 100 46 112 64 112 C82 112 102 100 102 74" fill="none" stroke="${C.iron}" stroke-width="12" stroke-linecap="round"/>
    <path d="M14 80 L26 64 L38 80 Z" fill="${C.iron}" ${o()}/>
    <path d="M90 80 L102 64 L114 80 Z" fill="${C.iron}" ${o()}/>
    <path d="M40 46 H88" stroke="${INK}" stroke-width="${10 + 2 * W}" stroke-linecap="round"/>
    <path d="M40 46 H88" stroke="${C.iron}" stroke-width="10" stroke-linecap="round"/>
    <circle cx="64" cy="22" r="12" fill="none" stroke="${INK}" stroke-width="${8 + 2 * W}"/>
    <circle cx="64" cy="22" r="12" fill="none" stroke="${C.iron}" stroke-width="8"/>
    <path d="M60 36 V96" stroke="${C.ironLight}" stroke-width="3" stroke-linecap="round"/>
    <path d="M44 44 H70" stroke="${C.ironLight}" stroke-width="3" stroke-linecap="round"/>`,

  // Fort: a squat stone tower with battlements, a dark door and a stone line.
  tower: () => `
    <path d="M30 40 H98 L94 116 H34 Z" fill="${C.stone}" ${o()}/>
    <path d="M24 22 H40 V34 H54 V22 H74 V34 H88 V22 H104 V46 H24 Z" fill="${C.stoneLight}" ${o()}/>
    <path d="M78 46 L94 46 L92 114 L80 114 Z" fill="${C.stoneDark}" opacity="0.35"/>
    <path d="M52 116 V90 C52 82 58 78 64 78 C70 78 76 82 76 90 V116 Z" fill="${C.wood}" ${o(5)}/>
    <path d="M36 64 H92 M34 88 H50 M78 88 H94" stroke="${C.stoneDark}" stroke-width="4" stroke-linecap="round"/>
    ${shine('M36 50 H52 L50 104 H40 Z', 0.35)}`,

  // Blockade: a heavy iron chain stretched across, two links and a half each side.
  chain: () => `
    ${link(18, 64, 40, 24, 0, C.ironDark, C.ironLight)}
    ${link(64, 64, 40, 24, 0, C.iron, C.ironLight)}
    ${link(110, 64, 40, 24, 0, C.ironDark, C.ironLight)}
    <rect x="34" y="60" width="14" height="8" rx="3" fill="${C.iron}" ${o(4)}/>
    <rect x="80" y="60" width="14" height="8" rx="3" fill="${C.iron}" ${o(4)}/>`,
};

const ORDER = ['knot', 'broken', 'anchor', 'tower', 'chain'];
const svg = (w, h, body) => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${body}</svg>`;

(async () => {
  let sheet = '';
  ORDER.forEach((name, i) => { sheet += `<g transform="translate(${i * 128} 0)">${ICONS[name]()}</g>`; });
  await sharp(Buffer.from(svg(640, 128, sheet))).png().toFile(path.join(OUT, 'PactIcons.png'));
  let rv = `<rect width="100%" height="100%" fill="${C.wood}"/>`;
  ORDER.forEach((name, i) => {
    const x = 16 + i * 150;
    rv += `<rect x="${x - 6}" y="10" width="140" height="140" rx="8" fill="#4A3828"/>`;
    rv += `<g transform="translate(${x} 16)">${ICONS[name]()}</g>`;
    rv += `<g transform="translate(${x + 52} 166) scale(0.1875)">${ICONS[name]()}</g>`;
    rv += `<text x="${x + 64}" y="214" text-anchor="middle" font-family="Georgia" font-size="16" fill="${C.parchment}">${name}</text>`;
  });
  await sharp(Buffer.from(svg(770, 228, rv))).png().toFile(path.join(OUT, 'review.png'));
  console.log('PactIcons.png, review.png');
})();
