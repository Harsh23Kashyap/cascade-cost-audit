import "@fontsource-variable/bricolage-grotesque";
import "@fontsource-variable/figtree";
import "./base.css";
import "./site.css";
import { loadData, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";
import { ICONS } from "./icons";

interface Comparison {
  id: string; task: string; task_label: string; baseline: string; level: number;
  released_ratio: string; complete_ratio: string; released_ratio_value: number; complete_ratio_value: number;
  abc_released_cost: string; abc_complete_cost: string; baseline_cost: string;
  ci95: [string, string] | null; ci95_value: [number, number] | null; band30: [string, string] | null;
  side: "above" | "below" | "spans"; label: string; claim_ids: string[];
  thresholds: { w: string; w_star: Record<string, string>; w_star_value: Record<string, number>; bracket?: [string, string]; at_local_rate?: string };
}
interface Beater { name: string; cost: string; accuracy: string }
interface Config {
  id: string; task: string; task_label: string; level: number; accuracy: string; metric: string;
  cost: Record<Rule, string>; dominated: Record<Rule, boolean>; dominated_by: Record<Rule, Beater[]>;
}
type Rule = "released" | "complete" | "cheapest_complete";
interface Prefs { selected: string; pinned: string | null }

const PREFS_KEY = "abc-recount-prefs";
const DEFAULT_CASE = "overruling-frugalgpt-3";
const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const app2 = document.querySelector<HTMLElement>("#app-2")!;
const appWait = document.querySelector<HTMLElement>("[data-app-wait]")!;
const svgNS = "http://www.w3.org/2000/svg";

let rows: Comparison[] = [];
let configs: Config[] = [];
let data: StudyData;
let prefs: Prefs = { selected: DEFAULT_CASE, pinned: null };
let playback: Playback | null = null;

function el<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, text?: string): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
}
function svg(tag: string, attrs: Record<string, string | number> = {}, text?: string): SVGElement {
  const node = document.createElementNS(svgNS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (text !== undefined) node.textContent = text;
  return node;
}
const byId = (id: string) => rows.find((r) => r.id === id);
const caseName = (r: Comparison) => `${r.task_label}, ${r.baseline}, ${r.level} levels`;

// Log axis shared by the drop chart and the case strip: 0.25 to 32 over the plot width.
function logX(v: number, x0: number, width: number): number {
  const lo = Math.log2(0.25), hi = Math.log2(32);
  return x0 + ((Math.log2(Math.min(32, Math.max(0.25, v))) - lo) / (hi - lo)) * width;
}

function drawDrop(): void {
  const host = document.querySelector<HTMLElement>("#drop-chart")!;
  host.textContent = "";
  const W = 1280, x0 = 320, pw = 920, rowH = 12, groupGap = 10, top = 8;
  const tasks = [...new Set(rows.map((r) => r.task))];
  const H = top + tasks.length * groupGap + rows.length * rowH + 44;
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Drop chart of the 32 comparisons; the recount tool below lists every value" });
  const plotTop = top, plotBottom = H - 44;
  root.append(svg("rect", { x: logX(1, x0, pw), y: plotTop, width: x0 + pw - logX(1, x0, pw), height: plotBottom - plotTop, class: "s-cheap" }));
  root.append(svg("text", { x: x0 + pw - 8, y: plotTop + 18, class: "s-zone", "text-anchor": "end" }, "ABC cheaper"));
  for (const t of [0.25, 0.5, 1, 2, 4, 8, 16, 32]) {
    const x = logX(t, x0, pw);
    root.append(svg("path", { d: `M${x} ${plotTop} V${plotBottom}`, class: t === 1 ? "s-parity" : "b-grid" }));
    const g = svg("g", { class: "s-ticks" });
    g.append(svg("text", { x, y: plotBottom + 18 }, String(t)));
    root.append(g);
  }
  root.append(svg("text", { x: x0 + pw / 2, y: plotBottom + 38, class: "s-lab", "text-anchor": "middle" }, "Baseline cost over ABC cost, log scale. Ring: released. Dot: every tier billed, with its conditional interval where local runs exist."));
  let y = top;
  for (const task of tasks) {
    y += groupGap;
    // The task name sits on its first row, in a column of its own, so it never meets the row above.
    const label = rows.find((r) => r.task === task)!.task_label;
    root.append(svg("path", { d: `M0 ${y - groupGap / 2} H${W}`, class: "b-grid" }));
    root.append(svg("text", { x: 0, y: y + rowH / 2 + 4, class: "dc-task" }, label));
    for (const r of rows.filter((q) => q.task === task)) {
      const cy = y + rowH / 2;
      const on = r.id === prefs.selected;
      if (on) root.append(svg("rect", { x: 0, y, width: W, height: rowH, class: "dc-row--on" }));
      root.append(svg("text", { x: 124, y: cy + 4, class: on ? "dc-label dc-label--on" : "dc-label" }, `${r.baseline}, ${r.level} levels`));
      const xr = logX(r.released_ratio_value, x0, pw), xc = logX(r.complete_ratio_value, x0, pw);
      root.append(svg("path", { d: `M${xr} ${cy} H${xc}`, class: on ? "dc-link dc-link--on" : "dc-link" }));
      if (r.ci95_value) root.append(svg("path", { d: `M${logX(r.ci95_value[0], x0, pw)} ${cy} H${logX(r.ci95_value[1], x0, pw)}`, class: "dc-ci" }));
      root.append(svg("circle", { cx: xr, cy, r: 4.5, class: "dc-released" }));
      root.append(svg("circle", { cx: xc, cy, r: 4.5, class: "dc-complete" }));
      y += rowH;
    }
  }
  host.append(root);
}

// The drop chart is the largest drawing on the page; it is redrawn in its own task so the first paint and each
// selection stay short.
let dropPending = 0;
function scheduleDrop(): void {
  if (dropPending) return;
  dropPending = window.setTimeout(() => { dropPending = 0; drawDrop(); }, 0);
}

function radio(set: HTMLElement, name: string, value: string, text: string, checked: boolean): void {
  const label = el("label");
  const input = el("input", { type: "radio", name, value });
  input.checked = checked;
  label.append(input, document.createTextNode(text));
  set.append(label);
}

function buildControls(): void {
  const taskSet = document.querySelector<HTMLElement>("#task-set")!;
  const depthSet = document.querySelector<HTMLElement>("#depth-set")!;
  const sel = document.querySelector<HTMLSelectElement>("#baseline")!;
  taskSet.querySelectorAll("label").forEach((n) => n.remove());
  depthSet.querySelectorAll("label").forEach((n) => n.remove());
  sel.textContent = "";
  const cur = byId(prefs.selected)!;
  for (const t of [...new Set(rows.map((r) => r.task))]) radio(taskSet, "task", t, rows.find((r) => r.task === t)!.task_label, t === cur.task);
  for (const b of [...new Set(rows.map((r) => r.baseline))]) {
    const o = el("option", { value: b }, b);
    if (b === cur.baseline) o.selected = true;
    sel.append(o);
  }
  for (const lv of [2, 3]) radio(depthSet, "depth", String(lv), `${lv} levels`, lv === cur.level);
  const pick = () => {
    playback?.pause();
    const task = (taskSet.querySelector("input:checked") as HTMLInputElement).value;
    const level = Number((depthSet.querySelector("input:checked") as HTMLInputElement).value);
    const r = rows.find((q) => q.task === task && q.baseline === sel.value && q.level === level);
    if (r) select(r.id);
  };
  taskSet.onchange = pick;
  depthSet.onchange = pick;
  sel.onchange = pick;
}

function syncControls(r: Comparison): void {
  document.querySelectorAll<HTMLInputElement>("#task-set input").forEach((i) => { i.checked = i.value === r.task; });
  document.querySelectorAll<HTMLInputElement>("#depth-set input").forEach((i) => { i.checked = Number(i.value) === r.level; });
  document.querySelector<HTMLSelectElement>("#baseline")!.value = r.baseline;
}

function row(dl: HTMLElement, term: string, value: string): void {
  const d = el("div");
  d.append(el("dt", {}, term), el("dd", {}, value));
  dl.append(d);
}

function drawMini(r: Comparison): void {
  const host = document.querySelector<HTMLElement>("#case-mini")!;
  host.textContent = "";
  const W = 560, x0 = 16, pw = 528;
  const root = svg("svg", { viewBox: `0 0 ${W} 72`, role: "img", "aria-label": `Released ratio ${r.released_ratio}, ratio with every tier billed ${r.complete_ratio}` });
  root.append(svg("rect", { x: logX(1, x0, pw), y: 8, width: x0 + pw - logX(1, x0, pw), height: 36, class: "s-cheap" }));
  root.append(svg("path", { d: `M${logX(1, x0, pw)} 8 V44`, class: "s-parity" }));
  const g = svg("g", { class: "s-ticks" });
  for (const t of [0.25, 1, 4, 16]) g.append(svg("text", { x: logX(t, x0, pw), y: 64 }, String(t)));
  root.append(g);
  const xr = logX(r.released_ratio_value, x0, pw), xc = logX(r.complete_ratio_value, x0, pw);
  root.append(svg("path", { d: `M${xr} 26 H${xc}`, class: "dc-link dc-link--on" }));
  if (r.ci95_value) root.append(svg("path", { d: `M${logX(r.ci95_value[0], x0, pw)} 26 H${logX(r.ci95_value[1], x0, pw)}`, class: "dc-ci" }));
  root.append(svg("circle", { cx: xr, cy: 26, r: 6, class: "dc-released" }));
  root.append(svg("circle", { cx: xc, cy: 26, r: 6, class: "dc-complete" }));
  host.append(root);
}

function drawCompare(r: Comparison): void {
  const host = document.querySelector<HTMLElement>("#case-compare")!;
  host.textContent = "";
  const pinned = prefs.pinned ? byId(prefs.pinned) : undefined;
  if (!pinned || pinned.id === r.id) {
    host.append(el("p", { class: "muted" }, pinned ? "This case is pinned. Pick another to see them side by side." : "Pin a case to compare it with the one selected."));
    return;
  }
  const wrap = el("div", { class: "scroll-region", role: "region", "aria-label": "Pinned and selected cases side by side", tabindex: "0" });
  const table = el("table");
  const head = el("tr");
  head.append(el("th", { scope: "col" }, "Value"), el("th", { scope: "col" }, `Pinned: ${caseName(pinned)}`), el("th", { scope: "col" }, `Selected: ${caseName(r)}`));
  table.append(head);
  const lines: [string, (c: Comparison) => string][] = [
    ["Ratio as released", (c) => c.released_ratio],
    ["Ratio, every tier billed", (c) => c.complete_ratio + (c.ci95 ? ` (${c.ci95[0]} to ${c.ci95[1]})` : "")],
    ["ABC cost, every tier billed", (c) => `${c.abc_complete_cost} USD`],
  ];
  for (const [name, f] of lines) {
    const tr = el("tr");
    tr.append(el("th", { scope: "row" }, name), el("td", {}, f(pinned)), el("td", {}, f(r)));
    table.append(tr);
  }
  wrap.append(table);
  host.append(wrap);
}

function select(id: string): void {
  const r = byId(id);
  if (!r) return;
  prefs.selected = id;
  writePrefs(PREFS_KEY, prefs);
  syncControls(r);
  document.querySelector("#case-title")!.textContent = caseName(r);
  const dl = document.querySelector<HTMLElement>("#case-rows")!;
  dl.textContent = "";
  row(dl, "ABC, as released", `${r.abc_released_cost} USD`);
  row(dl, "ABC, every tier billed", `${r.abc_complete_cost} USD`);
  row(dl, `${r.baseline}, as released`, `${r.baseline_cost} USD`);
  const verdict = r.side === "above" ? "ABC cheaper" : r.side === "below" ? "ABC costs more" : "cost difference unresolved";
  row(dl, "Ratio as released, then every tier billed", `${r.released_ratio}, then ${r.complete_ratio} (${verdict})`);
  row(dl, "Conditional interval; 30% token band", r.ci95 ? `${r.ci95[0]} to ${r.ci95[1]}; ${r.band30![0]} to ${r.band30![1]}` : "point replay only, no interval");
  const th = r.thresholds;
  const ws = th.w_star_value["1.0"];
  row(dl, "Cost-weighted share w, released; the w at which the two costs are equal, tokens as released (tokens x0.7, x1.3)", `${th.w}; ${th.w_star["1.0"]} (${th.w_star["0.7"]}, ${th.w_star["1.3"]})${ws < 0 ? ", dearer at any share" : ""}`);
  if (th.bracket) row(dl, "Tier-2 share from 0 to 1" + (th.at_local_rate ? "; at the local row rate" : ""), `${th.bracket[0]} to ${th.bracket[1]}` + (th.at_local_rate ? `; ${th.at_local_rate}` : ""));
  document.querySelector("#case-label")!.textContent = r.label === "actual local execution"
    ? "Costs: released-output replay. Interval: actual local execution."
    : "Released-output replay";
  drawMini(r);
  drawDominance(r);
  drawDomPanel(r);
  drawCompare(r);
  scheduleDrop();
  const pin = document.querySelector<HTMLButtonElement>("#pin")!;
  pin.textContent = prefs.pinned === r.id ? "Unpin this case" : "Pin this case";
}

const configOf = (r: Comparison) => configs.find((c) => c.task === r.task && c.level === r.level)!;
const RULE_NAMES: [Rule, string][] = [["released", "As released"], ["complete", "With every tier billed"], ["cheapest_complete", "At the cheapest allowed price"]];

function drawDominance(r: Comparison): void {
  const c = configOf(r);
  const parts = RULE_NAMES.map(([rule, name]) => {
    const by = c.dominated_by[rule];
    return by.length ? `${name} (${c.cost[rule]} USD) it is beaten by ${by.map((b) => `${b.name}, ${b.cost} USD at ${b.accuracy}`).join("; ")}`
      : `${name} (${c.cost[rule]} USD) no released configuration dominates it`;
  });
  document.querySelector("#case-dom")!.textContent = `ABC at ${c.level} levels on ${c.task_label} scores ${c.accuracy} (${c.metric}). ${parts.join(". ")}.`;
}

// The selected configuration on a cost (USD) by score plane: its three prices on one line, what beats it, and the
// other depth of the same task drawn faint for scale.
function drawDomPanel(r: Comparison): void {
  const host = document.querySelector<HTMLElement>("#case-dom-chart")!;
  host.textContent = "";
  const c = configOf(r);
  const same = configs.filter((q) => q.task === c.task);
  const beaters = new Map<string, Beater & { cv: number; av: number }>();
  for (const q of same) for (const rule of ["complete", "cheapest_complete"] as Rule[]) for (const b of q.dominated_by[rule]) {
    const raw = (q as unknown as { dominated_by: Record<Rule, { name: string; cost_value: number; accuracy_value: number }[]> }).dominated_by[rule].find((x) => x.name === b.name)!;
    if (q.id === c.id) beaters.set(b.name, { ...b, cv: raw.cost_value, av: raw.accuracy_value });
  }
  const cv = (q: Config, rule: Rule) => (q as unknown as { cost_value: Record<Rule, number> }).cost_value[rule];
  const av = (q: Config) => (q as unknown as { accuracy_value: number }).accuracy_value;
  const xs = [...same.flatMap((q) => (["released", "complete", "cheapest_complete"] as Rule[]).map((k) => cv(q, k))), ...[...beaters.values()].map((b) => b.cv)];
  const ys = [...same.map(av), ...[...beaters.values()].map((b) => b.av)];
  const W = 560, H = 380, x0 = 64, y0 = 16, pw = 470, ph = 310;
  const xmax = [0.5, 0.6, 0.8, 1, 1.5, 2, 2.5, 3].find((m) => Math.max(...xs) * 1.08 <= m) ?? Math.ceil(Math.max(...xs));
  const lo = Math.min(...ys), hi = Math.max(...ys), pad = Math.max(0.004, (hi - lo) * 0.2);
  const X = (v: number) => x0 + (v / xmax) * pw;
  const Y = (v: number) => y0 + ph - ((v - (lo - pad)) / (hi - lo + 2 * pad)) * ph;
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `${c.task_label}: ABC at ${c.level} levels on cost and ${c.metric}, with every configuration that beats it` });
  root.append(svg("rect", { x: x0, y: y0, width: pw, height: ph, class: "dm-plot" }));
  for (const b of c.dominated_by.complete) {
    const q = beaters.get(b.name)!;
    root.append(svg("rect", { x: X(q.cv), y: Y(q.av), width: x0 + pw - X(q.cv), height: y0 + ph - Y(q.av), class: "dm-zone" }));
  }
  for (const t of [0, xmax / 2, xmax]) root.append(svg("text", { x: X(t), y: y0 + ph + 18, class: "dm-tick" }, String(t)));
  const ylo = lo - pad, yhi = hi + pad, step = yhi - ylo > 0.025 ? 0.01 : 0.005;
  for (let v = Math.ceil(ylo / step) * step; v <= yhi; v += step) {
    root.append(svg("path", { d: `M${x0} ${Y(v)} H${x0 + pw}`, class: "dm-grid" }));
    root.append(svg("text", { x: x0 - 6, y: Y(v) + 4, class: "dm-tick dm-tick--y" }, v.toFixed(3)));
  }
  root.append(svg("text", { x: x0 + pw / 2, y: y0 + ph + 38, class: "dm-axis" }, `USD for the test set; up: ${c.metric}`));
  for (const q of same) {
    const on = q.id === c.id, y = Y(av(q));
    const pts = (["released", "complete", "cheapest_complete"] as Rule[]).map((k) => X(cv(q, k)));
    root.append(svg("path", { d: `M${Math.min(...pts)} ${y} H${Math.max(...pts)}`, class: on ? "dm-move" : "dm-move dm-faint" }));
    root.append(svg("circle", { cx: pts[0], cy: y, r: 5, class: on ? "dm-released" : "dm-released dm-faint" }));
    root.append(svg("circle", { cx: pts[2], cy: y, r: 4, class: on ? "dm-cheap" : "dm-cheap dm-faint" }));
    root.append(svg("circle", { cx: pts[1], cy: y, r: 6, class: (q.dominated.complete ? "dm-billed dm-billed--beaten" : "dm-billed") + (on ? "" : " dm-faint") }));
    root.append(svg("text", { x: pts[1], y: y + 21, class: on ? "dm-lab" : "dm-lab dm-faint", "text-anchor": "middle" }, `${q.level} levels`));
  }
  for (const b of beaters.values()) {
    root.append(svg("rect", { x: X(b.cv) - 5, y: Y(b.av) - 5, width: 10, height: 10, class: "dm-beat" }));
    const left = X(b.cv) > x0 + pw * 0.6;
    root.append(svg("text", { x: X(b.cv) + (left ? -9 : 9), y: Y(b.av) - 8, class: "dm-lab", "text-anchor": left ? "end" : "start" }, b.name.replace(" alone", "")));
  }
  host.append(root);
}

