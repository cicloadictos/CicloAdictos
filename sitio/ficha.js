const bici = D.bicis.find(b => b.id === new URLSearchParams(location.search).get('id'));
const volver = el('a', 'volver', '← Volver a las bicicletas');
const antes = document.referrer; // conserva la página y los filtros de donde vienes
volver.href = antes.startsWith(location.origin) && !/\/(bici|filosofia|contacto)\.html/.test(antes) ? antes : 'index.html#bicis';
$('ficha').append(volver);
if (!bici) $('ficha').append(el('p', '', 'Esta bicicleta ya no está disponible.'));
else {
  document.title = `${bici.nombre} ${bici.modelo} · Ciclo Adictos`;
  const galeria = el('div'), visor = carrusel(bici.fotos, `${bici.nombre} ${bici.modelo}`);
  galeria.append(visor);
  if (bici.fotos.length > 1) {
    const minis = el('div', 'minis');
    bici.fotos.forEach((src, i) => {
      const b = el('button'), img = el('img'); b.type = 'button';
      img.src = src; img.alt = `Ver foto ${i + 1}`;
      b.onclick = () => visor.ir(i);
      b.append(img); minis.append(b);
    });
    galeria.append(minis);
  }
  const info = el('div', 'info');
  info.append(el('h1', '', bici.nombre), el('p', 'modelo', bici.modelo),
              el('p', 'precio', bici.precio === null ? 'Consultar precio' : pesos(bici.precio) + ' MXN'));
  if (bici.descripcion) info.append(el('p', '', bici.descripcion));
  const tabla = el('dl');
  [['Uso', bici.usos.join(', ')], ['Tallas', bici.tallas.join(', ')], ...bici.specs]
    .filter(([, v]) => v)
    .forEach(([k, v]) => tabla.append(el('dt', '', k), el('dd', '', v)));
  info.append(tabla);
  $('ficha').append(galeria, info);
}
