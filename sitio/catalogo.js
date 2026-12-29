/* Carrusel de portada (solo en la página principal) */
if ($('portada')) (() => {
  const caja = $('portada'), pista = el('div', 'p-diapos'), n = D.portadas.length;
  if (!n) { caja.textContent = 'Aquí van las fotos de portada'; return; }
  D.portadas.forEach((p, i) => {
    const d = el('div', 'p-diapo'), img = el('img'), t = el('h2', '', p.texto);
    img.src = p.src; img.alt = p.texto;
    if (i) img.loading = 'lazy';
    d.append(img, t); pista.append(d);
  });
  caja.append(pista);
  if (n < 2) return;
  let actual = 0, pausa = false;
  const puntos = el('div', 'p-puntos');
  const ir = i => { actual = (i + n) % n; pista.scrollTo({left: pista.clientWidth * actual, behavior: 'smooth'}); };
  D.portadas.forEach((p, i) => {
    const b = el('button'); b.type = 'button'; b.setAttribute('aria-label', 'Imagen ' + (i + 1));
    b.onclick = () => ir(i); puntos.append(b);
  });
  [['‹', -1, 'Anterior'], ['›', 1, 'Siguiente']].forEach(([s, paso, nombre]) => {
    const b = el('button', 'flecha ' + (paso < 0 ? 'izq' : 'der'), s);
    b.type = 'button'; b.setAttribute('aria-label', nombre); b.onclick = () => ir(actual + paso); caja.append(b);
  });
  pista.onscroll = () => {
    actual = Math.round(pista.scrollLeft / pista.clientWidth);
    [...puntos.children].forEach((b, i) => b.className = i === actual ? 'activo' : '');
  };
  puntos.firstChild.className = 'activo';
  caja.append(puntos);
  caja.onmouseenter = caja.onfocusin = () => pausa = true;
  caja.onmouseleave = caja.onfocusout = () => pausa = false;
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches)
    setInterval(() => { if (!pausa && !document.hidden) ir(actual + 1); }, 5000);
})();

const params = new URLSearchParams(location.search);
const USO = document.body.dataset.uso; // vacío en la página principal
const sel = {talla: new Set(params.getAll('talla'))};
const min = $('min'), max = $('max'), TOPE = 150000;
if (params.has('min')) min.value = params.get('min');
if (params.has('max')) max.value = params.get('max');

function chips(cont, grupo, opciones) {
  opciones.forEach(o => {
    const b = el('button', 'chip', o); b.type = 'button';
    b.setAttribute('aria-pressed', sel[grupo].has(o));
    b.onclick = () => {
      sel[grupo].has(o) ? sel[grupo].delete(o) : sel[grupo].add(o);
      b.setAttribute('aria-pressed', sel[grupo].has(o));
      pintar();
    };
    $(cont).append(b);
  });
}
/* Cada uso lleva a su página; tocar el uso activo regresa a todas */
const usos = ['Gravel', 'Ruta', 'Urbana', 'MTB'].map(u => {
  const a = el('a', 'chip', u);
  a.dataset.pagina = u === USO ? 'index.html' : u.toLowerCase() + '.html';
  if (u === USO) a.setAttribute('aria-current', 'page');
  $('f-uso').append(a);
  return a;
});
chips('f-talla', 'talla', ['XS', 'S', 'M', 'L', 'XL']);

const tarjetas = D.bicis.map(b => {
  const art = el('article', 'tarjeta'), url = 'bici.html?id=' + encodeURIComponent(b.id);
  const pie = el('a', 'pie'); pie.href = url;
  pie.append(el('strong', '', b.nombre), el('span', '', b.modelo));
  art.append(carrusel(b.fotos, `${b.nombre} ${b.modelo}`, url), pie);
  $('rejilla').append(art);
  return [b, art];
});

function pintar() {
  const lo = +min.value, hi = +max.value;
  const completo = lo === 0 && hi === TOPE;
  let n = 0;
  tarjetas.forEach(([b, art]) => {
    const ok = (!USO || b.usos.includes(USO))
      && (!sel.talla.size || b.tallas.some(t => sel.talla.has(t)))
      && (b.precio === null ? completo : b.precio >= lo && (hi === TOPE || b.precio <= hi));
    art.hidden = !ok; if (ok) n++;
  });
  $('cuenta').textContent = n ? `${n} ${n === 1 ? 'bicicleta' : 'bicicletas'}` : 'No hay bicicletas con estos filtros.';
  $('precios').textContent = `${pesos(lo)} – ${pesos(hi)}${hi === TOPE ? '+' : ''}`;
  $('tramo').style.left = lo / TOPE * 100 + '%';
  $('tramo').style.right = 100 - hi / TOPE * 100 + '%';
  const q = new URLSearchParams();
  Object.entries(sel).forEach(([k, s]) => s.forEach(v => q.append(k, v)));
  if (lo) q.set('min', lo);
  if (hi < TOPE) q.set('max', hi);
  const cola = q.toString() ? '?' + q : '';
  usos.forEach(a => a.href = a.dataset.pagina + cola + '#bicis');
  history.replaceState(null, '', location.pathname + cola + location.hash);
}
min.oninput = () => { if (+min.value > +max.value) min.value = max.value; min.style.zIndex = +min.value > TOPE / 2 ? 3 : 1; pintar(); };
max.oninput = () => { if (+max.value < +min.value) max.value = min.value; pintar(); };
$('limpiar').onclick = () => {
  sel.talla.clear(); min.value = 0; max.value = TOPE;
  document.querySelectorAll('button.chip').forEach(c => c.setAttribute('aria-pressed', false));
  pintar();
};
$('abrir').onclick = () => $('abrir').setAttribute('aria-expanded', $('filtros').classList.toggle('abierto'));
pintar();
