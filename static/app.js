const money = (n) => '₹' + Number(n).toFixed(2);
const esc = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const $ = (id) => document.getElementById(id);
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

let products = [];
let cart = [];
let category = 'All';
let payMethod = 'Cash';

async function api(url, options = {}) {
  const res = await fetch('/api' + url, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
   if (res.status === 401) {
    window.location = '/login';
    throw new Error('Please log in');
  }
  const data = await res.json();
  if (!res.ok) throw new Error(data.message || 'Something went wrong');
  return data;
}

function toast(msg, error = false) {
  const t = $('toast');
  t.textContent = msg;
  t.className = 'toast show' + (error ? ' error' : '');
  setTimeout(() => (t.className = 'toast'), 2500);
}

/* ---------- Navigation ---------- */
document.querySelectorAll('.nav-btn').forEach((btn) =>
  btn.addEventListener('click', () => {
    document.querySelectorAll('.nav-btn').forEach((b) => b.classList.remove('active'));
    document.querySelectorAll('.view').forEach((v) => v.classList.remove('active'));
    btn.classList.add('active');
    $(btn.dataset.view).classList.add('active');
    if (btn.dataset.view === 'dashboard') loadDashboard();
    if (btn.dataset.view === 'products') renderProductTable();
    if (btn.dataset.view === 'expenses') loadExpenses();
    if (btn.dataset.view === 'reports') loadReport(reportDays);
  })
);

/* ---------- Products and billing screen ---------- */
async function loadProducts() {
  products = await api('/products');
  renderCategories();
  renderGrid();
  renderProductTable();
}

function renderCategories() {
  const cats = ['All', ...new Set(products.map((p) => p.category))];
  $('categories').innerHTML = cats
    .map((c) => `<button class="chip ${c === category ? 'active' : ''}" data-cat="${esc(c)}">${esc(c)}</button>`)
    .join('');
}

function renderGrid() {
  const q = $('search').value.toLowerCase();
  const list = products.filter(
    (p) => (category === 'All' || p.category === category) && p.name.toLowerCase().includes(q)
  );
  $('productGrid').innerHTML = list
    .map(
      (p) => `
      <div class="card ${p.stock < 1 ? 'out' : ''}" data-id="${p._id}">
                <div class="emoji">
          <span>${esc(p.emoji)}</span>
          <img src="/static/images/products/${slug(p.name)}.jpg" alt="" loading="lazy" onerror="this.remove()" />
        </div>
        <div class="name">${esc(p.name)}</div>
        <div class="price">${money(p.price)}</div>
        <div class="stock">${p.stock < 1 ? 'Out of stock' : p.stock + ' left'}</div>
      </div>`
    )
    .join('');
}

$('categories').addEventListener('click', (e) => {
  if (!e.target.dataset.cat) return;
  category = e.target.dataset.cat;
  renderCategories();
  renderGrid();
});
$('search').addEventListener('input', renderGrid);
$('productGrid').addEventListener('click', (e) => {
  const card = e.target.closest('.card');
  if (card) addToCart(card.dataset.id);
});

/* ---------- Cart ---------- */
function addToCart(id) {
  const p = products.find((x) => x._id === id);
  const line = cart.find((x) => x.id === id);
  const current = line ? line.qty : 0;
  if (current + 1 > p.stock) return toast('No more stock for ' + p.name, true);
  if (line) line.qty++;
  else cart.push({ id, name: p.name, price: p.price, qty: 1 });
  renderCart();
}

function changeQty(id, delta) {
  const line = cart.find((x) => x.id === id);
  const p = products.find((x) => x._id === id);
  if (!line) return;
  if (delta > 0 && line.qty + 1 > p.stock) return toast('No more stock', true);
  line.qty += delta;
  if (line.qty < 1) cart = cart.filter((x) => x.id !== id);
  renderCart();
}

function totals() {
  const subtotal = cart.reduce((s, l) => s + l.price * l.qty, 0);
  const discount = Math.min(Math.max(Number($('discount').value) || 0, 0), subtotal);
  const tax = Math.max(Number($('tax').value) || 0, 0);
  return { subtotal, discount, tax, total: subtotal - discount + tax };
}

function renderCart() {
  $('cartItems').innerHTML = cart.length
    ? cart
        .map(
          (l) => `
        <div class="cart-line">
          <div class="info">${esc(l.name)}<small>${money(l.price)} each</small></div>
          <div class="qty">
            <button data-act="minus" data-id="${l.id}">−</button>
            <b>${l.qty}</b>
            <button data-act="plus" data-id="${l.id}">+</button>
          </div>
          <b>${money(l.price * l.qty)}</b>
        </div>`
        )
        .join('')
    : '<div class="empty">No products selected yet</div>';

  const t = totals();
  $('subtotal').textContent = money(t.subtotal);
  $('total').textContent = money(t.total);
}

$('cartItems').addEventListener('click', (e) => {
  const btn = e.target.closest('button');
  if (!btn) return;
  changeQty(btn.dataset.id, btn.dataset.act === 'plus' ? 1 : -1);
});
$('discount').addEventListener('input', renderCart);
$('tax').addEventListener('input', renderCart);

$('payMethods').addEventListener('click', (e) => {
  if (!e.target.dataset.method) return;
  payMethod = e.target.dataset.method;
  document.querySelectorAll('.pay-btn').forEach((b) => b.classList.toggle('active', b === e.target));
});

function clearCart() {
  cart = [];
  $('discount').value = 0;
  $('tax').value = 0;
  renderCart();
}
$('clearBtn').addEventListener('click', clearCart);

/* ---------- Checkout ---------- */
$('checkoutBtn').addEventListener('click', async () => {
  if (!cart.length) return toast('Add products first', true);
  try {
    const order = await api('/orders', {
      method: 'POST',
      body: JSON.stringify({
        items: cart.map((l) => ({ productId: l.id, qty: l.qty })),
        discount: $('discount').value,
        tax: $('tax').value,
        paymentMethod: payMethod,
      }),
    });
    showReceipt(order);
    clearCart();
    await loadProducts();
    toast('Bill ' + order.invoiceNo + ' created');
  } catch (err) {
    toast(err.message, true);
  }
});

function showReceipt(o) {
  const rows = o.items
    .map((i) => `<tr><td>${esc(i.name)}</td><td class="r">${i.qty}</td><td class="r">${money(i.amount)}</td></tr>`)
    .join('');
  $('receipt').innerHTML = `
    <div class="center">
      <b style="font-size:16px">YOUR BAKERY</b><br>
      Fresh Snacks • Tea • Coffee • Juice<br>
      Coimbatore, Tamil Nadu
    </div>
    <hr>
    Bill No: ${esc(o.invoiceNo)}<br>
    Date: ${new Date(o.createdAt).toLocaleString('en-IN')}<br>
    Payment: ${esc(o.paymentMethod)}
    <hr>
    <table style="width:100%">
      <tr><th align="left">Item</th><th class="r">Qty</th><th class="r">Amount</th></tr>
      ${rows}
    </table>
    <hr>
    <table style="width:100%">
      <tr><td>Subtotal</td><td class="r">${money(o.subtotal)}</td></tr>
      <tr><td>Discount</td><td class="r">${money(o.discount)}</td></tr>
      <tr><td>Tax</td><td class="r">${money(o.tax)}</td></tr>
      <tr><td><b>TOTAL</b></td><td class="r"><b>${money(o.total)}</b></td></tr>
    </table>
    <hr>
    <div class="center">Thank you! Visit Again.</div>`;
  $('modal').classList.remove('hidden');
}
$('closeBtn').addEventListener('click', () => $('modal').classList.add('hidden'));
$('printBtn').addEventListener('click', () => window.print());

/* ---------- Dashboard ---------- */
async function loadDashboard() {
  const s = await api('/orders/summary');
  $('stSales').textContent = money(s.sales);
  $('stBills').textContent = s.bills;
  $('stAvg').textContent = money(s.avg);
  $('stLow').textContent = s.lowStock;
  $('stExpenses').textContent = money(s.expenses);
  $('stProfit').textContent = money(s.profit);

  const orders = await api('/orders');
  $('billsTable').innerHTML = orders.length
    ? orders
        .map(
          (o) => `<tr class="${o.status === 'cancelled' ? 'cancelled-row' : ''}">
            <td>${esc(o.invoiceNo)}</td>
            <td>${new Date(o.createdAt).toLocaleString('en-IN')}</td>
            <td>${esc(o.paymentMethod)}</td>
            <td><b>${money(o.total)}</b></td>
            <td><span class="badge ${o.status === 'cancelled' ? 'cancel' : ''}">${o.status === 'cancelled' ? 'Cancelled' : 'Paid'}</span></td>
            <td>${o.status === 'cancelled' ? '' : `<button class="small-btn danger" data-cancel="${o._id}">Cancel</button>`}</td>
          </tr>`
        )
        .join('')
    : '<tr><td colspan="6" class="empty">No bills yet</td></tr>';
}

/* ---------- Products page ---------- */
function renderProductTable() {
  $('productTable').innerHTML = products
    .map(
      (p) => `<tr>
        <td>${esc(p.emoji)} ${esc(p.name)}</td>
        <td>${esc(p.category)}</td>
        <td>${money(p.price)}</td>
        <td><span class="badge ${p.stock <= p.lowStockLimit ? 'low' : ''}">${p.stock}</span></td>
        <td><button class="small-btn" data-id="${p._id}">+ Stock</button></td>
      </tr>`
    )
    .join('');
}

$('productTable').addEventListener('click', async (e) => {
  const id = e.target.dataset.id;
  if (!id) return;
  const add = prompt('How many units to add?');
  if (!add) return;
  try {
    await api(`/products/${id}/stock`, { method: 'PUT', body: JSON.stringify({ add }) });
    await loadProducts();
    toast('Stock updated');
  } catch (err) {
    toast(err.message, true);
  }
});

$('productForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  try {
    await api('/products', {
      method: 'POST',
      body: JSON.stringify({
        name: $('pName').value,
        price: Number($('pPrice').value),
        category: $('pCategory').value,
        emoji: $('pEmoji').value || '🍽️',
        stock: Number($('pStock').value),
      }),
    });
    e.target.reset();
    await loadProducts();
    toast('Product added');
  } catch (err) {
    toast(err.message, true);
  }
});

