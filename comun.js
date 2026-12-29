const D = window.DATOS;
const $ = id => document.getElementById(id);
function el(tag, clase, texto) {
  const e = document.createElement(tag);
  if (clase) e.className = clase;
  if (texto !== undefined) e.textContent = texto;
  return e;
}
const pesos = n => new Intl.NumberFormat('es-MX', {style:'currency', currency:'MXN', maximumFractionDigits:0}).format(n);

function pintarTema() {
  const oscuro = document.documentElement.dataset.tema === 'oscuro';
  $('tema').textContent = oscuro ? '☀ Claro' : '☾ Oscuro';
  $('tema').setAttribute('aria-label', oscuro ? 'Cambiar a tema claro' : 'Cambiar a tema oscuro');
  if (D.logo) {
    const img = el('img');
    img.alt = 'Ciclo Adictos';
    img.src = oscuro && D.logoOscuro ? D.logoOscuro : D.logo;
    $('logo').replaceChildren(img);
    $('logo').classList.toggle('placa', oscuro && !D.logoOscuro);
  }
}
$('tema').onclick = () => {
  const r = document.documentElement;
  r.dataset.tema = r.dataset.tema === 'oscuro' ? 'claro' : 'oscuro';
  try { localStorage.setItem('tema', r.dataset.tema); } catch (e) {}
  pintarTema();
};
pintarTema();

/* Menú lateral */
const menu = $('menu');
$('abrir-menu').onclick = () => menu.showModal();
$('cerrar-menu').onclick = () => menu.close();
menu.onclick = e => { if (e.target === menu || e.target.closest('a')) menu.close(); };
const aqui = location.pathname.split('/').pop() || 'index.html';
menu.querySelectorAll('a').forEach(a => {
  if (a.getAttribute('href') === aqui) {
    a.setAttribute('aria-current', 'page');
    const grupo = a.closest('details'); if (grupo) grupo.open = true;
  }
});

/* Carrusel deslizable, con flechas y puntos */
function carrusel(fotos, alt, enlace) {
  const caja = el('div', 'carrusel'), pista = el('div', 'diapos');
  if (!fotos.length) {
    const vacio = el(enlace ? 'a' : 'div', 'diapo sin-foto', 'Foto próximamente');
    if (enlace) vacio.href = enlace;
    pista.append(vacio);
  }
  fotos.forEach((src, i) => {
    const d = el(enlace ? 'a' : 'div', 'diapo'), img = el('img');
    if (enlace) d.href = enlace;
    img.src = src; img.alt = `${alt}, foto ${i + 1}`; img.loading = 'lazy';
    d.append(img); pista.append(d);
  });
  caja.append(pista);
  let actual = 0;
  const ir = i => pista.scrollTo({left: pista.clientWidth * (i + fotos.length) % (pista.clientWidth * fotos.length), behavior:'smooth'});
  if (fotos.length > 1) {
    const puntos = el('div', 'puntos');
    fotos.forEach(() => puntos.append(el('span')));
    puntos.firstChild.className = 'activo';
    [['‹', -1, 'Foto anterior'], ['›', 1, 'Foto siguiente']].forEach(([s, paso, nombre]) => {
      const b = el('button', 'flecha ' + (paso < 0 ? 'izq' : 'der'), s);
      b.type = 'button'; b.setAttribute('aria-label', nombre);
      b.onclick = () => ir(actual + paso);
      caja.append(b);
    });
    pista.onscroll = () => {
      actual = Math.round(pista.scrollLeft / pista.clientWidth);
      [...puntos.children].forEach((p, i) => p.className = i === actual ? 'activo' : '');
    };
    caja.append(puntos);
  }
  caja.ir = ir;
  return caja;
}
