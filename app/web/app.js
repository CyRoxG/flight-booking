const $ = s => document.querySelector(s);
const el = (tag, text) => Object.assign(document.createElement(tag), { textContent: text });
const say = t => { $('#msg').textContent = t; };
let lastDocument = '';

async function api(url, options) {
  const res = await fetch(url, options);
  const data = res.status === 204 ? null : await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || 'El servicio no responde. Intenta de nuevo.');
  return data;
}

async function loadFlights() {
  const flights = await api('/api/flights');
  $('#flights').replaceChildren(...flights.map(f => {
    const li = el('li');
    li.append(el('b', f.code), el('span', `${f.origin} a ${f.destination}`),
      el('span', f.departure), el('span', f.seats ? `${f.seats} asientos` : 'Lleno'));
    return li;
  }));
  $('select').replaceChildren(...flights.filter(f => f.seats)
    .map(f => new Option(`${f.code} a ${f.destination}`, f.id)));
}

async function loadMine() {
  const q = encodeURIComponent(lastDocument);
  const list = await api(`/api/bookings?document=${q}`);
  $('#mine').replaceChildren(...list.map(b => {
    const li = el('li');
    const button = el('button', 'Cancelar');
    button.onclick = async () => {
      try {
        await api(`/api/bookings/${b.id}?document=${q}`, { method: 'DELETE' });
        say('Reserva cancelada.');
        await Promise.all([loadMine(), loadFlights()]);
      } catch (e) { say(e.message); }
    };
    li.append(el('span', `${b.code}, ${b.origin} a ${b.destination}, ${b.name}`), button);
    return li;
  }));
  if (!list.length) $('#mine').append(el('li', 'No hay reservas con ese documento.'));
}

$('#book').onsubmit = async e => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(e.target));
  data.flight_id = Number(data.flight_id);
  try {
    const { id } = await api('/api/bookings', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data)
    });
    say(`Asiento reservado. Número de reserva: ${id}.`);
    e.target.reset();
    await loadFlights();
  } catch (err) { say(err.message); }
};

$('#search').onsubmit = async e => {
  e.preventDefault();
  lastDocument = new FormData(e.target).get('document').trim();
  try { await loadMine(); } catch (err) { say(err.message); }
};

loadFlights().catch(e => say(e.message));
