// 본선 그리퍼(구상안) 렌더 → docs/application/render/*.png, 이어서 지원서 그림 → docs/application/그리퍼-구조.png
// 사용: node scripts/application-render.mjs   (Playwright 필요. Chromium 이 없으면 PW_CHANNEL=msedge 또는 chrome)
// ES module + importmap 이라 file:// 대신 레포 루트를 로컬 http 로 연다.
import { createRequire } from "node:module";
import { createServer } from "node:http";
import { readFile, mkdir } from "node:fs/promises";
import { resolve, extname } from "node:path";
const { chromium } = createRequire(resolve("package.json"))("playwright");

const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".png": "image/png", ".json": "application/json" };
const server = createServer(async (req, res) => {
  try {
    const p = resolve("." + decodeURIComponent(new URL(req.url, "http://x").pathname));
    if (!p.startsWith(resolve("."))) throw new Error("outside");
    const body = await readFile(p);
    res.writeHead(200, { "content-type": TYPES[extname(p)] ?? "application/octet-stream" });
    res.end(body);
  } catch { res.writeHead(404); res.end(); }
});
await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
const base = `http://127.0.0.1:${server.address().port}`;

const channel = process.env.PW_CHANNEL;
const browser = await chromium.launch({ ...(channel ? { channel } : {}), args: ["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"] });
const errors = [];
await mkdir("docs/application/render", { recursive: true });

const shots = [
  ["_warmup", "pose=open&view=hero&w=400&h=300"], // 첫 WebGL 페이지는 빈 화면으로 찍혀서 버림
  ["hero", "pose=open&view=hero&ann=1&w=2000&h=1300"],
  ["hard", "pose=hard&view=hero&w=900&h=700"],
  ["soft", "pose=soft&view=hero&w=900&h=700"],
  ["bottom", "pose=open&view=bottom&w=900&h=700"],
];
for (const [name, qs] of shots) {
  const [w, h] = [+new URLSearchParams(qs).get("w"), +new URLSearchParams(qs).get("h")];
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  page.on("pageerror", (e) => errors.push(`${name}: ${e}`));
  page.on("console", (m) => m.type() === "error" && errors.push(`${name}: ${m.text()}`));
  await page.goto(`${base}/docs/application/render.html?${qs}`);
  await page.waitForFunction(() => document.body.dataset.ready === "1", null, { timeout: 60000 });
  await page.waitForTimeout(300);
  const out = `docs/application/render/${name}.png`;
  if (name.startsWith("_")) { await page.close(); continue; }
  await (await page.$("#wrap")).screenshot({ path: out });
  console.log(out);
  await page.close();
}

const page = await browser.newPage({ viewport: { width: 2400, height: 1380 } });
page.on("pageerror", (e) => errors.push(`figure: ${e}`));
await page.goto(`${base}/docs/application/figure.html`);
await page.waitForFunction(() => document.body.dataset.ready === "1");
await page.waitForTimeout(500);
await (await page.$("#fig")).screenshot({ path: "docs/application/그리퍼-구조.png" });
console.log("docs/application/그리퍼-구조.png");
if (errors.length) console.log("errors:", errors);
await browser.close();
server.close();
