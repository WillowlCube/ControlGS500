// Frontend logic for the GS500 maintenance tracker.
// This script interacts with the backend API and dynamically builds
// the interface. It focuses on simplicity and does not rely on
// external libraries to keep the application self-contained and
// functional even without network access during build.

const API_BASE = '/api';

document.addEventListener('DOMContentLoaded', () => {
  loadApp();
});

async function loadApp() {
  const main = document.getElementById('app');
  main.innerHTML = '';
  // Fetch bikes; assuming one bike for now
  let bikes = [];
  try {
    const res = await fetch(`${API_BASE}/bikes`);
    bikes = await res.json();
  } catch (err) {
    console.error('Error loading bikes', err);
  }
  if (!bikes || bikes.length === 0) {
    renderBikeForm(main);
  } else {
    const bike = bikes[0];
    renderDashboard(main, bike);
  }
}

function renderBikeForm(container) {
  const card = document.createElement('div');
  card.className = 'card';
  const title = document.createElement('h2');
  title.textContent = 'Crear motocicleta';
  const form = document.createElement('form');
  form.innerHTML = `
    <input type="text" name="name" placeholder="Nombre" required />
    <input type="text" name="alias" placeholder="Alias" />
    <input type="number" name="year" placeholder="Año" />
    <input type="number" name="odometer" placeholder="Km actual" />
    <button type="submit">Crear</button>
  `;
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(form).entries());
    data.year = data.year ? parseInt(data.year) : null;
    data.odometer = data.odometer ? parseInt(data.odometer) : null;
    try {
      const res = await fetch(`${API_BASE}/bikes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });
      if (res.ok) {
        loadApp();
      } else {
        alert('Error al crear la moto');
      }
    } catch (err) {
      alert('Error al conectar con el servidor');
    }
  });
  card.appendChild(title);
  card.appendChild(form);
  container.appendChild(card);
}

async function renderDashboard(container, bike) {
  // load data
  const [alerts, items, readings, services] = await Promise.all([
    fetch(`${API_BASE}/alerts?bike_id=${bike.id}`).then((r) => r.json()),
    fetch(`${API_BASE}/items?bike_id=${bike.id}&active=true`).then((r) => r.json()),
    fetch(`${API_BASE}/readings?bike_id=${bike.id}`).then((r) => r.json()),
    fetch(`${API_BASE}/events?bike_id=${bike.id}`).then((r) => r.json()),
  ]);
  // KPI calculation
  const proximas = alerts.filter((a) => a.status === 'Próximo').length;
  const vencidas = alerts.filter((a) => a.status === 'Vencido').length;
  // Header card
  const headerCard = document.createElement('div');
  headerCard.className = 'card';
  headerCard.innerHTML = `<h2>${bike.name} (${bike.year || ''})</h2><p>Km actual: ${bike.odometer}</p>`;
  container.appendChild(headerCard);
  // KPI cards
  const kpiContainer = document.createElement('div');
  kpiContainer.className = 'kpi-container';
  kpiContainer.innerHTML = `
    <div class="kpi"><div class="label">Próximos</div><div class="value">${proximas}</div></div>
    <div class="kpi"><div class="label">Vencidos</div><div class="value">${vencidas}</div></div>
    <div class="kpi"><div class="label">Lecturas</div><div class="value">${readings.length}</div></div>
    <div class="kpi"><div class="label">Servicios</div><div class="value">${services.length}</div></div>
  `;
  container.appendChild(kpiContainer);
  // Quick odometer reading form
  const odoCard = document.createElement('div');
  odoCard.className = 'card';
  const odoTitle = document.createElement('h3');
  odoTitle.textContent = 'Registrar lectura de km';
  const odoForm = document.createElement('form');
  const today = new Date().toISOString().slice(0, 16);
  odoForm.innerHTML = `
    <input type="datetime-local" name="date" value="${today}" />
    <input type="number" name="km" placeholder="Km" required />
    <button type="submit">Añadir</button>
  `;
  odoForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(odoForm).entries());
    const payload = {
      bike_id: bike.id,
      date: new Date(data.date).toISOString(),
      km: parseInt(data.km),
    };
    try {
      const res = await fetch(`${API_BASE}/readings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (res.ok) {
        loadApp();
      } else {
        alert('Error al registrar lectura');
      }
    } catch (err) {
      alert('Error al conectar con el servidor');
    }
  });
  odoCard.appendChild(odoTitle);
  odoCard.appendChild(odoForm);
  container.appendChild(odoCard);
  // Service event form
  const svcCard = document.createElement('div');
  svcCard.className = 'card';
  svcCard.innerHTML = `<h3>Registrar servicio</h3>`;
  const svcForm = document.createElement('form');
  svcForm.innerHTML = `
    <input type="datetime-local" name="date" value="${today}" />
    <input type="number" name="km" placeholder="Km" required />
    <input type="number" step="0.01" name="cost" placeholder="Coste" />
    <input type="text" name="workshop" placeholder="Taller" />
    <input type="text" name="note" placeholder="Notas" />
    <div style="flex-basis:100%"></div>
    <label>Ítems:</label>
    <div id="items-list" style="display:flex;flex-wrap:wrap;gap:0.5rem;"></div>
    <div style="flex-basis:100%"></div>
    <button type="submit">Guardar servicio</button>
  `;
  // populate items checkboxes
  const itemsList = svcForm.querySelector('#items-list');
  items.forEach((item) => {
    const label = document.createElement('label');
    label.style.display = 'flex';
    label.style.alignItems = 'center';
    label.style.gap = '0.25rem';
    const checkbox = document.createElement('input');
    checkbox.type = 'checkbox';
    checkbox.value = item.id;
    label.appendChild(checkbox);
    label.appendChild(document.createTextNode(item.name));
    itemsList.appendChild(label);
  });
  svcForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(svcForm).entries());
    const selected = [];
    svcForm.querySelectorAll('input[type=checkbox]').forEach((cb) => {
      if (cb.checked) selected.push(parseInt(cb.value));
    });
    const payload = {
      bike_id: bike.id,
      date: new Date(data.date).toISOString(),
      km: parseInt(data.km),
      cost: data.cost ? parseFloat(data.cost) : 0,
      workshop: data.workshop || null,
      note: data.note || null,
      items_ids: selected,
    };
    if (selected.length === 0) {
      alert('Seleccione al menos un ítem para el servicio');
      return;
    }
    try {
      const res = await fetch(`${API_BASE}/events`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (res.ok) {
        loadApp();
      } else {
        alert('Error al registrar servicio');
      }
    } catch (err) {
      alert('Error al conectar con el servidor');
    }
  });
  svcCard.appendChild(svcForm);
  container.appendChild(svcCard);
  // Alerts table
  const alertsCard = document.createElement('div');
  alertsCard.className = 'card';
  alertsCard.innerHTML = `<h3>Alertas de mantenimiento</h3>`;
  if (alerts.length === 0) {
    const p = document.createElement('p');
    p.textContent = 'No hay ítems activos.';
    alertsCard.appendChild(p);
  } else {
    const table = document.createElement('table');
    const thead = document.createElement('thead');
    thead.innerHTML = `
      <tr>
        <th>Ítem</th>
        <th>Estado</th>
        <th>Próximo Km</th>
        <th>Próxima fecha</th>
        <th>Kms restantes</th>
        <th>Días restantes</th>
      </tr>
    `;
    table.appendChild(thead);
    const tbody = document.createElement('tbody');
    alerts.forEach((a) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${a.item_name}</td>
        <td class="status-${a.status}">${a.status}</td>
        <td>${a.next_km ?? '-'}</td>
        <td>${a.next_date ? new Date(a.next_date).toLocaleDateString() : '-'}</td>
        <td>${a.km_remaining != null ? a.km_remaining : '-'}</td>
        <td>${a.days_remaining != null ? a.days_remaining : '-'}</td>
      `;
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    alertsCard.appendChild(table);
  }
  container.appendChild(alertsCard);
  // Chart
  const chartCard = document.createElement('div');
  chartCard.className = 'card';
  chartCard.innerHTML = '<h3>Km desde último servicio</h3>';
  const canvas = document.createElement('canvas');
  canvas.width = 800;
  canvas.height = 300;
  canvas.id = 'chart';
  chartCard.appendChild(canvas);
  container.appendChild(chartCard);
  drawBarChart(alerts, canvas);
}

function drawBarChart(alerts, canvas) {
  const ctx = canvas.getContext('2d');
  const width = canvas.width;
  const height = canvas.height;
  ctx.clearRect(0, 0, width, height);
  const data = alerts.map((a) => ({ name: a.item_name, value: Math.max(0, a.last_service_km != null ? (a.next_km ? a.next_km - a.last_service_km : 0) : 0) }));
  if (data.length === 0) return;
  const barWidth = width / data.length;
  const maxVal = Math.max(...data.map((d) => d.value));
  const margin = 20;
  data.forEach((d, i) => {
    const barHeight = maxVal > 0 ? (d.value / maxVal) * (height - 2 * margin) : 0;
    const x = i * barWidth + margin;
    const y = height - margin - barHeight;
    ctx.fillStyle = '#0ea5e9';
    ctx.fillRect(x, y, barWidth - 2 * margin, barHeight);
    ctx.fillStyle = '#f1f5f9';
    ctx.font = '12px sans-serif';
    ctx.save();
    ctx.translate(x + (barWidth - 2 * margin) / 2, height - margin + 12);
    ctx.rotate(-Math.PI / 4);
    ctx.textAlign = 'right';
    ctx.fillText(d.name, 0, 0);
    ctx.restore();
  });
}