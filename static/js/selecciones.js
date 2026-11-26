(() => {
 const money = n => '$' + n.toLocaleString('es-CL') + ' CLP';
 const form = document.getElementById('reserva-form');
 if (form) {
  const qty = document.getElementById('id_cantidad');
  const radios = [...form.querySelectorAll('input[name="funcion"]')];
  const submit = document.getElementById('confirmar-reserva');
  if (!qty.value) qty.value = 1;
  qty.min = 1;
  form.querySelectorAll('.quantity-step').forEach(b => { b.hidden = false; b.addEventListener('click', () => {const n = Number(qty.value) || 1; qty.value = Math.max(1, Math.min(Number(qty.max) || 2147483647, n + Number(b.dataset.step))); update();});});
  function update() {
   const selected = radios.find(r => r.checked && !r.disabled);
   const n = Number(qty.value);
   const valid = selected && Number.isInteger(n) && n > 0 && n <= Number(selected.dataset.capacity);
   submit.disabled = !valid;
   qty.max = selected ? selected.dataset.capacity : '';
   document.getElementById('funcion-resumen').textContent = selected ? selected.dataset.label : 'Selecciona una función para comenzar.';
   document.getElementById('precio-entrada').textContent = selected ? money(Number(selected.dataset.price)) : '—';
   document.getElementById('total-reserva').textContent = valid ? money(Number(selected.dataset.price) * n) : '—';
   document.getElementById('cupos-resumen').textContent = selected ? (valid ? selected.dataset.capacity + ' entradas disponibles.' : 'Ingresa entre 1 y ' + selected.dataset.capacity + ' entradas.') : '';
   form.querySelectorAll('.quantity-step').forEach(b => b.disabled = !selected || (Number(b.dataset.step)<0 ? n <= 1 : n >= Number(selected.dataset.capacity)));
  }
  radios.forEach(r => r.addEventListener('change', update)); qty.addEventListener('input', update); update();
  form.querySelector('.booking-filters').hidden = false;
  let day = '';
  const search = document.getElementById('buscar-funcion');
  function filter() {
   let visible = 0;
   form.querySelectorAll('.function-option').forEach(card => {card.hidden = !!((day && card.dataset.date !== day) || !card.dataset.title.includes(search.value.toLocaleLowerCase('es').trim()));if (!card.hidden) visible++;});
   document.getElementById('sin-resultados').hidden = visible > 0;
  }
  form.querySelectorAll('.day-filter').forEach(b => b.addEventListener('click', () => {day = b.dataset.date;form.querySelectorAll('.day-filter').forEach(x => {x.classList.toggle('selected',x===b);x.setAttribute('aria-pressed',String(x===b));});filter();}));
  search.addEventListener('input',filter);
 }
 const date = document.getElementById('id_fecha_0');
 const time = document.getElementById('id_fecha_1');
 if (date && time) {
  date.setAttribute('aria-label','Día de la función');time.setAttribute('aria-label','Hora de la función');
  function preview() {
   const label = document.getElementById('schedule-preview');
   if (!date.value) {label.textContent = 'Elige un día y un horario.';return;}
   const d = new Date(date.value + 'T12:00:00');
   label.textContent = d.toLocaleDateString('es-CL',{weekday:'long',day:'numeric',month:'long',year:'numeric'}) + (time.value ? ' · ' + time.value + ' hrs' : ' · Elige un horario');
  }
  document.querySelectorAll('[data-day]').forEach(b => b.addEventListener('click', () => {const d = new Date();d.setDate(d.getDate()+Number(b.dataset.day));date.value = d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');preview();}));
  document.querySelectorAll('[data-time]').forEach(b => b.addEventListener('click', () => {time.value = b.dataset.time;preview();}));
  date.addEventListener('change',preview);time.addEventListener('input',preview);preview();
 }
})();
