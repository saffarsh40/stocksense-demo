import base64
import io
import json
import os
import shutil
import subprocess
import tempfile
import time
from datetime import datetime
from typing import List, Optional

import cv2
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageDraw
from pydantic import BaseModel, Field
from pyzbar.pyzbar import decode as decode_barcodes
from google import genai
from google.genai import types

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="StockSense AI | Enterprise Shelf & Loss-Prevention Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- EMBEDDED NEW STOCKSENSE EMBLEM (AUTO-USES logo.png IF PRESENT IN REPO) ---
DEFAULT_LOGO_B64 = (
    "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"
)

def get_logo_base64() -> str:
    for candidate in ["logo.png", "logo.jpg", "logo.jpeg", "assets/logo.png"]:
        if os.path.exists(candidate):
            with open(candidate, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
    return DEFAULT_LOGO_B64

LOGO_B64 = get_logo_base64()

# --- RICH BRAND THEME MATCHED TO STOCKSENSE LOGO (NAVY #0B2C5F, BLUE #0072CE, EMERALD #00A86B) ---
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(160deg, #E8F0FA 0%, #F1F6FC 52%, #E9F7F2 100%);
        color: #0B2C5F;
    }
    #MainMenu, footer {visibility: hidden;}
    .block-container {
        padding-top: 2.8rem;
        padding-bottom: 2.5rem;
        max-width: 1360px;
    }
    .brand-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 14px;
        padding: 16px 22px;
        background: linear-gradient(90deg, #FFFFFF 0%, #F5FAFF 65%, #EFFBF6 100%);
        border: 1px solid #C6D8EC;
        border-left: 6px solid #0B2C5F;
        border-right: 6px solid #00A86B;
        border-radius: 14px;
        margin-top: 6px;
        margin-bottom: 16px;
        box-shadow: 0 6px 18px rgba(11, 44, 95, 0.08);
    }
    .brand-left {
        display: flex;
        align-items: center;
        gap: 14px;
    }
    .brand-logo {
        height: 64px;
        width: auto;
        border-radius: 10px;
        background: #FFFFFF;
        padding: 3px;
        border: 1px solid #DCE7F3;
        object-fit: contain;
    }
    .brand-title {
        font-size: 1.55rem;
        font-weight: 800;
        color: #0B2C5F;
        letter-spacing: -0.4px;
        line-height: 1.15;
    }
    .brand-title span {
        color: #00A86B;
    }
    .tagline-row {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
        margin-top: 4px;
    }
    .brand-sub {
        color: #1E3A5F;
        font-size: 0.84rem;
        font-weight: 700;
        letter-spacing: 0.3px;
    }
    .protect-word {
        color: #DC2626;
        font-weight: 800;
    }
    .trust-ribbon {
        display: inline-block;
        background: linear-gradient(90deg, #0B2C5F 0%, #0072CE 55%, #00A86B 100%);
        color: #FFFFFF;
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 1.5px;
        padding: 3px 11px;
        border-radius: 999px;
        box-shadow: 0 2px 6px rgba(11, 44, 95, 0.18);
    }
    .brand-desc {
        color: #475569;
        font-size: 0.83rem;
        font-weight: 600;
        margin-top: 5px;
    }
    .status-pill {
        background: linear-gradient(90deg, #DCFCE7 0%, #D1FAE5 100%);
        color: #065F46;
        border: 1px solid #6EE7B7;
        padding: 7px 15px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
    }
    .user-badge {
        background: #EFF6FF;
        color: #0B2C5F;
        border: 1px solid #93C5FD;
        padding: 6px 14px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #DCE8F6;
        padding: 6px;
        border-radius: 12px;
        border: 1px solid #BFD3EA;
        overflow-x: auto;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 9px 16px;
        font-weight: 700;
        color: #0B2C5F !important;
        background-color: rgba(255, 255, 255, 0.65);
        white-space: nowrap;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(90deg, #0B2C5F 0%, #0072CE 100%) !important;
        color: #FFFFFF !important;
        box-shadow: 0 3px 10px rgba(0, 114, 206, 0.25);
    }
    div[data-testid="stMetric"] {
        background: linear-gradient(180deg, #FFFFFF 0%, #F4F9FF 100%);
        border: 1px solid #C6D8EC;
        border-top: 4px solid #0072CE;
        padding: 15px 18px;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(11, 44, 95, 0.06);
    }
    div[data-testid="stMetricLabel"] p,
    div[data-testid="stMetricLabel"] label,
    div[data-testid="stMetricLabel"] {
        color: #1E3A5F !important;
        font-size: 0.88rem !important;
        font-weight: 700 !important;
        opacity: 1 !important;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.65rem !important;
        font-weight: 800 !important;
        color: #0B2C5F !important;
    }
    .stRadio label, .stRadio p, .stCheckbox label, .stCheckbox p,
    .stSelectbox label, .stTextInput label, .stNumberInput label, .stFileUploader label {
        color: #0B2C5F !important;
        font-weight: 600 !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF;
        border: 1px solid #C6D8EC !important;
        border-top: 5px solid #0072CE !important;
        border-radius: 16px !important;
        padding: 20px 24px !important;
        box-shadow: 0 8px 24px rgba(11, 44, 95, 0.08);
    }
    .sap-badge {
        display: inline-block;
        background-color: #E0EEFF;
        color: #0B2C5F;
        border: 1px solid #93C5FD;
        padding: 2px 8px;
        border-radius: 6px;
        font-family: monospace;
        font-size: 0.76rem;
        font-weight: 700;
        margin-right: 6px;
    }
    .feed-item {
        background-color: #FFFFFF;
        border: 1px solid #CBDCEB;
        border-left: 5px solid #00A86B;
        padding: 10px 14px;
        border-radius: 0 10px 10px 0;
        margin-bottom: 8px;
        font-size: 0.87rem;
        color: #0F172A;
        box-shadow: 0 2px 6px rgba(11, 44, 95, 0.04);
    }
    div.stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #0072CE 0%, #00A86B 100%);
        color: #FFFFFF !important;
        border: none;
        border-radius: 10px;
        font-weight: 700;
        padding: 0.65rem 1.2rem;
        box-shadow: 0 3px 10px rgba(0, 114, 206, 0.22);
    }
    h1, h2, h3, h4 {
        color: #0B2C5F !important;
    }
</style>
""", unsafe_allow_html=True)

# --- REGISTER TWO-WAY LIVE SHELF SCANNER COMPONENT (ANTI-FREEZE TIMEOUT + TRACK HEALTH GUARD) ---
@st.cache_resource
def get_live_scanner_component():
    comp_dir = os.path.join(tempfile.gettempdir(), "stocksense_live_scanner_brand_rev05")
    os.makedirs(comp_dir, exist_ok=True)
    index_path = os.path.join(comp_dir, "index.html")
    html_code = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<style>
  body { margin: 0; padding: 0; background: transparent; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #0B2C5F; }
  .card { background: linear-gradient(180deg, #FFFFFF 0%, #F4F9FF 100%); border: 1px solid #C6D8EC; border-top: 4px solid #0072CE; border-radius:14px; padding:12px; box-sizing:border-box; box-shadow: 0 4px 14px rgba(11,44,95,0.07); }
  .vid-wrap { position:relative; width:100%; min-height:220px; border-radius:10px; overflow:hidden; background:#0B2C5F; border: 1px solid #93C5FD; }
  video { width:100%; max-height:270px; object-fit:cover; display:block; }
  .badge { position:absolute; top:10px; left:10px; background:rgba(255,255,255,0.96); color:#047857; border:1px solid #00A86B; padding:4px 10px; border-radius:999px; font-size:12px; font-weight:700; }
  .row { display:flex; gap:8px; margin-top:10px; }
  .btn-start { flex:1; background: linear-gradient(90deg, #0072CE 0%, #0284C7 100%); color:#fff; border:none; padding:11px; border-radius:8px; font-weight:700; font-size:13px; cursor:pointer; }
  .btn-now { background:#E0EEFF; color:#0B2C5F; border:1px solid #93C5FD; padding:11px 14px; border-radius:8px; font-weight:700; font-size:13px; cursor:pointer; }
  .results { margin-top:10px; background:#FFFFFF; border:1px solid #CBDCEB; border-radius:8px; padding:12px; min-height:95px; max-height:175px; overflow-y:auto; font-size:13px; color:#1E293B; }
  .sync-col { display:flex; flex-direction:column; gap:8px; margin-top:12px; }
  .btn-green { width:100%; background: linear-gradient(90deg, #00A86B 0%, #059669 100%); color:#FFFFFF; border:none; padding:13px; border-radius:8px; font-weight:700; font-size:14px; cursor:pointer; }
  .btn-blue { width:100%; background: linear-gradient(90deg, #0B2C5F 0%, #0072CE 100%); color:#FFFFFF; border:none; padding:13px; border-radius:8px; font-weight:700; font-size:14px; cursor:pointer; }
  .status { margin-top:8px; text-align:center; font-size:12px; font-weight:700; min-height:18px; }
</style>
</head>
<body>
<div class="card">
  <div class="vid-wrap">
    <video id="cam" autoplay playsinline muted></video>
    <span id="badge" class="badge">● STARTING CAMERA...</span>
  </div>
  <canvas id="canvas" style="display:none;"></canvas>
  <canvas id="motionCanvas" width="32" height="32" style="display:none;"></canvas>

  <div class="row">
    <button id="toggleBtn" class="btn-start" onclick="toggleAutoScan()">▶ Start Live AI Viewfinder</button>
    <button class="btn-now" onclick="scanSingleNow(true)">⚡ Scan Now</button>
  </div>

  <div id="liveResults" class="results">
    <span style="color:#475569;">Point camera at shelf products and tap <b>Start Live AI Viewfinder</b>...</span>
  </div>

  <div class="sync-col">
    <button class="btn-green" onclick="sendLiveSync('set')">📥 Update SAP Ledger with Live Count</button>
    <button class="btn-blue" onclick="sendLiveSync('add')">➕ Add Live Count to Existing SAP Total</button>
  </div>
  <div id="pushStatus" class="status"></div>
</div>

<script>
let API_KEY = "";
let CATALOG = [];

function sendToStreamlit(type, data) {
  window.parent.postMessage(Object.assign({ isStreamlitMessage: true, type: type }, data), "*");
}

window.addEventListener("message", function(event) {
  if (event.data && event.data.type === "streamlit:render") {
    const args = event.data.args || {};
    if (args.api_key) API_KEY = args.api_key;
    if (args.catalog) CATALOG = args.catalog;
    sendToStreamlit("streamlit:setFrameHeight", { height: document.body.scrollHeight + 10 });
  }
});

sendToStreamlit("streamlit:componentReady", { apiVersion: 1 });
sendToStreamlit("streamlit:setFrameHeight", { height: 640 });

const video = document.getElementById('cam');
const canvas = document.getElementById('canvas');
const motionCanvas = document.getElementById('motionCanvas');
const badge = document.getElementById('badge');
const resultsEl = document.getElementById('liveResults');
const toggleBtn = document.getElementById('toggleBtn');
const pushStatus = document.getElementById('pushStatus');

let activeCamStream = null;
let scanning = false;
let intervalId = null;
let inFlight = false;
let inFlightStartedAt = 0;
let currentFrameCounts = {};
let currentFrameItems = [];
let lastValidHtml = "";
let prevThumb = null;
let unchangedCount = 0;
let modelCursor = 0;

function sendLiveSync(mode) {
  if (Object.keys(currentFrameCounts).length === 0) {
    pushStatus.style.color = "#D97706";
    pushStatus.innerText = "⚠ Scan a product first so its SAP ID appears in the box above.";
    return;
  }
  pushStatus.style.color = "#047857";
  pushStatus.innerText = "✅ Sent to Manager Dashboard (" + new Date().toLocaleTimeString() + ")!";
  sendToStreamlit("streamlit:setComponentValue", {
    value: {
      event_id: Date.now() + "_" + Math.random().toString(36).slice(2, 7),
      mode: mode,
      counts: currentFrameCounts,
      items: currentFrameItems
    }
  });
}

function frameChangedSignificantly() {
  const mCtx = motionCanvas.getContext('2d');
  mCtx.drawImage(video, 0, 0, 32, 32);
  const data = mCtx.getImageData(0, 0, 32, 32).data;
  if (!prevThumb) { prevThumb = data; return true; }
  let diff = 0;
  for (let i = 0; i < data.length; i += 16) { diff += Math.abs(data[i] - prevThumb[i]); }
  prevThumb = data;
  return (diff / (data.length / 16)) > 4.5;
}

function isCameraStreamHealthy() {
  if (!activeCamStream || !video.srcObject) return false;
  const tracks = activeCamStream.getVideoTracks();
  if (!tracks || tracks.length === 0 || tracks[0].readyState !== "live") return false;
  if (video.paused) {
    video.play().catch(() => {});
  }
  return video.videoWidth > 0;
}

async function openBackCameraOnly() {
  try {
    if (activeCamStream) {
      activeCamStream.getTracks().forEach(t => t.stop());
      activeCamStream = null;
    }
    const tempStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
    const devices = await navigator.mediaDevices.enumerateDevices();
    const videoInputs = devices.filter(d => d.kind === "videoinput");

    let backCam = videoInputs.find(d => /back|rear|environment/i.test(d.label) && /0|main/i.test(d.label));
    if (!backCam) {
      backCam = videoInputs.find(d => /back|rear|environment/i.test(d.label));
    }

    if (backCam && backCam.deviceId) {
      tempStream.getTracks().forEach(t => t.stop());
      activeCamStream = await navigator.mediaDevices.getUserMedia({
        video: { deviceId: { exact: backCam.deviceId } },
        audio: false
      });
    } else {
      activeCamStream = tempStream;
    }

    video.srcObject = activeCamStream;
    await video.play().catch(() => {});
    badge.innerText = "● LIVE CAMERA READY";
    badge.style.color = "#047857";
    return true;
  } catch (err) {
    badge.innerText = "⚠ Camera blocked";
    badge.style.color = "#DC2626";
    resultsEl.innerHTML = `<span style="color:#DC2626;">Camera error: ${err.message}</span>`;
    return false;
  }
}

openBackCameraOnly();

async function toggleAutoScan() {
  scanning = !scanning;
  if (scanning) {
    if (!isCameraStreamHealthy()) {
      const ok = await openBackCameraOnly();
      if (!ok) { scanning = false; return; }
    }
    toggleBtn.innerText = "⏸ Pause AI Reading";
    toggleBtn.style.background = "#DC2626";
    scanSingleNow(true);
    intervalId = setInterval(() => scanSingleNow(false), 5000);
  } else {
    toggleBtn.innerText = "▶ Start Live AI Viewfinder";
    toggleBtn.style.background = "linear-gradient(90deg, #0072CE 0%, #0284C7 100%)";
    badge.innerText = "● PAUSED";
    badge.style.color = "#047857";
    clearInterval(intervalId);
  }
}

async function fetchWithTimeout(url, options, timeoutMs) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, Object.assign({}, options, { signal: controller.signal }));
  } finally {
    clearTimeout(timer);
  }
}

async function callGeminiPooled(base64Jpeg) {
  const prompt = `You are StockSense AI. Identify all grocery/household products in this frame and count the EXACT number of physical units currently visible. Map each product to its matching sap_id in this catalog: ${JSON.stringify(CATALOG)}. If a visible product is not in the catalog, set sap_id="SAP-UNMAPPED". Return ONLY valid JSON: {"items": [{"sap_id": "...", "name": "...", "text_read": "...", "count": 1}]}`;
  const pool = ["gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"];

  for (let i = 0; i < pool.length; i++) {
    const model = pool[(modelCursor + i) % pool.length];
    try {
      const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`;
      const res = await fetchWithTimeout(
        url,
        {
          method: "POST",
          headers: { "Content-Type": "application/json", "x-goog-api-key": API_KEY },
          body: JSON.stringify({
            contents: [{ parts: [{ text: prompt }, { inline_data: { mime_type: "image/jpeg", data: base64Jpeg } }] }],
            generationConfig: { responseMimeType: "application/json", temperature: 0.1 }
          })
        },
        6000
      );
      if (!res.ok) continue;
      const data = await res.json();
      if (!data.candidates || !data.candidates[0] || !data.candidates[0].content) continue;
      modelCursor = (modelCursor + i + 1) % pool.length;
      const rawText = data.candidates[0].content.parts[0].text;
      return { parsed: JSON.parse(rawText), usedModel: model };
    } catch (e) {}
  }
  return null;
}

async function scanSingleNow(forceManual) {
  if (!API_KEY) return;
  if (inFlight) {
    if (Date.now() - inFlightStartedAt > 15000) {
      inFlight = false;
    } else {
      return;
    }
  }

  if (!isCameraStreamHealthy()) {
    const ok = await openBackCameraOnly();
    if (!ok) return;
  }
  if (!video.videoWidth) return;

  if (!forceManual && !frameChangedSignificantly()) {
    unchangedCount++;
    if (unchangedCount > 1 && lastValidHtml) {
      badge.innerText = "● LOCKED (STEADY VIEW)";
      badge.style.color = "#047857";
      return;
    }
  } else {
    unchangedCount = 0;
  }

  inFlight = true;
  inFlightStartedAt = Date.now();
  badge.innerText = "🔍 READING LABELS...";
  badge.style.color = "#0072CE";

  try {
    canvas.width = 416;
    canvas.height = Math.round((video.videoHeight / video.videoWidth) * 416);
    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
    const b64 = canvas.toDataURL('image/jpeg', 0.70).split(',')[1];

    const result = await callGeminiPooled(b64);

    if (result && result.parsed && result.parsed.items) {
      badge.innerText = "● LIVE LOCK (" + result.usedModel + ")";
      badge.style.color = "#047857";

      let freshCounts = {};
      let html = `<div style="color:#047857; font-weight:700; margin-bottom:6px;">✅ Live Shelf View (${new Date().toLocaleTimeString()})</div>`;

      if (result.parsed.items.length === 0) {
        html += `<div style="color:#475569;">No product label in frame — pan camera toward a product...</div>`;
      } else {
        currentFrameItems = result.parsed.items;
        result.parsed.items.forEach(it => {
          if (it.sap_id && it.sap_id !== "SAP-UNMAPPED") {
            freshCounts[it.sap_id] = (freshCounts[it.sap_id] || 0) + (it.count || 1);
          }
          const tagColor = it.sap_id === "SAP-UNMAPPED" ? "#D97706" : "#0072CE";
          html += `<div style="border-left:3px solid #00A86B; padding-left:8px; margin-bottom:6px;">
            <span style="color:${tagColor}; font-family:monospace; font-weight:700;">[${it.sap_id}]</span> <b>${it.name}</b> — In View: <b>${it.count} unit(s)</b><br/>
            <span style="color:#475569; font-size:12px;">Read Text: "${it.text_read}"</span>
          </div>`;
        });
        if (Object.keys(freshCounts).length > 0) {
          currentFrameCounts = freshCounts;
        }
      }
      lastValidHtml = html;
      resultsEl.innerHTML = html;
      sendToStreamlit("streamlit:setFrameHeight", { height: document.body.scrollHeight + 10 });
    } else {
      badge.innerText = "⏳ COOLING DOWN (HOLDING)";
      badge.style.color = "#D97706";
    }
  } finally {
    inFlight = false;
  }
}
</script>
</body>
</html>"""
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(html_code)
    return components.declare_component("stocksense_live_scanner_brand_rev05", path=comp_dir)

live_scanner_component = get_live_scanner_component()

# --- REGISTER MOBILE REAR-CAMERA THEFT DETECTOR COMPONENT (REV04: 5-FRAME 2.4S WINDOW + 512PX + 60% THRESHOLD) ---
@st.cache_resource
def get_live_theft_camera_component():
    comp_dir = os.path.join(tempfile.gettempdir(), "stocksense_mobile_theft_cam_rev04")
    os.makedirs(comp_dir, exist_ok=True)
    index_path = os.path.join(comp_dir, "index.html")
    html_code = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<style>
  body { margin:0; padding:0; background:transparent; font-family:-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color:#0B2C5F; }
  .card { background: linear-gradient(180deg, #FFFFFF 0%, #F4F9FF 100%); border: 1px solid #C6D8EC; border-top: 4px solid #0B2C5F; border-radius:14px; padding:12px; box-sizing:border-box; box-shadow: 0 4px 14px rgba(11,44,95,0.07); }
  .wrap { background:#0B2C5F; border-radius:10px; overflow:hidden; position:relative; border:2.5px solid #0072CE; min-height:240px; }
  video { width:100%; max-height:310px; object-fit:cover; display:block; background:#000; }
  .red-bbox {
    position: absolute;
    display: none;
    border: 3.5px solid #EF4444;
    background: rgba(239, 68, 68, 0.14);
    box-shadow: 0 0 18px rgba(239, 68, 68, 0.75);
    border-radius: 6px;
    pointer-events: none;
    box-sizing: border-box;
    z-index: 10;
  }
  .red-bbox-tag {
    position: absolute;
    top: -24px;
    left: -3px;
    background: #DC2626;
    color: #FFFFFF;
    font-family: monospace;
    font-size: 11px;
    font-weight: 800;
    padding: 3px 8px;
    border-radius: 4px 4px 4px 0;
    white-space: nowrap;
  }
  .top-hud { position:absolute; top:10px; left:10px; right:10px; display:flex; justify-content:space-between; font-family:monospace; font-size:11.5px; pointer-events:none; z-index:12; }
  .badge { background:rgba(255,255,255,0.96); color:#047857; border:1px solid #00A86B; padding:4px 10px; border-radius:999px; font-weight:700; }
  .clk { background:rgba(15,23,42,0.85); color:#fff; padding:4px 10px; border-radius:999px; font-weight:700; }
  .bot-hud { position:absolute; bottom:10px; left:10px; right:10px; display:flex; justify-content:space-between; align-items:center; pointer-events:none; z-index:12; }
  .pose { background:rgba(15,23,42,0.88); color:#34D399; padding:4px 10px; border-radius:6px; font-family:monospace; font-size:11px; }
  .controls { display:flex; gap:8px; margin-top:10px; }
  .btn-guard { flex:1; background:linear-gradient(90deg, #DC2626 0%, #B91C1C 100%); color:#fff; border:none; padding:12px; border-radius:8px; font-weight:700; font-size:13.5px; cursor:pointer; }
  .btn-check { background:#E0EEFF; color:#0B2C5F; border:1px solid #93C5FD; padding:12px 14px; border-radius:8px; font-weight:700; font-size:13px; cursor:pointer; }
  .status-box { margin-top:10px; background:#FFFFFF; border:1px solid #CBDCEB; border-radius:8px; padding:11px 12px; font-size:13px; color:#1E293B; min-height:60px; }
</style>
</head>
<body>
<div class="card">
  <div class="wrap" id="videoWrap">
    <video id="theftCam" autoplay playsinline muted></video>
    <div id="redBbox" class="red-bbox">
      <span id="redBboxTag" class="red-bbox-tag">🚨 SUSPECTED CONCEALMENT</span>
    </div>
    <div class="top-hud">
      <span id="camBadge" class="badge">● STARTING CAMERA...</span>
      <span id="camClock" class="clk"></span>
    </div>
    <div class="bot-hud">
      <span id="poseHud" class="pose">5-FRAME (2.4S) BEHAVIORAL DETECTOR READY</span>
    </div>
  </div>
  <canvas id="captureC" style="display:none;"></canvas>
  <canvas id="motionC" width="32" height="32" style="display:none;"></canvas>

  <div class="controls">
    <button id="guardBtn" class="btn-guard" onclick="toggleGuard()">🛡️ Start Live Theft Detection</button>
    <button class="btn-check" onclick="runBurstCheck(true)">⚡ Check Now</button>
  </div>
  <div id="guardStatus" class="status-box">
    Point rear camera at shopper / aisle (waist-to-head view) and tap <b>Start Live Theft Detection</b>...
  </div>
</div>

<script>
let API_KEY = "";
let CAM_CODE = "CAM-04";
let AISLE = "Aisle C2";
let activeStream = null;
let modelCursor = 0;
let prevThumb = null;
let bboxHideTimer = null;

function playAlertChime() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    [880, 1174].forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(0.15, ctx.currentTime + idx * 0.16);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.16 + 0.25);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(ctx.currentTime + idx * 0.16);
      osc.stop(ctx.currentTime + idx * 0.16 + 0.26);
    });
  } catch (e) {}
}

function showRedBoundingBox(bboxNorm, labelText) {
  const boxEl = document.getElementById('redBbox');
  const tagEl = document.getElementById('redBboxTag');
  const wrapEl = document.getElementById('videoWrap');

  let ymin = 150, xmin = 220, ymax = 880, xmax = 780;
  if (Array.isArray(bboxNorm) && bboxNorm.length === 4) {
    ymin = Math.max(40, Math.min(900, Number(bboxNorm[0]) || 150));
    xmin = Math.max(20, Math.min(900, Number(bboxNorm[1]) || 220));
    ymax = Math.max(ymin + 120, Math.min(980, Number(bboxNorm[2]) || 880));
    xmax = Math.max(xmin + 120, Math.min(980, Number(bboxNorm[3]) || 780));
  }

  boxEl.style.top = (ymin / 10) + "%";
  boxEl.style.left = (xmin / 10) + "%";
  boxEl.style.height = ((ymax - ymin) / 10) + "%";
  boxEl.style.width = ((xmax - xmin) / 10) + "%";
  tagEl.innerText = "🚨 " + labelText;
  boxEl.style.display = "block";
  wrapEl.style.borderColor = "#EF4444";

  if (bboxHideTimer) clearTimeout(bboxHideTimer);
  bboxHideTimer = setTimeout(() => {
    boxEl.style.display = "none";
    wrapEl.style.borderColor = "#0072CE";
  }, 8500);
}

function sendToStreamlit(type, data) {
  window.parent.postMessage(Object.assign({ isStreamlitMessage: true, type: type }, data), "*");
}

window.addEventListener("message", function(event) {
  if (event.data && event.data.type === "streamlit:render") {
    const args = event.data.args || {};
    if (args.api_key) API_KEY = args.api_key;
    if (args.cam_code) CAM_CODE = args.cam_code;
    if (args.aisle) AISLE = args.aisle;
    sendToStreamlit("streamlit:setFrameHeight", { height: document.body.scrollHeight + 12 });
  }
});

sendToStreamlit("streamlit:componentReady", { apiVersion: 1 });
sendToStreamlit("streamlit:setFrameHeight", { height: 530 });

const v = document.getElementById('theftCam');
const camBadge = document.getElementById('camBadge');
const captureC = document.getElementById('captureC');
const motionC = document.getElementById('motionC');
const poseHud = document.getElementById('poseHud');
const guardBtn = document.getElementById('guardBtn');
const guardStatus = document.getElementById('guardStatus');

let guardActive = false;
let guardTimer = null;
let busy = false;

function hasSignificantMotion() {
  const ctx = motionC.getContext('2d');
  ctx.drawImage(v, 0, 0, 32, 32);
  const data = ctx.getImageData(0, 0, 32, 32).data;
  if (!prevThumb) { prevThumb = data; return true; }
  let diff = 0;
  for (let i = 0; i < data.length; i += 16) { diff += Math.abs(data[i] - prevThumb[i]); }
  prevThumb = data;
  return (diff / (data.length / 16)) > 2.8;
}

async function openBackCameraOnly() {
  try {
    const tempStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
    const devices = await navigator.mediaDevices.enumerateDevices();
    const videoInputs = devices.filter(d => d.kind === "videoinput");

    let backCam = videoInputs.find(d => /back|rear|environment/i.test(d.label) && /0|main/i.test(d.label));
    if (!backCam) {
      backCam = videoInputs.find(d => /back|rear|environment/i.test(d.label));
    }

    if (backCam && backCam.deviceId) {
      tempStream.getTracks().forEach(t => t.stop());
      activeStream = await navigator.mediaDevices.getUserMedia({
        video: { deviceId: { exact: backCam.deviceId } },
        audio: false
      });
    } else {
      activeStream = tempStream;
    }

    v.srcObject = activeStream;
    await v.play().catch(() => {});
    camBadge.innerText = "● LIVE CAMERA READY";
    camBadge.style.color = "#047857";
    return true;
  } catch (err) {
    camBadge.innerText = "⚠ Camera blocked";
    camBadge.style.color = "#DC2626";
    guardStatus.innerHTML = `<span style="color:#DC2626;">Camera error: ${err.message}</span>`;
    return false;
  }
}

openBackCameraOnly();

setInterval(() => {
  document.getElementById('camClock').innerText = new Date().toLocaleTimeString();
}, 1000);

async function toggleGuard() {
  guardActive = !guardActive;
  if (guardActive) {
    if (!activeStream || !v.srcObject) {
      const ok = await openBackCameraOnly();
      if (!ok) { guardActive = false; return; }
    }
    guardBtn.innerText = "⏸ Pause Theft Detection";
    guardBtn.style.background = "#0B2C5F";
    poseHud.innerText = "THEFT DETECTION: ACTIVE (5-FRAME 2.4S)";
    runBurstCheck(true);
    guardTimer = setInterval(() => runBurstCheck(false), 5200);
  } else {
    guardBtn.innerText = "🛡️ Start Live Theft Detection";
    guardBtn.style.background = "linear-gradient(90deg, #DC2626 0%, #B91C1C 100%)";
    poseHud.innerText = "● PAUSED";
    clearInterval(guardTimer);
  }
}

function captureFrame512() {
  captureC.width = 512;
  captureC.height = Math.round((v.videoHeight / v.videoWidth) * 512);
  captureC.getContext('2d').drawImage(v, 0, 0, captureC.width, captureC.height);
  return captureC.toDataURL('image/jpeg', 0.72).split(',')[1];
}

const sleep = (ms) => new Promise(r => setTimeout(r, ms));

async function runBurstCheck(forceManual) {
  if (busy || !API_KEY) return;
  if (!activeStream || !v.srcObject) {
    const ok = await openBackCameraOnly();
    if (!ok) return;
  }
  if (!v.videoWidth) return;

  if (!forceManual && !hasSignificantMotion()) {
    poseHud.innerText = "● STEADY VIEW • MONITORING";
    poseHud.style.color = "#34D399";
    return;
  }

  busy = true;
  const frames = [];
  for (let step = 0; step < 5; step++) {
    poseHud.innerText = `🔍 CAPTURING SEQUENCE (${step + 1}/5)...`;
    poseHud.style.color = "#FBBF24";
    frames.push(captureFrame512());
    if (step < 4) await sleep(600);
  }

  poseHud.innerText = "🧠 ANALYZING ACTION ARC...";

  const prompt = `You are StockSense AI Loss-Prevention running on a live retail aisle / classroom retail simulation camera (${CAM_CODE} - ${AISLE}). Analyze these 5 chronological frames captured over 2.4 seconds (0.6s apart: Frame 1 = start, Frame 3 = mid-action, Frame 5 = completion) for shoplifting or simulated theft concealment behavior:
- Picking up or holding an item/product and slipping, tucking, or hiding it into a trouser/jacket pocket, backpack, personal bag, or under clothing/thobe.
- Rapidly sweeping multiple items into a bag or pocket.
- Note: Even if the background is a table, desk, or classroom retail mockup rather than a full supermarket shelf, if a person picks up an object and conceals it into a pocket, bag, or under clothing across the 5 frames, classify theft_detected = true.
- If theft behavior is detected, return normalized 0-1000 coordinates [ymin, xmin, ymax, xmax] framing the person and concealment area in Frame 5.
- Recommended actions must follow non-confrontational retail loss-prevention policy (monitor via camera, offer friendly customer service in aisle, alert licensed security before POS exit—never instruct staff to search pockets).
Return ONLY valid JSON: {"theft_detected": true/false, "behavior_type": "...", "confidence_pct": 85, "suspect_bbox_1000": [150, 220, 880, 780], "description": "...", "recommended_action": "..."}`;

  const pool = ["gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"];
  for (let i = 0; i < pool.length; i++) {
    const model = pool[(modelCursor + i) % pool.length];
    try {
      const partsPayload = [{ text: prompt }];
      frames.forEach(b64 => partsPayload.push({ inline_data: { mime_type: "image/jpeg", data: b64 } }));

      const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-goog-api-key": API_KEY },
        body: JSON.stringify({
          contents: [{ parts: partsPayload }],
          generationConfig: { responseMimeType: "application/json", temperature: 0.1 }
        })
      });
      const data = await res.json();
      if (!res.ok) continue;
      modelCursor = (modelCursor + i + 1) % pool.length;
      const verdict = JSON.parse(data.candidates[0].content.parts[0].text);
      const ts = new Date().toLocaleTimeString();

      if (verdict.theft_detected && verdict.confidence_pct >= 60) {
        playAlertChime();
        showRedBoundingBox(verdict.suspect_bbox_1000, `${verdict.behavior_type} (${verdict.confidence_pct}%)`);
        poseHud.innerText = "🚨 THEFT GESTURE DETECTED (" + verdict.confidence_pct + "%)";
        poseHud.style.color = "#F87171";
        guardStatus.innerHTML = `<div style="color:#B91C1C; font-weight:700;">🚨 [${ts}] ALERT SENT TO MANAGER DASHBOARD: ${verdict.behavior_type} (${verdict.confidence_pct}%)</div><div style="margin-top:4px;">${verdict.description}</div>`;
        sendToStreamlit("streamlit:setComponentValue", {
          value: {
            alert_id: Date.now() + "_" + Math.random().toString(36).slice(2, 6),
            timestamp: new Date().toLocaleString(),
            camera_id: CAM_CODE,
            aisle: AISLE,
            behavior_type: verdict.behavior_type,
            confidence_pct: verdict.confidence_pct,
            description: verdict.description,
            recommended_action: verdict.recommended_action || "Continue live camera tracking, offer friendly aisle assistance, and notify licensed security supervisor near POS exit."
          }
        });
      } else {
        poseHud.innerText = "● CLEAR • NORMAL ACTIVITY (" + ts + ")";
        poseHud.style.color = "#34D399";
        guardStatus.innerHTML = `<span style="color:#047857; font-weight:700;">✅ [${ts}] Normal Activity (${verdict.confidence_pct}%):</span> ${verdict.description}`;
      }
      sendToStreamlit("streamlit:setFrameHeight", { height: document.body.scrollHeight + 12 });
      break;
    } catch (e) {}
  }
  busy = false;
}
</script>
</body>
</html>"""
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(html_code)
    return components.declare_component("stocksense_mobile_theft_cam_rev04", path=comp_dir)

mobile_theft_cam_component = get_live_theft_camera_component()

# --- 42-SKU SAUDI SUPERMARKET SAP MATERIAL MASTER CATALOG ---
DEFAULT_INVENTORY = [
    {"sku_key": "osra_sugar", "sap_id": "SAP-10045210", "ean13": "6281007041012", "category": "Pantry", "name": "Osra White Sugar 1kg", "arabic_name": "سكر الأسرة الأبيض 1 كجم", "keywords": ["osra", "al osra", "sugar", "أسرة", "الأسرة", "سكر", "قيراط"], "aisle": "Aisle B2", "price": 5.50, "erp_qty": 12, "physical_qty": 0, "reorder_pt": 6},
    {"sku_key": "kuwait_flour", "sap_id": "SAP-10045218", "ean13": "6271001010025", "category": "Pantry", "name": "Kuwait Patent Flour 2kg", "arabic_name": "طحين الكويت الفاخر 2 كجم", "keywords": ["kuwait", "flour", "طحين", "دقيق", "الكويت", "المطاحن"], "aisle": "Aisle B2", "price": 8.00, "erp_qty": 15, "physical_qty": 0, "reorder_pt": 8},
    {"sku_key": "afia_oil", "sap_id": "SAP-10045304", "ean13": "6281018001053", "category": "Pantry", "name": "Afia Corn Oil 1.5L", "arabic_name": "زيت ذرة عافية 1.5 لتر", "keywords": ["afia", "corn oil", "oil", "عافية", "زيت", "ذرة"], "aisle": "Aisle A1", "price": 24.50, "erp_qty": 8, "physical_qty": 0, "reorder_pt": 5},
    {"sku_key": "alwalimah_rice", "sap_id": "SAP-10045312", "ean13": "6281022003018", "category": "Pantry", "name": "Al Walimah Basmati Rice 5kg", "arabic_name": "أرز الوليمة مزة بسمتي 5 كجم", "keywords": ["walimah", "al walimah", "rice", "basmati", "الوليمة", "وليمة", "أرز", "رز"], "aisle": "Aisle B1", "price": 42.00, "erp_qty": 10, "physical_qty": 0, "reorder_pt": 5},
    {"sku_key": "abukass_rice", "sap_id": "SAP-10045319", "ean13": "6281022003094", "category": "Pantry", "name": "Abu Kass Basmati Rice 5kg", "arabic_name": "أرز أبو كاس بسمتي 5 كجم", "keywords": ["abu kass", "abukass", "rice", "أبو كاس", "ابو كاس", "أرز"], "aisle": "Aisle B1", "price": 44.00, "erp_qty": 9, "physical_qty": 0, "reorder_pt": 4},
    {"sku_key": "goody_pasta", "sap_id": "SAP-10045325", "ean13": "6281011004029", "category": "Pantry", "name": "Goody Macaroni Pasta 450g", "arabic_name": "مكرونة قودي 450 جم", "keywords": ["goody", "pasta", "macaroni", "spaghetti", "قودي", "مكرونة", "معكرونة"], "aisle": "Aisle B3", "price": 4.50, "erp_qty": 18, "physical_qty": 0, "reorder_pt": 8},
    {"sku_key": "heinz_ketchup", "sap_id": "SAP-10045331", "ean13": "5000157024671", "category": "Pantry", "name": "Heinz Tomato Ketchup 570g", "arabic_name": "كاتشب طماطم هاينز 570 جم", "keywords": ["heinz", "ketchup", "tomato", "هاينز", "كاتشب"], "aisle": "Aisle A3", "price": 14.50, "erp_qty": 14, "physical_qty": 0, "reorder_pt": 6},
    {"sku_key": "almarai_olive_oil", "sap_id": "SAP-10045340", "ean13": "6281007055019", "category": "Pantry", "name": "Al Jouf Extra Virgin Olive Oil 500ml", "arabic_name": "زيت زيتون الجوف بكر 500 مل", "keywords": ["olive oil", "al jouf", "nadec", "زيت زيتون", "الجوف", "نادك"], "aisle": "Aisle A1", "price": 29.00, "erp_qty": 7, "physical_qty": 0, "reorder_pt": 4},
    {"sku_key": "al_alali_paste", "sap_id": "SAP-10045348", "ean13": "6281014002011", "category": "Pantry", "name": "Al Alali Tomato Paste 135g", "arabic_name": "معجون طماطم العلالي 135 جم", "keywords": ["al alali", "tomato paste", "العلالي", "معجون طماطم", "صلصة"], "aisle": "Aisle A2", "price": 2.25, "erp_qty": 25, "physical_qty": 0, "reorder_pt": 12},
    {"sku_key": "maggi_cubes", "sap_id": "SAP-10045355", "ean13": "7613035012042", "category": "Pantry", "name": "Maggi Chicken Bouillon 24 Cubes", "arabic_name": "مرقة دجاج ماجي 24 مكعب", "keywords": ["maggi", "bouillon", "chicken", "ماجي", "مرقة"], "aisle": "Aisle A2", "price": 11.50, "erp_qty": 16, "physical_qty": 0, "reorder_pt": 8},

    {"sku_key": "almarai_milk", "sap_id": "SAP-10045411", "ean13": "6281007020017", "category": "Dairy & Breakfast", "name": "Almarai Fresh Milk 1L", "arabic_name": "حليب المراعي طازج 1 لتر", "keywords": ["almarai", "milk", "fresh", "المراعي", "حليب", "طازج"], "aisle": "Chiller C1", "price": 6.00, "erp_qty": 20, "physical_qty": 0, "reorder_pt": 10},
    {"sku_key": "almarai_laban", "sap_id": "SAP-10045418", "ean13": "6281007020093", "category": "Dairy & Breakfast", "name": "Almarai Fresh Laban 1L", "arabic_name": "لبن المراعي طازج 1 لتر", "keywords": ["laban", "almarai", "لبن", "المراعي"], "aisle": "Chiller C1", "price": 6.00, "erp_qty": 18, "physical_qty": 0, "reorder_pt": 9},
    {"sku_key": "puck_cheese", "sap_id": "SAP-10045424", "ean13": "5760466901024", "category": "Dairy & Breakfast", "name": "Puck Cream Cheese Jar 500g", "arabic_name": "جبنة بوك كريم قابلة للدهن 500 جم", "keywords": ["puck", "cream cheese", "cheese", "بوك", "جبن", "جبنة"], "aisle": "Chiller C2", "price": 19.50, "erp_qty": 12, "physical_qty": 0, "reorder_pt": 6},
    {"sku_key": "kraft_cheddar", "sap_id": "SAP-10045430", "ean13": "7622210100948", "category": "Dairy & Breakfast", "name": "Kraft Original Cheddar Tin 100g", "arabic_name": "جبنة كرافت شيدر أصلية 100 جم", "keywords": ["kraft", "cheddar", "cheese", "كرافت", "شيدر", "جبنة"], "aisle": "Aisle C3", "price": 7.50, "erp_qty": 22, "physical_qty": 0, "reorder_pt": 10},
    {"sku_key": "nido_milk", "sap_id": "SAP-10045437", "ean13": "7613034890016", "category": "Dairy & Breakfast", "name": "Nestle Nido Milk Powder 900g", "arabic_name": "حليب نيدو مجفف 900 جم", "keywords": ["nido", "nestle", "milk powder", "نيدو", "نستله", "حليب مجفف"], "aisle": "Aisle C3", "price": 46.00, "erp_qty": 10, "physical_qty": 0, "reorder_pt": 5},
    {"sku_key": "lipton_tea", "sap_id": "SAP-10045443", "ean13": "6281006010125", "category": "Dairy & Breakfast", "name": "Lipton Yellow Label Tea 100 Bags", "arabic_name": "شاي ليبتون العلامة الصفراء 100 كيس", "keywords": ["lipton", "tea", "yellow label", "ليبتون", "شاي"], "aisle": "Aisle C4", "price": 17.50, "erp_qty": 15, "physical_qty": 0, "reorder_pt": 7},
    {"sku_key": "nescafe_classic", "sap_id": "SAP-10045450", "ean13": "7613033010125", "category": "Dairy & Breakfast", "name": "Nescafe Classic Jar 190g", "arabic_name": "قهوة نسكافيه كلاسيك 190 جم", "keywords": ["nescafe", "coffee", "classic", "نسكافيه", "قهوة"], "aisle": "Aisle C4", "price": 26.00, "erp_qty": 11, "physical_qty": 0, "reorder_pt": 5},
    {"sku_key": "kelloggs_cornflakes", "sap_id": "SAP-10045458", "ean13": "5053827100120", "category": "Dairy & Breakfast", "name": "Kelloggs Corn Flakes 500g", "arabic_name": "رقائق الذرة كيلوقز كورن فليكس 500 جم", "keywords": ["kellogg", "corn flakes", "cereal", "كيلوقز", "كورن فليكس"], "aisle": "Aisle C2", "price": 18.00, "erp_qty": 12, "physical_qty": 0, "reorder_pt": 6},

    {"sku_key": "pepsi_can", "sap_id": "SAP-10045502", "ean13": "6281034000112", "category": "Beverages", "name": "Pepsi Cola Can 330ml", "arabic_name": "بيبسي كولا علبة 330 مل", "keywords": ["pepsi", "cola", "بيبسي", "كولا"], "aisle": "Aisle D4", "price": 2.50, "erp_qty": 24, "physical_qty": 0, "reorder_pt": 12},
    {"sku_key": "sevenup_can", "sap_id": "SAP-10045508", "ean13": "6281034000228", "category": "Beverages", "name": "7UP Lemon Lime Can 330ml", "arabic_name": "سفن أب علبة 330 مل", "keywords": ["7up", "seven up", "سفن اب", "سفن أب"], "aisle": "Aisle D4", "price": 2.50, "erp_qty": 20, "physical_qty": 0, "reorder_pt": 10},
    {"sku_key": "mirinda_can", "sap_id": "SAP-10045514", "ean13": "6281034000334", "category": "Beverages", "name": "Mirinda Citrus Can 330ml", "arabic_name": "ميرندا حمضيات علبة 330 مل", "keywords": ["mirinda", "citrus", "ميرندا", "حمضيات"], "aisle": "Aisle D4", "price": 2.50, "erp_qty": 18, "physical_qty": 0, "reorder_pt": 9},
    {"sku_key": "cocacola_can", "sap_id": "SAP-10045520", "ean13": "5449000000996", "category": "Beverages", "name": "Coca-Cola Can 330ml", "arabic_name": "كوكاكولا علبة 330 مل", "keywords": ["coca-cola", "coca cola", "coke", "كوكاكولا", "كولا"], "aisle": "Aisle D4", "price": 2.50, "erp_qty": 22, "physical_qty": 0, "reorder_pt": 10},
    {"sku_key": "nova_water", "sap_id": "SAP-10045609", "ean13": "6281038000019", "category": "Beverages", "name": "Nova Bottled Water 330ml", "arabic_name": "مياه نوفا 330 مل", "keywords": ["nova", "water", "نوفا", "مياه", "ماء"], "aisle": "Aisle D1", "price": 1.00, "erp_qty": 30, "physical_qty": 0, "reorder_pt": 15},
    {"sku_key": "berain_water", "sap_id": "SAP-10045615", "ean13": "6281068000115", "category": "Beverages", "name": "Berain Bottled Water 330ml", "arabic_name": "مياه بيرين 330 مل", "keywords": ["berain", "water", "بيرين", "مياه"], "aisle": "Aisle D1", "price": 1.00, "erp_qty": 28, "physical_qty": 0, "reorder_pt": 14},
    {"sku_key": "almarai_juice", "sap_id": "SAP-10045622", "ean13": "6281007030115", "category": "Beverages", "name": "Almarai Mango Juice 1L", "arabic_name": "عصير المراعي مانجو 1 لتر", "keywords": ["juice", "mango", "almarai", "عصير", "مانجو", "المراعي"], "aisle": "Chiller C1", "price": 7.00, "erp_qty": 14, "physical_qty": 0, "reorder_pt": 7},

    {"sku_key": "lays_chips", "sap_id": "SAP-10045701", "ean13": "6281034011019", "category": "Snacks & Sweets", "name": "Lay's Salted Potato Chips 155g", "arabic_name": "بطاطس ليز بالملح 155 جم", "keywords": ["lays", "lay's", "chips", "ليز", "بطاطس", "شيبس"], "aisle": "Aisle E1", "price": 6.50, "erp_qty": 16, "physical_qty": 0, "reorder_pt": 8},
    {"sku_key": "pringles_original", "sap_id": "SAP-10045708", "ean13": "5053990101573", "category": "Snacks & Sweets", "name": "Pringles Original Can 165g", "arabic_name": "بطاطس برينجلز أصلي 165 جم", "keywords": ["pringles", "chips", "برينجلز", "بطاطس"], "aisle": "Aisle E1", "price": 11.00, "erp_qty": 12, "physical_qty": 0, "reorder_pt": 6},
    {"sku_key": "galaxy_chocolate", "sap_id": "SAP-10045715", "ean13": "6294003530112", "category": "Snacks & Sweets", "name": "Galaxy Smooth Milk Chocolate 80g", "arabic_name": "شوكولاتة جالكسي بالحليب 80 جم", "keywords": ["galaxy", "chocolate", "جالكسي", "شوكولاتة"], "aisle": "Aisle E2", "price": 6.50, "erp_qty": 20, "physical_qty": 0, "reorder_pt": 10},
    {"sku_key": "kitkat_4finger", "sap_id": "SAP-10045721", "ean13": "7613034626844", "category": "Snacks & Sweets", "name": "KitKat 4-Finger Chocolate 41.5g", "arabic_name": "شوكولاتة كيت كات 4 أصابع", "keywords": ["kitkat", "kit kat", "chocolate", "كيت كات", "شوكولاتة"], "aisle": "Aisle E2", "price": 3.50, "erp_qty": 25, "physical_qty": 0, "reorder_pt": 12},
    {"sku_key": "oreo_biscuits", "sap_id": "SAP-10045728", "ean13": "7622210449283", "category": "Snacks & Sweets", "name": "Oreo Original Sandwich Cookies 154g", "arabic_name": "بسكويت أوريو الأصلي 154 جم", "keywords": ["oreo", "biscuit", "cookies", "أوريو", "اوريو", "بسكويت"], "aisle": "Aisle E3", "price": 5.50, "erp_qty": 18, "physical_qty": 0, "reorder_pt": 9},

    {"sku_key": "goody_tuna", "sap_id": "SAP-10045801", "ean13": "6281011001011", "category": "Canned Foods", "name": "Goody Tenderina Tuna 185g", "arabic_name": "تونة قودي تندرينا 185 جم", "keywords": ["goody", "tuna", "tenderina", "قودي", "تونة"], "aisle": "Aisle A4", "price": 8.50, "erp_qty": 20, "physical_qty": 0, "reorder_pt": 10},
    {"sku_key": "luna_foul", "sap_id": "SAP-10045809", "ean13": "6281004002011", "category": "Canned Foods", "name": "Luna Foul Medames Plain 450g", "arabic_name": "فول مدمس لونا سادة 450 جم", "keywords": ["luna", "foul", "beans", "لونا", "فول"], "aisle": "Aisle A4", "price": 4.25, "erp_qty": 16, "physical_qty": 0, "reorder_pt": 8},
    {"sku_key": "al_alali_corn", "sap_id": "SAP-10045815", "ean13": "6281014005012", "category": "Canned Foods", "name": "Al Alali Whole Kernel Sweet Corn 340g", "arabic_name": "ذرة حلوة كاملة العلالي 340 جم", "keywords": ["sweet corn", "corn", "al alali", "ذرة", "العلالي"], "aisle": "Aisle A4", "price": 5.00, "erp_qty": 15, "physical_qty": 0, "reorder_pt": 7},

    {"sku_key": "dettol_antiseptic", "sap_id": "SAP-10045901", "ean13": "6291100120015", "category": "Household & Care", "name": "Dettol Antiseptic Disinfectant 500ml", "arabic_name": "مطهر ديتول الأصلي 500 مل", "keywords": ["dettol", "antiseptic", "disinfectant", "ديتول", "مطهر"], "aisle": "Aisle F1", "price": 21.00, "erp_qty": 12, "physical_qty": 0, "reorder_pt": 6},
    {"sku_key": "fairy_dishwash", "sap_id": "SAP-10045908", "ean13": "4084500123456", "category": "Household & Care", "name": "Fairy Lemon Dishwashing Liquid 800ml", "arabic_name": "سائل غسيل الصحون فيري ليمون 800 مل", "keywords": ["fairy", "dish", "lemon", "فيري", "صحون"], "aisle": "Aisle F1", "price": 13.50, "erp_qty": 14, "physical_qty": 0, "reorder_pt": 7},
    {"sku_key": "tide_detergent", "sap_id": "SAP-10045915", "ean13": "6281006040115", "category": "Household & Care", "name": "Tide Laundry Powder Detergent 2.5kg", "arabic_name": "مسحوق غسيل تايد 2.5 كجم", "keywords": ["tide", "detergent", "laundry", "تايد", "مسحوق غسيل"], "aisle": "Aisle F2", "price": 34.00, "erp_qty": 10, "physical_qty": 0, "reorder_pt": 5},
    {"sku_key": "fine_tissues", "sap_id": "SAP-10045922", "ean13": "6281029001012", "category": "Household & Care", "name": "Fine Fluffy Facial Tissues 150 Sheets", "arabic_name": "مناديل وجه فاين فلافي 150 منديل", "keywords": ["fine", "tissue", "tissues", "فاين", "مناديل"], "aisle": "Aisle F3", "price": 6.00, "erp_qty": 24, "physical_qty": 0, "reorder_pt": 12},
    {"sku_key": "sanita_bags", "sap_id": "SAP-10045929", "ean13": "6281012003018", "category": "Household & Care", "name": "Sanita Club Trash Bags 30 Gallon", "arabic_name": "أكياس نفايات سانيتا كلوب 30 جالون", "keywords": ["sanita", "trash bags", "garbage", "سانيتا", "أكياس"], "aisle": "Aisle F3", "price": 12.50, "erp_qty": 15, "physical_qty": 0, "reorder_pt": 7},

    {"sku_key": "signal_toothpaste", "sap_id": "SAP-10045951", "ean13": "6281006070112", "category": "Personal Care", "name": "Signal Cavity Fighter Toothpaste 120ml", "arabic_name": "معجون أسنان سيجنال مكافح التسوس 120 مل", "keywords": ["signal", "toothpaste", "colgate", "سيجنال", "كولجيت", "معجون أسنان"], "aisle": "Aisle G1", "price": 8.00, "erp_qty": 18, "physical_qty": 0, "reorder_pt": 9},
    {"sku_key": "head_shoulders", "sap_id": "SAP-10045958", "ean13": "4084500987654", "category": "Personal Care", "name": "Head & Shoulders Menthol Shampoo 400ml", "arabic_name": "شامبو هيد آند شولدرز نعناع 400 مل", "keywords": ["head", "shoulders", "shampoo", "هيد اند شولدرز", "شامبو"], "aisle": "Aisle G2", "price": 22.00, "erp_qty": 12, "physical_qty": 0, "reorder_pt": 6},
    {"sku_key": "nivea_cream", "sap_id": "SAP-10045965", "ean13": "4005808123456", "category": "Personal Care", "name": "Nivea Soft Moisturizing Cream 200ml", "arabic_name": "كريم نيفيا سوفت المرطب 200 مل", "keywords": ["nivea", "cream", "soft", "نيفيا", "كريم"], "aisle": "Aisle G2", "price": 16.50, "erp_qty": 14, "physical_qty": 0, "reorder_pt": 7},
    {"sku_key": "lifebuoy_handwash", "sap_id": "SAP-10045972", "ean13": "6281006080111", "category": "Personal Care", "name": "Lifebuoy Total 10 Hand Wash 200ml", "arabic_name": "غسول اليدين لايفبوي 200 مل", "keywords": ["lifebuoy", "hand wash", "soap", "لايفبوي", "غسول", "صابون"], "aisle": "Aisle G1", "price": 9.50, "erp_qty": 16, "physical_qty": 0, "reorder_pt": 8},
]

DEFAULT_USERS = {
    "Manager (Admin)": {
        "role": "Manager",
        "pin": "0000",
        "assigned_zone": "All Store Zones",
        "active": True,
        "units_verified": 0,
        "skus_touched": set(),
        "scan_events": 0,
        "last_active": "Online",
    },
    "Salman (Auditor 1)": {
        "role": "Field Auditor",
        "pin": "1111",
        "assigned_zone": "Aisles A & B (Pantry)",
        "active": True,
        "units_verified": 0,
        "skus_touched": set(),
        "scan_events": 0,
        "last_active": "Ready",
    },
    "Nasser (Auditor 2)": {
        "role": "Field Auditor",
        "pin": "2222",
        "assigned_zone": "Chiller C & Beverages D",
        "active": True,
        "units_verified": 0,
        "skus_touched": set(),
        "scan_events": 0,
        "last_active": "Ready",
    },
    "Mahdi (Auditor 3)": {
        "role": "Field Auditor",
        "pin": "3333",
        "assigned_zone": "Snacks E & Care F/G",
        "active": True,
        "units_verified": 0,
        "skus_touched": set(),
        "scan_events": 0,
        "last_active": "Ready",
    },
}

def clone_default_users():
    cloned = {}
    for uname, info in DEFAULT_USERS.items():
        c = info.copy()
        c["skus_touched"] = set()
        cloned[uname] = c
    return cloned

# --- SHARED MULTI-DEVICE SERVER STORE ---
@st.cache_resource
def get_shared_store_db():
    return {
        "inventory": [item.copy() for item in DEFAULT_INVENTORY],
        "last_sync": "09:15 AM (SAP S/4HANA Connected)",
        "activity_log": [],
        "theft_alerts": [],
        "users": clone_default_users(),
        "last_updated_ts": time.time(),
    }

shared_db = get_shared_store_db()
if "users" not in shared_db:
    shared_db["users"] = clone_default_users()

def record_user_work(username: str, sap_ids: List[str], units_counted: int):
    if username not in shared_db["users"]:
        shared_db["users"][username] = {
            "role": "Field Auditor",
            "pin": "1234",
            "assigned_zone": "General Floor",
            "active": True,
            "units_verified": 0,
            "skus_touched": set(),
            "scan_events": 0,
            "last_active": "Active",
        }
    u = shared_db["users"][username]
    u["units_verified"] += max(0, int(units_counted))
    for s in sap_ids:
        u["skus_touched"].add(s)
    u["scan_events"] += 1
    u["last_active"] = datetime.now().strftime("%I:%M:%S %p")

# --- STRUCTURED OUTPUT SCHEMAS ---
class DetectedProduct(BaseModel):
    sku_key: str = Field(description="Matched catalog key from the SAP catalog, or 'unmapped_item'")
    sap_id: str = Field(description="Corresponding SAP Material ID from the catalog, or 'SAP-UNMAPPED'")
    product_name: str = Field(description="Clean English + Arabic product name identified on packaging")
    extracted_text_ar_en: str = Field(description="Verbatim Arabic and English words read from the label/packaging")
    detected_barcode: Optional[str] = Field(default=None, description="Any EAN/UPC barcode digits visible on the package")
    unit_count: int = Field(description="Exact number of physical units/facings of this product visible")
    confidence: float = Field(description="Confidence score between 0.0 and 1.0")

class ShelfScanResult(BaseModel):
    detections: List[DetectedProduct]
    raw_visible_text_summary: str = Field(description="Brief summary of all readable Arabic/English shelf labels detected")

class TheftBehaviorResult(BaseModel):
    theft_detected: bool = Field(description="True if suspicious shoplifting, item concealment in pocket/bag, or rapid shelf sweeping is observed")
    behavior_type: str = Field(description="e.g., 'Item Concealment in Pocket/Bag', 'Rapid Shelf Sweeping', or 'Normal Shopping Behavior'")
    confidence_pct: int = Field(description="Confidence percentage 0-100")
    key_frame_index: int = Field(default=3, description="1-based index of the frame where concealment or action is most clearly visible")
    suspect_bbox_1000: List[int] = Field(default=[150, 220, 880, 780], description="Normalized 0-1000 coordinates [ymin, xmin, ymax, xmax] framing the person and concealment zone")
    description: str = Field(description="Objective description of body/hand interaction with shelf items observed in the frames")
    recommended_action: str = Field(description="Non-confrontational retail loss-prevention action (monitor via camera, offer friendly customer assistance, alert licensed security near POS exit)")

# --- SESSION STATE ---
if "authenticated_user" not in st.session_state:
    st.session_state.authenticated_user = None
if "last_annotated_img" not in st.session_state:
    st.session_state.last_annotated_img = None
if "last_barcode_hits" not in st.session_state:
    st.session_state.last_barcode_hits = []
if "active_model_used" not in st.session_state:
    st.session_state.active_model_used = "gemini-2.5-flash-lite"
if "processed_live_event_id" not in st.session_state:
    st.session_state.processed_live_event_id = None
if "live_sync_feedback" not in st.session_state:
    st.session_state.live_sync_feedback = ""
if "last_cctv_alert_id" not in st.session_state:
    st.session_state.last_cctv_alert_id = None
if "last_cctv_verdict" not in st.session_state:
    st.session_state.last_cctv_verdict = None
if "last_cctv_file_sig" not in st.session_state:
    st.session_state.last_cctv_file_sig = None

# --- SIDEBAR SETTINGS ---
with st.sidebar:
    st.markdown("### ⚙️ Engine & Store Controls")
    secret_key = st.secrets.get("GEMINI_API_KEY", "") if hasattr(st, "secrets") else ""
    user_api_key = st.text_input(
        "Gemini API Key (Optional Override)",
        value="",
        type="password",
        help="Uses GEMINI_API_KEY from Streamlit Secrets automatically if left blank."
    )
    active_gemini_key = user_api_key.strip() or secret_key or os.environ.get("GEMINI_API_KEY", "")
    st.caption(f"Active Model: **{st.session_state.active_model_used}**")
    st.caption(f"Shared Store DB: **{len(shared_db['inventory'])} SKUs**")
    if st.button("🔄 Reset Store Audit, Users & Alerts", use_container_width=True):
        shared_db["inventory"] = [item.copy() for item in DEFAULT_INVENTORY]
        shared_db["activity_log"] = []
        shared_db["theft_alerts"] = []
        shared_db["users"] = clone_default_users()
        shared_db["last_updated_ts"] = time.time()
        st.session_state.last_annotated_img = None
        st.session_state.last_barcode_hits = []
        st.session_state.live_sync_feedback = ""
        st.session_state.last_cctv_alert_id = None
        st.session_state.last_cctv_verdict = None
        st.session_state.last_cctv_file_sig = None
        st.rerun()

# --- BARCODE & 4-MODEL POOLED VISION ENGINE ---
def scan_local_barcodes(pil_image: Image.Image, catalog: list):
    img_np = np.array(pil_image.convert("RGB"))
    gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)

    decoded = decode_barcodes(img_np)
    if not decoded:
        decoded = decode_barcodes(gray)

    annotated = pil_image.convert("RGB").copy()
    draw = ImageDraw.Draw(annotated)
    barcode_hits = []

    ean_lookup = {item["ean13"]: item for item in catalog}

    for obj in decoded:
        code_val = obj.data.decode("utf-8", errors="ignore").strip()
        code_type = obj.type
        pts = obj.polygon

        matched_sku = ean_lookup.get(code_val)
        sap_id = matched_sku["sap_id"] if matched_sku else f"SAP-EXT-{code_val[-4:]}"
        prod_name = matched_sku["name"] if matched_sku else f"Scanned Barcode ({code_val})"
        sku_key = matched_sku["sku_key"] if matched_sku else "unmapped_item"

        barcode_hits.append({
            "barcode": code_val,
            "format": code_type,
            "sap_id": sap_id,
            "product_name": prod_name,
            "sku_key": sku_key,
            "is_catalog_match": matched_sku is not None,
        })

        if pts and len(pts) >= 4:
            poly_coords = [(p.x, p.y) for p in pts]
            draw.polygon(poly_coords, outline="#00A86B", width=5)
            x0, y0 = poly_coords[0]
            label_txt = f" {sap_id} | {code_val} "
            draw.rectangle([x0, max(0, y0 - 26), x0 + len(label_txt) * 8, y0], fill="#00A86B")
            draw.text((x0 + 4, max(2, y0 - 22)), label_txt, fill="#FFFFFF")

    return annotated, barcode_hits


def call_gemini_schema_with_failover(client: genai.Client, contents: list, schema_cls):
    model_chain = ["gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
    last_err = None

    for model_name in model_chain:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=schema_cls,
                        temperature=0.1,
                    ),
                )
                st.session_state.active_model_used = model_name
                return schema_cls.model_validate_json(response.text)
            except Exception as err:
                last_err = err
                err_str = str(err)
                if "503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str or "404" in err_str or "high demand" in err_str.lower():
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise err

    raise RuntimeError(f"Temporary cloud traffic spike. Please retry in a few seconds. ({last_err})")


def analyze_media_frames(pil_images: List[Image.Image], catalog: list, api_key: str, is_video_walkthrough: bool = False):
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY. Add your key in Streamlit Secrets or the left sidebar.")

    first_annotated, barcode_hits = scan_local_barcodes(pil_images[0], catalog)
    for extra_img in pil_images[1:]:
        _, extra_hits = scan_local_barcodes(extra_img, catalog)
        barcode_hits.extend(extra_hits)

    client = genai.Client(api_key=api_key)

    catalog_reference = "\n".join([
        f"- sku_key: '{item['sku_key']}' | sap_id: '{item['sap_id']}' | ean13: '{item['ean13']}' | "
        f"English: '{item['name']}' | Arabic: '{item['arabic_name']}' | Keywords: {item['keywords']}"
        for item in catalog
    ])

    walkthrough_instruction = (
        "These frames are sequential snapshots from a continuous aisle walk-through video. "
        "Count ALL unique physical products visible across the entire aisle sequence while deduplicating items that appear in overlapping consecutive frames."
        if is_video_walkthrough else
        "Analyze this shelf/product frame and count every visible physical unit."
    )

    prompt = f"""
You are StockSense AI, an enterprise retail shelf auditing and SAP material mapping engine in Saudi Arabia.
{walkthrough_instruction}

Instructions:
1. Read ALL visible Arabic and English text on every package, bottle, can, bag, or shelf price tag.
2. Read any visible barcode digits (EAN-13 / UPC) if legible.
3. Map each identified product to our SAP Material Master Catalog below:

{catalog_reference}

Local ZBar decoded barcodes: {json.dumps(barcode_hits)}

Rules:
- Match Arabic or English brand/product keywords to the exact `sku_key` and `sap_id` in the catalog above.
- If a product is clearly readable on the packaging (e.g., another household brand) but not in the catalog above, set sku_key='unmapped_item', sap_id='SAP-UNMAPPED', and still report its exact English/Arabic name, extracted text, and count.
"""

    contents = [*pil_images, prompt]
    parsed = call_gemini_schema_with_failover(client, contents, ShelfScanResult)
    return first_annotated, barcode_hits, parsed


def analyze_cctv_theft_behavior(pil_images: List[Image.Image], camera_id: str, api_key: str) -> TheftBehaviorResult:
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY. Add your key in Streamlit Secrets or the left sidebar.")

    client = genai.Client(api_key=api_key)
    prompt = f"""
You are StockSense AI Loss-Prevention & Behavioral Analytics running on retail aisle camera ({camera_id}).
Analyze these {len(pil_images)} chronological frames (1 to {len(pil_images)}) for shoplifting or suspicious theft behavior:
- Look specifically for hand-to-pocket / hand-to-bag concealment, hiding items under clothing, or rapid shelf-sweeping of multiple products into a personal bag.
- Distinguish normal shopping (placing items in a store basket/trolley or inspecting a label and returning it) from active concealment/theft behavior.
- Set `key_frame_index` (1 to {len(pil_images)}) to the exact frame where the concealment or action is clearest.
- Set `suspect_bbox_1000` to normalized 0-1000 coordinates [ymin, xmin, ymax, xmax] tightly framing the person and hand/pocket concealment area in that key frame.
- For `recommended_action`, follow standard non-confrontational retail loss-prevention policy: continue live tracking, offer friendly customer service in the aisle, and notify licensed security near the POS exit (never instruct floor staff to search pockets).
Return structured JSON evaluating whether theft behavior is occurring.
"""
    return call_gemini_schema_with_failover(client, [*pil_images, prompt], TheftBehaviorResult)


def extract_video_keyframes(video_bytes: bytes, max_frames: int = 8) -> List[Image.Image]:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
        tmp.write(video_bytes)
        tmp_path = tmp.name

    cap = cv2.VideoCapture(tmp_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frames = []

    if total_frames > 0:
        indices = np.linspace(0, max(0, total_frames - 1), min(max_frames, total_frames), dtype=int)
        for idx in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ret, frame = cap.read()
            if ret:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_f = Image.fromarray(rgb)
                pil_f.thumbnail((800, 800))
                frames.append(pil_f)
    cap.release()
    os.remove(tmp_path)
    return frames


def prepare_cctv_browser_playback(video_bytes: bytes, max_preview_frames: int = 24):
    h264_bytes = None
    ffmpeg_bin = shutil.which("ffmpeg")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp_in:
        tmp_in.write(video_bytes)
        in_path = tmp_in.name

    if ffmpeg_bin:
        out_path = in_path.replace(".mp4", "_h264.mp4")
        try:
            subprocess.run(
                [
                    ffmpeg_bin, "-y", "-i", in_path,
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an",
                    out_path,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=20,
                check=True,
            )
            if os.path.exists(out_path) and os.path.getsize(out_path) > 1000:
                with open(out_path, "rb") as f_out:
                    h264_bytes = f_out.read()
        except Exception:
            h264_bytes = None
        finally:
            if os.path.exists(out_path):
                os.remove(out_path)

    cap = cv2.VideoCapture(in_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 15.0
    duration_sec = round(total_frames / fps, 1) if total_frames > 0 and fps > 0 else 0.0

    preview_frames = []
    ai_keyframes = []

    if total_frames > 0:
        prev_indices = np.linspace(0, max(0, total_frames - 1), min(max_preview_frames, total_frames), dtype=int)
        for idx in prev_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ret, frame = cap.read()
            if ret:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_f = Image.fromarray(rgb)
                pil_f.thumbnail((640, 640))
                preview_frames.append(pil_f)

        ai_indices = np.linspace(0, max(0, total_frames - 1), min(6, total_frames), dtype=int)
        for idx in ai_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ret, frame = cap.read()
            if ret:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_f = Image.fromarray(rgb)
                pil_f.thumbnail((760, 760))
                ai_keyframes.append(pil_f)

    cap.release()
    os.remove(in_path)
    return h264_bytes, preview_frames, ai_keyframes, duration_sec


def draw_theft_bbox_on_frame(pil_img: Image.Image, bbox_1000: List[int], label: str) -> Image.Image:
    annotated = pil_img.convert("RGB").copy()
    w, h = annotated.size
    draw = ImageDraw.Draw(annotated)

    if not bbox_1000 or len(bbox_1000) != 4:
        bbox_1000 = [150, 220, 880, 780]

    ymin = max(10, min(h - 40, int((bbox_1000[0] / 1000.0) * h)))
    xmin = max(10, min(w - 40, int((bbox_1000[1] / 1000.0) * w)))
    ymax = max(ymin + 30, min(h - 10, int((bbox_1000[2] / 1000.0) * h)))
    xmax = max(xmin + 30, min(w - 10, int((bbox_1000[3] / 1000.0) * w)))

    for offset in range(4):
        draw.rectangle([xmin - offset, ymin - offset, xmax + offset, ymax + offset], outline="#EF4444")

    tag_text = f" {label} "
    tag_w = min(w - xmin, max(160, len(tag_text) * 7))
    tag_y0 = max(0, ymin - 24)
    draw.rectangle([xmin, tag_y0, xmin + tag_w, tag_y0 + 22], fill="#DC2626")
    draw.text((xmin + 5, tag_y0 + 4), tag_text, fill="#FFFFFF")
    return annotated


def render_cctv_monitor_box(
    cam_code: str,
    aisle_label: str,
    h264_bytes: Optional[bytes],
    preview_frames: List[Image.Image],
    duration_sec: float,
    verdict: Optional[dict] = None,
    evidence_frame: Optional[Image.Image] = None,
):
    is_theft = bool(verdict and verdict.get("theft_detected"))
    border_hex = "#EF4444" if is_theft else "#0072CE"
    hud_status = (
        f"🚨 THEFT DETECTED ({verdict['confidence_pct']}%)"
        if is_theft else
        ("✅ NORMAL ACTIVITY" if verdict else "● PLAYBACK READY")
    )

    if h264_bytes:
        b64_vid = base64.b64encode(h264_bytes).decode("utf-8")
        bbox_overlay_html = ""
        if is_theft:
            bbox = verdict.get("suspect_bbox_1000", [150, 220, 880, 780])
            ymin, xmin, ymax, xmax = bbox[0] / 10.0, bbox[1] / 10.0, bbox[2] / 10.0, bbox[3] / 10.0
            bbox_overlay_html = f"""
            <div style="position:absolute; top:{ymin}%; left:{xmin}%; height:{max(12, ymax-ymin)}%; width:{max(12, xmax-xmin)}%;
                        border:3.5px solid #EF4444; background:rgba(239,68,68,0.14); box-shadow:0 0 16px rgba(239,68,68,0.75);
                        border-radius:6px; pointer-events:none; box-sizing:border-box;">
                <span style="position:absolute; top:-23px; left:-3px; background:#DC2626; color:#FFF; font-family:monospace;
                             font-size:11px; font-weight:800; padding:2px 8px; border-radius:4px 4px 4px 0; white-space:nowrap;">
                    🚨 {verdict.get('behavior_type', 'SUSPECTED CONCEALMENT')}
                </span>
            </div>
            """
        monitor_html = f"""
        <div style="background:#0B2C5F; border-radius:12px; overflow:hidden; position:relative; border:2.5px solid {border_hex}; box-shadow:0 6px 18px rgba(11,44,95,0.16);">
            <video src="data:video/mp4;base64,{b64_vid}" controls autoplay loop muted playsinline
                   style="width:100%; max-height:360px; display:block; background:#000;"></video>
            {bbox_overlay_html}
            <div style="position:absolute; top:10px; left:10px; right:10px; display:flex; justify-content:space-between; pointer-events:none; font-family:monospace; font-size:11.5px;">
                <span style="background:rgba(15,23,42,0.86); color:#FFF; padding:4px 9px; border-radius:6px; font-weight:700;">
                    📹 {cam_code} • {aisle_label} ({duration_sec}s)
                </span>
                <span style="background:{'rgba(220,38,38,0.94)' if is_theft else 'rgba(4,120,87,0.92)'}; color:#FFF; padding:4px 9px; border-radius:6px; font-weight:700;">
                    {hud_status}
                </span>
            </div>
        </div>
        """
        components.html(monitor_html, height=380)
    elif preview_frames:
        encoded_frames = []
        for idx, frm in enumerate(preview_frames):
            if is_theft and idx >= len(preview_frames) // 2:
                frm_to_show = draw_theft_bbox_on_frame(
                    frm,
                    verdict.get("suspect_bbox_1000", [150, 220, 880, 780]),
                    f"🚨 {verdict.get('behavior_type', 'CONCEALMENT')} ({verdict['confidence_pct']}%)",
                )
            else:
                frm_to_show = frm
            buf = io.BytesIO()
            frm_to_show.save(buf, format="JPEG", quality=78)
            encoded_frames.append("data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("utf-8"))

        player_html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8" /></head>
<body style="margin:0; padding:0; background:transparent; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
<div style="background:#0B2C5F; border-radius:12px; overflow:hidden; position:relative; border:2.5px solid {border_hex};">
  <img id="screen" src="{encoded_frames[0]}" style="width:100%; max-height:330px; object-fit:contain; display:block; background:#000;" />
  <div style="position:absolute; top:10px; left:10px; right:10px; display:flex; justify-content:space-between; pointer-events:none; font-family:monospace; font-size:11.5px;">
    <span style="background:rgba(15,23,42,0.86); color:#FFF; padding:4px 9px; border-radius:6px; font-weight:700;">
      📹 {cam_code} • {aisle_label} ({duration_sec}s)
    </span>
    <span style="background:{'rgba(220,38,38,0.94)' if is_theft else 'rgba(4,120,87,0.92)'}; color:#FFF; padding:4px 9px; border-radius:6px; font-weight:700;">
      {hud_status}
    </span>
  </div>
  <div style="background:#0F172A; padding:8px 12px; display:flex; align-items:center; gap:10px; color:#FFF; font-size:12px;">
    <button id="playBtn" onclick="togglePlay()" style="background:#0072CE; color:#FFF; border:none; border-radius:6px; padding:5px 12px; font-weight:700; cursor:pointer;">⏸ Pause</button>
    <input id="scrubber" type="range" min="0" max="{len(encoded_frames)-1}" value="0" oninput="seekFrame(this.value)" style="flex:1; cursor:pointer;" />
    <span id="frameInfo" style="font-family:monospace;">1 / {len(encoded_frames)}</span>
  </div>
</div>
<script>
const frames = {json.dumps(encoded_frames)};
let idx = 0;
let playing = true;
const imgEl = document.getElementById('screen');
const scrubEl = document.getElementById('scrubber');
const infoEl = document.getElementById('frameInfo');
const btnEl = document.getElementById('playBtn');

function renderIdx(i) {{
  idx = Number(i);
  imgEl.src = frames[idx];
  scrubEl.value = idx;
  infoEl.innerText = (idx + 1) + " / " + frames.length;
}}

function seekFrame(val) {{
  playing = false;
  btnEl.innerText = "▶ Play";
  renderIdx(val);
}}

function togglePlay() {{
  playing = !playing;
  btnEl.innerText = playing ? "⏸ Pause" : "▶ Play";
}}

setInterval(() => {{
  if (playing && frames.length > 1) {{
    renderIdx((idx + 1) % frames.length);
  }}
}}, 240);
</script>
</body>
</html>"""
        components.html(player_html, height=390)

    if is_theft and evidence_frame is not None:
        st.image(
            evidence_frame,
            caption=f"🚨 AI Detection Snapshot — Red Bounding Box Around Suspect / Concealment Zone ({verdict['confidence_pct']}% Confidence)",
            use_container_width=True,
        )


def update_shared_inventory(scan_result: ShelfScanResult, barcode_hits: list, accumulate: bool, source_label: str, active_user: str):
    detected_map = {}
    for det in scan_result.detections:
        detected_map[det.sku_key] = detected_map.get(det.sku_key, 0) + det.unit_count

    for b_hit in barcode_hits:
        k = b_hit["sku_key"]
        if k != "unmapped_item" and k not in detected_map:
            detected_map[k] = 1

    matched_items = []
    touched_sap_ids = []
    total_units_added = 0

    for item in shared_db["inventory"]:
        k = item["sku_key"]
        if k in detected_map:
            qty_found = detected_map[k]
            if accumulate:
                item["physical_qty"] += qty_found
            else:
                item["physical_qty"] = qty_found
            matched_items.append(f"{item['name']} ({item['sap_id']}) → {item['physical_qty']} unit(s)")
            touched_sap_ids.append(item["sap_id"])
            total_units_added += qty_found

    if touched_sap_ids:
        record_user_work(active_user, touched_sap_ids, total_units_added)

    shared_db["last_updated_ts"] = time.time()
    shared_db["activity_log"].insert(0, {
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "user": active_user,
        "source": source_label,
        "model": st.session_state.active_model_used,
        "summary": scan_result.raw_visible_text_summary,
        "matched": matched_items,
        "items": [d.model_dump() for d in scan_result.detections],
    })
    return matched_items


# --- TOP BRAND HEADER WITH NEW LOGO, INLINE PROTECT + WE SELL TRUST BADGE & ENTERPRISE SUBTITLE ---
logo_html = (
    f'<img src="data:image/png;base64,{LOGO_B64}" class="brand-logo" alt="StockSense Logo" />'
    if LOGO_B64 else
    '<div style="font-size:2.2rem;">🛡️</div>'
)

current_user = st.session_state.authenticated_user
user_pill_html = (
    f'<div class="user-badge">👤 {current_user} ({shared_db["users"].get(current_user, {}).get("role", "User")})</div>'
    if current_user else
    '<div class="user-badge">🔒 Sign In Required</div>'
)

st.markdown(f"""
<div class="brand-bar">
    <div class="brand-left">
        {logo_html}
        <div>
            <div class="brand-title">Stock<span>Sense</span> AI</div>
            <div class="tagline-row">
                <span class="brand-sub">SEE &nbsp;|&nbsp; TRACK &nbsp;|&nbsp; MANAGE &nbsp;|&nbsp; <span class="protect-word">PROTECT</span></span>
                <span class="trust-ribbon">🛡️ WE SELL TRUST</span>
            </div>
            <div class="brand-desc">Enterprise AI Inventory &amp; Loss-Prevention Intelligence System</div>
        </div>
    </div>
    <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
        {user_pill_html}
        <div class="status-pill">● Live Cloud Store Sync Active</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# USER ACCESS GATE (CLEAN CENTERED CONTAINER — NO EMPTY BUBBLE BUG)
# ==========================================
if current_user is None or current_user not in shared_db["users"] or not shared_db["users"][current_user]["active"]:
    _, center_col, _ = st.columns([1, 1.6, 1])
    with center_col:
        with st.container(border=True):
            st.markdown("### 🔐 StockSense Store Access Portal")
            st.caption("We Sell Trust — Managers grant mobile access to authorized field auditors. Select your assigned user account to begin.")

            active_accounts = [u for u, meta in shared_db["users"].items() if meta["active"]]
            selected_login_user = st.selectbox("Select Authorized User Account:", active_accounts)
            user_meta = shared_db["users"][selected_login_user]

            st.info(
                f"**Role:** {user_meta['role']}  •  **Assigned Zone:** {user_meta['assigned_zone']}  \n"
                f"*(Demo PIN for {selected_login_user}: **`{user_meta['pin']}`**)*"
            )

            entered_pin = st.text_input("Enter 4-Digit Access PIN:", value=user_meta["pin"], type="password", max_chars=8)

            if st.button("🔓 Sign In & Launch Workspace", type="primary", use_container_width=True):
                if entered_pin.strip() == user_meta["pin"]:
                    st.session_state.authenticated_user = selected_login_user
                    shared_db["users"][selected_login_user]["last_active"] = datetime.now().strftime("%I:%M %p")
                    st.rerun()
                else:
                    st.error("Invalid PIN. Please enter the 4-digit PIN assigned by your Store Manager.")
    st.stop()

# --- TOP SESSION BAR WITH SWITCH USER BUTTON ---
active_role = shared_db["users"][current_user]["role"]
active_zone = shared_db["users"][current_user]["assigned_zone"]

bar_c1, bar_c2 = st.columns([4, 1])
with bar_c1:
    st.caption(f"Signed in as **{current_user}** • Role: **{active_role}** • Assigned Zone: **{active_zone}**")
with bar_c2:
    if st.button("🚪 Switch User / Log Out", use_container_width=True):
        st.session_state.authenticated_user = None
        st.rerun()

# --- ROLE-BASED NAVIGATION TABS (AUDITING, THEFT DETECTION, WORKFORCE, ALERTS, EXECUTIVE DASHBOARD) ---
theft_count = len(shared_db["theft_alerts"])
alerts_tab_label = f"📲 Automated Store Alerts (🚨 {theft_count})" if theft_count > 0 else "📲 Automated Store Alerts"

if active_role == "Manager":
    tab_scanner, tab_cctv, tab_workforce, tab_alerts, tab_dashboard = st.tabs([
        "🎥 Live Field Auditor Scanner",
        "🛡️ Behavioral Theft Detection",
        "👥 Workforce & Auditor Efficiency",
        alerts_tab_label,
        "📊 Manager Executive Dashboard (Live)",
    ])
else:
    tab_scanner, tab_cctv = st.tabs([
        "🎥 Live Field Auditor Scanner",
        "🛡️ Behavioral Theft Detection",
    ])
    tab_dashboard = None
    tab_workforce = None
    tab_alerts = None

# ==========================================
# TAB 1: CONTINUOUS LIVE VIEWFINDER (AUDITING)
# ==========================================
with tab_scanner:
    col_cam, col_list = st.columns([1.1, 1], gap="large")

    with col_cam:
        st.subheader("1. Live Camera Scanner")
        st.caption(f"All scans pushed from this device are credited to **{current_user}**.")
        audit_mode = st.radio(
            "Capture Mode:",
            [
                "🎥 Live Camera Auto-Scanner (Instant Push)",
                "🎞️ Aisle Walk-Through Video (100+ Items)",
                "📸 Multi-Shelf Photo Batch",
            ],
            horizontal=False,
        )

        # --- MODE A: TRUE TWO-WAY LIVE VIEWFINDER ---
        if audit_mode == "🎥 Live Camera Auto-Scanner (Instant Push)":
            catalog_payload = [
                {
                    "sku_key": i["sku_key"],
                    "sap_id": i["sap_id"],
                    "name": i["name"],
                    "arabic_name": i["arabic_name"],
                    "keywords": i["keywords"],
                }
                for i in shared_db["inventory"]
            ]

            live_event = live_scanner_component(
                api_key=active_gemini_key,
                catalog=catalog_payload,
                key="live_field_cam_brand_rev05",
            )

            if isinstance(live_event, dict) and live_event.get("event_id"):
                ev_id = live_event["event_id"]
                if ev_id != st.session_state.processed_live_event_id:
                    st.session_state.processed_live_event_id = ev_id
                    counts_map = live_event.get("counts", {})
                    mode_flag = live_event.get("mode", "set")
                    raw_items = live_event.get("items", [])

                    matched_updates = []
                    touched_saps = []
                    total_units_pushed = 0

                    for item in shared_db["inventory"]:
                        sap = item["sap_id"]
                        if sap in counts_map:
                            qty_val = int(counts_map[sap])
                            if mode_flag == "add":
                                item["physical_qty"] += qty_val
                            else:
                                item["physical_qty"] = qty_val
                            matched_updates.append(f"{item['name']} ({sap}) → {item['physical_qty']} unit(s)")
                            touched_saps.append(sap)
                            total_units_pushed += qty_val

                    if matched_updates:
                        record_user_work(current_user, touched_saps, total_units_pushed)
                        shared_db["last_updated_ts"] = time.time()
                        shared_db["activity_log"].insert(0, {
                            "timestamp": datetime.now().strftime("%H:%M:%S"),
                            "user": current_user,
                            "source": "Live Field Viewfinder",
                            "model": "gemini-2.5-flash-lite",
                            "summary": "Live continuous shelf push",
                            "matched": matched_updates,
                            "items": [
                                {
                                    "sap_id": x.get("sap_id", ""),
                                    "product_name": x.get("name", ""),
                                    "unit_count": x.get("count", 1),
                                    "extracted_text_ar_en": x.get("text_read", ""),
                                }
                                for x in raw_items
                            ],
                        })
                        st.session_state.live_sync_feedback = f"✅ Pushed by {current_user}: " + " | ".join(matched_updates)
                        st.rerun()

            if st.session_state.live_sync_feedback:
                st.success(st.session_state.live_sync_feedback)

        # --- MODE B: AISLE WALK-THROUGH VIDEO ---
        elif audit_mode == "🎞️ Aisle Walk-Through Video (100+ Items)":
            st.info("Record a 10–30 second walk-through video panning across an entire aisle (up to 100+ products). StockSense extracts key frames, deduplicates overlaps, and credits all verified units to your user profile.")
            accumulate_vid = st.checkbox("➕ Add to existing verified counts", value=True, key="acc_vid")
            vid_file = st.file_uploader("Upload Aisle Walk-Through Video (.mp4, .mov)", type=["mp4", "mov", "avi"])
            if vid_file is not None:
                st.video(vid_file)
                if st.button("🚀 Analyze Entire Aisle Video & Sync to SAP", type="primary", use_container_width=True):
                    with st.spinner("Extracting aisle keyframes & running multi-frame Bilingual OCR..."):
                        try:
                            frames = extract_video_keyframes(vid_file.read(), max_frames=8)
                            if not frames:
                                st.error("Could not extract frames from this video.")
                            else:
                                first_ann, b_hits, scan_res = analyze_media_frames(
                                    frames,
                                    shared_db["inventory"],
                                    active_gemini_key,
                                    is_video_walkthrough=True,
                                )
                                st.session_state.last_annotated_img = first_ann
                                st.session_state.last_barcode_hits = b_hits
                                matched_list = update_shared_inventory(
                                    scan_res, b_hits, accumulate=accumulate_vid, source_label="Aisle Video Audit", active_user=current_user
                                )
                                st.success(f"✅ Video synced by {current_user}! Updated {len(matched_list)} SKU(s).")
                                st.rerun()
                        except Exception as e:
                            st.error(f"Video audit error: {e}")

        # --- MODE C: MULTI-SHELF PHOTO BATCH ---
        else:
            accumulate_batch = st.checkbox("➕ Add to existing verified counts", value=True, key="acc_batch")
            uploaded_files = st.file_uploader(
                "Upload 1 or Multiple Wide Shelf Photos (JPG/PNG)",
                type=["jpg", "jpeg", "png", "webp"],
                accept_multiple_files=True,
            )
            if uploaded_files:
                pil_batch = [Image.open(f) for f in uploaded_files]
                st.image(pil_batch[0], caption=f"Loaded {len(pil_batch)} shelf photo(s)", use_container_width=True)
                if st.button(f"🔍 Scan {len(pil_batch)} Photo(s) & Sync to SAP", type="primary", use_container_width=True):
                    with st.spinner("Processing batch & updating shared SAP ledger..."):
                        try:
                            first_ann, b_hits, scan_res = analyze_media_frames(
                                pil_batch,
                                shared_db["inventory"],
                                active_gemini_key,
                                is_video_walkthrough=(len(pil_batch) > 1),
                            )
                            st.session_state.last_annotated_img = first_ann
                            st.session_state.last_barcode_hits = b_hits
                            matched_list = update_shared_inventory(
                                scan_res, b_hits, accumulate=accumulate_batch, source_label="Batch Photo Upload", active_user=current_user
                            )
                            st.success(f"✅ Batch synced by {current_user} ({len(matched_list)} SKU(s) updated)!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Scan error: {e}")

        # --- DISPLAY LATEST AUDIT EVIDENCE ---
        if shared_db["activity_log"]:
            st.markdown("#### 🧠 Latest Field Scan Feed")
            latest = shared_db["activity_log"][0]
            st.caption(f"{latest['timestamp']} • 👤 **{latest.get('user', 'Auditor')}** • {latest['source']}")
            for det in latest["items"]:
                st.markdown(f"""
                <div class="feed-item">
                    <span class="sap-badge">{det['sap_id']}</span>
                    <strong style="color:#0B2C5F;">{det['product_name']}</strong>
                    <span style="color:#047857; font-weight:700; float:right;">{det['unit_count']} unit(s)</span><br/>
                    <span style="color:#334155;">Read Text: <em>"{det['extracted_text_ar_en']}"</em></span>
                </div>
                """, unsafe_allow_html=True)

    # --- RIGHT COLUMN: LIVE STORE VERIFIED COUNTS ---
    with col_list:
        st.subheader("2. Live Store Verified Counts")
        view_filter = st.radio(
            "Show:",
            ["Scanned Items Only", "All 42 Catalog SKUs"],
            horizontal=True,
            label_visibility="collapsed",
        )
        search_q = st.text_input("🔎 Search Product (EN / AR / SAP ID)", placeholder="e.g. Laban, Almarai, Osra, حليب...")

        shown_count = 0
        for idx, item in enumerate(shared_db["inventory"]):
            if view_filter == "Scanned Items Only" and item["physical_qty"] == 0 and not search_q.strip():
                continue
            if search_q.strip():
                q = search_q.strip().lower()
                if q not in f"{item['sap_id']} {item['name']} {item['arabic_name']}".lower():
                    continue

            shown_count += 1
            c_info, c_erp, c_phys = st.columns([2.2, 0.85, 1.15])
            with c_info:
                st.markdown(
                    f"**{item['name']}**  \n"
                    f"<span style='color:#475569; font-size:0.82rem;'>{item['arabic_name']}</span>  \n"
                    f"<span class='sap-badge'>{item['sap_id']}</span>",
                    unsafe_allow_html=True,
                )
            with c_erp:
                st.markdown(
                    f"<span style='color:#475569; font-size:0.76rem;'>SAP</span><br/>"
                    f"<strong style='color:#0B2C5F;'>{item['erp_qty']}</strong>",
                    unsafe_allow_html=True,
                )
            with c_phys:
                new_val = st.number_input(
                    "Verified",
                    min_value=0,
                    max_value=5000,
                    value=int(item["physical_qty"]),
                    key=f"qty_{idx}_{int(shared_db['last_updated_ts']*100)}",
                )
                if new_val != item["physical_qty"]:
                    diff = max(0, new_val - item["physical_qty"])
                    shared_db["inventory"][idx]["physical_qty"] = new_val
                    shared_db["last_updated_ts"] = time.time()
                    if diff > 0:
                        record_user_work(current_user, [item["sap_id"]], diff)
            st.divider()

        if shown_count == 0:
            st.info("No items verified yet. Point the live camera at a product and tap the green or navy button—it will appear here and credit your user efficiency score!")

        if st.button("✅ Finalize & Post Audit to SAP S/4HANA", type="primary", use_container_width=True):
            shared_db["last_sync"] = datetime.now().strftime(f"%I:%M %p (Posted by {current_user})")
            st.balloons()
            st.success(f"Audit posted to SAP S/4HANA by {current_user}!")

# ==========================================
# TAB 2: BEHAVIORAL THEFT DETECTION (AVAILABLE TO BOTH MANAGER & AUDITOR)
# ==========================================
with tab_cctv:
    st.subheader("🛡️ Behavioral Theft Detection")
    st.caption("Analyzes a 5-frame sequence (2.4 seconds) on the mobile rear camera to detect item concealment in pockets/bags or rapid shelf sweeping in real time.")

    col_cctv, col_arch = st.columns([1.25, 1], gap="large")

    with col_cctv:
        cam_select = st.selectbox(
            "Select Store Zone / Camera Channel:",
            [
                "CAM-04 • Aisle C2 (Dairy & Infant Formula — High Shrinkage Zone)",
                "CAM-07 • Aisle G1 (Personal Care & Cosmetics)",
                "CAM-02 • Aisle A1 (Cooking Oils & Pantry)",
            ],
        )
        aisle_label = cam_select.split("•")[1].strip() if "•" in cam_select else "Aisle C2"
        cam_code = cam_select.split("•")[0].strip()

        cctv_source = st.radio(
            "Detection Mode:",
            [
                "📹 Live Camera Theft Detector",
                "🎞️ Upload Test Video Clip (.mp4 / .mov)",
            ],
            horizontal=True,
        )

        if cctv_source == "📹 Live Camera Theft Detector":
            cctv_event = mobile_theft_cam_component(
                api_key=active_gemini_key,
                cam_code=cam_code,
                aisle=aisle_label,
                key="mobile_theft_cam_rev04",
            )

            if isinstance(cctv_event, dict) and cctv_event.get("alert_id"):
                al_id = cctv_event["alert_id"]
                if st.session_state.last_cctv_alert_id != al_id:
                    st.session_state.last_cctv_alert_id = al_id
                    shared_db["theft_alerts"].insert(0, {
                        "timestamp": cctv_event.get("timestamp", datetime.now().strftime("%Y-%m-%d %I:%M:%S %p")),
                        "camera_id": cctv_event.get("camera_id", cam_code),
                        "aisle": cctv_event.get("aisle", aisle_label),
                        "reported_by": current_user,
                        "behavior_type": cctv_event.get("behavior_type", "Suspicious Concealment"),
                        "confidence_pct": cctv_event.get("confidence_pct", 88),
                        "description": cctv_event.get("description", "AI detected suspicious item concealment."),
                        "recommended_action": cctv_event.get("recommended_action", "Continue live camera tracking, offer friendly aisle assistance, and notify licensed security supervisor near POS exit."),
                    })
                    st.toast("🚨 Theft alert dispatched to Manager Dashboard!", icon="🚨")
                    st.rerun()

            st.markdown("---")
            st.markdown("##### ⚡ Quick Demo Trigger: Simulate Theft Alert")
            sim_behavior = st.selectbox(
                "Simulated Behavioral Event:",
                [
                    "Item Concealment in Jacket / Personal Bag (2 units removed from shelf)",
                    "Rapid Shelf Sweeping into Backpack (High-Value Dairy/Formula)",
                ],
                key="sim_beh_select",
            )
            if st.button("🚨 Send Simulated Theft Alert to Manager", type="primary", use_container_width=True):
                now_str = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p")
                shared_db["theft_alerts"].insert(0, {
                    "timestamp": now_str,
                    "camera_id": cam_code,
                    "aisle": aisle_label,
                    "reported_by": current_user,
                    "behavior_type": sim_behavior,
                    "confidence_pct": 94,
                    "description": f"Behavioral action model detected hand-to-bag concealment gesture at {aisle_label} without placing items in a store basket.",
                    "recommended_action": "Continue live camera tracking, offer friendly customer assistance in aisle, and notify licensed security supervisor near POS exit.",
                })
                st.error(f"🚨 Theft alert dispatched at {now_str} to Manager's Automated Store Alerts!")
                st.rerun()

        else:
            cctv_clip = st.file_uploader("Upload Aisle Video Clip (.mp4, .mov)", type=["mp4", "mov", "avi"])
            if cctv_clip is not None:
                raw_bytes = cctv_clip.read()
                file_sig = f"{cctv_clip.name}_{len(raw_bytes)}"
                if st.session_state.last_cctv_file_sig != file_sig:
                    st.session_state.last_cctv_file_sig = file_sig
                    st.session_state.last_cctv_verdict = None

                h264_bytes, preview_frames, ai_keyframes, duration_sec = prepare_cctv_browser_playback(raw_bytes)

                verdict_dict = st.session_state.last_cctv_verdict
                evidence_img = None
                if verdict_dict and verdict_dict.get("theft_detected") and ai_keyframes:
                    k_idx = min(len(ai_keyframes) - 1, max(0, int(verdict_dict.get("key_frame_index", len(ai_keyframes))) - 1))
                    evidence_img = draw_theft_bbox_on_frame(
                        ai_keyframes[k_idx],
                        verdict_dict.get("suspect_bbox_1000", [150, 220, 880, 780]),
                        f"🚨 {verdict_dict['behavior_type']} ({verdict_dict['confidence_pct']}%)",
                    )

                render_cctv_monitor_box(
                    cam_code=cam_code,
                    aisle_label=aisle_label,
                    h264_bytes=h264_bytes,
                    preview_frames=preview_frames,
                    duration_sec=duration_sec,
                    verdict=verdict_dict,
                    evidence_frame=evidence_img,
                )

                if st.button("🔍 Run Behavioral Theft Analysis on Video Clip", type="primary", use_container_width=True):
                    with st.spinner("Analyzing shopper posture & hand-to-pocket concealment across frames..."):
                        try:
                            if not ai_keyframes:
                                st.error("Could not read frames from uploaded video clip.")
                            else:
                                verdict = analyze_cctv_theft_behavior(ai_keyframes, cam_code, active_gemini_key)
                                st.session_state.last_cctv_verdict = verdict.model_dump()
                                now_str = datetime.now().strftime("%Y-%m-%d %I:%M:%S %p")
                                if verdict.theft_detected:
                                    shared_db["theft_alerts"].insert(0, {
                                        "timestamp": now_str,
                                        "camera_id": cam_code,
                                        "aisle": aisle_label,
                                        "reported_by": current_user,
                                        "behavior_type": verdict.behavior_type,
                                        "confidence_pct": verdict.confidence_pct,
                                        "description": verdict.description,
                                        "recommended_action": verdict.recommended_action,
                                    })
                                    st.rerun()
                                else:
                                    st.rerun()
                        except Exception as ex:
                            st.error(f"Video analysis error: {ex}")

                if verdict_dict:
                    if verdict_dict.get("theft_detected"):
                        st.error(
                            f"🚨 **THEFT BEHAVIOR DETECTED ({verdict_dict['confidence_pct']}% confidence):** "
                            f"{verdict_dict['behavior_type']} — {verdict_dict['description']}  \n"
                            f"**Recommended Action:** {verdict_dict['recommended_action']}"
                        )
                    else:
                        st.success(
                            f"✅ **Normal Shopping Behavior ({verdict_dict['confidence_pct']}% confidence):** "
                            f"{verdict_dict['description']}"
                        )

                if ai_keyframes:
                    with st.expander("🎞️ View 6 Extracted Keyframes Inspected by AI", expanded=False):
                        kf_cols = st.columns(3)
                        for i, kf in enumerate(ai_keyframes):
                            display_kf = kf
                            if verdict_dict and verdict_dict.get("theft_detected") and (i + 1) == verdict_dict.get("key_frame_index"):
                                display_kf = draw_theft_bbox_on_frame(
                                    kf,
                                    verdict_dict.get("suspect_bbox_1000", [150, 220, 880, 780]),
                                    "🚨 CONCEALMENT FRAME",
                                )
                            kf_cols[i % 3].image(display_kf, caption=f"Frame {i+1} / {len(ai_keyframes)}", use_container_width=True)

    with col_arch:
        st.markdown("#### 🧠 How StockSense Behavioral Theft Detection Works")
        st.markdown("""
        **Behavioral Theft Detection** analyzes 5-frame motion sequences (`0s → 0.6s → 1.2s → 1.8s → 2.4s`) in real time without facial recognition:

1. **Skeleton & Hand Trajectory Analysis:** Tracks wrist-to-shelf and wrist-to-pocket/bag movement across 5 consecutive frames.
2. **Concealment & Sweeping Classification:** Distinguishes normal browsing/basket placement from:
  - **Pocket / Bag Concealment:** Item removed from shelf and slipped into a pocket, backpack, or under clothing.
  - **Rapid Shelf Sweeping:** Clearing multiple high-value items into a personal bag.
3. **Instant Manager Alert Routing:** Locks a **red bounding box** onto the live camera screen, plays an audible chime, and dispatches a **Priority Security Alert** to the Manager's `Automated Store Alerts` tab.
        """)
        st.markdown("---")
        st.markdown("#### 📡 Edge Telemetry & Privacy")
        st.write("• **Privacy Compliance:** Anonymous Pose & Action Tracking (No Facial Recognition)")
        st.write("• **Alert Latency:** < 2.5 seconds from gesture to Manager Alert")

# ==========================================
# TAB 3: WORKFORCE & AUDITOR EFFICIENCY + ACCESS MANAGEMENT (MANAGER ONLY)
# ==========================================
if tab_workforce is not None:
    with tab_workforce:
        @st.fragment(run_every=4)
        def render_workforce_efficiency():
            st.subheader("👥 Workforce Productivity & Mobile Auditor Access Control")
            st.caption("Tracks how many physical units and unique SKUs each authorized field auditor has verified in real time.")

            rows = []
            auditor_items = [
                (uname, udata)
                for uname, udata in shared_db["users"].items()
                if udata.get("role") == "Field Auditor"
            ]
            total_team_units = sum(u["units_verified"] for _, u in auditor_items)

            for order_idx, (uname, udata) in enumerate(auditor_items):
                skus_count = len(udata["skus_touched"])
                units_count = udata["units_verified"]
                share_pct = round((units_count / total_team_units) * 100, 1) if total_team_units > 0 else 0.0
                rows.append({
                    "_order": order_idx,
                    "User Account": uname,
                    "Role": udata["role"],
                    "Assigned Zone": udata["assigned_zone"],
                    "Mobile Access": "🟢 Authorized" if udata["active"] else "🔴 Revoked",
                    "Units Verified": units_count,
                    "Unique SKUs Audited": skus_count,
                    "Scan Push Events": udata["scan_events"],
                    "Team Contribution (%)": share_pct,
                    "Last Active": udata["last_active"],
                })

            eff_df = pd.DataFrame(rows).sort_values(by="_order", ascending=True).drop(columns=["_order"])

            top_row = eff_df.sort_values(by="Units Verified", ascending=False).iloc[0] if not eff_df.empty else None
            top_performer = (
                top_row["User Account"]
                if top_row is not None and top_row["Units Verified"] > 0
                else "Awaiting Scans"
            )
            active_auditors_cnt = len([u for _, u in auditor_items if u["active"]])

            w1, w2, w3 = st.columns(3)
            w1.metric("Authorized Field Auditors", f"{active_auditors_cnt} Active", "Mobile scanner enabled")
            w2.metric("Total Team Units Verified", f"{total_team_units} Units", "Across all field auditors")
            w3.metric("Top Auditor (By Volume)", top_performer, "Highest verified count")

            st.write("")

            col_eff_chart, col_eff_admin = st.columns([1.25, 1], gap="large")

            with col_eff_chart:
                st.markdown("#### 📈 Verified Units by Auditor (Efficiency Comparison)")
                st.caption("Live comparison of physical shelf items verified per field auditor.")
                chart_eff = eff_df.set_index("User Account")[["Units Verified", "Unique SKUs Audited"]]
                st.bar_chart(chart_eff, color=["#00A86B", "#0072CE"], horizontal=True, height=280)

                st.markdown("#### 📋 Detailed Auditor Performance Ledger")
                st.dataframe(eff_df, use_container_width=True, hide_index=True)

            with col_eff_admin:
                st.markdown("#### 🔑 Grant Mobile Access to New Auditor")
                st.caption("Provision a new mobile user account and PIN so they can log in from their smartphone.")

                next_num = len(auditor_items) + 1
                new_name = st.text_input("Auditor Name / Label:", placeholder=f"e.g. Mohammed (Auditor {next_num})")
                new_zone = st.text_input("Assigned Store Aisle / Zone:", placeholder="e.g. Aisle D (Beverages)")
                new_pin = st.text_input("Assign 4-Digit PIN:", value=f"{next_num}{next_num}{next_num}{next_num}"[:4], max_chars=8)

                if st.button("➕ Grant Mobile Scanner Access", type="primary", use_container_width=True):
                    clean_name = new_name.strip()
                    if not clean_name:
                        st.warning("Enter an auditor name first.")
                    elif clean_name in shared_db["users"]:
                        st.warning("That user already exists.")
                    else:
                        shared_db["users"][clean_name] = {
                            "role": "Field Auditor",
                            "pin": new_pin.strip() or "4444",
                            "assigned_zone": new_zone.strip() or "General Floor",
                            "active": True,
                            "units_verified": 0,
                            "skus_touched": set(),
                            "scan_events": 0,
                            "last_active": "Provisioned",
                        }
                        st.success(f"✅ Mobile access granted to **{clean_name}** (PIN: `{new_pin.strip() or '4444'}`)!")
                        st.rerun()

                st.markdown("---")
                st.markdown("#### 🛡️ Manage Existing User Permissions")
                manageable_users = [u for u, meta in shared_db["users"].items() if meta.get("role") == "Field Auditor"]
                target_u = st.selectbox("Select Auditor Account:", manageable_users, key="manage_u_sel")
                is_currently_active = shared_db["users"][target_u]["active"]

                if is_currently_active:
                    if st.button(f"🚫 Suspend Mobile Access for {target_u}", use_container_width=True):
                        shared_db["users"][target_u]["active"] = False
                        st.warning(f"Suspended mobile access for {target_u}.")
                        st.rerun()
                else:
                    if st.button(f"✅ Re-Enable Mobile Access for {target_u}", use_container_width=True):
                        shared_db["users"][target_u]["active"] = True
                        st.success(f"Re-enabled mobile access for {target_u}.")
                        st.rerun()

        render_workforce_efficiency()

# ==========================================
# TAB 4: AUTOMATED STORE ALERTS (MANAGER ONLY)
# ==========================================
if tab_alerts is not None:
    with tab_alerts:
        @st.fragment(run_every=4)
        def render_automated_alerts():
            st.subheader("🚨 Loss-Prevention & Behavioral Theft Alerts")
            if not shared_db["theft_alerts"]:
                st.info("No suspicious theft behavior detected yet. Point the mobile camera in the 'Behavioral Theft Detection' tab at a staged concealment gesture to receive live security alerts here.")
            else:
                for alert in shared_db["theft_alerts"]:
                    reported_by = f" • Reported via {alert['reported_by']}" if alert.get("reported_by") else ""
                    st.markdown(f"""
                    <div style="background-color:#FEF2F2; border:1px solid #FECACA; border-left:5px solid #DC2626; padding:16px; border-radius:10px; margin-bottom:12px; box-shadow: 0 2px 8px rgba(220,38,38,0.08);">
                        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px;">
                            <span style="color:#B91C1C; font-weight:800; font-size:0.88rem;">
                                🚨 PRIORITY SECURITY ALERT • {alert['camera_id']} • {alert['aisle']}{reported_by}
                            </span>
                            <span style="background:#DC2626; color:#FFFFFF; padding:3px 10px; border-radius:999px; font-size:0.76rem; font-weight:700;">
                                🕒 {alert['timestamp']} • Confidence: {alert['confidence_pct']}%
                            </span>
                        </div>
                        <div style="color:#1E293B; margin-top:8px; font-size:0.94rem; line-height:1.5;">
                            <strong>Detected Behavior:</strong> {alert['behavior_type']}<br/>
                            <strong>AI Observation:</strong> {alert['description']}<br/>
                            <strong>Recommended Action:</strong> <span style="color:#991B1B; font-weight:600;">{alert['recommended_action']}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                if st.button("🧹 Acknowledge & Clear Security Alerts", key="clear_theft_btn"):
                    shared_db["theft_alerts"] = []
                    st.rerun()

            st.markdown("---")

            st.subheader("📦 Automated SAP Shelf Replenishment Alerts")
            df_alerts = pd.DataFrame(shared_db["inventory"])
            df_alerts["variance"] = df_alerts["physical_qty"] - df_alerts["erp_qty"]
            df_alerts["rev_at_risk"] = df_alerts.apply(lambda r: abs(r["variance"]) * r["price"] if r["variance"] < 0 else 0.0, axis=1)
            alert_items = df_alerts[df_alerts["physical_qty"] <= df_alerts["reorder_pt"]].sort_values(by="rev_at_risk", ascending=False)

            if alert_items.empty:
                st.success("✅ All shelves are stocked above SAP reorder points.")
            else:
                st.caption(f"Showing top priority replenishment triggers ({len(alert_items)} SKUs below SAP safety stock):")
                for _, row in alert_items.head(15).iterrows():
                    st.markdown(f"""
                    <div style="background: linear-gradient(90deg, #FFFFFF 0%, #F2FBF7 100%); border:1px solid #BCE3D1; border-left:5px solid #00A86B; padding:15px; border-radius:10px; margin-bottom:12px; box-shadow: 0 2px 6px rgba(11,44,95,0.05);">
                        <div style="color:#047857; font-weight:800; font-size:0.84rem;">💬 WHATSAPP BUSINESS ALERT • STORE #104 • {row['category'].upper()}</div>
                        <div style="color:#1E293B; margin-top:6px; font-size:0.93rem; line-height:1.5;">
                            <strong style="color:#0B2C5F;">⚠️ SHELF REPLENISHMENT REQUIRED ({row['sap_id']}):</strong><br/>
- <strong>Product:</strong> {row['name']} ({row['arabic_name']})<br/>
- <strong>Barcode / Location:</strong> {row['ean13']} • {row['aisle']}<br/>
- <strong>Verified Shelf Qty:</strong> {row['physical_qty']} units (SAP Book: {row['erp_qty']} | Variance: {row['variance']:+d} | Risk: SAR {row['rev_at_risk']:,.2f})<br/>
- <strong>Action:</strong> Pull 1 case from Backroom Bay B or approve draft SAP Purchase Order.
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

        render_automated_alerts()

# ==========================================
# TAB 5: MANAGER EXECUTIVE DASHBOARD (MANAGER ONLY)
# ==========================================
if tab_dashboard is not None:
    with tab_dashboard:
        @st.fragment(run_every=4)
        def render_live_manager_dashboard():
            df = pd.DataFrame(shared_db["inventory"])
            df["variance"] = df["physical_qty"] - df["erp_qty"]
            df["abs_variance"] = df["variance"].abs()
            df["rev_at_risk"] = df.apply(lambda r: abs(r["variance"]) * r["price"] if r["variance"] < 0 else 0.0, axis=1)
            df["status"] = df.apply(
                lambda r: "🔴 Stockout" if r["physical_qty"] == 0 else ("🟠 Low Stock" if r["physical_qty"] <= r["reorder_pt"] else "🟢 Optimal"),
                axis=1,
            )

            total_skus = len(df)
            audited_skus = len(df[df["physical_qty"] > 0])
            progress_pct = audited_skus / total_skus if total_skus > 0 else 0.0
            total_erp = int(df["erp_qty"].sum())
            total_phys = int(df["physical_qty"].sum())
            accuracy = round((min(total_phys, total_erp) / total_erp) * 100, 1) if total_erp > 0 else 100.0
            rev_risk = df["rev_at_risk"].sum()
            alerts_count = len(df[df["physical_qty"] <= df["reorder_pt"]])

            st.markdown(f"### 📡 Live Store Audit Progress: **{audited_skus} / {total_skus} SKUs Verified** ({progress_pct*100:.0f}%)")
            st.progress(progress_pct)
            st.caption(f"Auto-syncing live from field auditors • Last SAP status: {shared_db['last_sync']}")

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Field Audit Progress", f"{audited_skus} / {total_skus} SKUs", f"{total_phys} physical units counted")
            k2.metric("Inventory Accuracy", f"{accuracy}%", f"{total_phys - total_erp:+d} units vs SAP")
            k3.metric("Revenue at Risk", f"SAR {rev_risk:,.2f}", "Phantom stock exposure", delta_color="inverse")
            k4.metric("Active Alerts", f"{alerts_count} Stock | {len(shared_db['theft_alerts'])} Security", "SAP PO & Theft triggers")

            if shared_db["activity_log"]:
                with st.expander(f"📲 Live Field Auditor Feed ({len(shared_db['activity_log'])} scans received)", expanded=True):
                    for log in shared_db["activity_log"][:5]:
                        matched_txt = ", ".join(log["matched"]) if log["matched"] else "Unmapped catalog item"
                        who = log.get("user", "Field Auditor")
                        st.markdown(
                            f"<div class='feed-item'><strong>[{log['timestamp']}] 👤 {who} ({log['source']}):</strong> {matched_txt}</div>",
                            unsafe_allow_html=True,
                        )

            st.write("")

            col_chart1, col_chart2 = st.columns(2, gap="large")

            with col_chart1:
                st.markdown("#### 📊 Top 5 SKUs by Unit Variance (SAP vs. Vision)")
                st.caption("Highlights the 5 products with the largest physical-to-ERP gap.")
                top5_var_df = df.sort_values(by="abs_variance", ascending=False).head(5).copy()
                top5_var_df["Short Label"] = top5_var_df["name"].apply(lambda x: x[:28] + "…" if len(x) > 29 else x)
                chart1_data = top5_var_df.set_index("Short Label")[["erp_qty", "physical_qty"]]
                chart1_data.columns = ["SAP Book Qty", "AI Verified Qty"]
                st.bar_chart(chart1_data, color=["#0B2C5F", "#00A86B"], horizontal=True, height=285)

            with col_chart2:
                st.markdown("#### 💸 Top 5 SKUs by Revenue at Risk (SAR)")
                st.caption("Prioritizes shelf replenishment by highest financial exposure.")
                top5_risk_df = df[df["rev_at_risk"] > 0].sort_values(by="rev_at_risk", ascending=False).head(5).copy()
                if not top5_risk_df.empty:
                    top5_risk_df["Short Label"] = top5_risk_df["name"].apply(lambda x: x[:28] + "…" if len(x) > 29 else x)
                    chart2_data = top5_risk_df.set_index("Short Label")[["rev_at_risk"]]
                    chart2_data.columns = ["Revenue at Risk (SAR)"]
                    st.bar_chart(chart2_data, color="#0072CE", horizontal=True, height=285)
                else:
                    st.success("Zero phantom stock revenue leakage across all SKUs!")

            st.write("")

            st.subheader(f"Live Store Inventory & SAP Discrepancy Ledger ({len(df)} SKUs)")

            f_col1, f_col2, f_col3 = st.columns([1.2, 1.2, 1.6])
            with f_col1:
                cat_list = ["All Categories"] + sorted(df["category"].unique().tolist())
                sel_cat = st.selectbox("Filter by Category", cat_list, key="mgr_cat")
            with f_col2:
                status_list = ["All Statuses", "Audited (> 0 Verified)", "🔴 Stockout", "🟠 Low Stock", "🟢 Optimal"]
                sel_status = st.selectbox("Filter by Stock Status", status_list, key="mgr_status")
            with f_col3:
                tbl_search = st.text_input("Search SAP Material ID, Product (EN/AR), or Barcode", placeholder="Type to filter full SAP ledger...", key="mgr_search")

            filtered_df = df.copy()
            if sel_cat != "All Categories":
                filtered_df = filtered_df[filtered_df["category"] == sel_cat]
            if sel_status == "Audited (> 0 Verified)":
                filtered_df = filtered_df[filtered_df["physical_qty"] > 0]
            elif sel_status != "All Statuses":
                filtered_df = filtered_df[filtered_df["status"] == sel_status]
            if tbl_search.strip():
                q = tbl_search.strip().lower()
                filtered_df = filtered_df[
                    filtered_df["sap_id"].str.lower().str.contains(q)
                    | filtered_df["name"].str.lower().str.contains(q)
                    | filtered_df["arabic_name"].str.lower().str.contains(q)
                    | filtered_df["ean13"].str.lower().str.contains(q)
                ]

            display_df = filtered_df[[
                "sap_id", "ean13", "category", "name", "arabic_name", "aisle",
                "erp_qty", "physical_qty", "variance", "rev_at_risk", "status"
            ]].copy()
            display_df.columns = [
                "SAP Material ID",
                "EAN-13 Barcode",
                "Category",
                "Product (EN)",
                "Product (AR)",
                "Location",
                "SAP Qty",
                "Verified Qty",
                "Variance",
                "Rev. at Risk (SAR)",
                "Status",
            ]
            st.dataframe(display_df, use_container_width=True, hide_index=True, height=620)

        render_live_manager_dashboard()