function exportCase(): void {
  const r = byId(prefs.selected)!;
  const pinned = prefs.pinned ? byId(prefs.pinned) : undefined;
  const strip = (c: Comparison) => ({
    id: c.id, task: c.task_label, baseline: c.baseline, levels: c.level,
    abc_released_cost_usd: c.abc_released_cost, abc_complete_cost_usd: c.abc_complete_cost, baseline_cost_usd: c.baseline_cost,
    released_ratio: c.released_ratio, complete_ratio: c.complete_ratio, ci95: c.ci95, band30: c.band30, label: c.label,
    thresholds: { w: c.thresholds.w, w_star: c.thresholds.w_star, bracket: c.thresholds.bracket ?? null, at_local_rate: c.thresholds.at_local_rate ?? null },
    abc_configuration: (({ id, accuracy, metric, cost, dominated, dominated_by }) => ({ id, accuracy, metric, cost, dominated,
      dominated_by: Object.fromEntries(Object.entries(dominated_by).map(([k, v]) => [k, v.map((b) => ({ name: b.name, cost: b.cost, accuracy: b.accuracy }))])) }))(configOf(c)),
  });
  const claims = [...new Set([...r.claim_ids, ...(pinned ? pinned.claim_ids : [])])];
  downloadJson(`abc-recount-${r.id}.json`, { kind: "abc-cost-recount", selected: strip(r), pinned: pinned ? strip(pinned) : null,
    source: data.source, ratio_definition: "baseline cost over ABC cost; above 1 means ABC is cheaper" }, data, claims);
}

