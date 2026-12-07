/*
 * SPDX-License-Identifier: Tom05ivier-commits-1.0
 * Copyright (c) 2026 Tomi vier
 * Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
 */
'use strict';

const $ = (id) => document.getElementById(id);
const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[c]));

let toastTimer;
function toast(message) {
  const el = $('toast');
  el.textContent = message;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), 2600);
}

async function api(path, options) {
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({ status: 'ERROR', message: 'Respons bukan JSON' }));
  if (!response.ok || data.status === 'ERROR') throw new Error(data.message || `HTTP ${response.status}`);
  return data;
}

document.querySelectorAll('#tabs button').forEach((button) => {
  button.addEventListener('click', () => {
    const name = button.dataset.tab;
    document.querySelectorAll('#tabs button').forEach((b) => b.classList.toggle('active', b === button));
    document.querySelectorAll('.tab').forEach((tab) => tab.classList.toggle('active', tab.id === `tab-${name}`));
    if (name === 'changes') loadChanges();
    if (name === 'files') loadFiles($('file-path').value || '.');
    if (name === 'browse') loadPorts();
    if (name === 'swarm') loadSwarm();
  });
});

async function loadStatus() {
  try {
    const data = await api('/api/status');
    $('status').textContent = `${data.services} layanan · ${data.session_report}`;
  } catch (error) {
    $('status').textContent = 'Status tidak tersedia';
  }
}

async function loadSwarm() {
  const data = await api('/api/swarm');
  const target = $('task-target');
  const reports = $('report-name');
  target.innerHTML = '';
  reports.innerHTML = '';
  ['final-status', 'service-watch', 'sessions', 'heartbeat', 'security-score', 'chip-score']
    .forEach((name) => reports.insertAdjacentHTML('beforeend', `<option value="${esc(name)}">${esc(name)}</option>`));
  const groups = $('swarm-groups');
  groups.innerHTML = '';
  for (const [kind, items] of Object.entries(data.groups || {})) {
    const wrapper = document.createElement('div');
    wrapper.className = 'group';
    const cards = items.map((item) => `
      <li>
        <strong>${esc(item.name)}</strong>
        ${item.external ? '<span class="badge external">eksternal</span>' : '<span class="badge ok">lokal</span>'}
        <div class="meta">${esc(item.description)}</div>
      </li>`).join('');
    if (kind !== 'peer') {
      const option = document.createElement('option');
      option.value = items[0]?.name || '';
      option.textContent = items[0]?.name || '';
    }
    items.forEach((item) => {
      if (item.external) return;
      const option = document.createElement('option');
      option.value = item.name;
      option.textContent = `${item.name} · ${kind}`;
      target.appendChild(option);
    });
    wrapper.innerHTML = `<h2>${esc(kind)} <span class="badge">${items.length}</span></h2><ul class="list">${cards}</ul>`;
    groups.appendChild(wrapper);
  }
}

$('task-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const message = $('task-message').value;
  const target = $('task-target').value;
  try {
    const data = await api('/api/task', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, targets: [target] })
    });
    $('task-result').textContent = JSON.stringify(data, null, 2);
    toast(`Tugas masuk antrean: ${data.id}`);
    if ('Notification' in window && Notification.permission === 'granted') {
      new Notification('IT Agenty', { body: `Tugas ${data.id} masuk antrean` });
    }
  } catch (error) {
    toast(error.message);
  }
});

$('report-load').addEventListener('click', async () => {
  try {
    const data = await api(`/api/report?name=${encodeURIComponent($('report-name').value)}`);
    $('report-output').textContent = JSON.stringify(data.content, null, 2).slice(0, 12000);
  } catch (error) {
    $('report-output').textContent = error.message;
  }
});

async function loadChanges() {
  try {
    const data = await api('/api/changes');
    $('changes-summary').innerHTML = `
      <div class="card"><strong>${data.changed}</strong><span>berkas berubah</span></div>
      <div class="card"><strong>${data.available ? 'ADA' : 'BERSIH'}</strong><span>status git</span></div>`;
    $('changes-output').textContent = [data.status_text, data.diffstat].filter(Boolean).join('\n\n') || 'Tidak ada perubahan.';
  } catch (error) {
    $('changes-output').textContent = error.message;
  }
}

async function loadFiles(path) {
  try {
    const data = await api(`/api/files?path=${encodeURIComponent(path)}`);
    $('file-path').value = data.path;
    const list = $('file-list');
    list.innerHTML = '';
    data.entries.forEach((entry) => {
      const li = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = `${entry.type === 'dir' ? '▸ ' : '· '}${entry.name}`;
      button.addEventListener('click', () => {
        if (entry.type === 'dir') loadFiles(`${data.path}/${entry.name}`.replace(/^\.\//, ''));
        else api(`/api/file?path=${encodeURIComponent(`${data.path}/${entry.name}`.replace(/^\.\//, ''))}`)
          .then((file) => { $('file-output').textContent = file.content.slice(0, 12000); })
          .catch((error) => { $('file-output').textContent = error.message; });
      });
      li.appendChild(button);
      if (entry.type === 'file') {
        const meta = document.createElement('span');
        meta.className = 'meta';
        meta.textContent = `${entry.size} B`;
        li.appendChild(meta);
      }
      list.appendChild(li);
    });
    if (!data.entries.length) list.innerHTML = '<li>Direktori kosong.</li>';
  } catch (error) {
    toast(error.message);
  }
}

$('file-go').addEventListener('click', () => loadFiles($('file-path').value || '.'));

async function loadPorts() {
  try {
    const data = await api('/api/ports');
    const up = data.ports.filter((p) => p.probe === 'UP').length;
    $('port-summary').innerHTML = `
      <div class="card"><strong>${data.total}</strong><span>layanan terdaftar</span></div>
      <div class="card"><strong>${up}</strong><span>port sehat</span></div>`;
    $('port-list').innerHTML = data.ports.map((p) => `
      <li>
        <strong>${esc(p.name)}</strong>
        <span class="badge ${p.probe === 'UP' ? 'up' : 'warn'}">${esc(p.probe)}</span>
        <div class="meta">${esc(p.kind)} · 127.0.0.1:${esc(p.port)} ${esc(p.health)}</div>
      </li>`).join('') || '<li>Belum ada port.</li>';
  } catch (error) {
    toast(error.message);
  }
}

loadStatus();
loadSwarm();
loadChanges();
if ('Notification' in window && Notification.permission === 'default') {
  Notification.requestPermission().catch(() => {});
}
