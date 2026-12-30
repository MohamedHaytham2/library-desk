const input = document.getElementById('q');
const clock = document.getElementById('clock');
const results = document.getElementById('results');
const bars = document.getElementById('bars');
const note = document.getElementById('benchnote');
const queue = document.getElementById('queue');

let timer = null;
let lastQuery = '';
let lang = 'en';
let benchData = null;
let lastRows = [];
let lastQueue = [];

const T = {
  en: {
    mark: 'Raff',
    sub: 'The library desk · 100,000 books',
    stamp: 'Index ready',
    label: 'Find a book',
    placeholder: 'Type the first letters of a title…',
    hint: 'The search reads the sorted index; it never walks the whole shelf.',
    panel1: 'Index against shelf',
    panel2: 'Holds queue',
    empty: 'No title matches those letters',
    copies: 'copies',
    copy: 'copy',
    hold: 'Hold',
    holdN: (n) => `Hold (${n})`,
    inQueue: (n) => `In the queue · ${n}`,
    noHolds: 'No holds yet',
    inTheQueue: (n) => `${n} in the queue`,
    us: 'µs',
    guest: 'Visitor',
    b1: 'Sorted index · result found',
    b2: 'Whole shelf · result found',
    b3: 'Sorted index · no result',
    b4: 'Whole shelf · no result',
    note: (b) => `The scale is logarithmic, so the gap between 3 and 6,000 microseconds shows. ${b.books.toLocaleString('en-US')} books · ${b.distinct_titles.toLocaleString('en-US')} distinct titles · index built in ${b.build_ms} ms. The slowest search over the shelf is ${Math.round(b.linear_worst_us).toLocaleString('en-US')} µs; the slowest index search is ${b.prefix_hit_p95_us} µs at the 95th percentile.`,
  },
  ar: {
    mark: 'رفّ',
    sub: 'مكتبة الاستعارة · ١٠٠٬٠٠٠ كتاب',
    stamp: 'فهرس جاهز',
    label: 'دوّر على كتاب',
    placeholder: 'اكتب أول حروف العنوان…',
    hint: 'البحث بيقرا الفهرس المرتّب، مش بيمشي على الرف كله.',
    panel1: 'الفهرس مقابل الرف',
    panel2: 'طابور الاستعارة',
    empty: 'مفيش نتيجة بالحروف دي',
    copies: 'نسخة',
    copy: 'نسخة',
    hold: 'حجز',
    holdN: (n) => `حجز (${n})`,
    inQueue: (n) => `في الطابور · ${n}`,
    noHolds: 'مفيش حجوزات لسه',
    inTheQueue: (n) => `${n} في الطابور`,
    us: 'ميكروثانية',
    guest: 'زائر',
    b1: 'الفهرس المرتّب — نتيجة موجودة',
    b2: 'الرف كله — نتيجة موجودة',
    b3: 'الفهرس المرتّب — مفيش نتيجة',
    b4: 'الرف كله — مفيش نتيجة',
    note: (b) => `المقياس لوغاريتمي، عشان الفرق بين ٣ و٦٠٠٠ ميكروثانية يبان. ${b.books.toLocaleString('en-US')} كتاب · ${b.distinct_titles.toLocaleString('en-US')} عنوان مختلف · بناء الفهرس في ${b.build_ms} مللي ثانية. أبطأ بحث على الرف ${Math.round(b.linear_worst_us).toLocaleString('en-US')} ميكروثانية، وأبطأ بحث في الفهرس ${b.prefix_hit_p95_us} ميكروثانية عند ٩٥٪ من الحالات.`,
  },
};

const t = (key) => T[lang][key];

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function renderRows(rows) {
  lastRows = rows;
  results.textContent = '';
  if (!rows.length) {
    const empty = el('div', 'row');
    empty.append(el('span', 'shelf', '—'), el('h3', '', t('empty')));
    results.append(empty);
    return;
  }
  rows.forEach((book) => {
    const row = el('div', 'row');
    row.append(el('span', 'shelf', book.shelf));
    const box = el('div');
    const h3 = el('h3', '', book.title); h3.dir = 'auto'; box.append(h3);
    const copiesTxt = `${book.copies} ${book.copies === 1 ? t('copy') : t('copies')}`;
    const meta = el('p', '', lang === 'en'
      ? `${copiesTxt} · ${book.year} · ${book.author}`
      : `${book.author} · ${book.year} · ${copiesTxt}`);
    meta.dir = 'auto'; box.append(meta);
    row.append(box);
    const btn = el('button', '', book.holds ? T[lang].holdN(book.holds) : t('hold'));
    btn.addEventListener('click', async () => {
      const res = await fetch('/api/hold', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ book_id: book.id, member: t('guest') }),
      });
      const body = await res.json();
      btn.textContent = T[lang].inQueue(body.position);
      btn.className = 'held';
      btn.disabled = true;
      drawQueue(body.rows);
    });
    row.append(btn);
    results.append(row);
  });
}

function drawQueue(rows) {
  lastQueue = rows;
  queue.textContent = '';
  if (!rows.length) {
    queue.append(el('li', 'empty', t('noHolds')));
    return;
  }
  rows.slice(0, 6).forEach((row) => {
    const li = el('li');
    const tt = el('span', '', row.title); tt.dir = 'auto'; li.append(tt);
    li.append(el('span', 'who', T[lang].inTheQueue(row.queue.length)));
    queue.append(li);
  });
}

async function search(query) {
  lastQuery = query;
  const res = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
  const body = await res.json();
  if (query !== lastQuery) return;
  clock.textContent = `${body.took_us} ${t('us')}`;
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
  if (!benchData) {
    const res = await fetch('/api/bench');
    benchData = await res.json();
  }
  const b = benchData;
  const max = b.linear_miss_median_us;
  bars.textContent = '';
  bar(t('b1'), b.prefix_hit_median_us, max, t('us'), false);
  bar(t('b2'), b.linear_hit_median_us, max, t('us'), true);
  bar(t('b3'), b.prefix_miss_median_us, max, t('us'), false);
  bar(t('b4'), b.linear_miss_median_us, max, t('us'), true);
  note.textContent = T[lang].note(b);
}

function applyLang(next) {
  lang = next;
  const html = document.documentElement;
  html.lang = lang;
  html.dir = lang === 'ar' ? 'rtl' : 'ltr';
  document.querySelectorAll('.langs button').forEach((b) => b.classList.toggle('on', b.dataset.lang === lang));
  document.querySelectorAll('[data-i18n]').forEach((node) => {
    const key = node.dataset.i18n;
    if (T[lang][key] !== undefined && typeof T[lang][key] === 'string') node.textContent = T[lang][key];
  });
  document.querySelectorAll('[data-i18n-placeholder]').forEach((node) => {
    const key = node.dataset.i18nPlaceholder;
    if (T[lang][key] !== undefined) node.placeholder = T[lang][key];
  });
  renderRows(lastRows);
  drawQueue(lastQueue);
  bench();
}

document.querySelectorAll('.langs button').forEach((b) => b.addEventListener('click', () => applyLang(b.dataset.lang)));

input.addEventListener('input', () => {
  clearTimeout(timer);
  const value = input.value;
  timer = setTimeout(() => search(value), 90);
});

applyLang('en');
drawQueue([]);
search(input.value);
bench();
