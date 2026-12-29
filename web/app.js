const PAGES = { home: 'Home', delivery: 'Delivery', mtf: 'MTF', funds: 'Mutual funds', market: 'Market' };
const $ = (s) => document.querySelector(s);
const inr = (n, d = 0) => (n < 0 ? '−' : '') + '₹' + Math.abs(n).toLocaleString('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d });
const cls = (n) => (n > 0 ? 'up' : n < 0 ? 'dn' : '');
const pct = (n) => `<span class="${cls(n)}">${n > 0 ? '+' : n < 0 ? '−' : ''}${Math.abs(n).toFixed(2)}%</span>`;
const pnl = (n) => `<span class="${cls(n)}">${n > 0 ? '+' : ''}${inr(n)}</span>`;
const esc = (s) => String(s).replace(/&/g, '&amp;');
const stats = (o) => `<div class="stats">${Object.entries(o).map(([k, v]) => `<div><span>${k}</span><b>${v}</b></div>`).join('')}</div>`;
const table = (head, rows, empty) => rows.length ? `<div class="scroll"><table><tr>${head.map((h) => `<th>${h}</th>`).join('')}</tr>${rows.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join('')}</tr>`).join('')}</table></div>` : `<p>${empty}</p>`;
const stockBtn = (n) => `<button data-stock="${esc(n)}">${esc(n)}</button>`;
let S, charts = [], picked = null;

async function call(path, method = 'GET') {
  const r = await fetch(path, { method });
  const body = await r.json();
  if (!r.ok) throw new Error(body.error);
  return body;
}
function chart(el) {
  const c = LightweightCharts.createChart(el, { autoSize: true, layout: { background: { color: 'transparent' }, textColor: '#a6a6a6' },
    grid: { vertLines: { visible: false }, horzLines: { color: 'rgba(255,255,255,.05)' } },
    rightPriceScale: { borderVisible: false }, timeScale: { borderVisible: false }, handleScroll: { mouseWheel: false }, handleScale: { mouseWheel: false },
    localization: { priceFormatter: (p) => p.toLocaleString('en-IN', { maximumFractionDigits: 0 }) } });
  charts.push(c);
  return c;
}
const line = (c, data, color, title = '') => c.addLineSeries({ color, lineWidth: 2, title, priceLineVisible: false, lastValueVisible: !!title }).setData(data);
const lineChart = (id, ...lines) => { const c = chart($(id)); lines.forEach((l) => line(c, ...l)); c.timeScale().fitContent(); };

const draw = {
  home() {
    const { delivery: d, mtf: m, funds: f, market: k } = S, e = d.equity;
    const mtfNow = m.own + m.net, total = d.value + mtfNow + f.value;
    $('#view').innerHTML = `<span class="mut">Total paper value</span><h1>${inr(total)}</h1>
      ${stats({ 'Delivery today': pnl(d.value - e[e.length - 2].value), 'Market trend': k.trend, 'Shares rising today': `${k.up} of ${k.total}` })}
      <h2>Your money</h2>${table(['Account', 'Put in', 'Now', 'Gain'], [
        ['<a href="#delivery">Delivery automation</a>', inr(d.capital), inr(d.value), pnl(d.value - d.capital)],
        ['<a href="#mtf">MTF</a>', inr(m.own), inr(mtfNow), pnl(m.net)],
        ['<a href="#funds">Mutual funds</a>', inr(f.invested), inr(f.value), pnl(f.value - f.invested)]])}
      <h2>Delivery account value</h2><div class="chart" id="c1"></div>
      <h2>Latest activity</h2>${log(d.log.slice(0, 6))}`;
    lineChart('#c1', [e, '#f2f2f2']);
  },
  delivery() {
    const d = S.delivery;
    $('#view').innerHTML = `<h1>Delivery automation</h1><p>Each evening the engine checks every share, applies the risk limits and queues paper orders for the next morning's open.</p>
      <div class="flow"><b>Scan</b>→<b>Signal</b>→<b>Risk check</b>→<b>Paper order</b>→<b>Exit</b></div>
      ${stats({ 'Account value': inr(d.value), 'Cash': inr(d.cash), 'Positions': `${d.positions.length} of 6`, 'Profitable closed trades': `${d.wins} of ${d.trade_count}` })}
      <button data-do="pause">${d.paused ? 'Resume new buys' : 'Pause new buys'}</button> <span class="mut">${d.paused ? 'New buys are paused. Exits still run.' : ''}</span>
      <h2>Holdings</h2>${table(['Share', 'Qty', 'Bought at', 'Now', 'Stop', 'Gain'], d.positions.map((p) => [stockBtn(p.name) + `<small>${p.sector}</small>`, p.qty, inr(p.entry, 2), inr(p.price, 2), inr(p.stop, 2), pnl(p.pnl) + `<small>${pct(p.pct)}</small>`]), 'No holdings right now.')}
      <div id="stock"></div>
      <h2>Waiting for the next open</h2>${table(['Share', 'Side', 'Reason'], d.pending.map((o) => [esc(o.name), o.side, o.reason]), 'No orders waiting.')}
      <h2>What the engine did</h2>${log(d.log)}
      <h2>Closed trades</h2>${table(['Share', 'Bought', 'Sold', 'Why it sold', 'After charges'], d.trades.map((t) => [stockBtn(t.name), t.bought, t.sold, t.reason, pnl(t.net)]), 'No closed trades yet.')}
      <h2>Rule and limits</h2><p>Buy when the 20-day average crosses above the 50-day average. Sell when it crosses back, or when the price closes 10% below its peak. At most 6 positions, and 2 in any sector. This is a textbook rule used to show the automation, not a claim of profit.</p>`;
    const first = picked || d.positions[0]?.name || d.trades[0]?.name;
    if (first) showStock(first);
  },
  mtf() {
    const m = S.mtf;
    $('#view').innerHTML = `<h1>MTF</h1><p>With a margin trading facility, the broker lends part of the purchase price. Gains and losses both grow, and interest is charged every day.</p>
      ${stats({ 'Position value': inr(m.value), 'Own money': inr(m.own), 'Borrowed': inr(m.loan), 'Interest so far': inr(m.interest), 'Gain after interest': pnl(m.net) })}
      <h2>Positions</h2>${table(['Share', 'Bought at', 'Now', 'Borrowed', 'Interest', 'After interest', 'Margin call below', 'Status'], m.rows.map((r) => [
        `${r.name}<small>${r.qty} shares · ${r.leverage}x · ${r.days} days</small>`, inr(r.entry, 2), inr(r.price, 2), inr(r.loan), inr(r.interest), pnl(r.net) + `<small>${pct(r.return_pct)} on own money</small>`, inr(r.call_price, 2),
        `<span class="${{ Safe: 'up', Watch: 'am' }[r.status] || 'dn'}">${r.status}</span><small>own share ${r.own_share}%</small>`]))}
      <h2>Try your own numbers</h2><form id="calc">${[['entry', 'Buy price', 500], ['price', 'Price now', 540], ['qty', 'Quantity', 100], ['leverage', 'Leverage', 3], ['days', 'Days held', 30], ['rate', 'Interest % a year', m.rate]]
        .map(([k, t, v]) => `<label>${t}<input name="${k}" type="number" step="any" min="0" value="${v}" required></label>`).join('')}</form><div id="calcOut"></div>
      <p>Sample terms: ${m.rate}% interest a year, and your own share must stay at ${m.maintenance}% or more of the position's value.</p>`;
    $('#calc').oninput = calc;
    $('#calc').onsubmit = (e) => e.preventDefault();
    calc();
  },
  funds() {
    const f = S.funds;
    $('#view').innerHTML = `<h1>Mutual funds</h1><p>A fixed amount goes into each fund on the first trading day of every month (a SIP).</p>
      ${stats({ 'Current value': inr(f.value), 'Invested': inr(f.invested), 'Gain': pnl(f.value - f.invested) })}
      <div class="chart" id="c1"></div>
      <h2>Funds</h2>${table(['Fund', 'Monthly SIP', 'Invested', 'Value', 'Gain', 'Yearly return (XIRR)', 'Share'], f.rows.map((r) => [`${r.name}<small>${r.kind} · ${r.instalments} instalments</small>`, inr(r.sip), inr(r.invested), inr(r.value), pnl(r.gain), r.xirr === null ? '–' : pct(r.xirr), r.share + '%']))}
      <p>XIRR is the yearly return after allowing for the date of each instalment.</p>`;
    lineChart('#c1', [f.history, '#59c9a5', 'Value'], [f.history.map((h) => ({ time: h.time, value: h.invested })), '#8c8c8c', 'Invested']);
  },
  market() {
    const k = S.market, top = Math.max(...k.sectors.map((s) => Math.abs(s.pct)), 0.01);
    const rows = (l) => table(['Share', 'Price', 'Today'], l.map((r) => [`${esc(r.name)}<small>${r.sector}</small>`, inr(r.price, 2), pct(r.pct)]), 'None today.');
    $('#view').innerHTML = `<span class="mut">Sample index</span><h1>${k.level.toLocaleString('en-IN')}</h1>${pct(k.change)} today
      ${stats({ 'Trend': k.trend, '50-day average': k.a50.toLocaleString('en-IN'), '200-day average': k.a200.toLocaleString('en-IN'), 'Up / down today': `${k.up} / ${k.down}`, 'Above 50-day average': `${k.above} of ${k.total}` })}
      <div class="chart" id="c1"></div>
      <h2>Sector strength, last month</h2>${k.sectors.map((s) => `<div class="meter"><span>${s.name}</span><div><i class="${s.pct < 0 ? 'neg' : ''}" style="width:${Math.abs(s.pct) / top * 100}%"></i></div><b>${pct(s.pct)}</b></div>`).join('')}
      <div class="two"><div><h2>Top gainers</h2>${rows(k.movers.filter((r) => r.pct > 0).slice(0, 5))}</div><div><h2>Top losers</h2>${rows(k.movers.filter((r) => r.pct < 0).slice(-5).reverse())}</div></div>`;
    lineChart('#c1', [k.index, '#f2f2f2']);
  },
};
const log = (rows) => `<div class="log">${rows.map((r) => `<div><span>${r.date}</span><span>${r.step}</span>${esc(r.text)}</div>`).join('')}</div>`;