/* ---------- Greeting, clock and dark mode ---------- */
function tick() {
  const d = new Date();
  const h = d.getHours();
  $('greeting').textContent =
    (h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening') + ' 👋';
  $('clock').textContent = d.toLocaleString('en-IN', {
    weekday: 'long', day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit',
  });
}
tick();
setInterval(tick, 30000);

function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  $('themeBtn').textContent = theme === 'dark' ? '☀️' : '🌙';
}
applyTheme(localStorage.getItem('theme') || 'light');

$('themeBtn').addEventListener('click', () => {
  const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  localStorage.setItem('theme', next);
  applyTheme(next);
});

/* ---------- Start ---------- */
loadProducts().then(renderCart);

/* ---------- User, roles and logout ---------- */
api('/me').then((me) => {
  $('userChip').textContent = (me.role === 'admin' ? '👑 ' : '🧑‍💼 ') + me.name;
  if (me.role !== 'admin') {
    document
    .querySelectorAll('[data-view="dashboard"], [data-view="products"], [data-view="expenses"], [data-view="reports"]')
    .forEach((b) => (b.style.display = 'none'));
  }
});

$('logoutBtn').addEventListener('click', async () => {
  await api('/logout', { method: 'POST' });
  window.location = '/login';
});

/* ---------- Expenses ---------- */
async function loadExpenses() {
  const list = await api('/expenses');
  $('expenseTable').innerHTML = list.length
    ? list
        .map(
          (e) => `<tr>
            <td>${new Date(e.createdAt).toLocaleDateString('en-IN')}</td>
            <td>${esc(e.title)}</td>
            <td>${esc(e.category)}</td>
            <td><b>${money(e.amount)}</b></td>
            <td><button class="small-btn danger" data-id="${e._id}">Delete</button></td>
          </tr>`
        )
        .join('')
    : '<tr><td colspan="5" class="empty">No expenses yet</td></tr>';
}

