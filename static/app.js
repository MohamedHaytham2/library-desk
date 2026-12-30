const input = document.getElementById('q');
const clock = document.getElementById('clock');
const results = document.getElementById('results');
const bars = document.getElementById('bars');
const note = document.getElementById('benchnote');
const queue = document.getElementById('queue');

let timer = null;
let lastQuery = '';

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function renderRows(rows) {
  results.textContent = '';
  if (!rows.length) {
    const empty = el('div', 'row');
    empty.append(el('span', 'shelf', '—'), el('h3', '', 'مفيش نتيجة بالحروف دي'));
    results.append(empty);
    return;
  }
  rows.forEach((book) => {
    const row = el('div', 'row');
    row.append(el('span', 'shelf', book.shelf));
    const box = el('div');
    box.append(el('h3', '', book.title));
    box.append(el('p', '', `${book.author} · ${book.year} · ${book.copies} نسخة`));
    row.append(box);
    const btn = el('button', '', book.holds ? `حجز (${book.holds})` : 'حجز');
    btn.addEventListener('click', async () => {
      const res = await fetch('/api/hold', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ book_id: book.id, member: 'زائر' }),
      });
      const body = await res.json();
      btn.textContent = `في الطابور · ${body.position}`;
      btn.className = 'held';
      btn.disabled = true;
      drawQueue(body.rows);
    });
    row.append(btn);
    results.append(row);
  });
}

function drawQueue(rows) {
  queue.textContent = '';
  if (!rows.length) {
    queue.append(el('li', 'empty', 'مفيش حجوزات لسه'));
    return;
  }
  rows.slice(0, 6).forEach((row) => {
    const li = el('li');
    li.append(el('span', '', row.title));
    li.append(el('span', 'who', `${row.queue.length} في الطابور`));
    queue.append(li);
  });
}

async function search(query) {
  lastQuery = query;
  const res = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
  const body = await res.json();
  if (query !== lastQuery) return;
  clock.textContent = `${body.took_us} ميكروثانية`;
  renderRows(body.results);
}

function bar(label, value, max, unit, slow) {
  const wrap = el('div', 'bar');
  const top = el('div', 'top');
  top.append(el('span', '', label));
  top.append(el('b', '', `${value.toLocaleString('en-US')} ${unit}`));
  const track = el('div', 'track');
  const fill = el('div', slow ? 'fill slow' : 'fill');
  track.append(fill);
  wrap.append(top, track);
  bars.append(wrap);
  const share = Math.log10(Math.max(value, 1)) / Math.log10(Math.max(max, 10));
  requestAnimationFrame(() => {
    fill.style.width = `${Math.max(3, Math.min(100, share * 100))}%`;
  });
}

async function bench() {
  const res = await fetch('/api/bench');
  const b = await res.json();
  const max = b.linear_miss_median_us;
  bars.textContent = '';
  bar('الفهرس المرتّب — نتيجة موجودة', b.prefix_hit_median_us, max, 'µs', false);
  bar('الرف كله — نتيجة موجودة', b.linear_hit_median_us, max, 'µs', true);
  bar('الفهرس المرتّب — مفيش نتيجة', b.prefix_miss_median_us, max, 'µs', false);
  bar('الرف كله — مفيش نتيجة', b.linear_miss_median_us, max, 'µs', true);
  note.textContent = `المقياس لوغاريتمي، عشان الفرق بين ٣ و٦٠٠٠ ميكروثانية يبان. ${b.books.toLocaleString('en-US')} كتاب · ${b.distinct_titles.toLocaleString('en-US')} عنوان مختلف · بناء الفهرس في ${b.build_ms} مللي ثانية. أبطأ بحث على الرف ${Math.round(b.linear_worst_us).toLocaleString('en-US')} ميكروثانية، وأبطأ بحث في الفهرس ${b.prefix_hit_p95_us} ميكروثانية عند ٩٥٪ من الحالات.`;
}

input.addEventListener('input', () => {
  clearTimeout(timer);
  const value = input.value;
  timer = setTimeout(() => search(value), 90);
});

drawQueue([]);
search(input.value);
bench();
