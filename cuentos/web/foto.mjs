// node foto.mjs <url> <salida.png> [ancho] [alto] [segundos]
import { createRequire } from "node:module";
const { chromium } = createRequire("/home/kheiron/blender/comic/motion/package.json")("playwright-core");
const [url, out, w = 1500, h = 1000, s = 0.5] = process.argv.slice(2);
const b = await chromium.launch({ executablePath: "/usr/bin/google-chrome" });
const p = await b.newPage({ viewport: { width: +w, height: +h } });
p.on("pageerror", (e) => console.log("ERROR", e.message));
await p.goto(url); await p.waitForTimeout(s * 1000); await p.screenshot({ path: out, fullPage: true }); await b.close();