function setupPlayback(): void {
  const measured = rows.filter((r) => r.ci95);
  const play = document.querySelector<HTMLButtonElement>("#play")!;
  const pause = document.querySelector<HTMLButtonElement>("#pause")!;
  const state = document.querySelector<HTMLElement>("#playstate")!;
  play.querySelector(".ic")!.innerHTML = ICONS.play;
  pause.querySelector(".ic")!.innerHTML = ICONS.pause;
  const apply = () => { play.hidden = reducedMotion.matches; pause.hidden = reducedMotion.matches; };
  apply();
  reducedMotion.addEventListener("change", apply);
  playback = new Playback(measured.length, 1400, (i) => select(measured[i].id), (s) => {
    state.textContent = s === "playing" ? "Playing the measured cases" : s === "paused" ? "Playback paused" : "Playback done";
    pause.disabled = s !== "playing";
    play.disabled = s === "playing";
  });
  play.onclick = () => playback!.play();
  pause.onclick = () => playback!.pause();
}

function render(d: StudyData): void {
  data = d;
  rows = d.comparisons as Comparison[];
  configs = d.dominance as Config[];
  const saved = readPrefs<Prefs>(PREFS_KEY, { selected: DEFAULT_CASE, pinned: null });
  prefs = { selected: byId(String(saved.selected)) ? String(saved.selected) : DEFAULT_CASE, pinned: saved.pinned && byId(String(saved.pinned)) ? String(saved.pinned) : null };
  buildControls();
  document.querySelector("#export .ic")!.innerHTML = ICONS.download;
  document.querySelector<HTMLButtonElement>("#export")!.onclick = exportCase;
  document.querySelector<HTMLButtonElement>("#pin")!.onclick = () => {
    playback?.pause();
    prefs.pinned = prefs.pinned === prefs.selected ? null : prefs.selected;
    writePrefs(PREFS_KEY, prefs);
    select(prefs.selected);
  };
  if (!playback) setupPlayback();
  select(prefs.selected);
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const d = await loadData();
    if (!Array.isArray(d.comparisons) || (d.comparisons as unknown[]).length !== 32 || !Array.isArray(d.dominance) || (d.dominance as unknown[]).length !== 8) throw new Error("unexpected data shape");
    render(d);
    app.hidden = false;
    app2.hidden = false;
    appWait.hidden = true;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
    appWait.textContent = "The saved comparisons could not load. Use Retry in the section above.";
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
// Load the saved results after the first screen has painted, so the hero entrance is not held up by the tool.
const idle = (window as Window & { requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => number }).requestIdleCallback;
if (idle) idle(() => void start(), { timeout: 1500 }); else window.setTimeout(() => void start(), 200);
