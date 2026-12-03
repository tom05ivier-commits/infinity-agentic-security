/*
 * SPDX-License-Identifier: Tom05ivier-commits-1.0
 * Copyright (c) 2026 Tomi vier
 * Lisensi: Tom05ivier-commits v1.0 — lihat file LICENSE di root proyek.
 */
(function () {
  "use strict";

  var current = "";
  var el = function (id) { return document.getElementById(id); };

  function setStatus(message, isError) {
    var node = el("status");
    node.textContent = message || "";
    node.className = isError ? "status error" : "status";
  }

  function join(base, name) {
    return base ? base + "/" + name : name;
  }

  function request(path, options) {
    return fetch(path, options).then(function (response) {
      return response.json().then(function (data) {
        if (!response.ok) {
          throw new Error(data.error || ("HTTP " + response.status));
        }
        return data;
      });
    });
  }

  function post(path, payload) {
    return request(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
  }

  function formatSize(bytes) {
    if (bytes < 1024) { return bytes + " B"; }
    if (bytes < 1024 * 1024) { return (bytes / 1024).toFixed(1) + " KB"; }
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }

  function load() {
    request("/api/list?path=" + encodeURIComponent(current)).then(function (data) {
      el("crumb").textContent = "/" + current;
      var rows = el("rows");
      rows.textContent = "";
      el("empty").hidden = data.entries.length !== 0;
      data.entries.forEach(function (item) {
        var tr = document.createElement("tr");

        var nameCell = document.createElement("td");
        var link = document.createElement("a");
        link.href = "#";
        link.textContent = item.name;
        link.addEventListener("click", function (event) {
          event.preventDefault();
          if (item.type === "dir") {
            current = item.path;
            load();
          }
        });
        nameCell.appendChild(link);
        tr.appendChild(nameCell);

        var typeCell = document.createElement("td");
        typeCell.textContent = item.type === "dir" ? "folder" : "file";
        tr.appendChild(typeCell);

        var sizeCell = document.createElement("td");
        sizeCell.textContent = item.type === "dir" ? "—" : formatSize(item.size || 0);
        tr.appendChild(sizeCell);

        var dateCell = document.createElement("td");
        dateCell.textContent = item.modified
          ? new Date(item.modified).toLocaleString("id-ID") : "—";
        tr.appendChild(dateCell);

        var actionCell = document.createElement("td");
        if (item.type === "file") {
          var download = document.createElement("a");
          download.href = "/api/download?path=" + encodeURIComponent(item.path);
          download.textContent = "Unduh";
          download.setAttribute("download", item.name);
          actionCell.appendChild(download);
        }
        var remove = document.createElement("button");
        remove.type = "button";
        remove.textContent = "Hapus";
        remove.addEventListener("click", function () {
          if (!window.confirm("Hapus " + item.name + "?")) { return; }
          post("/api/delete", { path: item.path }).then(function () {
            setStatus("Dihapus: " + item.name);
            load();
          }).catch(function (err) { setStatus(err.message, true); });
        });
        actionCell.appendChild(remove);
        tr.appendChild(actionCell);

        rows.appendChild(tr);
      });
    }).catch(function (err) { setStatus(err.message, true); });
  }

  el("up").addEventListener("click", function () {
    var parts = current.split("/").filter(Boolean);
    parts.pop();
    current = parts.join("/");
    load();
  });

  el("refresh").addEventListener("click", function () { load(); });

  el("mkdir").addEventListener("click", function () {
    var name = el("folder-name").value.trim();
    if (!name) { setStatus("Isi nama folder.", true); return; }
    post("/api/mkdir", { path: join(current, name) }).then(function () {
      el("folder-name").value = "";
      setStatus("Folder dibuat: " + name);
      load();
    }).catch(function (err) { setStatus(err.message, true); });
  });

  el("file-input").addEventListener("change", function () {
    el("upload").disabled = el("file-input").files.length === 0;
  });

  el("upload").addEventListener("click", function () {
    var file = el("file-input").files[0];
    if (!file) { return; }
    var reader = new FileReader();
    reader.onload = function () {
      var base64 = String(reader.result).split(",")[1] || "";
      post("/api/upload", {
        path: join(current, file.name),
        content_base64: base64
      }).then(function () {
        el("file-input").value = "";
        el("upload").disabled = true;
        setStatus("Diunggah: " + file.name);
        load();
      }).catch(function (err) { setStatus(err.message, true); });
    };
    reader.onerror = function () { setStatus("Gagal membaca berkas.", true); };
    reader.readAsDataURL(file);
  });

  load();
})();
