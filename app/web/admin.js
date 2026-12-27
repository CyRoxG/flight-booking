const $ = s => document.querySelector(s);
const el = (tag, text, cls) => {
  const n = Object.assign(document.createElement(tag), { textContent: text });
  if (cls) n.className = cls;
  return n;
};
const say = (t, ok = false) => {
  const m = $('#msg');
  m.textContent = t;
  m.className = ok ? 'msg-ok' : (t ? 'msg-error' : '');
};

async function api(url, options) {
  const res = await fetch(url, options);
  const data = res.status === 204 ? null : await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || 'El servicio no responde. Intenta de nuevo.');
  return data;
}

function toLocalInput(value) {
  // "2027-01-15 08:30" -> "2027-01-15T08:30"
  if (!value) return '';
  return value.replace(' ', 'T').slice(0, 16);
}

function readForm() {
  const code = $('#code').value.trim().toUpperCase();
  const origin = $('#origin').value.trim().toUpperCase();
  const destination = $('#destination').value.trim().toUpperCase();
  const departure = $('#departure').value;
  const seatsRaw = $('#seats').value;
  const seats = Number(seatsRaw);
  return { code, origin, destination, departure, seats, seatsRaw };
}

function fillForm(f) {
  $('#flight-id').value = f.id;
  $('#code').value = f.code;
  $('#origin').value = f.origin;
  $('#destination').value = f.destination;
  $('#departure').value = toLocalInput(f.departure);
  $('#seats').value = f.seats;
  $('#form-title').textContent = `Editar vuelo ${f.code}`;
  $('#save-btn').textContent = 'Actualizar vuelo';
  $('#cancel-btn').hidden = false;
  $('#code').focus();
}

function clearForm() {
  $('#flight-form').reset();
  $('#flight-id').value = '';
  $('#form-title').textContent = 'Agregar vuelo';
  $('#save-btn').textContent = 'Guardar vuelo';
  $('#cancel-btn').hidden = true;
}

async function loadFlights() {
  const flights = await api('/api/flights');
  const list = $('#admin-flights');
  list.replaceChildren(...flights.map(f => {
    const li = el('li', '', 'admin-row');
    const info = el('div', '', 'admin-info');
    info.append(
      el('b', f.code),
      el('span', `${f.origin} → ${f.destination}`),
      el('span', f.departure),
      el('span', f.seats === 1 ? '1 asiento' : `${f.seats} asientos`)
    );
    const actions = el('div', '', 'admin-actions');
    const editBtn = el('button', 'Editar', 'btn-secondary btn-small');
    editBtn.type = 'button';
    editBtn.onclick = () => { fillForm(f); say('Editando vuelo. Modifica los datos y guarda.'); window.scrollTo({ top: 0, behavior: 'smooth' }); };
    const delBtn = el('button', 'Borrar', 'btn-danger btn-small');
    delBtn.type = 'button';
    delBtn.onclick = () => removeFlight(f);
    actions.append(editBtn, delBtn);
    li.append(info, actions);
    return li;
  }));
  if (!flights.length) list.append(el('li', 'No hay vuelos registrados.', 'empty'));
}

async function removeFlight(f) {
  if (!confirm(`¿Borrar el vuelo ${f.code} (${f.origin} → ${f.destination})? Esta acción no se puede deshacer.`)) return;
  try {
    await api(`/api/flights/${f.id}`, { method: 'DELETE' });
    if ($('#flight-id').value === String(f.id)) clearForm();
    say(`Vuelo ${f.code} eliminado.`, true);
    await loadFlights();
  } catch (e) { say(e.message); }
}

$('#flight-form').onsubmit = async e => {
  e.preventDefault();
  const id = $('#flight-id').value.trim();
  const data = readForm();
  if (!/^[A-Z0-9]{1,8}$/.test(data.code)) return say('El código debe tener 1 a 8 letras o números.');
  if (!/^[A-Z]{3}$/.test(data.origin)) return say('El origen debe ser un código IATA de 3 letras.');
  if (!/^[A-Z]{3}$/.test(data.destination)) return say('El destino debe ser un código IATA de 3 letras.');
  if (data.origin === data.destination) return say('El origen y el destino deben ser diferentes.');
  if (!data.departure) return say('La fecha y hora de salida es obligatoria.');
  if (!Number.isInteger(data.seats) || data.seats < 0 || data.seatsRaw === '') return say('Los asientos deben ser un número entero mayor o igual a 0.');
  const payload = { code: data.code, origin: data.origin, destination: data.destination, departure: data.departure, seats: data.seats };
  try {
    if (id) {
      await api(`/api/flights/${id}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
      say(`Vuelo ${data.code} actualizado.`, true);
    } else {
      await api('/api/flights', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
      say(`Vuelo ${data.code} creado.`, true);
    }
    clearForm();
    await loadFlights();
  } catch (err) { say(err.message); }
};

$('#cancel-btn').onclick = () => { clearForm(); say('Edición cancelada.'); };

loadFlights().catch(e => say(e.message));
