const $ = (s, from = document) => from.querySelector(s), $$ = (s, from = document) => [...from.querySelectorAll(s)];
const up = document.body.dataset.up;
const make = (tag, set, ...kids) => { const e = Object.assign(document.createElement(tag), set); e.append(...kids); return e; };
const list = INDEX.map(([name, title, swap, alts, summary, kind, icon, stars]) => ({ name, title, swap, summary, kind, icon, stars, low: title.toLowerCase(), alts: ` ${alts.toLowerCase()} `, all: `${name} ${title} ${alts} ${summary} ${kind}`.toLowerCase() }));
// Names come first, then programs a project stands in for, then everything else.
function match(query) {
  const q = query.trim().toLowerCase(), words = q.split(/\s+/);
  if (!q) return [];
  return list.filter(a => words.every(w => a.all.includes(w)))
    .map(a => [a, (a.low === q || a.name === q ? 90 : a.low.startsWith(q) ? 60 : a.low.includes(q) ? 30 : 0) + (a.swap.toLowerCase() === q ? 130 : a.alts.includes(` ${q}`) ? 45 : 0)])
    .sort((a, b) => b[1] - a[1] || b[0].stars - a[0].stars).map(([a]) => a);
}

// Navigation
const nav = $('.nav'), links = $('#links'), more = $('.more'), drop = $('.drop');
const stick = () => nav.classList.toggle('stuck', scrollY > 24);
addEventListener('scroll', stick, { passive: true }); stick();
const menu = open => { links.classList.toggle('open', open); more.setAttribute('aria-expanded', open); document.body.style.overflow = open ? 'hidden' : ''; };
more.onclick = () => menu(!links.classList.contains('open'));
matchMedia('(min-width: 861px)').onchange = () => menu(false);
drop.onpointerenter = () => drop.classList.remove('shut');
drop.onfocusin = () => drop.classList.remove('shut');

// Stars on our own repository, asked for at most once an hour
const repo = $('.repo');
const starred = n => { if (n) { $('span', repo).append(n.toLocaleString('en')); repo.ariaLabel += `, ${n} so far`; } };
(async () => {
  try {
    const [n, when] = JSON.parse(localStorage.stars ?? '[0,0]');
    if (Date.now() - when < 36e5) return starred(n);
    const answer = await fetch(repo.href.replace('github.com', 'api.github.com/repos'));
    const now = answer.ok ? (await answer.json()).stargazers_count : n;
    localStorage.stars = JSON.stringify([now, Date.now()]);
    starred(now);
  } catch { /* The link works without a number. */ }
})();

// Search, in the page and in the dialog
const finder = $('.finder');
$$('form.search').forEach((form, n) => {
  const input = $('input', form), box = $('.found', form); let at = 0;
  const rows = () => $$('a', box), mark = () => rows().forEach((r, i) => { r.setAttribute('aria-selected', i === at); if (i === at) input.setAttribute('aria-activedescendant', r.id); });
  box.id = `found${n}`; box.role = 'listbox';
  for (const [k, v] of Object.entries({ role: 'combobox', 'aria-controls': box.id, 'aria-expanded': 'false', 'aria-autocomplete': 'list' })) input.setAttribute(k, v);
  const show = () => {
    const all = match(input.value), q = input.value.trim(); at = 0;
    box.replaceChildren(...all.slice(0, 6).map((a, i) => make('a', { href: `/apps/${a.name}`, id: `${box.id}-${i}`, role: 'option', tabIndex: -1 },
      make('img', { className: 'icon', src: up + a.icon, alt: '' }),
      make('div', {}, make('b', { textContent: a.title }), make('small', { textContent: (a.swap ? `Alternative to ${a.swap}. ` : '') + a.summary })))));
    if (q && !all.length) box.append(make('p', { textContent: 'No project matches that yet' }));
    if (all.length > 6) box.append(make('a', { href: `/apps?q=${encodeURIComponent(q)}`, id: `${box.id}-all`, role: 'option', tabIndex: -1, textContent: `See all ${all.length} results` }));
    box.hidden = !q; input.setAttribute('aria-expanded', !box.hidden); mark();
  };
  input.oninput = show;
  input.onfocus = () => input.value && show();
  input.onkeydown = e => {
    const all = rows();
    if (e.key === 'Escape' && !box.hidden) { e.preventDefault(); box.hidden = true; input.setAttribute('aria-expanded', false); }
    if (!all.length || box.hidden) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); at = (at + (e.key === 'ArrowDown' ? 1 : all.length - 1)) % all.length; mark(); }
    if (e.key === 'Enter') { e.preventDefault(); all[at].click(); }
  };
  form.addEventListener('focusout', e => { if (!form.contains(e.relatedTarget)) { box.hidden = true; input.setAttribute('aria-expanded', false); } });
  box.onpointerdown = e => e.preventDefault(); // keep focus so the click lands
});
const find = () => { menu(false); finder.showModal(); $('input', finder).select(); };
$('.find').onclick = find;
finder.onclick = e => { if (e.target === finder) finder.close(); };
addEventListener('keydown', e => {
  if (e.key === 'Escape') { menu(false); drop.classList.add('shut'); }
  if ((e.key === '/' && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) || (e.key === 'k' && (e.ctrlKey || e.metaKey))) { e.preventDefault(); if (!finder.open) find(); }
});