$('expenseForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  try {
    await api('/expenses', {
      method: 'POST',
      body: JSON.stringify({
        title: $('eTitle').value,
        category: $('eCategory').value,
        amount: Number($('eAmount').value),
      }),
    });
    e.target.reset();
    await loadExpenses();
    toast('Expense added');
  } catch (err) {
    toast(err.message, true);
  }
});

$('expenseTable').addEventListener('click', async (e) => {
  const id = e.target.dataset.id;
  if (!id || !confirm('Delete this expense?')) return;
  try {
    await api('/expenses/' + id, { method: 'DELETE' });
    await loadExpenses();
    toast('Expense deleted');
  } catch (err) {
    toast(err.message, true);
  }
});

/* ---------- Cancel a bill ---------- */
$('billsTable').addEventListener('click', async (e) => {
  const id = e.target.dataset.cancel;
  if (!id) return;
  if (!confirm('Cancel this bill? The items will go back into stock.')) return;
  try {
    await api(`/orders/${id}/cancel`, { method: 'POST' });
    await loadDashboard();
    await loadProducts();
    toast('Bill cancelled and stock restored');
  } catch (err) {
    toast(err.message, true);
  }
});

/* ---------- Reports ---------- */
let reportDays = 7;

async function loadReport(days) {
  reportDays = days;
  const r = await api('/reports?days=' + days);

  $('rSales').textContent = money(r.totals.sales);
  $('rExpenses').textContent = money(r.totals.expenses);
  $('rProfit').textContent = money(r.totals.profit);
  $('rBills').textContent = r.totals.bills;

  const max = Math.max(...r.sales, ...r.expenses, 1);
  const step = Math.ceil(r.labels.length / 8);
  $('chart').innerHTML = r.labels
    .map(
      (label, i) => `
      <div class="bar-col" title="${esc(label)}: Sales ${money(r.sales[i])} | Expenses ${money(r.expenses[i])}">
        <div class="bars">
          <div class="bar sales" style="height:${(r.sales[i] / max) * 100}%"></div>
          <div class="bar exp" style="height:${(r.expenses[i] / max) * 100}%"></div>
        </div>
        <span>${i % step === 0 ? esc(label) : ''}</span>
      </div>`
    )
    .join('');

  $('topTable').innerHTML = r.top.length
    ? r.top
        .map((t) => `<tr><td>${esc(t.name)}</td><td>${t.qty}</td><td>${money(t.amount)}</td></tr>`)
        .join('')
    : '<tr><td colspan="3" class="empty">No sales yet</td></tr>';

  const methods = Object.entries(r.payments);
  $('payTable').innerHTML = methods.length
    ? methods.map(([m, a]) => `<tr><td>${esc(m)}</td><td>${money(a)}</td></tr>`).join('')
    : '<tr><td colspan="2" class="empty">No sales yet</td></tr>';
}

$('reportRange').addEventListener('click', (e) => {
  if (!e.target.dataset.days) return;
  document.querySelectorAll('#reportRange .chip').forEach((c) => c.classList.toggle('active', c === e.target));
  loadReport(Number(e.target.dataset.days));
});