async function calc() {
  const out = $('#calcOut');
  try {
    const r = await call('/api/mtf?' + new URLSearchParams(new FormData($('#calc'))));
    out.innerHTML = stats({ 'Own money': inr(r.own), 'Borrowed': inr(r.loan), 'Interest': inr(r.interest), 'Gain after interest': pnl(r.net), 'Return on own money': pct(r.return_pct), 'Margin call below': inr(r.call_price, 2), 'Status': r.status });
  } catch { out.innerHTML = '<p>Enter positive prices and quantity, and leverage of 1 or more.</p>'; }
}
async function showStock(name) {
  const s = await call('/api/stock/' + encodeURIComponent(name)), box = $('#stock');
  if (!box) return;
  picked = name;
  box.innerHTML = `<h2>${esc(name)}</h2><span class="mut">Candles with the 20-day (white) and 50-day (amber) averages. Arrows are paper orders.</span><div class="chart"></div>`;
  const c = chart(box.querySelector('.chart'));
  const k = c.addCandlestickSeries({ upColor: '#59c9a5', downColor: '#ef7878', borderVisible: false, wickUpColor: '#59c9a5', wickDownColor: '#ef7878', priceLineVisible: false });
  k.setData(s.candles);
  k.setMarkers(s.orders.map((o) => o.side === 'BUY' ? { time: o.date, position: 'belowBar', shape: 'arrowUp', color: '#59c9a5', text: 'Buy' } : { time: o.date, position: 'aboveBar', shape: 'arrowDown', color: '#ef7878', text: 'Sell' }));
  line(c, s.fast, '#f2f2f2'); line(c, s.slow, '#d6a868');
  c.timeScale().fitContent();
}
function render() {
  const page = PAGES[location.hash.slice(1)] ? location.hash.slice(1) : 'home';
  charts.forEach((c) => c.remove()); charts = [];
  $('#nav').innerHTML = Object.entries(PAGES).map(([k, v]) => `<a href="#${k}" class="${k === page ? 'on' : ''}">${v}</a>`).join('');
  $('#date').textContent = S.date;
  document.querySelectorAll('[data-do=next],[data-do=month]').forEach((b) => { b.disabled = !S.days_left; });
  draw[page]();
}
const guard = (fn) => async (...a) => { try { $('#err').textContent = ''; await fn(...a); } catch { $('#err').textContent = 'The demo server is not answering. Run start_demo.bat again.'; } };
document.addEventListener('click', guard(async (e) => {
  const act = e.target.closest('[data-do]'), stock = e.target.closest('[data-stock]');
  if (act) { if (act.dataset.do === 'reset') picked = null; S = await call('/api/' + act.dataset.do, 'POST'); render(); }
  if (stock) { await showStock(stock.dataset.stock); $('#stock').scrollIntoView({ behavior: 'smooth', block: 'center' }); }
}));
addEventListener('hashchange', () => { render(); scrollTo(0, 0); });
guard(async () => { S = await call('/api/state'); render(); })();
