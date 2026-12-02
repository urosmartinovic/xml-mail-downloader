import json
import threading
import webview
from download_xml_from_config import app_dir, run_download
import sys
from scheduler import sync_windows_tasks

HTML_UI = """
<!DOCTYPE html>
<html lang="sr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>XML Mail Downloader</title>
<style>
  :root {
    --bg-app: #09090b;
    --bg-sidebar: #0f0f12;
    --bg-card: #141418;
    --bg-input: #1c1c22;
    --border: #27272f;
    --border-focus: #3b82f6;
    --text-main: #f4f4f5;
    --text-muted: #a1a1aa;
    --accent: #3b82f6;
    --accent-hover: #2563eb;
    --danger: #ef4444;
    --danger-bg: rgba(239, 68, 68, 0.12);
    --success: #10b981;
    --radius: 10px;
  }

  * {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
  }

  body {
    background: var(--bg-app);
    color: var(--text-main);
    display: flex;
    height: 100vh;
    overflow: hidden;
    user-select: none;
  }

  /* Sidebar */
  .sidebar {
    width: 220px;
    background: var(--bg-sidebar);
    border-right: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    padding: 20px 14px;
    justify-content: space-between;
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 0 8px 20px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 16px;
  }

  .brand-icon {
    width: 30px;
    height: 30px;
    border-radius: 8px;
    background: linear-gradient(135deg, #3b82f6, #6366f1);
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 14px;
    color: #fff;
  }

  .brand-title {
    font-size: 14px;
    font-weight: 600;
    letter-spacing: -0.01em;
  }

  .brand-sub {
    font-size: 11px;
    color: var(--text-muted);
  }

  .nav-group {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .nav-btn {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 8px;
    border: none;
    background: transparent;
    color: var(--text-muted);
    font-size: 13.5px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.15s ease;
    text-align: left;
  }

  .nav-btn:hover {
    background: rgba(255, 255, 255, 0.04);
    color: var(--text-main);
  }

  .nav-btn.active {
    background: rgba(59, 130, 246, 0.14);
    color: #60a5fa;
  }

  .sidebar-footer {
    font-size: 11px;
    color: var(--text-muted);
    padding: 10px 8px 0;
    border-top: 1px solid var(--border);
  }

  /* Main Content */
  .main {
    flex: 1;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  .view {
    display: none;
    flex: 1;
    flex-direction: column;
    padding: 20px 24px;
    overflow-y: auto;
    gap: 16px;
    max-width: 960px;
    width: 100%;
   margin: 0 auto;
  }

  .view.active {
    display: flex;
  }

  .header-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  h1 {
    font-size: 20px;
    font-weight: 600;
    letter-spacing: -0.02em;
  }

  .subtitle {
    font-size: 13px;
    color: var(--text-muted);
    margin-top: 2px;
  }

  /* Buttons */
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    padding: 9px 16px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 500;
    border: 1px solid transparent;
    cursor: pointer;
    transition: all 0.15s ease;
  }

  .btn-primary {
    background: var(--accent);
    color: #fff;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.15);
  }

  .btn-primary:hover:not(:disabled) {
    background: var(--accent-hover);
    transform: translateY(-1px);
  }

  .btn-primary:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }

  .btn-secondary {
    background: var(--bg-input);
    color: var(--text-main);
    border-color: var(--border);
  }

  .btn-secondary:hover {
    background: #25252d;
  }

  .btn-danger {
    background: var(--danger-bg);
    color: var(--danger);
    border-color: rgba(239, 68, 68, 0.25);
  }

  .btn-danger:hover {
    background: rgba(239, 68, 68, 0.2);
  }

  /* Status Badge */
  .badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 10px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 500;
    background: var(--bg-card);
    border: 1px solid var(--border);
    color: var(--text-muted);
  }

  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--text-muted);
  }

  .badge.running .dot {
    background: var(--accent);
    box-shadow: 0 0 8px var(--accent);
    animation: pulse 1.2s infinite;
  }

  .badge.done .dot {
    background: var(--success);
  }

  @keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.35; }
  }

  /* Terminal Log Box */
  .terminal {
    flex: 1;
    background: #0c0c0e;
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px;
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 12.5px;
    line-height: 1.6;
    color: #d4d4d8;
    overflow-y: auto;
    white-space: pre-wrap;
    user-select: text;
  }

  /* Cards & Forms */
  .card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 18px;
  }

  .card-title {
    font-size: 14px;
    font-weight: 600;
    margin-bottom: 14px;
    color: var(--text-main);
  }

  .grid-2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
  }

  .field {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  label {
    font-size: 12px;
    font-weight: 500;
    color: var(--text-muted);
  }

  input[type="text"],
  input[type="password"],
  input[type="date"],
  textarea {
    background: var(--bg-input);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 9px 12px;
    color: var(--text-main);
    font-size: 13px;
    outline: none;
    transition: border-color 0.15s;
    width:100%;
    min-width:0;
  }

  input:focus, textarea:focus {
    border-color: var(--border-focus);
  }

  textarea {
    resize: vertical;
    min-height: 76px;
    font-family: "Consolas", monospace;
    font-size: 12.5px;
  }

  .input-group {
    display: flex;
    gap: 8px;
  }

  .input-group input {
    flex: 1;
  }

  /* Toggle Switches */
  .toggles {
    display: flex;
    gap: 24px;
    margin-top: 14px;
    padding-top: 14px;
    border-top: 1px solid var(--border);
  }

  .toggle-item {
    display: flex;
    align-items: center;
    gap: 10px;
    cursor: pointer;
    font-size: 13px;
  }

  .switch {
    position: relative;
    width: 36px;
    height: 20px;
  }

  .switch input {
    opacity: 0;
    width: 0;
    height: 0;
  }

  .slider {
    position: absolute;
    inset: 0;
    background: var(--bg-input);
    border: 1px solid var(--border);
    border-radius: 999px;
    transition: 0.2s;
  }

  .slider:before {
    content: "";
    position: absolute;
    height: 14px;
    width: 14px;
    left: 2px;
    bottom: 2px;
    background: var(--text-muted);
    border-radius: 50%;
    transition: 0.2s;
  }

  input:checked + .slider {
    background: var(--accent);
    border-color: var(--accent);
  }

  input:checked + .slider:before {
    transform: translateX(16px);
    background: #fff;
  }

  /* Accounts Layout */
  .accounts-split {
    display: grid;
    grid-template-columns: 165px minmax(0, 1fr);
    gap: 16px;
  }

  .acc-list {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .acc-item {
    padding: 9px 12px;
    border-radius: 8px;
    background: var(--bg-input);
    border: 1px solid transparent;
    color: var(--text-muted);
    font-size: 12.5px;
    cursor: pointer;
    text-align: left;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .acc-item:hover {
    color: var(--text-main);
  }

  .acc-item.active {
    border-color: var(--accent);
    background: rgba(59, 130, 246, 0.12);
    color: var(--text-main);
    font-weight: 500;
  }

  .toast {
    position: fixed;
    bottom: 20px;
    right: 24px;
    background: #18181b;
    border: 1px solid var(--border);
    color: var(--text-main);
    padding: 10px 16px;
    border-radius: 8px;
    font-size: 13px;
    box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
    opacity: 0;
    transform: translateY(10px);
    pointer-events: none;
    transition: all 0.2s ease;
  }

  .toast.show {
    opacity: 1;
    transform: translateY(0);
  }

  ::-webkit-scrollbar { width: 6px; height: 6px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: #27272f; border-radius: 3px; }
  ::-webkit-scrollbar-thumb:hover { background: #3f3f46; }
</style>
</head>
<body>

  <aside class="sidebar">
    <div>
      <div class="brand">
        <div class="brand-icon">XML</div>
        <div>
          <div class="brand-title">Mail Downloader</div>
          <div class="brand-sub">IMAP Sync Tool</div>
        </div>
      </div>

      <nav class="nav-group">
        <button class="nav-btn active" onclick="switchTab('run', this)">
          <span>⚡</span> Preuzimanje
        </button>
        <button class="nav-btn" onclick="switchTab('settings', this)">
          <span>⚙️</span> Podešavanja
        </button>
        <button class="nav-btn" onclick="switchTab('help', this)">
          <span>📘</span> Uputstvo
        </button>
      </nav>
    </div>

    <div class="sidebar-footer">
      config.json • Lokalno
    </div>
  </aside>

  <main class="main">
    <!-- TAB 1: PREUZIMANJE -->
    <section id="view-run" class="view active">
      <div class="header-row">
        <div>
          <h1>Preuzimanje XML fajlova</h1>
          <div class="subtitle">Povezivanje na IMAP naloge i preuzimanje priloga</div>
        </div>
        <div style="display: flex; align-items: center; gap: 12px;">
          <div id="status-badge" class="badge">
            <span class="dot"></span>
            <span id="status-text">Spremno</span>
          </div>
          <button id="btn-run" class="btn btn-primary" onclick="startDownload()">
            Preuzmi XML
          </button>
        </div>
      </div>

      <div id="terminal" class="terminal">Klikni "Preuzmi XML" za početak sinhronizacije...</div>
    </section>

    <!-- TAB 2: PODEŠAVANJA -->
    <section id="view-settings" class="view">
      <div class="header-row">
        <div>
          <h1>Podešavanja</h1>
          <div class="subtitle">Konfiguracija foldera, datuma i email naloga</div>
        </div>
        <button class="btn btn-primary" onclick="saveAll()">Sačuvaj izmene</button>
      </div>

      <div class="card">
        <div class="card-title">Opšta podešavanja</div>
        <div class="grid-2">
          <div class="field">
            <label>Folder za čuvanje XML fajlova</label>
            <div class="input-group">
              <input type="text" id="save_dir" placeholder="xml" />
              <button class="btn btn-secondary" onclick="browseFolder()">Izaberi</button>
            </div>
          </div>
          <div class="field">
            <label>Preuzmi poruke od datuma</label>
            <input type="date" id="from_date" />
          </div>
        </div>

        <div class="toggles">
          <label class="toggle-item">
            <span class="switch">
              <input type="checkbox" id="only_unseen" />
              <span class="slider"></span>
            </span>
            Samo nepročitane poruke
          </label>

          <label class="toggle-item">
            <span class="switch">
              <input type="checkbox" id="mark_seen" />
              <span class="slider"></span>
            </span>
            Označi preuzete kao pročitane
          </label>
        </div>
      </div>

      <div class="card">
  <div class="card-title">Automatsko pokretanje (Windows Task Scheduler)</div>
  <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 14px;">
    <label class="toggle-item">
      <span class="switch">
        <input type="checkbox" id="auto_enabled" />
        <span class="slider"></span>
      </span>
      Pokreći automatski u pozadini
    </label>

    <div class="field" style="min-width: 260px; flex: 1; max-width: 380px;">
      <label>Vremena pokretanja (odvojena zarezom, 24h format)</label>
      <input type="text" id="auto_times" placeholder="08:00, 17:00" />
    </div>
  </div>
</div>

      <div class="card" style="flex: 1;">
        <div class="header-row" style="margin-bottom: 14px;">
          <div class="card-title" style="margin: 0;">Email nalozi</div>
          <button class="btn btn-secondary" style="padding: 6px 12px; font-size: 12px;" onclick="newAccount()">
            + Dodaj nalog
          </button>
        </div>

        <div class="accounts-split">
          <div id="acc-list" class="acc-list"></div>

          <div style="display: flex; flex-direction: column; gap: 12px;">
            <div class="grid-2">
              <div class="field">
                <label>IMAP Host</label>
                <input type="text" id="acc_host" placeholder="imap.gmail.com" />
              </div>
              <div class="field">
                <label>IMAP Folder</label>
                <input type="text" id="acc_folder" placeholder="INBOX" />
              </div>
            </div>

            <div class="grid-2">
              <div class="field">
                <label>Email adresa</label>
                <input type="text" id="acc_user" placeholder="vas_email@gmail.com" />
              </div>
              <div class="field">
                <label>App Password</label>
                <input type="password" id="acc_pass" placeholder="16-karakterna lozinka" />
              </div>
            </div>

            <div class="field">
              <label>Dozvoljeni pošiljaoci (jedan email po redu, ostavi prazno za sve)</label>
              <textarea id="acc_senders" placeholder="izvodi@banka.rs&#10;noreply@druga-banka.rs"></textarea>
            </div>

            <div style="display: flex; justify-content: flex-end; gap: 10px; margin-top: 4px;">
              <button class="btn btn-danger" onclick="deleteAccount()">Obriši nalog</button>
              <button class="btn btn-secondary" onclick="saveCurrentAccount()">Primeni na nalog</button>
            </div>
          </div>
        </div>
      </div>
    </section>
    <!-- TAB 3: UPUTSTVO -->
<section id="view-help" class="view">
  <div class="header-row">
    <div>
      <h1>Kako koristiti aplikaciju</h1>
      <div class="subtitle">Brzo uputstvo za podešavanje email naloga i preuzimanje XML fajlova</div>
    </div>
  </div>

  <div class="card">
    <div class="card-title">1. Šta upisati u polja za Email nalog?</div>
    <div style="display: flex; flex-direction: column; gap: 12px; font-size: 13px; color: var(--text-muted); line-height: 1.55;">
      <div>
        <strong style="color: var(--text-main);">IMAP Host (Server dolazne pošte):</strong><br/>
        Adresa servera vašeg email provajdera. Za Gmail upišite <code style="color: #60a5fa;">imap.gmail.com</code>, za Outlook/Hotmail <code style="color: #60a5fa;">outlook.office365.com</code>, a za Yahoo <code style="color: #60a5fa;">imap.mail.yahoo.com</code>.
      </div>
      <div>
        <strong style="color: var(--text-main);">IMAP Folder:</strong><br/>
        Folder u kojem aplikacija traži poruke. U 99% slučajeva ostavite podrazumevano <code style="color: #60a5fa;">INBOX</code> (prijemno sanduče).
      </div>
      <div>
        <strong style="color: var(--text-main);">Dozvoljeni pošiljaoci:</strong><br/>
        Email adrese banaka ili firmi od kojih očekujete XML izvode/fakture (jedna adresa po redu). Ako ostavite prazno, aplikacija će proveriti sve poruke od izabranog datuma.
      </div>
    </div>
  </div>

  <div class="card">
    <div class="card-title">2. Kako napraviti Gmail App Password (16 karaktera)?</div>
    <div style="display: flex; flex-direction: column; gap: 8px; font-size: 13px; color: var(--text-muted); line-height: 1.6;">
      <p>Zbog Google bezbednosti, <strong>ne možete koristiti svoju običnu Gmail lozinku</strong>. Potrebno je da generišete posebnu lozinku za aplikaciju:</p>
      <ol style="padding-left: 20px; display: flex; flex-direction: column; gap: 6px;">
        <li>Otvorite vaš Google nalog: <strong style="color: var(--text-main);">myaccount.google.com/security</strong></li>
        <li>Uključite <strong style="color: var(--text-main);">2-Step Verification</strong> (Verifikacija u 2 koraka) ako već nije uključena.</li>
        <li>U pretrazi na vrhu stranice ukucajte <strong style="color: var(--text-main);">App passwords</strong> i otvorite tu opciju.</li>
        <li>Upišite naziv (npr. <em>XML Downloader</em>) i kliknite <strong style="color: var(--text-main);">Create</strong>.</li>
        <li>Kopirajte dobijenu šifru od 16 slova i nalepite je u polje <strong style="color: var(--text-main);">App Password</strong> u ovoj aplikaciji.</li>
      </ol>
    </div>
  </div>

  <div class="card">
    <div class="card-title">3. Korak-po-korak do prvog preuzimanja</div>
    <div style="font-size: 13px; color: var(--text-muted); line-height: 1.6;">
      1. U tabu <strong style="color: var(--text-main);">Podešavanja</strong> izaberite folder gde želite da se čuvaju XML fajlovi i datum od kog se traže poruke.<br/>
      2. Unesite podatke svog naloga, kliknite <strong style="color: var(--text-main);">Primeni na nalog</strong>, a zatim <strong style="color: var(--text-main);">Sačuvaj izmene</strong>.<br/>
      3. Pređite na tab <strong style="color: var(--text-main);">Preuzimanje</strong> i kliknite <strong style="color: var(--text-main);">Preuzmi XML</strong>. Aplikacija pamti već preuzete fajlove i nikada ih neće skinuti duplo.
    </div>
  </div>
</section>
  </main>

  <div id="toast" class="toast">Podešavanja su sačuvana</div>

<script>
  let config = {
    SAVE_DIR: "xml",
    ONLY_UNSEEN: true,
    MARK_SEEN: true,
    FROM_DATE: "2026-01-01",
    ACCOUNTS: []
  };
  let selectedIdx = null;

  window.addEventListener("pywebviewready", async () => {
    config = await window.pywebview.api.get_config();
    populateGeneral();
    renderAccountList();
    if (config.ACCOUNTS && config.ACCOUNTS.length > 0) {
      selectAccount(0);
    } else {
      newAccount();
    }
  });

  function switchTab(tab, btn) {
    document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
    document.getElementById("view-" + tab).classList.add("active");
  }

  function showToast(msg) {
    const t = document.getElementById("toast");
    t.textContent = msg;
    t.classList.add("show");
    setTimeout(() => t.classList.remove("show"), 2500);
  }

  function populateGeneral() {
    document.getElementById("auto_enabled").checked = Boolean(config.AUTO_ENABLED);
    document.getElementById("auto_times").value = (config.AUTO_TIMES || ["08:00", "17:00"]).join(", ");
    document.getElementById("save_dir").value = config.SAVE_DIR || "xml";
    document.getElementById("from_date").value = config.FROM_DATE || "2026-01-01";
    document.getElementById("only_unseen").checked = config.ONLY_UNSEEN !== false;
    document.getElementById("mark_seen").checked = config.MARK_SEEN !== false;
  }

  function renderAccountList() {
    const list = document.getElementById("acc-list");
    list.innerHTML = "";
    (config.ACCOUNTS || []).forEach((acc, idx) => {
      const btn = document.createElement("button");
      btn.className = "acc-item" + (idx === selectedIdx ? " active" : "");
      btn.textContent = acc.IMAP_USER || `Nalog #${idx + 1}`;
      btn.onclick = () => selectAccount(idx);
      list.appendChild(btn);
    });
  }

  function selectAccount(idx) {
    selectedIdx = idx;
    const acc = config.ACCOUNTS[idx];
    document.getElementById("acc_host").value = acc.IMAP_HOST || "imap.gmail.com";
    document.getElementById("acc_folder").value = acc.IMAP_FOLDER || "INBOX";
    document.getElementById("acc_user").value = acc.IMAP_USER || "";
    document.getElementById("acc_pass").value = acc.IMAP_PASS || "";
    document.getElementById("acc_senders").value = (acc.ALLOWED_SENDERS || []).join("\\n");
    renderAccountList();
  }

  function newAccount() {
    selectedIdx = null;
    document.getElementById("acc_host").value = "imap.gmail.com";
    document.getElementById("acc_folder").value = "INBOX";
    document.getElementById("acc_user").value = "";
    document.getElementById("acc_pass").value = "";
    document.getElementById("acc_senders").value = "";
    renderAccountList();
  }

  function saveCurrentAccount(silent = false) {
    const user = document.getElementById("acc_user").value.trim();
    if (!user && silent) return;

    const senders = document.getElementById("acc_senders").value
      .split("\\n")
      .map(s => s.trim())
      .filter(Boolean);

    const accObj = {
      IMAP_HOST: document.getElementById("acc_host").value.trim() || "imap.gmail.com",
      IMAP_FOLDER: document.getElementById("acc_folder").value.trim() || "INBOX",
      IMAP_USER: user,
      IMAP_PASS: document.getElementById("acc_pass").value.trim(),
      ALLOWED_SENDERS: senders
    };

    if (!config.ACCOUNTS) config.ACCOUNTS = [];
    if (selectedIdx !== null && selectedIdx < config.ACCOUNTS.length) {
      config.ACCOUNTS[selectedIdx] = accObj;
    } else {
      config.ACCOUNTS.push(accObj);
      selectedIdx = config.ACCOUNTS.length - 1;
    }
    renderAccountList();
    if (!silent) showToast("Nalog ažuriran (klikni 'Sačuvaj izmene')");
  }

  function deleteAccount() {
    if (selectedIdx === null || !config.ACCOUNTS) return;
    config.ACCOUNTS.splice(selectedIdx, 1);
    selectedIdx = null;
    renderAccountList();
    if (config.ACCOUNTS.length > 0) selectAccount(0);
    else newAccount();
  }

  async function saveAll() {
    saveCurrentAccount(true);
    config.SAVE_DIR = document.getElementById("save_dir").value.trim() || "xml";
    config.FROM_DATE = document.getElementById("from_date").value.trim();
    config.ONLY_UNSEEN = document.getElementById("only_unseen").checked;
    config.MARK_SEEN = document.getElementById("mark_seen").checked;
    config.AUTO_ENABLED = document.getElementById("auto_enabled").checked;
    config.AUTO_TIMES = document.getElementById("auto_times").value
    .split(",")
    .map(s => s.trim())
    .filter(Boolean);

    await window.pywebview.api.save_config(config);
    showToast("✔ Podešavanja su sačuvana u config.json");
  }

  async function browseFolder() {
    const folder = await window.pywebview.api.pick_folder();
    if (folder) {
      document.getElementById("save_dir").value = folder;
    }
  }

  async function startDownload() {
    await saveAll();
    const btn = document.getElementById("btn-run");
    const badge = document.getElementById("status-badge");
    const statusText = document.getElementById("status-text");
    const term = document.getElementById("terminal");

    btn.disabled = true;
    badge.className = "badge running";
    statusText.textContent = "Preuzimanje u toku...";
    term.textContent = "";

    await window.pywebview.api.run_sync();
  }

  function appendLog(line) {
    const term = document.getElementById("terminal");
    term.textContent += line + "\\n";
    term.scrollTop = term.scrollHeight;
  }

  function onDownloadDone() {
    const btn = document.getElementById("btn-run");
    const badge = document.getElementById("status-badge");
    const statusText = document.getElementById("status-text");

    btn.disabled = false;
    badge.className = "badge done";
    statusText.textContent = "Završeno";
  }
</script>
</body>
</html>
"""


