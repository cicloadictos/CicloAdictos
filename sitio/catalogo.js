if (D.portada) {
  const img = el('img'); img.src = D.portada; img.alt = 'Ciclo Adictos';
  $('portada').append(img);
} else $('portada').textContent = 'Aquí va la foto de portada';

const params = new URLSearchParams(location.search);
const sel = {uso: new Set(params.getAll('uso')), talla: new Set(params.getAll('talla'))};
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
chips('f-uso', 'uso', ['Gravel', 'Ruta', 'Urbana', 'MTB']);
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
    const ok = (!sel.uso.size || b.usos.some(u => sel.uso.has(u)))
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
  history.replaceState(null, '', q.size ? '?' + q : location.pathname);
}
min.oninput = () => { if (+min.value > +max.value) min.value = max.value; min.style.zIndex = +min.value > TOPE / 2 ? 3 : 1; pintar(); };
max.oninput = () => { if (+max.value < +min.value) max.value = min.value; pintar(); };
$('limpiar').onclick = () => {
  sel.uso.clear(); sel.talla.clear(); min.value = 0; max.value = TOPE;
  document.querySelectorAll('.chip').forEach(c => c.setAttribute('aria-pressed', false));
  pintar();
};
$('abrir').onclick = () => $('abrir').setAttribute('aria-expanded', $('filtros').classList.toggle('abierto'));
pintar();
