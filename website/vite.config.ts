import { defineConfig, type Plugin } from "vite";

// Preload the two latin font files the first screen uses, so the hero text paints once in its own face instead of
// repainting when the font arrives (that repaint was the page's largest contentful paint on a throttled phone).
function preloadFonts(): Plugin {
  return {
    name: "preload-fonts",
    enforce: "post",
    transformIndexHtml: {
      order: "post",
      handler(html, ctx) {
        const files = Object.keys(ctx.bundle ?? {}).filter((f) => /(figtree|bricolage-grotesque)-latin-wght-normal-.*\.woff2$/.test(f));
        return { html, tags: files.map((f) => ({ tag: "link", attrs: { rel: "preload", as: "font", type: "font/woff2", href: f, crossorigin: "" }, injectTo: "head-prepend" as const })) };
      },
    },
  };
}

// SITE_BASE is the path the host serves the site under; SITE_URL is the proposed production address used for the
// share card and canonical link (deployment/DEPLOYMENT_HANDOFF.md says to rebuild when the real address differs).
process.env.VITE_SITE_URL ??= process.env.SITE_URL ?? "https://abc-cost-recount.pages.dev/";

export default defineConfig({
  plugins: [preloadFonts(), { name: "crawler-policy", generateBundle() { this.emitFile({ type: "asset", fileName: "robots.txt", source: "User-agent: *\nDisallow: /\n" }); } }],
  base: process.env.SITE_BASE ?? "/",
  build: { outDir: "dist", emptyOutDir: true, assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
  server: { host: "127.0.0.1" },
  preview: { host: "127.0.0.1" },
});
