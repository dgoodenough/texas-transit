/* Which growth the statewide pages show. "?growth=best" reads the best case's data (data/timeline_best.json and
   data/intercity_best.json: every county keeps its own trend); without it, the standard case, scaled to the Census
   projection. Any element with data-growth becomes the switch; links between the pages, the metro maps and DFW's included, keep the choice.
   How the two compare: study/best_case.md. */
const GROWTH_BEST = new URLSearchParams(location.search).get("growth") === "best";
const growthData = name => `data/${name}${GROWTH_BEST ? "_best" : ""}.json`;
const keepGrowth = url => GROWTH_BEST ? url.replace(/^(metros\/[a-z-]+?)(?:-best)?\.html/, "$1-best.html").replace(/(\/dfw-transit\/)map\.html/, "$1map-best.html").replace(/^((?:index|plan|map)\.html)(?:\?([^#]*))?/, (_, page, q) => `${page}?growth=best${q ? "&" + q : ""}`) : url;

function growthSwitch(T) {
  const m = y => Math.round(T.texas_pop[y] / 1e6), other = y => Math.round(T.texas_pop_other[y] / 1e6);
  const note = GROWTH_BEST
    ? `Best case: every county keeps growing on its own trend, to ${m(2100)} million Texans in 2100 instead of ${other(2100)} million. `
      + `Same lines, costs and rules.`
    : `Growth adds up to the Census projection: ${m(2100)} million Texans in 2100. Best case: ${other(2100)} million, every county on its own trend.`;
  document.querySelectorAll("[data-growth]").forEach(box => {
    box.innerHTML = `<div role="group" aria-label="Growth" class="${box.dataset.growth}"></div><p class="note small"></p>`;
    [["Expected growth", false], ["Best case", true]].forEach(([label, best]) => {
      const b = document.createElement("button");
      b.type = "button"; b.textContent = label;
      b.setAttribute("aria-pressed", String(best === GROWTH_BEST));
      b.addEventListener("click", () => {
        if (best === GROWTH_BEST) return;
        const q = new URLSearchParams(location.search);
        if (best) q.set("growth", "best"); else q.delete("growth");
        const hash = location.hash, s = String(q);
        location.href = location.pathname + (s ? "?" + s : "") + hash;
      });
      box.firstChild.appendChild(b);
    });
    box.lastChild.textContent = note;
  });
  if (GROWTH_BEST) document.querySelectorAll("a[href]").forEach(a => {
    const h = a.getAttribute("href"), k = keepGrowth(h);
    if (k !== h) a.setAttribute("href", k);
  });
}
