const esc = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const money = (n) => '₹' + Number(n).toFixed(0);
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

let items = [];
let tab = 'All';

function card(p, i) {
  return `
    <div class="item" style="animation-delay:${Math.min(i, 12) * 0.04}s">
      <div class="pic">
        <span>${esc(p.emoji)}</span>
        <img src="/static/images/products/${slug(p.name)}.jpg" alt="${esc(p.name)}" loading="lazy" onerror="this.remove()" />
      </div>
      <h4>${esc(p.name)}</h4>
      <div class="cat">${esc(p.category)}</div>
      <div class="price">${money(p.price)}</div>
    </div>`;
}

function renderMenu() {
  const cats = ['All', ...new Set(items.map((p) => p.category))];
  document.getElementById('menuTabs').innerHTML = cats
    .map((c) => `<button class="tab ${c === tab ? 'active' : ''}" data-cat="${esc(c)}">${esc(c)}</button>`)
    .join('');

  const list = items.filter((p) => tab === 'All' || p.category === tab);
  document.getElementById('menuGrid').innerHTML = list.length
    ? list.map(card).join('')
    : '<p class="muted">Nothing here right now.</p>';
}

async function loadMenu() {
  try {
    const res = await fetch('/api/menu');
    items = await res.json();
    renderMenu();

    const juices = items.filter((p) => p.category === 'Fresh Juices');
    document.getElementById('juiceGrid').innerHTML = juices.length
      ? juices.map(card).join('')
      : '<p class="muted">Fresh juices are coming soon.</p>';
  } catch (err) {
    document.getElementById('menuGrid').innerHTML = '<p class="muted">Menu is not available right now.</p>';
    document.getElementById('juiceGrid').innerHTML = '';
  }
}

document.getElementById('menuTabs').addEventListener('click', (e) => {
  if (!e.target.dataset.cat) return;
  tab = e.target.dataset.cat;
  renderMenu();
});

// Fade-in on scroll
const io = new IntersectionObserver(
  (entries) => entries.forEach((en) => en.isIntersecting && en.target.classList.add('show')),
  { threshold: 0.15 }
);
document.querySelectorAll('.reveal').forEach((el) => io.observe(el));

loadMenu();