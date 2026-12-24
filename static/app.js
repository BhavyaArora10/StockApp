const $ = id => document.getElementById(id);
const charts = {};

function draw(id, type, labels, datasets) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart($(id), {
    type, data: { labels, datasets },
    options: { elements: { point: { radius: 0 } } }
  });
}

$("form").addEventListener("submit", async e => {
  e.preventDefault();
  const button = e.target.querySelector("button");
  button.disabled = true;
  $("status").textContent = "Training the model, this takes a little while...";
  try {
    const res = await fetch(`/api/analyze?ticker=${encodeURIComponent($("ticker").value)}`);
    const d = await res.json();
    if (!res.ok) throw new Error(d.error);

    const recent = d.close.slice(-120);
    const labels = [...d.dates.slice(-120), ...d.forecast.map((_, i) => `Day +${i + 1}`)];
    draw("price", "line", labels, [
      { label: "Close", data: recent },
      { label: "Forecast", borderDash: [6, 4],
        data: [...Array(recent.length - 1).fill(null), recent.at(-1), ...d.forecast] }
    ]);
    draw("test", "line", d.dates.slice(-d.actual.length), [
      { label: "Actual", data: d.actual },
      { label: "Predicted", data: d.predicted }
    ]);
    $("mae").textContent =
      `Mean absolute error: ${d.mae.toFixed(2)} (naive baseline: ${d.naive_mae.toFixed(2)})`;

    const names = ["positive", "neutral", "negative"];
    draw("mood", "bar", names, [
      { label: "Headlines", data: names.map(n => d.news.filter(x => x.label === n).length) }
    ]);
    $("news").replaceChildren(...d.news.map(n => {
      const li = document.createElement("li");
      li.textContent = `[${n.label} ${n.score}] ${n.title}`;
      return li;
    }));
    $("status").textContent = `Prices: ${d.source}, up to ${d.dates.at(-1)}.` +
      (d.news.length ? "" : " News sentiment was not available.");
  } catch (err) {
    $("status").textContent = err.message;
  } finally {
    button.disabled = false;
  }
});
