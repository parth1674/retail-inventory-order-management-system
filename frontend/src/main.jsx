import React, { useState, useEffect, useRef } from 'react';
import { createRoot } from 'react-dom/client';
import { LayoutDashboard, Package, Boxes, ShoppingCart, Users, History, Tags, Search, Plus, ChevronDown, ChevronRight, ArrowUpRight, ArrowDownLeft, TriangleAlert, ChartNoAxesCombined, IndianRupee, Menu, X, LogOut, SlidersHorizontal, RefreshCw, Archive, Edit3, Eye, Check, Clock, Store, Headphones, Mouse, Notebook, Lightbulb, ShoppingBag, Sparkles, ShieldCheck, BookOpen, Layers3, ArrowRight, Ellipsis, AlertCircle } from 'lucide-react';
import { api, getToken } from './api';
import './styles.css';

const SHOW_DEMO_LOGIN = import.meta.env.DEV;

const money = v => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(Number(v || 0));
const num = v => Number(v || 0).toLocaleString('en-IN');
const date = v => new Date(v).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
const statuses = ['PENDING', 'CONFIRMED', 'COMPLETED', 'CANCELLED'];
const statusText = s => s ? s[0] + s.slice(1).toLowerCase() : '';
const categoryIcon = name => ({ Electronics: Headphones, Accessories: Mouse, 'Home & Living': Lightbulb, Office: Notebook, Lifestyle: ShoppingBag }[name] || Package);
function ProductIcon({ category }) { const I = categoryIcon(category); return <span className={'product-icon ' + (['Electronics', 'Accessories', 'Home & Living', 'Office', 'Lifestyle'].includes(category) ? category.toLowerCase().replaceAll(' ', '-').replace('&', 'and') : 'other')}><I size={20} /></span> }
function Badge({ state, children }) { return <span className={'badge ' + String(state || '').toLowerCase()}><i />{children || statusText(state)}</span> }
function StockBadge({ qty, level, active = true }) { return !active ? <Badge state="cancelled">Archived</Badge> : qty === 0 ? <Badge state="out">Out of stock</Badge> : qty <= level ? <Badge state="low">Low stock</Badge> : <Badge state="completed">In stock</Badge> }
function Btn({ children, icon: Icon, variant = '', ...props }) { return <button className={'btn ' + variant} {...props}>{Icon && <Icon size={17} />} {children}</button> }
function Empty({ text = 'No matching records.' }) { return <div className="empty"><Package size={32} /><p>{text}</p></div> }
function Modal({ title, subtitle, close, children }) {
  useEffect(() => { const handler = e => { if (e.key === 'Escape') close() }; document.addEventListener('keydown', handler); return () => document.removeEventListener('keydown', handler) }, [close]);
  return <div className="overlay" onMouseDown={e => { if (e.target === e.currentTarget) close() }}><section className="modal" role="dialog" aria-modal="true" aria-label={title}><header><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div><button className="icon-btn" onClick={close} aria-label="Close"><X size={22} /></button></header>{children}</section></div>
}
function Field({ label, children }) { return <label className="field"><span>{label}</span>{children}</label> }
function Form({ children, onSubmit, close, button = 'Save changes' }) { const [err, setErr] = useState(''), [busy, setBusy] = useState(false); return <form className="form" onSubmit={async e => { e.preventDefault(); setErr(''); setBusy(true); try { await onSubmit(); close() } catch (e) { setErr(e.message) } finally { setBusy(false) } }}>{children}{err && <div className="error"><AlertCircle size={16} />{err}</div>}<footer><Btn type="button" variant="secondary" onClick={close}>Cancel</Btn><Btn disabled={busy} type="submit">{busy ? 'Saving…' : button}</Btn></footer></form> }
function ProductForm({ product, categories, close, done }) { const [v, S] = useState({ sku: product?.sku || '', name: product?.name || '', category: product?.category || categories[0]?.id || '', price: product?.price || '', description: product?.description || '', initial_stock: 0, initial_reorder_level: 10, active: product?.active ?? true }); const set = (k, x) => S(p => ({ ...p, [k]: x })); return <Modal title={product ? 'Edit product' : 'Add product'} subtitle="Manage catalogue details and opening inventory." close={close}><Form close={close} button={product ? 'Save product' : 'Create product'} onSubmit={async () => { const body = { ...v, category: Number(v.category), initial_stock: Number(v.initial_stock), initial_reorder_level: Number(v.initial_reorder_level) }; if (product) { delete body.initial_stock; delete body.initial_reorder_level; } await api('/products/' + (product ? product.id + '/' : ''), { method: product ? 'PATCH' : 'POST', body }); done(product ? 'Product updated' : 'Product added') }}><Field label="Product name"><input required value={v.name} onChange={e => set('name', e.target.value)} placeholder="e.g. Wireless keyboard" /></Field><div className="form-grid"><Field label="SKU"><input required value={v.sku} onChange={e => set('sku', e.target.value)} placeholder="EL-1004" /></Field><Field label="Category"><select required value={v.category} onChange={e => set('category', e.target.value)}><option value="">Choose category</option>{categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field></div><Field label="Selling price (₹)"><input required type="number" min="0" step=".01" value={v.price} onChange={e => set('price', e.target.value)} /></Field>{!product && <div className="form-grid"><Field label="Opening quantity"><input required type="number" min="0" value={v.initial_stock} onChange={e => set('initial_stock', e.target.value)} /></Field><Field label="Low stock threshold"><input required type="number" min="0" value={v.initial_reorder_level} onChange={e => set('initial_reorder_level', e.target.value)} /></Field></div>}<Field label="Description (optional)"><textarea rows="2" value={v.description} onChange={e => set('description', e.target.value)} /></Field>{product && <label className="check"><input type="checkbox" checked={v.active} onChange={e => set('active', e.target.checked)} />Active in catalogue</label>}</Form></Modal> }
function CustomerForm({ customer, close, done }) { const [v, S] = useState({ name: customer?.name || '', email: customer?.email || '', phone: customer?.phone || '', city: customer?.city || '' }); return <Modal title={customer ? 'Edit customer' : 'Add customer'} close={close}><Form close={close} button="Save customer" onSubmit={async () => { await api('/customers/' + (customer ? customer.id + '/' : ''), { method: customer ? 'PATCH' : 'POST', body: v }); done('Customer saved') }}>{[['name', 'Full name', 'text'], ['email', 'Email address', 'email'], ['phone', 'Phone number', 'tel'], ['city', 'City', 'text']].map(([k, l, t]) => <Field label={l} key={k}><input type={t} required={k === 'name' || k === 'email'} value={v[k]} onChange={e => S({ ...v, [k]: e.target.value })} /></Field>)}</Form></Modal> }
function StockForm({ stock, close, done, threshold = false }) { const [type, T] = useState('add'), [qty, Q] = useState(threshold ? stock.reorder_level : 1), [note, N] = useState(''); return <Modal title={threshold ? 'Set reorder threshold' : 'Adjust stock'} subtitle={stock.product_name + ' · ' + stock.sku + ' · ' + stock.quantity + ' units available'} close={close}><Form close={close} button="Apply adjustment" onSubmit={async () => { await api('/stock/' + stock.id + '/' + (threshold ? 'threshold/' : 'adjust/'), { method: threshold ? 'PATCH' : 'POST', body: threshold ? { reorder_level: Number(qty) } : { delta: Number(qty) * (type === 'add' ? 1 : -1), note } }); done('Inventory updated') }}>{!threshold && <Field label="Adjustment type"><select value={type} onChange={e => T(e.target.value)}><option value="add">Add stock / Restock</option><option value="remove">Remove stock / Reconcile</option></select></Field>}<Field label={threshold ? 'Reorder level' : 'Quantity'}><input type="number" min={threshold ? 0 : 1} required value={qty} onChange={e => Q(e.target.value)} /></Field>{!threshold && <Field label="Reason"><textarea required value={note} onChange={e => N(e.target.value)} placeholder="e.g. Shipment received" /></Field>}</Form></Modal> }
function OrderForm({ products, customers, manager, close, done, initialProduct }) {
  const available = products.filter(p => p.active && p.quantity > 0); const [customer, C] = useState(customers[0]?.id || ''), [lines, L] = useState([{ product_id: initialProduct?.id || available[0]?.id || '', quantity: 1 }]);
  const total = lines.reduce((n, l) => n + Number(products.find(p => p.id === Number(l.product_id))?.price || 0) * Number(l.quantity || 0), 0);
  const set = (i, k, v) => L(a => a.map((l, j) => i === j ? { ...l, [k]: v } : l));
  return <Modal title="Create order" subtitle="Stock is reserved immediately after order creation." close={close}><Form close={close} button="Place order" onSubmit={async () => { const body = { items: lines.map(l => ({ product_id: Number(l.product_id), quantity: Number(l.quantity) })) }; if (manager) body.customer_id = Number(customer); await api('/orders/', { method: 'POST', body }); done('Order placed successfully') }}>{manager && <Field label="Customer"><select required value={customer} onChange={e => C(e.target.value)}><option value="">Select customer</option>{customers.map(c => <option key={c.id} value={c.id}>{c.name} · {c.email}</option>)}</select></Field>}<div className="line-head"><b>Order items</b><Btn type="button" variant="text" icon={Plus} onClick={() => L([...lines, { product_id: '', quantity: 1 }])}>Add item</Btn></div>{lines.map((line, i) => { const p = available.find(p => p.id === Number(line.product_id)); return <div className="order-line" key={i}><Field label="Product"><select required value={line.product_id} onChange={e => set(i, 'product_id', e.target.value)}><option value="">Select product</option>{available.map(p => <option key={p.id} value={p.id} disabled={lines.some((l, j) => j !== i && Number(l.product_id) === p.id)}>{p.name} ({p.quantity} avail.)</option>)}</select></Field><Field label="Qty"><input required type="number" min="1" max={p?.quantity || 1} value={line.quantity} onChange={e => set(i, 'quantity', e.target.value)} /></Field><button type="button" className="icon-btn" disabled={lines.length === 1} onClick={() => L(lines.filter((_, j) => j !== i))} aria-label="Remove item"><X size={18} /></button></div> })}<div className="total-line"><span>Order total</span><strong>{money(total)}</strong></div></Form></Modal>
}
function OrderDetail({ order, manager, close, done }) { const [err, E] = useState(''), [busy, B] = useState(false); const next = order.status === 'PENDING' ? ['CONFIRMED', 'CANCELLED'] : order.status === 'CONFIRMED' ? ['COMPLETED', 'CANCELLED'] : []; const change = async status => { if (status === 'CANCELLED' && !window.confirm('Cancel order and restore inventory?')) return; B(true); try { await api('/orders/' + order.id + '/status/', { method: 'PATCH', body: { status } }); done('Order ' + status.toLowerCase()); close() } catch (e) { E(e.message) } finally { B(false) } }; return <Modal title={order.number} subtitle={order.customer_name + ' · ' + date(order.created_at)} close={close}><div className="detail"><Badge state={order.status} /><div className="table-wrap"><table><thead><tr><th>Product</th><th>Qty</th><th>Subtotal</th></tr></thead><tbody>{order.items.map(i => <tr key={i.id}><td>{i.product_name}<small>{i.sku}</small></td><td>{i.quantity}</td><td>{money(i.subtotal)}</td></tr>)}</tbody></table></div><div className="total-line"><span>Total amount</span><strong>{money(order.total)}</strong></div>{err && <div className="error">{err}</div>}{manager && next.length > 0 && <footer className="detail-actions">{next.map(s => <Btn key={s} disabled={busy} variant={s === 'CANCELLED' ? 'danger' : 'primary'} onClick={() => change(s)}>{s === 'CANCELLED' ? 'Cancel order' : s === 'CONFIRMED' ? 'Confirm order' : 'Complete order'}</Btn>)}</footer>}</div></Modal> }
function CategoryForm({ close, done }) { const [name, N] = useState(''); return <Modal title="Add category" close={close}><Form close={close} button="Create category" onSubmit={async () => { await api('/categories/', { method: 'POST', body: { name } }); done('Category added') }}><Field label="Category name"><input required value={name} onChange={e => N(e.target.value)} /></Field></Form></Modal> }
function ConfirmForm({ title, message, close, action, done }) { return <Modal title={title} close={close}><Form close={close} button="Confirm" onSubmit={async () => { await action(); done('Record updated') }}><p>{message}</p></Form></Modal> }
function OrderTable({ orders, onView, compact = false }) { return <div className="table-wrap"><table><thead><tr><th>Order ID</th><th>Customer</th><th>Date</th>{!compact && <th>Items</th>}<th>Amount</th><th>Status</th><th className="right">Action</th></tr></thead><tbody>{orders.map(o => <tr key={o.id}><td><button className="link" onClick={() => onView(o)}>{o.number}</button></td><td><b>{o.customer_name}</b>{!compact && <small>{o.customer_email}</small>}</td><td>{date(o.created_at)}</td>{!compact && <td>{o.items.reduce((n, i) => n + i.quantity, 0)}</td>}<td className="strong">{money(o.total)}</td><td><Badge state={o.status} /></td><td className="right"><button className="icon-btn" title="View order" aria-label={'View ' + o.number} onClick={() => onView(o)}><Eye size={18} /></button></td></tr>)}</tbody></table>{!orders.length && <Empty />}</div> }
function Login({ onLogin }) {
  const [username, U] = useState(''), [password, P] = useState(''), [error, E] = useState(''), [busy, B] = useState(false);
  const [creating, setCreating] = useState(false);
  const [success, setSuccess] = useState('');
  const emptyAccount = () => ({ name: '', username: '', email: '', password: '', confirmPassword: '' });
  const [account, setAccount] = useState(emptyAccount);
  const setAccountField = (field, value) => setAccount(previous => ({ ...previous, [field]: value }));

  const enter = async (u, p) => {
    E(''); setSuccess(''); B(true);
    try {
      const data = await api('/auth/login/', { method: 'POST', body: { username: u, password: p } });
      sessionStorage.setItem('stockroom_token', data.token);
      onLogin(data.user);
    } catch (e) { E(e.message); }
    finally { B(false); }
  };

  const changeMode = mode => {
    E(''); setSuccess(''); P(''); setAccount(emptyAccount()); setCreating(mode);
  };

  const register = async e => {
    e.preventDefault();
    E(''); setSuccess('');
    if (account.password !== account.confirmPassword) {
      E('Passwords do not match.');
      return;
    }
    B(true);
    try {
      const { confirmPassword, ...body } = account;
      const result = await api('/auth/register/', { method: 'POST', body });
      U(result.username); P('');
      setAccount(emptyAccount()); setCreating(false);
      setSuccess('Your customer account is ready. Sign in to continue.');
    } catch (e) { E(e.message); }
    finally { B(false); }
  };
  return (
    <main className="login">
      <aside className="login-art">
        <div className="brand">
          <span><Boxes size={30} /></span>
          stockroom<span className="brand-dot">.</span>
        </div>

        <div>
          <p className="eyebrow">RETAIL MANAGEMENT</p>
          <h1>Know your stock.<br />Own your workflow.</h1>
          <p>
            Manage your catalogue, monitor inventory and
            process orders from one connected workspace.
          </p>

          <div className="login-preview">
            <div>
              <span>Inventory</span>
              <Boxes />
              <strong>Everything in its place.</strong>
            </div>

            <div>
              <span>Orders</span>
              <ShoppingCart />
              <strong>Every order accounted for.</strong>
            </div>
          </div>
        </div>

        <small>
          Built with React, Django REST Framework and MySQL.
        </small>
      </aside>

      <section className="login-form">
        <div className="login-inner">
          <div className="login-mark">
            <Boxes />
          </div>

          <h2>{creating ? 'Create your account' : 'Welcome back'}</h2>
          <p>{creating ? 'Join Stockroom as a customer.' : 'Sign in to your retail workspace.'}</p>

          {success && <div className="signup-success" role="status"><Check size={17} />{success}</div>}
          {creating ? (
            <form className="form" onSubmit={register}>
              <Field label="Full name">
                <input required maxLength={120} autoComplete="name" value={account.name}
                  onChange={e => setAccountField('name', e.target.value)} placeholder="Enter your name" />
              </Field>
              <Field label="Email">
                <input required type="email" maxLength={254} autoComplete="email" value={account.email}
                  onChange={e => setAccountField('email', e.target.value)} placeholder="you@example.test" />
              </Field>
              <Field label="Username">
                <input required minLength={3} maxLength={150} autoComplete="username" value={account.username}
                  onChange={e => setAccountField('username', e.target.value)} placeholder="Choose a username" />
              </Field>
              <Field label="Password">
                <input required type="password" minLength={12} maxLength={128} autoComplete="new-password" value={account.password}
                  onChange={e => setAccountField('password', e.target.value)} placeholder="At least 12 characters" />
              </Field>
              <Field label="Confirm password">
                <input required type="password" minLength={12} maxLength={128} autoComplete="new-password" value={account.confirmPassword}
                  onChange={e => setAccountField('confirmPassword', e.target.value)} placeholder="Re-enter your password" />
              </Field>
              <p className="signup-note">Portfolio demo only. Use a test email address. Orders are not paid for or delivered.</p>
              {error && <div className="error" role="alert">{error}</div>}
              <Btn disabled={busy} type="submit">{busy ? 'Creating account…' : 'Create account'}</Btn>
            </form>
          ) : (
          <form
            className="form"
            onSubmit={e => {
              e.preventDefault();
              enter(username, password);
            }}
          >
            <Field label="Username">
              <input
                value={username}
                onChange={e => U(e.target.value)}
                required
                placeholder="Enter username"
                autoComplete="username"
              />
            </Field>

            <Field label="Password">
              <input
                type="password"
                value={password}
                onChange={e => P(e.target.value)}
                required
                placeholder="Enter password"
                autoComplete="current-password"
              />
            </Field>

            {error && (
              <div className="error">{error}</div>
            )}

            <Btn disabled={busy} type="submit">
              {busy ? 'Signing in…' : 'Sign in'}
            </Btn>
          </form>
          )}

          <div className="signup-switch">
            <span>{creating ? 'Already have an account?' : 'New to Stockroom?'}</span>
            <button type="button" disabled={busy} onClick={() => changeMode(!creating)}>
              {creating ? 'Sign in' : 'Create an account'}
            </button>
          </div>

          {!creating && SHOW_DEMO_LOGIN && (
            <>
              <div className="login-divider">
                DEMO ACCOUNTS
              </div>

              <button
                className="demo"
                disabled={busy}
                onClick={() =>
                  enter('manager', 'RetailDemo123!')
                }
              >
                <ShieldCheck />
                <span>
                  <b>Store manager</b>
                  <small>
                    Manage products, stock and orders
                  </small>
                </span>
                <ChevronRight size={18} />
              </button>

              <button
                className="demo"
                disabled={busy}
                onClick={() =>
                  enter('customer', 'RetailDemo123!')
                }
              >
                <ShoppingBag />
                <span>
                  <b>Customer</b>
                  <small>
                    Browse catalogue and place orders
                  </small>
                </span>
                <ChevronRight size={18} />
              </button>
            </>
          )}
        </div>
      </section>
    </main>
  );
}
function Stat({ label, value, caption, icon: Icon, color = 'blue' }) { return <div className="stat"><div className="stat-top"><span>{label}</span><span className={'stat-icon ' + color}><Icon size={20} /></span></div><strong>{value}</strong><small>{caption}</small></div> }
function Dashboard({ d, go, onOrder, onAdjust }) { const max = Math.max(1, ...d.series.map(x => Number(x.sales))); const totalStatus = Object.values(d.status_counts).reduce((a, b) => a + b, 0); return <><div className="welcome"><div><div className="eyebrow">RETAIL OVERVIEW</div><h1>Overview</h1><p>Track your inventory, orders and store performance.</p></div><span className="date-pill"><Clock size={15} /> {new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}</span></div><div className="stats"><Stat label="Total order value" value={money(d.sales)} caption="Excludes cancelled orders" icon={IndianRupee} color="blue" /><Stat label="Active products" value={num(d.products)} caption={num(d.stock_units) + ' total units available'} icon={Package} color="purple" /><Stat label="Total orders" value={num(d.orders)} caption={(d.status_counts.PENDING || 0) + ' awaiting confirmation'} icon={ShoppingCart} color="green" /><Stat label="Low stock alerts" value={num(d.low_stock)} caption="At or below reorder level" icon={TriangleAlert} color="orange" /></div><div className="dash-grid"><section className="card sales-card"><div className="card-header"><div><h2>Sales overview</h2><p>Order value over the last 7 days</p></div><span className="sub-pill">Last 7 days</span></div><div className="chart-summary"><strong>{money(d.series.reduce((n, x) => n + Number(x.sales), 0))}</strong><span><span className="blue-dot" /> Sales</span></div><div className="chart"><div className="y-axis">{[1, .75, .5, .25, 0].map(x => <span key={x}>{money(max * x)}</span>)}</div><div className="plot"><div className="gridlines">{[1, 2, 3, 4, 5].map(i => <i key={i} />)}</div><div className="bars">{d.series.map((x, i) => <div className="bar-column" key={x.date}><div className="bar-track"><div className={'bar ' + (i === d.series.length - 1 ? 'today' : '')} style={{ height: Math.max(0, Number(x.sales) / max * 100) + '%' }} title={money(x.sales)}><span>{money(x.sales)}</span></div></div><small>{new Date(x.date + 'T12:00').toLocaleDateString('en-US', { weekday: 'short' })}</small></div>)}</div></div></div></section><section className="card stock-alerts"><div className="card-header"><div><h2>Needs attention</h2><p>Low and out-of-stock products</p></div><span className="alert-count">{d.low_stock}</span></div>{d.alerts.length ? d.alerts.map(s => <div className="alert-row" key={s.id}><ProductIcon category={s.category_name} /><div className="grow"><b>{s.product_name}</b><small>{s.sku} · {s.quantity} units left</small></div><button className="small-btn" onClick={() => onAdjust(s)}>Restock</button></div>) : <Empty text="All stock levels are healthy." />}<button className="card-link" onClick={() => go('Inventory')}>View inventory <ChevronRight size={17} /></button></section></div><div className="dash-grid lower"><section className="card recent"><div className="card-header"><div><h2>Recent orders</h2><p>Latest customer activity</p></div><Btn variant="secondary" onClick={() => go('Orders')}>View all</Btn></div><OrderTable orders={d.recent_orders} compact onView={onOrder} /></section><section className="card order-breakdown"><div className="card-header"><div><h2>Order breakdown</h2><p>All orders by status</p></div></div><div className="stacked-bar">{statuses.map(s => <div title={s + ': ' + (d.status_counts[s] || 0)} key={s} className={s.toLowerCase()} style={{ flex: d.status_counts[s] || 0 }} />)}</div>{statuses.map(s => <div className="breakdown-row" key={s}><span className={'status-dot ' + s.toLowerCase()} /><span>{statusText(s)}</span><b>{d.status_counts[s] || 0}</b><small>{totalStatus ? Math.round((d.status_counts[s] || 0) / totalStatus * 100) : 0}%</small></div>)}<div className="breakdown-footer"><span>Total orders</span><strong>{d.orders}</strong></div></section></div></> }
const navItems = [['Overview', LayoutDashboard], ['Products', Package], ['Inventory', Boxes], ['Orders', ShoppingCart], ['Customers', Users], ['Categories', Tags], ['Stock history', History]];
const EMPTY_DATA = { products: [], categories: [], stock: [], orders: [], customers: [], movements: [], dashboard: null };
function App() {
  const requestId = useRef(0); const [user, U] = useState(null), [checking, C] = useState(true), [page, G] = useState('Overview'), [data, D] = useState(EMPTY_DATA), [busy, B] = useState(false), [error, E] = useState(''), [search, S] = useState(''), [filter, F] = useState('All'), [modal, M] = useState(null), [toast, T] = useState(''), [mobile, Mobile] = useState(false);
  const manager = user?.role === 'manager';
  const go = p => { G(p); S(''); F('All'); Mobile(false) };
  useEffect(() => { if (getToken()) api('/auth/me/').then(u => { U(u); G(u.role === 'manager' ? 'Overview' : 'Catalogue') }).catch(() => { }).finally(() => C(false)); else C(false); const fn = () => { requestId.current++; D(EMPTY_DATA); U(null); C(false) }; window.addEventListener('session-expired', fn); return () => window.removeEventListener('session-expired', fn) }, []);
  const load = async () => { if (!user) return; const id = ++requestId.current; B(true); E(''); try { const keys = manager ? ['products', 'categories', 'stock', 'orders', 'customers', 'movements', 'dashboard'] : ['products', 'categories', 'orders']; const results = await Promise.all(keys.map(k => api('/' + k + '/'))); if (id === requestId.current) D(Object.fromEntries(keys.map((k, i) => [k, results[i]]))) } catch (e) { if (id === requestId.current) E(e.message) } finally { if (id === requestId.current) B(false) } };
  useEffect(() => { if (user) load() }, [user]);
  useEffect(() => { if (!toast) return; const id = setTimeout(() => T(''), 3500); return () => clearTimeout(id) }, [toast]);
  const done = message => { T(message); load() };
  const signout = async () => { requestId.current++; D(EMPTY_DATA); try { await api('/auth/logout/', { method: 'POST' }) } catch { } sessionStorage.removeItem('stockroom_token'); U(null); M(null) };
  const filtered = (items, fields) => items.filter(x => fields.some(k => String(x[k] ?? '').toLowerCase().includes(search.toLowerCase())));
  const products = filtered(data.products || [], ['name', 'sku', 'category_name']).filter(p => filter === 'All' || (filter === 'Archived' ? !p.active : String(p.category) === filter));
  const stock = filtered(data.stock || [], ['product_name', 'sku', 'category_name']).filter(s => filter === 'All' || (filter === 'Low stock' ? s.quantity > 0 && s.quantity <= s.reorder_level : filter === 'Out of stock' ? s.quantity === 0 : s.quantity > s.reorder_level));
  const orders = filtered(data.orders || [], ['number', 'customer_name', 'customer_email', 'status']).filter(o => filter === 'All' || o.status === filter);
  const customers = filtered(data.customers || [], ['name', 'email', 'phone', 'city']);
  const movements = filtered(data.movements || [], ['sku', 'product_name', 'kind', 'note']);
  const close = () => M(null);
  const renderModal = () => { if (!modal) return null; let props = { close, done }; switch (modal.type) { case 'product': return <ProductForm {...props} product={modal.record} categories={data.categories} />; case 'customer': return <CustomerForm {...props} customer={modal.record} />; case 'stock': return <StockForm {...props} stock={modal.record} threshold={modal.threshold} />; case 'order': return <OrderForm {...props} products={data.products} customers={data.customers || []} manager={manager} initialProduct={modal.record} />; case 'detail': return <OrderDetail {...props} manager={manager} order={modal.record} />; case 'category': return <CategoryForm {...props} />; case 'confirm': return <ConfirmForm {...props} {...modal} />; default: return null } };
  if (checking) return <div className="loading"><Boxes size={32} /> Loading Stockroom…</div>;
  if (!user) return <Login onLogin={u => { D(EMPTY_DATA); U(u); go(u.role === 'manager' ? 'Overview' : 'Catalogue') }} />;
  const nav = manager ? navItems : [['Catalogue', Package], ['My orders', ShoppingCart]];
  const searchField = <div className="search-field"><Search size={18} /><input placeholder={'Search ' + page.toLowerCase() + '…'} value={search} onChange={e => S(e.target.value)} />{search && <button className="icon-btn" onClick={() => S('')} aria-label="Clear search"><X size={16} /></button>}</div>;
  const filterField = options => <div className="filter-field"><SlidersHorizontal size={16} /><select aria-label="Filter records" value={filter} onChange={e => F(e.target.value)}>{options.map(x => typeof x === 'string' ? <option key={x} value={x}>{x === 'All' ? 'All statuses / categories' : statusText(x)}</option> : <option key={x.value} value={x.value}>{x.label}</option>)}</select></div>;
  const title = (name, sub, action) => <div className="welcome"><div><h1>{name}</h1><p>{sub}</p></div>{action}</div>;
  const tableHead = (name, count, children) => <div className="table-head"><div><h2>{name} <span className="count">{count}</span></h2></div><div className="table-tools">{children}</div></div>;
  return <div className="shell">{mobile && <div className="mobile-shade" onClick={() => Mobile(false)} />}<aside className={'sidebar ' + (mobile ? 'open' : '')}><div className="brand"><span><Boxes size={27} /></span> stockroom<span className="brand-dot">.</span></div><div className="workspace"><span className="workspace-icon"><Store size={19} /></span><div><b>Retail workspace</b><small>{manager ? 'Store management' : 'Customer portal'}</small></div><ChevronDown size={16} /></div><div className="nav-label">WORKSPACE</div><nav>{nav.map(([label, Icon]) => <button className={page === label ? 'nav active' : 'nav'} key={label} onClick={() => go(label)}><Icon size={19} /><span>{label}</span>{page === label && <ChevronRight size={16} />}</button>)}</nav><div className="sidebar-bottom"><div className="stack-label"><Layers3 size={17} /><div><b>Retail management</b><small>Inventory & orders</small></div></div><button className="nav" onClick={signout}><LogOut size={18} /> Log out</button></div></aside><main className="main"><header className="topbar"><div className="breadcrumb"><button className="icon-btn menu-btn" onClick={() => Mobile(true)} aria-label="Open menu"><Menu /></button><span>Workspace</span><ChevronRight size={15} /><b>{page}</b></div><div className="top-actions"><button className="icon-btn" onClick={load} title="Refresh data" aria-label="Refresh data"><RefreshCw size={19} className={busy ? 'spin' : ''} /></button><span className="top-separator" /><span className="avatar">{user.name.split(' ').map(s => s[0]).join('').slice(0, 2).toUpperCase()}</span><div className="profile"><b>{user.name}</b><small>{manager ? 'Store manager' : 'Customer'}</small></div></div></header><div className="content">{error && <div className="error banner">{error}<Btn variant="secondary" onClick={load}>Retry</Btn></div>}{busy && !data.dashboard && manager && page === 'Overview' && <div className="loading">Loading inventory…</div>}{page === 'Overview' && data.dashboard && <Dashboard d={data.dashboard} go={go} onOrder={o => M({ type: 'detail', record: o })} onAdjust={s => M({ type: 'stock', record: s })} />}
    {page === 'Products' && <>{title('Product catalogue', 'Manage products, categories, prices and availability.', <Btn icon={Plus} onClick={() => M({ type: 'product' })}>Add product</Btn>)}<section className="card">{tableHead('All products', products.length, <>{searchField}{filterField(['All', ...data.categories.map(c => ({ value: String(c.id), label: c.name })), { value: 'Archived', label: 'Archived' }])}</>)}<div className="table-wrap"><table><thead><tr><th>Product name</th><th>SKU</th><th>Category</th><th>Price</th><th>Stock</th><th>Status</th><th className="right">Actions</th></tr></thead><tbody>{products.map(p => <tr key={p.id}><td><div className="product-cell"><ProductIcon category={p.category_name} /><b>{p.name}</b></div></td><td>{p.sku}</td><td>{p.category_name}</td><td className="strong">{money(p.price)}</td><td>{p.quantity}</td><td><StockBadge qty={p.quantity} level={p.reorder_level} active={p.active} /></td><td className="right"><button className="icon-btn" title="Edit product" aria-label={'Edit ' + p.name} onClick={() => M({ type: 'product', record: p })}><Edit3 size={16} /></button>{p.active && <button className="icon-btn" title="Archive product" aria-label={'Archive ' + p.name} onClick={() => M({ type: 'confirm', title: 'Archive product?', message: p.name + ' will be removed from the customer catalogue. Existing order history stays intact.', action: () => api('/products/' + p.id + '/', { method: 'DELETE' }) })}><Archive size={16} /></button>}</td></tr>)}</tbody></table>{!products.length && <Empty />}</div></section></>}
    {page === 'Inventory' && <>{title('Inventory', 'Monitor stock levels and make auditable adjustments.', <Btn variant="secondary" icon={History} onClick={() => go('Stock history')}>Stock history</Btn>)}<div className="stats three"><Stat label="Units in stock" value={num(data.dashboard?.stock_units)} caption="Active products" icon={Boxes} /><Stat label="Inventory value" value={money(data.dashboard?.stock_value)} caption="At current selling price" icon={IndianRupee} color="green" /><Stat label="Reorder alerts" value={num(data.dashboard?.low_stock)} caption="Low or out of stock" icon={TriangleAlert} color="orange" /></div><section className="card">{tableHead('Stock levels', stock.length, <>{searchField}{filterField([{ value: 'All', label: 'All stock levels' }, { value: 'Low stock', label: 'Low stock' }, { value: 'Out of stock', label: 'Out of stock' }, { value: 'In stock', label: 'In stock' }])}</>)}<div className="table-wrap"><table><thead><tr><th>Product</th><th>SKU</th><th>Available</th><th>Reorder level</th><th>Status</th><th className="right">Actions</th></tr></thead><tbody>{stock.map(s => <tr key={s.id}><td><div className="product-cell"><ProductIcon category={s.category_name} /><b>{s.product_name}</b></div></td><td>{s.sku}</td><td><b>{s.quantity}</b> units</td><td>{s.reorder_level}</td><td><StockBadge qty={s.quantity} level={s.reorder_level} active={s.active} /></td><td className="right"><button className="small-btn" onClick={() => M({ type: 'stock', record: s })}>Adjust</button><button className="icon-btn" title="Set reorder level" aria-label={'Set threshold for ' + s.product_name} onClick={() => M({ type: 'stock', record: s, threshold: true })}><SlidersHorizontal size={17} /></button></td></tr>)}</tbody></table>{!stock.length && <Empty />}</div></section></>}
    {(page === 'Orders' || page === 'My orders') && <>{title(page === 'Orders' ? 'Orders' : 'My orders', 'View order history and track order status.', <Btn icon={Plus} onClick={() => M({ type: 'order' })}>Create order</Btn>)}<section className="card">{tableHead('Order history', orders.length, <>{searchField}{filterField(['All', ...statuses])}</>)}<OrderTable orders={orders} onView={o => M({ type: 'detail', record: o })} /></section></>}
    {page === 'Customers' && <>{title('Customers', 'Manage customer records and view order activity.', <Btn icon={Plus} onClick={() => M({ type: 'customer' })}>Add customer</Btn>)}<section className="card">{tableHead('All customers', customers.length, searchField)}<div className="table-wrap"><table><thead><tr><th>Customer</th><th>Phone</th><th>City</th><th>Orders</th><th className="right">Actions</th></tr></thead><tbody>{customers.map(c => <tr key={c.id}><td><div className="product-cell"><span className="avatar">{c.name.split(' ').map(s => s[0]).join('').slice(0, 2)}</span><div><b>{c.name}</b><small>{c.email}</small></div></div></td><td>{c.phone || '—'}</td><td>{c.city || '—'}</td><td>{c.order_count}</td><td className="right"><button className="icon-btn" title="Edit customer" aria-label={'Edit ' + c.name} onClick={() => M({ type: 'customer', record: c })}><Edit3 size={17} /></button></td></tr>)}</tbody></table>{!customers.length && <Empty />}</div></section></>}
    {page === 'Categories' && <>{title('Categories', 'Organize and classify your retail catalogue.', <Btn icon={Plus} onClick={() => M({ type: 'category' })}>Add category</Btn>)}<div className="category-grid">{data.categories.map(c => <section className="card category-card" key={c.id}><ProductIcon category={c.name} /><div><h2>{c.name}</h2><p>{data.products.filter(p => p.category === c.id).length} products</p></div><button className="icon-btn" title="Delete category" aria-label={'Delete ' + c.name} onClick={() => M({ type: 'confirm', title: 'Delete category?', message: 'Only empty categories can be deleted.', action: () => api('/categories/' + c.id + '/', { method: 'DELETE' }) })}><Archive size={17} /></button></section>)}</div></>}
    {page === 'Stock history' && <>{title('Stock history', 'Audit the latest 100 inventory movements.')}<section className="card">{tableHead('Movements', movements.length, searchField)}<div className="table-wrap"><table><thead><tr><th>Product</th><th>Type</th><th>Change</th><th>Balance</th><th>Note</th><th>Date</th></tr></thead><tbody>{movements.map(m => <tr key={m.id}><td><b>{m.product_name}</b><small>{m.sku}</small></td><td>{statusText(m.kind)}</td><td className={m.delta < 0 ? 'negative' : 'positive'}>{m.delta > 0 ? '+' + m.delta : m.delta}</td><td>{m.balance}</td><td>{m.note}</td><td>{date(m.created_at)}</td></tr>)}</tbody></table>{!movements.length && <Empty />}</div></section></>}
    {page === 'Catalogue' && <>{title('Product catalogue', 'Browse products and place an order.', <Btn icon={ShoppingCart} onClick={() => M({ type: 'order' })}>Create order</Btn>)}<div className="catalogue-tools">{searchField}{filterField(['All', ...data.categories.map(c => ({ value: String(c.id), label: c.name }))])}</div><div className="catalogue-grid">{products.filter(p => p.active).map(p => <section className="card catalog-card" key={p.id}><div className="catalog-icon"><ProductIcon category={p.category_name} /></div><small>{p.category_name} · {p.sku}</small><h2>{p.name}</h2><p>{p.description || p.quantity + ' available in stock'}</p><div className="catalog-foot"><strong>{money(p.price)}</strong><Btn disabled={!p.quantity} onClick={() => M({ type: 'order', record: p })}>{p.quantity ? 'Order' : 'Unavailable'}</Btn></div></section>)}</div></>}
  </div><footer className="app-footer">Stockroom · Retail Inventory & Order Management</footer></main>{renderModal()}{toast && <div className="toast"><Check size={19} />{toast}<button className="icon-btn" aria-label="Dismiss" onClick={() => T('')}><X size={17} /></button></div>}</div>
}
createRoot(document.getElementById('root')).render(<App />);