class Api:
    def __init__(self):
        self._window = None
        self.cfg_path = app_dir() / "config.json"

    def set_window(self, window):
        self._window = window

    def get_config(self) -> dict:
        if self.cfg_path.exists():
            try:
                return json.loads(self.cfg_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "SAVE_DIR": "xml",
            "ONLY_UNSEEN": True,
            "MARK_SEEN": True,
            "FROM_DATE": "2026-01-01",
            "ACCOUNTS": [],
        }

    def save_config(self, cfg: dict):
        self.cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        ok, msg = sync_windows_tasks(
            bool(cfg.get("AUTO_ENABLED", False)),
            cfg.get("AUTO_TIMES", []),
        )
        if not ok and self._window:
            self._window.evaluate_js(f"showToast({json.dumps(msg)})")

    def pick_folder(self):
        if not self._window:
            return None
        result = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        return result[0] if result else None

    def run_sync(self):
        cfg = self.get_config()

        def log_to_ui(msg: str):
            if self._window:
                safe_js = json.dumps(str(msg))
                self._window.evaluate_js(f"appendLog({safe_js})")

        def worker():
            try:
                run_download(cfg, log=log_to_ui)
            finally:
                if self._window:
                    self._window.evaluate_js("onDownloadDone()")

        threading.Thread(target=worker, daemon=True).start()


if __name__ == "__main__":
    api = Api()
    if "--auto" in sys.argv:
        cfg = api.get_config()
        run_download(cfg, log=lambda _: None)
        sys.exit(0)

    window = webview.create_window(
        "XML Mail Downloader",
        html=HTML_UI,
        js_api=api,
        width=940,
        height=700,
        min_size=(760, 560),
        background_color="#09090b",
    )
    api.set_window(window)
    webview.start()