// Copy buttons
$$('.copy').forEach(b => b.onclick = async () => {
  const text = b.previousElementSibling.textContent;
  try { await navigator.clipboard.writeText(text); } catch { getSelection().selectAllChildren(b.previousElementSibling); document.execCommand('copy'); getSelection().removeAllRanges(); }
  b.textContent = 'Copied'; setTimeout(() => b.textContent = 'Copy', 1600);
});

// Screenshots open full size
$('.view')?.addEventListener('click', e => {
  const box = make('dialog', { className: 'zoom', onclick: () => box.close(), onclose: () => box.remove() }, $('img', e.currentTarget).cloneNode());
  document.body.append(box); box.showModal();
});

// Home: programs and their counterparts
const swaps = $$('.list a'), shots = $$('.stage img');
swaps.forEach((a, i) => { const pick = () => [swaps, shots].forEach(all => all.forEach((e, n) => e.classList.toggle('on', n === i))); a.onpointerenter = e => e.pointerType === 'mouse' && pick(); a.onfocus = pick; });

// Home: terminal tabs
const tabs = $$('[role=tab]');
tabs.forEach((tab, i) => {
  tab.onclick = () => tabs.forEach((t, n) => {
    const panel = $('#' + t.getAttribute('aria-controls')), on = n === i;
    t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1; panel.hidden = !on; panel.classList.toggle('typing', on);
  });
  tab.onkeydown = e => { const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); const t = tabs[(i + d + tabs.length) % tabs.length]; t.focus(); t.click(); } };
});

// Catalog filters, kept in the address so a view can be shared
const grid = $('#cards');
if (grid) {
  const form = $('.filters'), q = $('#q'), sort = $('#sort'), cards = $$('.card', grid), none = $('.none'), ask = new URLSearchParams(location.search);
  q.value = ask.get('q') || '';
  const first = ask.get('group') || { Library: 'Libraries', Toolkit: 'Build' }[ask.get('kind')]; // older links used the type
  const group = $$('[name=group]', form).find(r => r.value === first); if (group) group.checked = true;
  const maker = name => name === 'Libraries' || name === 'Build';
  for (const box of [form.kind, form.system]) if ([...box.options].some(o => o.value === ask.get(box.name))) box.value = ask.get(box.name);
  form.direct.checked = ask.get('direct') === '1';
  if ([...sort.options].some(o => o.value === ask.get('sort'))) sort.value = ask.get('sort');
  const apply = () => {
    form.kind.disabled = maker(form.group.value);
    const now = { q: q.value.trim(), group: form.group.value, kind: form.kind.disabled ? '' : form.kind.value, system: form.system.value, direct: form.direct.checked ? '1' : '', sort: sort.value === 'stars' ? '' : sort.value };
    const order = new Map(match(now.q).map((a, i) => [a.name, i])); let shown = 0;
    for (const c of cards) { const d = c.dataset; c.hidden = !((!now.q || order.has(d.name)) && (now.group ? d.group === now.group : now.q || !maker(d.group)) && (!now.kind || d.kind === now.kind) && (!now.system || d.systems.split(' ').includes(now.system)) && (!now.direct || d.direct === '1')); shown += !c.hidden; }
    sort.options[0].text = now.q ? 'Best match' : 'Most stars';
    const title = c => $('h3', c).textContent.toLowerCase();
    grid.append(...cards.toSorted((a, b) => now.sort === 'name' ? title(a).localeCompare(title(b)) : now.sort === 'date' ? b.dataset.date.localeCompare(a.dataset.date)
      : now.q ? (order.get(a.dataset.name) ?? 999) - (order.get(b.dataset.name) ?? 999) : b.dataset.stars - a.dataset.stars));
    $('.head h1').textContent = now.group ? $('[name=group]:checked', form).nextSibling.data : 'All apps';
    $('.count').textContent = `${shown} ${shown === 1 ? 'project' : 'projects'}`; none.hidden = shown > 0;
    const text = new URLSearchParams(Object.entries(now).filter(([, v]) => v)).toString();
    try { history.replaceState(null, '', text ? `?${text}` : location.pathname); } catch {}
  };
  form.onsubmit = e => e.preventDefault(); form.onchange = form.kind.onchange = form.system.onchange = sort.onchange = q.oninput = apply;
  $('button', none).onclick = () => { form.reset(); q.value = ''; apply(); };
  apply();
}

// Alternatives filter
const programs = $('#programs');
if (programs) programs.oninput = () => {
  const text = programs.value.trim().toLowerCase(); let any = false;
  $$('.listing section').forEach(s => { let some = false; $$('.pairs a', s).forEach(a => { a.hidden = !a.dataset.find.includes(text); some ||= !a.hidden; }); s.hidden = !some; any ||= some; });
  $('.none').hidden = any;
};

// The icon travels between a card and its project page, where the browser supports it
const travel = url => url && $$('a').find(a => a.href === url && $('.icon', a) && a.getBoundingClientRect().bottom > 0 && a.getBoundingClientRect().top < innerHeight);
const carry = async (url, transition) => {
  transition?.ready.catch(() => {}); transition?.finished.catch(() => {});
  const icon = transition && travel(url) && $('.icon', travel(url)), own = $('.app > header .icon');
  if (!icon) return;
  if (own) own.style.viewTransitionName = 'none';
  icon.style.viewTransitionName = 'app'; await transition.finished.catch(() => {});
  icon.style.viewTransitionName = ''; if (own) own.style.viewTransitionName = '';
};
addEventListener('pageswap', e => carry(e.activation?.entry.url, e.viewTransition));
addEventListener('pagereveal', e => carry(self.navigation?.activation?.from?.url, e.viewTransition));
