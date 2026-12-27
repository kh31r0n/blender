// Recorre la web de verdad con Chrome y deja capturas:   node navegador.mjs <carpeta de capturas> [url] [solo]     (solo = parte del nombre de una prueba: gigantes, doble, movil…)
// Escritorio en español (crear, leer, comprar), móvil en inglés (idea propia) y las páginas dobles (7 a 10 años y «Amigos gigantes») en los dos. Avisa de errores de JavaScript y respuestas 4xx.
import { createRequire } from "node:module"; import fs from "node:fs";
const { chromium } = createRequire("/home/kheiron/blender/comic/motion/package.json")("playwright-core");
const [S = "capturas", U = "http://127.0.0.1:8768", solo = ""] = process.argv.slice(2); fs.mkdirSync(S, { recursive: true });
const b = await chromium.launch({ executablePath: "/usr/bin/google-chrome", args: ["--autoplay-policy=no-user-gesture-required"] });
const nueva = async (n, o) => { const p = await (await b.newContext(o)).newPage(); p.setDefaultTimeout(9000); p.on("pageerror", (e) => console.log(n, "ERROR", e.message)); p.on("response", (r) => r.status() >= 400 && console.log(n, r.status(), r.url())); return p; };
const toca = (p, op) => p.evaluate((op) => document.querySelector(`[data-op=${op}]`).click(), op); // sin el desplazamiento que hace Playwright
async function escritorio() {
  const p = await nueva("escritorio", { viewport: { width: 1366, height: 768 }, locale: "es-CO" });
  await p.goto(U + "/cuentos/"); await p.waitForSelector(".crear"); await p.waitForTimeout(600); await p.screenshot({ path: S + "/crear.png", fullPage: true });
  await p.check("input[name=cuento][value='florero-azul']", { force: true }); await p.fill("input[name=nombre]", "Emma"); await p.click(".enviar .primary"); await p.waitForSelector(".portada", { timeout: 60000 }); await p.screenshot({ path: S + "/portada.png" });
  await toca(p, "empezar"); await toca(p, "sigue"); await p.waitForTimeout(1500); await p.screenshot({ path: S + "/pagina.png" });
  console.log("mandos dentro de la ventana:", await p.evaluate(() => document.querySelector(".mandos").getBoundingClientRect().bottom <= innerHeight), "| línea iluminada:", await p.locator("#texto p.suena").count());
  await toca(p, "comprar"); await p.click("dialog [data-op=demoLogin]"); await p.waitForSelector("#dialog select"); await p.screenshot({ path: S + "/pagar.png" }); await p.click("#dialog button.primary"); await p.waitForSelector("[data-op=pdf]"); console.log("compra de prueba: ok", p.url());
}
async function movil() {
  const p = await nueva("móvil", { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true, locale: "en-US" });
  await p.goto(U + "/en/stories/"); await p.waitForSelector(".crear"); console.log("desborde horizontal:", await p.evaluate(() => document.documentElement.scrollWidth - innerWidth));
  await p.check("input[name=cuento][value='']", { force: true }); await p.fill("textarea", "won't wait for the plant to grow"); await p.screenshot({ path: S + "/movil-crear.png", fullPage: true });
  await p.click(".enviar .primary"); await p.waitForSelector(".portada", { timeout: 60000 }); await toca(p, "empezar"); await p.waitForTimeout(1200); await p.screenshot({ path: S + "/movil-leer.png" });
}
async function doble(n, opciones, ruta, cuento, estilo, libro = "7-10", amigo = "", N = 10) {
  const p = await nueva(n, opciones); await p.goto(U + ruta); await p.waitForSelector(".crear"); await p.check(`input[name=edad][value='${libro}']`, { force: true }); await p.waitForSelector(amigo ? ".crear.gigantes" : ".crear.mayor"); if (amigo) await p.check(`input[name=amigo][value='${amigo}']`, { force: true }); await p.waitForTimeout(500); await p.screenshot({ path: `${S}/${n}-crear.png`, fullPage: true });
  await p.check(`input[name=cuento][value='${cuento}']`, { force: true }); if (!amigo) await p.check(`input[name=estilo][value='${estilo}']`, { force: true }); await p.fill("input[name=nombre]", "Emma"); await p.click(".enviar .primary"); await p.waitForSelector(".portada", { timeout: 60000 }); await p.waitForTimeout(700); await p.screenshot({ path: `${S}/${n}-portada.png` });
  await toca(p, "empezar"); await toca(p, "pausa"); const mal = [];
  for (let i = 1; i <= N; i++) { await p.waitForTimeout(amigo ? 700 : 250); if (i % 3 === 1 || amigo) await p.screenshot({ path: `${S}/${n}-${i}.png` }); mal.push(...(await p.evaluate((i) => { const t = document.querySelector("#texto"), v = []; if (t.scrollHeight > t.clientHeight + 1) v.push(i + ": el texto no cabe"); if (document.querySelector(".mandos").getBoundingClientRect().bottom > innerHeight && innerWidth > 900) v.push(i + ": mandos fuera"); if (document.documentElement.scrollWidth > innerWidth) v.push(i + ": desborda"); return v; }, i))); if (i < N) await toca(p, "sigue"); }
  console.log(n, estilo, mal.length ? mal : `las ${N} páginas caben`);
}
async function cuaderno(nombre, pantalla, ruta) {
  const p = await nueva(nombre, pantalla);
  await p.goto(U + ruta);
  await p.waitForSelector(".crear");
  for (const [campo, valor] of Object.entries({estilo: "cuaderno", cuento: "la-semilla"})) {
    await p.locator(`input[name=${campo}][value="${valor}"]`).evaluate(x => x.click());
  }
  await p.fill("input[name=nombre]", "Lucía");
  await p.click(".enviar .primary");
  await p.waitForSelector(".portada .medallon", {timeout: 60000});
  await p.click(".ver-album a");
  await p.waitForSelector(".album .libro");
  await p.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all([...document.querySelectorAll(".album img")].map(img => {
      img.loading = "eager";
      return img.decode();
    }));
    const paginas = document.querySelectorAll(".album .libro");
    if (paginas.length !== 8 || !document.querySelector(".album .texto > div + div")) throw Error("Faltan láminas o columnas");
    if (document.documentElement.scrollWidth > innerWidth || [...document.querySelectorAll(".album .texto")].some(t => t.scrollHeight > t.clientHeight + 1)) throw Error("Texto fuera del álbum");
  });
  await p.locator(".album").screenshot({path: `${S}/${nombre}.jpg`, quality: 85});
  await p.locator(".ir-pagina").nth(3).click();
  await p.waitForSelector("#cuenta");
  if (await p.textContent("#cuenta") !== "4 / 8") throw Error("Página incorrecta");
  console.log(nombre, "álbum y navegación correctos");
}
const M = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true, locale: "en-US" }, E = { viewport: { width: 1366, height: 768 }, locale: "es-CO" };
const pruebas = { escritorio, movil,
  cuaderno: () => cuaderno("cuaderno", E, "/cuentos/"), "cuaderno-movil": () => cuaderno("cuaderno-movil", M, "/en/stories/"),
  doble: () => doble("doble", E, "/cuentos/", "la-panaderia-cerrada", "tinta"), "doble-movil": () => doble("doble-movil", M, "/en/stories/", "el-barco-de-luna", "gouache"),
  gigantes: () => doble("gigantes", E, "/cuentos/", "la-hoja-grande", "hojas", "gigantes", "rana", 8), "gigantes-movil": () => doble("gigantes-movil", M, "/en/stories/", "despacio-despacito", "hojas", "gigantes", "caracol", 8) };
await Promise.all(Object.entries(pruebas).filter(([n]) => n.includes(solo)).map(([, f]) => f())); await b.close();
