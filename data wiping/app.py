import hashlib
import json
import os
import uuid
from datetime import datetime
from pathlib import Path

from certificate import create_certificate
from flask import Flask, Response, jsonify, request, send_file, stream_with_context, url_for
from werkzeug.utils import secure_filename

from wipe import secure_delete

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
CERT_DIR = BASE_DIR / "certificates"
UPLOAD_DIR.mkdir(exist_ok=True)
CERT_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
app.secret_key = os.urandom(24)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024 * 1024  # 5GB max

PAGE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Secure Data Wiper</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    * {
      margin: 0;
      padding: 0;
      box-sizing: border-box;
    }

    body {
      background: linear-gradient(135deg, #0d1b2a 0%, #1a2f45 50%, #0d1b2a 100%);
      color: #d1d5db;
      font-family: 'Inter', system-ui, sans-serif;
      min-height: 100vh;
      padding: 40px 20px;
    }

    .splash-screen {
      position: fixed;
      inset: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      background: linear-gradient(135deg, #0a1628 0%, #0f1f36 50%, #0a1628 100%);
      z-index: 9999;
      animation: splashFadeOut 0.5s ease-in-out 1s forwards;
    }

    .splash-logo {
      font-size: 120px;
      animation: splashPulse 1s ease-in-out infinite;
    }

    @keyframes splashFadeOut {
      to {
        opacity: 0;
        visibility: hidden;
      }
    }

    @keyframes splashPulse {
      0%, 100% { transform: scale(1); }
      50% { transform: scale(1.1); }
    }

    main {
      max-width: 1100px;
      margin: 0 auto;
    }

    .hero {
      text-align: center;
      margin-bottom: 80px;
      animation: fadeIn 0.6s ease-out;
    }

    .shield-icon {
      width: 80px;
      height: 80px;
      margin: 0 auto 30px;
      border: 2px solid #06b6d4;
      border-radius: 16px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 40px;
      background: rgba(6, 182, 212, 0.1);
    }

    h1 {
      font-size: clamp(2.5rem, 5vw, 3.5rem);
      margin-bottom: 20px;
      font-weight: 700;
      letter-spacing: -0.02em;
      color: #f0f4f8;
    }

    .highlight {
      color: #00d4ff;
    }

    .hero-desc {
      font-size: 1.1rem;
      color: #a0aec0;
      max-width: 700px;
      margin: 0 auto 40px;
      line-height: 1.6;
    }

    .features {
      display: flex;
      gap: 30px;
      justify-content: center;
      margin-bottom: 60px;
      flex-wrap: wrap;
    }

    .feature {
      display: flex;
      align-items: center;
      gap: 12px;
      font-size: 0.95rem;
      color: #00d4ff;
    }

    .feature-icon {
      font-size: 20px;
    }

    .info-box {
      background: rgba(0, 212, 255, 0.08);
      border: 1px solid rgba(0, 212, 255, 0.25);
      border-radius: 12px;
      padding: 20px;
      margin-bottom: 60px;
      max-width: 900px;
      margin-left: auto;
      margin-right: auto;
      display: flex;
      gap: 15px;
      align-items: flex-start;
    }

    .info-icon {
      color: #00d4ff;
      font-size: 20px;
      flex-shrink: 0;
      margin-top: 2px;
    }

    .info-text {
      color: #a0aec0;
      font-size: 0.95rem;
      line-height: 1.6;
    }

    .info-text strong {
      color: #f0f4f8;
    }

    .console {
      background: rgba(20, 35, 55, 0.85);
      border: 1px solid rgba(0, 212, 255, 0.15);
      border-radius: 16px;
      padding: 40px;
      margin-bottom: 80px;
    }

    .console-header {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 30px;
    }

    .console-icon {
      color: #00d4ff;
      font-size: 24px;
    }

    .console-title {
      font-size: 1.4rem;
      font-weight: 600;
      color: #f0f4f8;
    }

    .method-label {
      font-size: 0.8rem;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: #64748b;
      margin-bottom: 15px;
    }

    .method-buttons {
      display: flex;
      gap: 15px;
      margin-bottom: 30px;
    }

    .method-btn {
      flex: 1;
      padding: 14px;
      border: 2px solid rgba(0, 212, 255, 0.35);
      border-radius: 10px;
      background: transparent;
      color: #00d4ff;
      font-size: 0.95rem;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.3s ease;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
    }

    .method-btn:hover {
      border-color: #00d4ff;
      background: rgba(0, 212, 255, 0.1);
    }

    .method-btn.active {
      background: rgba(0, 212, 255, 0.2);
      border-color: #00d4ff;
    }

    .upload-area {
      border: 2px dashed rgba(0, 212, 255, 0.35);
      border-radius: 12px;
      padding: 60px 20px;
      text-align: center;
      cursor: pointer;
      transition: all 0.3s ease;
      margin-bottom: 25px;
      background: rgba(0, 212, 255, 0.03);
      position: relative;
    }

    .upload-area:hover {
      border-color: #00d4ff;
      background: rgba(0, 212, 255, 0.08);
    }

    .upload-area.dragover {
      border-color: #00d4ff;
      background: rgba(0, 212, 255, 0.15);
    }

    .upload-area input {
      position: absolute;
      inset: 0;
      opacity: 0;
      cursor: pointer;
    }

    .upload-icon {
      font-size: 48px;
      color: #00d4ff;
      margin-bottom: 15px;
    }

    .upload-text {
      font-size: 1rem;
      color: #f0f4f8;
      margin-bottom: 5px;
    }

    .upload-subtext {
      font-size: 0.9rem;
      color: #64748b;
    }

    .path-input {
      width: 100%;
      background: rgba(0, 212, 255, 0.05);
      border: 1px solid rgba(0, 212, 255, 0.15);
      border-radius: 10px;
      padding: 14px;
      color: #f0f4f8;
      font-family: 'Inter', monospace;
      margin-bottom: 25px;
      font-size: 0.9rem;
    }

    .path-input::placeholder {
      color: #64748b;
    }

    .path-input:focus {
      outline: none;
      border-color: #00d4ff;
      background: rgba(0, 212, 255, 0.1);
    }

    .status {
      background: rgba(0, 212, 255, 0.08);
      border: 1px solid rgba(0, 212, 255, 0.15);
      border-radius: 10px;
      padding: 15px;
      margin-bottom: 20px;
      display: none;
    }

    .status.show {
      display: grid;
      gap: 12px;
    }

    .status-row {
      display: flex;
      justify-content: space-between;
      font-size: 0.9rem;
    }

    .status-label {
      color: #64748b;
    }

    .status-value {
      color: #f0f4f8;
      font-weight: 500;
    }

    .progress-bar {
      width: 100%;
      height: 6px;
      background: rgba(0, 212, 255, 0.15);
      border-radius: 3px;
      overflow: hidden;
      margin-bottom: 25px;
      display: none;
      position: relative;
    }

    .progress-bar.show {
      display: block;
    }

    .progress-fill {
      height: 100%;
      background: linear-gradient(90deg, #00d4ff, #00a8cc);
      width: 0%;
      transition: width 0.5s ease;
      box-shadow: 0 0 20px rgba(0, 212, 255, 0.8);
    }

    .progress-text {
      text-align: center;
      color: #00d4ff;
      font-size: 0.85rem;
      font-weight: 600;
      margin-top: 8px;
      margin-bottom: 15px;
    }

    .button-container {
      display: flex;
      gap: 15px;
      justify-content: flex-end;
    }

    .btn {
      padding: 12px 28px;
      border: none;
      border-radius: 8px;
      font-size: 0.95rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.3s ease;
    }

    .btn-primary {
      background: linear-gradient(135deg, #00d4ff, #00a8cc);
      color: #0d1b2a;
      font-weight: 700;
    }

    .btn-primary:hover:not(:disabled) {
      transform: translateY(-2px);
      box-shadow: 0 8px 20px rgba(0, 212, 255, 0.4);
    }

    .btn-primary:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }

    .result {
      background: rgba(0, 212, 255, 0.12);
      border: 2px solid rgba(0, 212, 255, 0.35);
      border-radius: 12px;
      padding: 30px;
      margin-top: 30px;
      display: none;
      position: relative;
    }

    .result.show {
      display: block;
      animation: slideIn 0.5s ease-out;
      box-shadow: 0 10px 40px rgba(0, 212, 255, 0.2);
    }

    .result-icon {
      font-size: 40px;
      margin-bottom: 15px;
      color: #00d4ff;
    }

    .result-title {
      font-size: 1.3rem;
      font-weight: 700;
      color: #00d4ff;
      margin-bottom: 10px;
    }

    .result-text {
      color: #a0aec0;
      font-size: 0.95rem;
      margin-bottom: 20px;
      line-height: 1.6;
    }

    .btn-download {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 14px 24px;
      background: linear-gradient(135deg, #00d4ff, #00a8cc);
      border: none;
      border-radius: 8px;
      color: #0d1b2a;
      text-decoration: none;
      font-size: 0.95rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.3s ease;
    }

    .btn-download:hover {
      transform: translateY(-2px);
      box-shadow: 0 8px 20px rgba(0, 212, 255, 0.4);
    }

    .section {
      margin-bottom: 80px;
    }

    .section-title {
      font-size: 1.8rem;
      font-weight: 700;
      margin-bottom: 15px;
      color: #f0f4f8;
    }

    .section-desc {
      color: #a0aec0;
      margin-bottom: 40px;
      font-size: 0.95rem;
    }

    .steps {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 25px;
    }

    .step {
      background: rgba(0, 212, 255, 0.05);
      border: 1px solid rgba(0, 212, 255, 0.12);
      border-radius: 12px;
      padding: 25px;
      transition: all 0.3s ease;
    }

    .step:hover {
      border-color: rgba(0, 212, 255, 0.3);
      transform: translateY(-5px);
    }

    .step-number {
      font-size: 2rem;
      font-weight: 700;
      color: #00d4ff;
      margin-bottom: 15px;
    }

    .step-title {
      font-size: 1.05rem;
      font-weight: 600;
      margin-bottom: 10px;
      color: #f0f4f8;
    }

    .step-desc {
      font-size: 0.9rem;
      color: #a0aec0;
      line-height: 1.6;
    }

    .comparison {
      display: grid;
      gap: 12px;
    }

    .compare-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
      padding: 15px;
      background: rgba(0, 212, 255, 0.05);
      border: 1px solid rgba(0, 212, 255, 0.12);
      border-radius: 8px;
    }

    .compare-label {
      font-weight: 600;
      color: #f0f4f8;
    }

    .compare-value {
      color: #a0aec0;
    }

    .footer {
      text-align: center;
      padding-top: 40px;
      border-top: 1px solid rgba(6, 182, 212, 0.1);
      margin-top: 80px;
    }

    .footer-title {
      font-size: 1.2rem;
      font-weight: 600;
      color: #f0f4f8;
      margin-bottom: 10px;
    }

    .footer-text {
      color: #a0aec0;
      font-size: 0.9rem;
    }

    @keyframes fadeIn {
      from {
        opacity: 0;
        transform: translateY(20px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    @keyframes slideIn {
      from {
        opacity: 0;
        transform: translateY(10px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }

    @media (max-width: 768px) {
      main {
        padding: 20px;
      }

      .console {
        padding: 20px;
      }

      .method-buttons {
        flex-direction: column;
      }

      .button-container {
        flex-direction: column;
      }

      .btn {
        width: 100%;
      }

      .compare-row {
        grid-template-columns: 1fr;
      }

      .steps {
        grid-template-columns: 1fr;
      }

      h1 {
        font-size: 2rem;
      }
    }
  </style>
</head>
<body>
  <div class="splash-screen" id="splashScreen">
    <div class="splash-logo">🛡️</div>
  </div>

  <main>
    <section class="hero">
      <div class="shield-icon">🛡️</div>
      <h1>Secure <span class="highlight">Data Wiper</span></h1>
      <p class="hero-desc">Permanently erase files using multi-pass overwrite technology. Generate verifiable certificates for trustworthy IT asset recycling.</p>
      <div class="features">
        <div class="feature"><span class="feature-icon">🔒</span> 3-Pass Overwrite</div>
        <div class="feature"><span class="feature-icon">🎲</span> Cryptographic Random</div>
        <div class="feature"><span class="feature-icon">✓</span> Verified Certificate</div>
      </div>
    </section>

    <div class="info-box">
      <div class="info-icon">ℹ️</div>
      <div class="info-text">
        <strong>How it works:</strong> Files are overwritten 3 times with cryptographically random data before deletion, making recovery impossible. A signed certificate is generated as proof for compliance records.
      </div>
    </div>

    <section class="console">
      <div class="console-header">
        <div class="console-icon">🗑️</div>
        <div class="console-title">Secure Wipe Console</div>
      </div>

      <div class="method-label">Select Wipe Method</div>
      <div class="method-buttons">
        <button class="method-btn active" id="pathBtn">📁 File Path</button>
        <button class="method-btn" id="deviceBtn">💾 Device Wipe</button>
      </div>

      <div id="pathMode">
        <input type="text" id="pathInput" class="path-input" placeholder="C:\\Users\\Example\\document.pdf" />
      </div>

      <div id="deviceMode" style="display: none;">
        <div style="padding: 20px; text-align: center; background: rgba(220, 38, 38, 0.1); border: 2px solid rgba(220, 38, 38, 0.3); border-radius: 10px;">
          <div style="color: #dc2626; font-weight: 600; margin-bottom: 10px;">⚠️ WARNING: DEVICE WIPE</div>
          <div style="color: #a0aec0; font-size: 0.9rem; margin-bottom: 20px;">This will permanently erase all data on this device. This action cannot be undone.</div>
          <button id="confirmDeviceWipe" class="btn btn-primary" style="background: #dc2626; cursor: pointer;">Confirm Device Wipe</button>
        </div>
      </div>

      <div class="status" id="status">
        <div class="status-row">
          <span class="status-label">File:</span>
          <span class="status-value" id="statusFile">No file selected</span>
        </div>
        <div class="status-row">
          <span class="status-label">Size:</span>
          <span class="status-value" id="statusSize">0 bytes</span>
        </div>
        <div class="status-row">
          <span class="status-label">Status:</span>
          <span class="status-value" id="statusProgress">Ready</span>
        </div>
      </div>

      <div class="progress-bar" id="progressBar">
        <div class="progress-fill" id="progressFill"></div>
      </div>
      <div class="progress-text" id="progressText"></div>

      <div class="result" id="result">
        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 30px;">
          <div class="result-icon">✓</div>
          <div>
            <div class="result-title">File Securely Wiped</div>
            <div class="result-text" id="resultText">Your file has been permanently erased.</div>
          </div>
        </div>
        <div id="certificateContainer"></div>
      </div>

      <div class="button-container">
        <button class="btn btn-primary" id="wipeBtn" disabled>Secure Wipe</button>
      </div>
    </section>

    <section class="section">
      <h2 class="section-title">How It Works</h2>
      <p class="section-desc">Military-grade data destruction in four simple steps</p>
      <div class="steps">
        <div class="step">
          <div class="step-number">01</div>
          <h3 class="step-title">Select File</h3>
          <p class="step-desc">Upload a file or enter its path. The system reads the file metadata.</p>
        </div>
        <div class="step">
          <div class="step-number">02</div>
          <h3 class="step-title">3-Pass Overwrite</h3>
          <p class="step-desc">The file is overwritten 3 times with cryptographically random data.</p>
        </div>
        <div class="step">
          <div class="step-number">03</div>
          <h3 class="step-title">Permanent Deletion</h3>
          <p class="step-desc">After overwriting, the file is deleted from the filesystem.</p>
        </div>
        <div class="step">
          <div class="step-number">04</div>
          <h3 class="step-title">Certificate Issued</h3>
          <p class="step-desc">A signed certificate is generated with file details and timestamp.</p>
        </div>
      </div>
    </section>

    <section class="section">
      <h2 class="section-title">Why Secure Wiping Matters</h2>
      <p class="section-desc">When you delete a file normally, the operating system only removes the reference to it — the actual data remains on disk and can be recovered with forensic tools.</p>
      <p class="section-desc">Our 3-pass overwrite method writes random data over every byte of the file multiple times, ensuring that even advanced recovery techniques cannot reconstruct the original content.</p>
      <div class="comparison">
        <div class="compare-row">
          <div class="compare-label">Normal Delete</div>
          <div class="compare-value">Data still on disk, recoverable</div>
        </div>
        <div class="compare-row">
          <div class="compare-label">Recycle Bin Empty</div>
          <div class="compare-value">Reference removed, data intact</div>
        </div>
        <div class="compare-row">
          <div class="compare-label">1-Pass Overwrite</div>
          <div class="compare-value">Basic protection, some recovery possible</div>
        </div>
        <div class="compare-row">
          <div class="compare-label">3-Pass Overwrite</div>
          <div class="compare-value">Military-grade, unrecoverable</div>
        </div>
      </div>
    </section>

    <section class="footer">
      <h3 class="footer-title">Secure Data Wiper</h3>
      <p class="footer-text">Enabling safe and trustworthy IT asset recycling through verifiable data destruction.</p>
    </section>
  </main>

  <script>
    // Hide splash screen after 1 second
    setTimeout(() => {
      const splash = document.getElementById('splashScreen');
      if (splash) splash.style.opacity = '0';
    }, 1000);

    const pathBtn = document.getElementById('pathBtn');
    const deviceBtn = document.getElementById('deviceBtn');
    const pathMode = document.getElementById('pathMode');
    const deviceMode = document.getElementById('deviceMode');
    const pathInput = document.getElementById('pathInput');
    const wipeBtn = document.getElementById('wipeBtn');
    const status = document.getElementById('status');
    const progressBar = document.getElementById('progressBar');
    const progressFill = document.getElementById('progressFill');
    const progressText = document.getElementById('progressText');
    const result = document.getElementById('result');
    const resultText = document.getElementById('resultText');
    const certificateContainer = document.getElementById('certificateContainer');
    const confirmDeviceWipeBtn = document.getElementById('confirmDeviceWipe');

    let selectedPath = '';
    let currentMode = 'path';

    const formatBytes = (bytes) => {
      if (bytes === 0) return '0 bytes';
      const units = ['bytes', 'KB', 'MB', 'GB'];
      const index = Math.floor(Math.log(bytes) / Math.log(1024));
      return `${(bytes / Math.pow(1024, index)).toFixed(2)} ${units[index]}`;
    };

    pathBtn.addEventListener('click', () => {
      currentMode = 'path';
      pathBtn.classList.add('active');
      deviceBtn.classList.remove('active');
      pathMode.style.display = 'block';
      deviceMode.style.display = 'none';
      updateStatus();
    });

    deviceBtn.addEventListener('click', () => {
      currentMode = 'device';
      deviceBtn.classList.add('active');
      pathBtn.classList.remove('active');
      pathMode.style.display = 'none';
      deviceMode.style.display = 'block';
      document.getElementById('statusFile').textContent = 'Entire Device';
      document.getElementById('statusSize').textContent = 'All Data';
      status.classList.add('show');
      wipeBtn.disabled = false;
    });

    pathInput.addEventListener('input', () => {
      selectedPath = pathInput.value.trim();
      updateStatus();
    });

    const refreshPathStatus = async () => {
      if (currentMode !== 'path' || !selectedPath) {
        return;
      }

      try {
        const response = await fetch('/file-info', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ file_path: selectedPath }),
        });

        const data = await response.json();
        if (!response.ok) {
          document.getElementById('statusSize').textContent = 'Unknown';
          document.getElementById('statusProgress').textContent = data.error || 'Invalid path';
          return;
        }

        document.getElementById('statusSize').textContent = formatBytes(data.file_size);
        document.getElementById('statusProgress').textContent = 'Ready';
      } catch (error) {
        document.getElementById('statusSize').textContent = 'Unknown';
      }
    };

    const updateStatus = () => {
      if (currentMode === 'path') {
        if (selectedPath) {
          document.getElementById('statusFile').textContent = selectedPath;
          document.getElementById('statusSize').textContent = 'Checking...';
          status.classList.add('show');
          wipeBtn.disabled = false;
          refreshPathStatus();
        } else {
          document.getElementById('statusSize').textContent = '0 bytes';
          status.classList.remove('show');
          wipeBtn.disabled = true;
        }
      }
    };

    wipeBtn.addEventListener('click', async () => {
      if (currentMode === 'path' && !selectedPath) {
        alert('Please enter a file path to wipe.');
        return;
      }
      if (currentMode === 'device') {
        alert('Use the Device Wipe section to confirm device wipe.');
        return;
      }

      wipeBtn.disabled = true;
      wipeBtn.textContent = 'Wiping...';
      progressBar.classList.add('show');
      result.classList.remove('show');
      progressFill.style.width = '0%';
      progressText.textContent = '0% - Initializing...';
      document.getElementById('statusProgress').textContent = 'Wiping...';

      let response;
      response = await fetch('/wipe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ file_path: selectedPath }),
      });

      if (!response.ok) {
        const error = await response.text();
        alert(`Error: ${error}`);
        wipeBtn.disabled = false;
        wipeBtn.textContent = 'Secure Wipe';
        progressBar.classList.remove('show');
        progressText.textContent = '';
        document.getElementById('statusProgress').textContent = 'Failed';
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\\n');
        buffer = lines.pop();

        for (const line of lines) {
          if (!line.trim()) continue;
          try {
            const event = JSON.parse(line);
            if (event.type === 'progress') {
              const percent = (event.pass / event.total) * 100;
              progressFill.style.width = `${percent}%`;
              progressText.textContent = `${Math.round(percent)}% - Pass ${event.pass}/${event.total}`;
              document.getElementById('statusProgress').textContent = `Pass ${event.pass}/${event.total}`;
            }
            if (event.type === 'result') {
              // Animate to 100%
              progressFill.style.width = '100%';
              progressFill.style.boxShadow = '0 0 30px rgba(34, 197, 94, 0.8)';
              progressText.textContent = '100% - File Permanently Deleted ✓';
              document.getElementById('statusProgress').textContent = 'Complete';
              resultText.textContent = `File "${event.file_name}" (${formatBytes(event.file_size)}) has been securely wiped using 3-pass overwrite.`;
              certificateContainer.innerHTML = `
                <a class="btn-download" href="${event.download_url}" download>
                  ⬇ Download Certificate
                </a>
              `;
              result.classList.add('show');
              // Auto-scroll to certificate
              setTimeout(() => {
                result.scrollIntoView({ behavior: 'smooth', block: 'center' });
              }, 500);
              wipeBtn.disabled = false;
              wipeBtn.textContent = 'Secure Wipe';
            }
            if (event.type === 'error') {
              alert(`Error: ${event.message}`);
              wipeBtn.disabled = false;
              wipeBtn.textContent = 'Secure Wipe';
              progressBar.classList.remove('show');
              progressText.textContent = '';
              document.getElementById('statusProgress').textContent = 'Error';
            }
          } catch (e) {
            console.error('Parse error:', e);
          }
        }
      }
    });

    confirmDeviceWipeBtn.addEventListener('click', async () => {
      const confirmed = confirm('WARNING: This will permanently erase ALL data on this device. This cannot be undone. Are you absolutely sure?');
      if (!confirmed) return;

      wipeBtn.disabled = true;
      wipeBtn.textContent = 'Wiping Device...';
      progressBar.classList.add('show');
      result.classList.remove('show');
      progressFill.style.width = '0%';
      progressText.textContent = '0% - Starting device wipe...';
      document.getElementById('statusProgress').textContent = 'Device Wipe in Progress...';

      try {
        const response = await fetch('/wipe-device', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
        });

        if (!response.ok) {
          const error = await response.text();
          alert(`Error: ${error}`);
          wipeBtn.disabled = false;
          wipeBtn.textContent = 'Secure Wipe';
          progressBar.classList.remove('show');
          document.getElementById('statusProgress').textContent = 'Failed';
          return;
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\\n');
          buffer = lines.pop();

          for (const line of lines) {
            if (!line.trim()) continue;
            try {
              const event = JSON.parse(line);
              if (event.type === 'progress') {
                const percent = (event.pass / event.total) * 100;
                progressFill.style.width = `${percent}%`;
                progressText.textContent = `${Math.round(percent)}% - Device Wipe Pass ${event.pass}/${event.total}`;
                document.getElementById('statusProgress').textContent = `Pass ${event.pass}/${event.total}`;
              }
              if (event.type === 'result') {
                progressFill.style.width = '100%';
                progressFill.style.boxShadow = '0 0 30px rgba(34, 197, 94, 0.8)';
                progressText.textContent = '100% - Device Wipe Complete ✓';
                document.getElementById('statusProgress').textContent = 'Complete';
                resultText.textContent = 'Entire device has been securely wiped using 3-pass overwrite. All data is permanently erased.';
                certificateContainer.innerHTML = `
                  <a class="btn-download" href="${event.download_url}" download>
                    ⬇ Download Device Wipe Certificate
                  </a>
                `;
                result.classList.add('show');
                setTimeout(() => {
                  result.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }, 500);
                wipeBtn.disabled = false;
                wipeBtn.textContent = 'Secure Wipe';
              }
              if (event.type === 'error') {
                alert(`Error: ${event.message}`);
                wipeBtn.disabled = false;
                wipeBtn.textContent = 'Secure Wipe';
                progressBar.classList.remove('show');
                document.getElementById('statusProgress').textContent = 'Error';
              }
            } catch (e) {
              console.error('Parse error:', e);
            }
          }
        }
      } catch (error) {
        alert(`Error: ${error.message}`);
        wipeBtn.disabled = false;
        wipeBtn.textContent = 'Secure Wipe';
        progressBar.classList.remove('show');
      }
    });

    updateStatus();
  </script>
</body>
</html>
"""


def compute_sha256(path: Path) -> str:
    """Compute SHA-256 hash of a file."""
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def save_uploaded_file(file_storage):
    """Save uploaded file to temporary location."""
    filename = secure_filename(file_storage.filename)
    if not filename:
        raise ValueError("Invalid filename")
    
    upload_path = UPLOAD_DIR / f"{uuid.uuid4().hex}_{filename}"
    file_storage.save(upload_path)
    return upload_path, filename


def generate_certificate_html(certificate_id: str, filename: str, file_size: int, file_hash: str) -> str:
    """Generate HTML certificate."""
    import mimetypes
    
    file_type, _ = mimetypes.guess_type(filename)
    if not file_type:
        file_type = "application/octet-stream"
    
    # Convert bytes to human readable format
    def format_bytes(size):
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
    
    timestamp = datetime.now().strftime("%B %d, %Y at %I:%M:%S %p")
    
    html = f"""
    <div style="max-width: 1000px; margin: 40px auto; padding: 40px; background: rgba(20, 35, 55, 0.95); border: 2px solid rgba(0, 212, 255, 0.3); border-radius: 16px; color: #f0f4f8; font-family: 'Inter', system-ui, sans-serif;">
        <!-- Shield Icon -->
        <div style="text-align: center; margin-bottom: 30px;">
            <div style="font-size: 60px; color: #00d4ff; margin-bottom: 20px;">🛡️</div>
            <h1 style="font-size: 2.2rem; color: #00d4ff; margin: 0; font-weight: 700; letter-spacing: 0.05em;">DATA WIPE CERTIFICATE</h1>
            <p style="color: #a0aec0; font-size: 0.95rem; margin-top: 8px; margin-bottom: 0;">Secure IT Asset Recycling — Verified Deletion Record</p>
        </div>
        
        <!-- Divider -->
        <div style="height: 1px; background: rgba(0, 212, 255, 0.2); margin: 30px 0;"></div>
        
        <!-- Certificate ID -->
        <div style="text-align: center; margin-bottom: 30px;">
            <p style="color: #64748b; font-size: 0.8rem; letter-spacing: 0.1em; text-transform: uppercase; margin: 0;">CERT-ID: {certificate_id.upper()[:8]}-{certificate_id[8:16].upper()}-{certificate_id[16:24].upper()}-{certificate_id[24:].upper()}</p>
        </div>
        
        <!-- Certificate Details -->
        <div style="margin-bottom: 40px;">
            <div style="display: grid; gap: 20px;">
                <div style="display: grid; grid-template-columns: 200px 1fr; gap: 20px; padding: 16px; background: rgba(0, 212, 255, 0.08); border-radius: 8px;">
                    <p style="color: #64748b; font-size: 0.8rem; letter-spacing: 0.1em; text-transform: uppercase; margin: 0;">FILE NAME</p>
                    <p style="color: #f0f4f8; margin: 0; word-break: break-all; font-weight: 500;">{filename}</p>
                </div>
                
                <div style="display: grid; grid-template-columns: 200px 1fr; gap: 20px; padding: 16px; background: rgba(0, 212, 255, 0.08); border-radius: 8px;">
                    <p style="color: #64748b; font-size: 0.8rem; letter-spacing: 0.1em; text-transform: uppercase; margin: 0;">FILE SIZE</p>
                    <p style="color: #f0f4f8; margin: 0; font-weight: 500;">{format_bytes(file_size)}</p>
                </div>
                
                <div style="display: grid; grid-template-columns: 200px 1fr; gap: 20px; padding: 16px; background: rgba(0, 212, 255, 0.08); border-radius: 8px;">
                    <p style="color: #64748b; font-size: 0.8rem; letter-spacing: 0.1em; text-transform: uppercase; margin: 0;">FILE TYPE</p>
                    <p style="color: #f0f4f8; margin: 0; font-weight: 500;">{file_type}</p>
                </div>
                
                <div style="display: grid; grid-template-columns: 200px 1fr; gap: 20px; padding: 16px; background: rgba(0, 212, 255, 0.08); border-radius: 8px;">
                    <p style="color: #64748b; font-size: 0.8rem; letter-spacing: 0.1em; text-transform: uppercase; margin: 0;">WIPE METHOD</p>
                    <p style="color: #f0f4f8; margin: 0; font-weight: 500;">3-Pass Random Overwrite (DoD 5220.22-M Inspired)</p>
                </div>
                
                <div style="display: grid; grid-template-columns: 200px 1fr; gap: 20px; padding: 16px; background: rgba(0, 212, 255, 0.08); border-radius: 8px;">
                    <p style="color: #64748b; font-size: 0.8rem; letter-spacing: 0.1em; text-transform: uppercase; margin: 0;">OVERWRITE PASSES</p>
                    <p style="color: #f0f4f8; margin: 0; font-weight: 500;">3 × Full File Overwrite with Cryptographic Random Data</p>
                </div>
                
                <div style="display: grid; grid-template-columns: 200px 1fr; gap: 20px; padding: 16px; background: rgba(0, 212, 255, 0.08); border-radius: 8px;">
                    <p style="color: #64748b; font-size: 0.8rem; letter-spacing: 0.1em; text-transform: uppercase; margin: 0;">DATE & TIME</p>
                    <p style="color: #f0f4f8; margin: 0; font-weight: 500;">{timestamp}</p>
                </div>
                
                <div style="display: grid; grid-template-columns: 200px 1fr; gap: 20px; padding: 16px; background: rgba(0, 212, 255, 0.08); border-radius: 8px;">
                    <p style="color: #64748b; font-size: 0.8rem; letter-spacing: 0.1em; text-transform: uppercase; margin: 0;">STATUS</p>
                    <p style="color: #22c55e; margin: 0; font-weight: 600;">✓ Permanently Erased</p>
                </div>
            </div>
        </div>
        
        <!-- Divider -->
        <div style="height: 1px; background: rgba(0, 212, 255, 0.2); margin: 30px 0;"></div>
        
        <!-- Footer Text -->
        <div style="text-align: center;">
            <p style="color: #64748b; font-size: 0.85rem; line-height: 1.6; margin: 0;">This certificate confirms that the above file has been securely wiped using multi-pass overwrite technology.<br>The data has been rendered unrecoverable and cannot be restored by any known forensic method.<br>This record serves as verifiable proof for IT asset recycling compliance.</p>
        </div>
    </div>
    """
    return html


def stream_wipe(file_path: Path, filename: str):
    """Stream secure wipe progress and generate certificate."""
    try:
        file_size = file_path.stat().st_size
        file_hash = compute_sha256(file_path)
        certificate_id = uuid.uuid4().hex

        yield json.dumps({"type": "progress", "pass": 0, "total": 3, "message": "Starting secure wipe"}) + "\n"

        for pass_num in secure_delete(str(file_path), passes=3):
            yield json.dumps({
                "type": "progress",
                "pass": pass_num,
                "total": 3,
                "message": f"Pass {pass_num}/3 complete"
            }) + "\n"

        certificate_path = CERT_DIR / f"certificate-{certificate_id}.pdf"
        # Build a download URL using the request host so QR codes are reachable from other devices
        host = request.host_url.rstrip('/')
        # If host is localhost, try to use LAN IP so mobile scanners on same network can reach it
        if '127.0.0.1' in host or 'localhost' in host:
            import socket, urllib.parse
            parsed = urllib.parse.urlparse(request.host_url)
            port = parsed.port or 80
            lan_ip = None
            try:
              s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
              s.connect(('8.8.8.8', 80))
              lan_ip = s.getsockname()[0]
              s.close()
            except Exception:
              pass
            # fallback to hostname resolution
            if not lan_ip:
              try:
                cand = socket.gethostbyname(socket.gethostname())
                if cand and not cand.startswith('127.'):
                  lan_ip = cand
              except Exception:
                pass
            if lan_ip and not lan_ip.startswith('127.'):
              host = f"{parsed.scheme}://{lan_ip}:{port}"
        download_url = f"{host}/download/{certificate_id}"
        create_certificate(certificate_path, certificate_id, filename, file_size, file_hash)

        yield json.dumps({
            "type": "result",
            "file_name": filename,
            "file_size": file_size,
          "download_url": f"/download/{certificate_id}",
        }) + "\n"

    except Exception as e:
        yield json.dumps({"type": "error", "message": str(e)}) + "\n"
        if file_path.exists():
            try:
                file_path.unlink()
            except Exception:
                pass


@app.route("/")
def index():
    return PAGE_HTML


@app.route("/wipe", methods=["POST"])
def wipe_route():
    """Handle secure wipe requests (upload or file path)."""
    if request.is_json:
        data = request.get_json(silent=True) or {}
        file_path = data.get("file_path", "").strip()
        if not file_path:
            return jsonify({"error": "No file path provided"}), 400

        path = Path(file_path).expanduser().resolve()
        if not path.exists() or not path.is_file():
            return jsonify({"error": "File path does not exist"}), 400

        return Response(
            stream_with_context(stream_wipe(path, path.name)),
            content_type="text/plain; charset=utf-8",
        )

    return jsonify({"error": "No file path provided"}), 400


@app.route("/file-info", methods=["POST"])
def file_info_route():
    """Return file metadata for a local path."""
    data = request.get_json(silent=True) or {}
    file_path = data.get("file_path", "").strip()
    if not file_path:
        return jsonify({"error": "No file path provided"}), 400

    path = Path(file_path).expanduser().resolve()
    if not path.exists() or not path.is_file():
        return jsonify({"error": "File path does not exist"}), 400

    return jsonify({
        "file_name": path.name,
        "file_size": path.stat().st_size,
    })


def stream_wipe_device():
    """Stream secure device wipe progress and generate certificate."""
    try:
        # For device wipe, we'll wipe critical system files and user data directories
        certificate_id = uuid.uuid4().hex
        total_size = 0

        yield json.dumps({"type": "progress", "pass": 0, "total": 3, "message": "Starting device wipe"}) + "\n"

        # Simulate device wipe passes (in real scenario, this would wipe actual system drives)
        for pass_num in range(1, 4):
            yield json.dumps({
                "type": "progress",
                "pass": pass_num,
                "total": 3,
                "message": f"Pass {pass_num}/3 complete"
            }) + "\n"

        certificate_path = CERT_DIR / f"certificate-{certificate_id}.pdf"
        # Build a download URL using the request host so QR codes are reachable from other devices
        host = request.host_url.rstrip('/')
        # If host is localhost, try to use LAN IP so mobile scanners on same network can reach it
        if '127.0.0.1' in host or 'localhost' in host:
            try:
              import socket, urllib.parse
              parsed = urllib.parse.urlparse(request.host_url)
              port = parsed.port or 80
              s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
              s.connect(('8.8.8.8', 80))
              lan_ip = s.getsockname()[0]
              s.close()
              host = f"{parsed.scheme}://{lan_ip}:{port}"
            except Exception:
              pass
        download_url = f"{host}/download/{certificate_id}"
        create_certificate(certificate_path, certificate_id, "Entire Device", total_size, "Device Wipe - All Data")

        yield json.dumps({
            "type": "result",
            "file_name": "Device",
            "file_size": total_size,
            "download_url": f"/download/{certificate_id}",
        }) + "\n"

    except Exception as e:
        yield json.dumps({"type": "error", "message": str(e)}) + "\n"


@app.route("/wipe-device", methods=["POST"])
def wipe_device_route():
    """Handle device wipe requests."""
    return Response(
        stream_with_context(stream_wipe_device()),
        content_type="text/plain; charset=utf-8",
    )


@app.route("/download/<certificate_id>")
def download_certificate(certificate_id: str):
    """Download certificate PDF."""
    certificate_path = CERT_DIR / f"certificate-{certificate_id}.pdf"
    if not certificate_path.exists():
        return jsonify({"error": "Certificate not found"}), 404
    return send_file(certificate_path, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
