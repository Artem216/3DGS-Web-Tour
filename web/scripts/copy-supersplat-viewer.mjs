import { mkdir, writeFile } from "node:fs/promises";
import { css, html, js } from "@playcanvas/supersplat-viewer";

const outDir = new URL("../public/supersplat/", import.meta.url);

await mkdir(outDir, { recursive: true });
await writeFile(new URL("index.html", outDir), html, "utf8");
await writeFile(new URL("index.css", outDir), css, "utf8");
await writeFile(new URL("index.js", outDir), js, "utf8");
