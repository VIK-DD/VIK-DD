// Builds the rounded "app icon" SVGs used in README.md from simple-icons.
// Usage (from the repo root):  npm i --no-save simple-icons && node scripts/build_icons.mjs
import * as si from "simple-icons";
import { mkdirSync, writeFileSync } from "node:fs";

const OUT = "assets/icons";
mkdirSync(OUT, { recursive: true });

// name -> [simple-icons export, optional background override]
const ICONS = {
  python: ["siPython"], typescript: ["siTypescript"], javascript: ["siJavascript"],
  swift: ["siSwift"], php: ["siPhp"], postgresql: ["siPostgresql"],
  react: ["siReact", "20232A"], nextjs: ["siNextdotjs", "111111"], astro: ["siAstro"],
  vite: ["siVite"], tailwind: ["siTailwindcss"], fastapi: ["siFastapi"],
  ollama: ["siOllama", "111111"],
  raspberrypi: ["siRaspberrypi"], cloudflare: ["siCloudflare"], docker: ["siDocker"],
  tailscale: ["siTailscale"], pm2: ["siPm2"],
};

// Perceived luminance, to pick a white or dark glyph.
const isLight = (hex) => {
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  return 0.299 * r + 0.587 * g + 0.114 * b > 0.62;
};

function appIcon(icon, bg) {
  const glyph = isLight(bg) ? "#1F2328" : "#FFFFFF";
  return `<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48" role="img" aria-label="${icon.title}">
  <title>${icon.title}</title>
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#fff" stop-opacity=".22"/>
      <stop offset=".55" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect width="48" height="48" rx="13" fill="#${bg}"/>
  <rect width="48" height="48" rx="13" fill="url(#g)"/>
  <rect x=".5" y=".5" width="47" height="47" rx="12.5" fill="none" stroke="#fff" stroke-opacity=".12"/>
  <g transform="translate(12 12)" fill="${glyph}"><path d="${icon.path}"/></g>
</svg>
`;
}

// Wide contact button: icon + label on the brand colour.
function pill(icon, label, bg, width) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="44" viewBox="0 0 ${width} 44" role="img" aria-label="${label}">
  <title>${label}</title>
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#fff" stop-opacity=".2"/>
      <stop offset=".6" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect width="${width}" height="44" rx="22" fill="#${bg}"/>
  <rect width="${width}" height="44" rx="22" fill="url(#g)"/>
  <g transform="translate(16 11) scale(.9167)" fill="#fff"><path d="${icon.path}"/></g>
  <text x="48" y="27.5" fill="#fff" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif" font-size="14" font-weight="600">${label}</text>
</svg>
`;
}

for (const [name, [key, bg]] of Object.entries(ICONS)) {
  const icon = si[key];
  writeFileSync(`${OUT}/${name}.svg`, appIcon(icon, bg ?? icon.hex));
}
writeFileSync(`${OUT}/contact-discord.svg`, pill(si.siDiscord, "Join my Discord", "5865F2", 176));
console.log("icons written to", OUT);

// ---------------------------------------------------------------------------
// Tech stack card: icons grouped under captions, one SVG per colour scheme.
const GROUPS = [
  ["Languages", ["python", "typescript", "javascript", "swift", "php"]],
  ["Frontend", ["react", "nextjs", "astro", "vite", "tailwind"]],
  ["Backend & AI", ["fastapi", "postgresql", "ollama"]],
  ["Infrastructure", ["raspberrypi", "docker", "cloudflare", "tailscale", "pm2"]],
];
const SCHEMES = { dark: "#8b949e", light: "#656d76" };
const esc = (t) => t.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif";

function iconBody(name, id) {
  const [key, bg] = ICONS[name];
  const icon = si[key];
  const fill = bg ?? icon.hex;
  const glyph = isLight(fill) ? "#1F2328" : "#FFFFFF";
  return `<title>${esc(icon.title)}</title>
    <rect width="48" height="48" rx="13" fill="#${fill}"/>
    <rect width="48" height="48" rx="13" fill="url(#hl-${id})"/>
    <rect x=".5" y=".5" width="47" height="47" rx="12.5" fill="none" stroke="#fff" stroke-opacity=".12"/>
    <g transform="translate(12 12)" fill="${glyph}"><path d="${icon.path}"/></g>`;
}

function stackCard(muted) {
  const ICON = 48, GAP = 12, COL_W = 400, ROW_H = 104;
  const width = COL_W * 2 - 40 + 2, height = ROW_H * 2 - 18;
  const out = [];
  let n = 0;
  GROUPS.forEach(([title, names], g) => {
    const x0 = (g % 2) * COL_W + 1, y0 = Math.floor(g / 2) * ROW_H;
    out.push(`<text x="${x0}" y="${y0 + 13}" font-family="${FONT}" font-size="12" font-weight="600" letter-spacing=".6" fill="${muted}">${esc(title.toUpperCase())}</text>`);
    names.forEach((name, i) => {
      const id = n++;
      out.push(`<g transform="translate(${x0 + i * (ICON + GAP)} ${y0 + 26})">
    <defs><linearGradient id="hl-${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".55" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>
    ${iconBody(name, id)}
  </g>`);
    });
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-label="Tech stack">
  <title>${esc(`Tech stack: ${GROUPS.map(([t, ns]) => `${t} — ${ns.map((x) => si[ICONS[x][0]].title).join(", ")}`).join("; ")}`)}</title>
  ${out.join("\n  ")}
</svg>
`;
}

for (const [scheme, muted] of Object.entries(SCHEMES)) {
  writeFileSync(`assets/stack-${scheme}.svg`, stackCard(muted));
}
console.log("stack cards written to assets/");
