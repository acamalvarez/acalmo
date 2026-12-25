import fs from "node:fs";
import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import type { Plugin } from "vite";
import { defineConfig } from "vitest/config";

const apiProxyTarget = process.env.VITE_API_PROXY_TARGET ?? "http://127.0.0.1:8000";

function preloadPrimaryFontPlugin(): Plugin {
  return {
    name: "preload-primary-font",
    transformIndexHtml: {
      order: "post",
      handler(_html, ctx) {
        if (!ctx.bundle) return [];
        const fontAsset = Object.keys(ctx.bundle).find(
          (fileName) => fileName.includes("inter-latin-wght-normal") && fileName.endsWith(".woff2"),
        );
        if (!fontAsset) return [];
        return [
          {
            tag: "link",
            attrs: {
              rel: "preload",
              href: `/${fontAsset}`,
              as: "font",
              type: "font/woff2",
              crossorigin: "",
            },
            injectTo: "head",
          },
        ];
      },
    },
  };
}

interface ImageWidthVariant {
  width: number;
  webp?: string;
  avif?: string;
}

interface ImageVariantEntry {
  avif?: string;
  widths: ImageWidthVariant[];
}

function scanImageVariants(imgDir: string): Record<string, ImageVariantEntry> {
  if (!fs.existsSync(imgDir)) return {};
  const files = new Set(fs.readdirSync(imgDir));
  const result: Record<string, ImageVariantEntry> = {};

  for (const file of files) {
    if (!file.endsWith(".webp") || /-\d+w\.webp$/.test(file)) continue;
    const stem = file.slice(0, -".webp".length);
    const widthMap = new Map<number, ImageWidthVariant>();

    for (const candidate of files) {
      const match = candidate.match(/^(.+)-(\d+)w\.(webp|avif)$/);
      if (!match || match[1] !== stem) continue;
      const width = Number(match[2]);
      const ext = match[3] as "webp" | "avif";
      const existing = widthMap.get(width) ?? { width };
      existing[ext] = `/img/${candidate}`;
      widthMap.set(width, existing);
    }

    const avifName = `${stem}.avif`;
    const entry: ImageVariantEntry = {
      avif: files.has(avifName) ? `/img/${avifName}` : undefined,
      widths: Array.from(widthMap.values()).sort((a, b) => a.width - b.width),
    };
    if (entry.avif || entry.widths.length > 0) {
      result[`/img/${file}`] = entry;
    }
  }

  return result;
}

function imageVariantsPlugin(): Plugin {
  const virtualId = "virtual:image-variants";
  const resolvedVirtualId = `\0${virtualId}`;
  const imgDir = path.resolve(import.meta.dirname, "public/img");

  return {
    name: "image-variants",
    resolveId(id) {
      if (id === virtualId) return resolvedVirtualId;
      return undefined;
    },
    load(id) {
      if (id !== resolvedVirtualId) return undefined;
      const variants = scanImageVariants(imgDir);
      return `export const IMAGE_VARIANTS = ${JSON.stringify(variants)};`;
    },
  };
}

export default defineConfig({
  plugins: [react(), tailwindcss(), preloadPrimaryFontPlugin(), imageVariantsPlugin()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: apiProxyTarget,
        changeOrigin: true,
      },
      "/health": {
        target: apiProxyTarget,
        changeOrigin: true,
      },
      "/robots.txt": {
        target: apiProxyTarget,
        changeOrigin: true,
      },
      "/sitemap.xml": {
        target: apiProxyTarget,
        changeOrigin: true,
      },
      "/llms.txt": {
        target: apiProxyTarget,
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/test/setup.ts",
  },
});
