/**
 * Copy third party frontend files from node_modules into the repository.
 * Run once after `npm install` when a version changes: `npm run vendor`.
 * The copied files are committed, so the server never fetches from a CDN.
 */
const fs = require("fs");
const path = require("path");

const root = path.resolve(__dirname, "..");
const nm = path.join(root, "node_modules");

function copy(src, dest) {
  /** Copy one file, creating the destination folder. */
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.copyFileSync(src, dest);
}

// HTMX
copy(path.join(nm, "htmx.org/dist/htmx.min.js"), path.join(root, "static/vendor/htmx/htmx.min.js"));
copy(path.join(nm, "htmx.org/LICENSE"), path.join(root, "static/vendor/htmx/LICENSE"));

// Noto Sans Bengali, regular, semibold and bold, Bengali and Latin subsets
const fontDir = path.join(nm, "@fontsource/noto-sans-bengali/files");
for (const subset of ["bengali", "latin"]) {
  for (const weight of [400, 600, 700]) {
    const name = `noto-sans-bengali-${subset}-${weight}-normal.woff2`;
    copy(path.join(fontDir, name), path.join(root, "static/vendor/fonts", name));
  }
}
copy(path.join(nm, "@fontsource/noto-sans-bengali/LICENSE"), path.join(root, "static/vendor/fonts/LICENSE"));

// Lucide icons: strip the licence comment, class, width and height so the
// template tag can set its own attributes. Stroke width stays at 2 for all.
const icons = [
  "circle-check", "triangle-alert", "octagon-x", "clock", "timer", "info",
  "circle-alert", "menu", "x", "languages", "inbox", "log-in", "log-out",
  "user-plus", "sprout", "chevron-down", "scale", "book-open", "circle-user",
];
const iconDir = path.join(root, "templates/icons");
fs.mkdirSync(iconDir, { recursive: true });
for (const name of icons) {
  let svg = fs.readFileSync(path.join(nm, "lucide-static/icons", `${name}.svg`), "utf8");
  svg = svg
    .replace(/<!--[\s\S]*?-->/g, "")
    .replace(/\s*class="[^"]*"/, "")
    .replace(/\s*width="24"/, "")
    .replace(/\s*height="24"/, "")
    .replace(/\s+/g, " ")
    .replace(/> </g, "><")
    .trim();
  fs.writeFileSync(path.join(iconDir, `${name}.svg`), svg + "\n");
}
copy(path.join(nm, "lucide-static/LICENSE"), path.join(iconDir, "LICENSE-lucide.txt"));

console.log("Vendored htmx, fonts and", icons.length, "icons.");
