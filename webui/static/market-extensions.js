"use strict";

let latestCatalogPreview = null;
let catalogPreviewFrozen = false;
let marketExtensionStates = {};
let marketExportError = null;
let marketDiagnosticsText = "";

function marketHintDismissed(name){
  try { return localStorage.getItem("market-extension-tip-" + name) === "dismissed"; }
  catch { return false; }
}

const dismissedMarketHints = new Set();
function dismissMarketHint(name){
  dismissedMarketHints.add(name);
  try { localStorage.setItem("market-extension-tip-" + name, "dismissed"); } catch {}
  drawMarketExtensionActions();
}

function drawMarketExtensionActions(){
  const catalogUsable = catalogConnected || catalogStaged || !!latestCatalogPreview || !!stagedInfo.ids?.length;
  const helperDetected = marketExtensionStates.adurite === "Detected";
  const credentialsDetected = marketExtensionStates.credentials === "Detected";
  const ready = {catalog:catalogUsable, adurite:helperDetected, credentials:credentialsDetected};
  $("marketCatalogAction").textContent = catalogUsable ? "Import from Catalog" : "Set up Catalog";
  $("marketHelperAction").textContent = helperDetected ? "Manage helper links" : "Get Adurite Helper";
  $("marketCredentialsAction").textContent = credentialsDetected ? "Manage sync" : "Set up Credential Sync";
  for(const group of document.querySelectorAll("[data-market-context]")){
    const name = group.dataset.marketContext;
    group.querySelector(".market-first-use").hidden = ready[name] || dismissedMarketHints.has(name) || marketHintDismissed(name);
  }
  const state = $("catalogExportStatus");
  const newerExport = catalogPreviewFrozen && latestCatalogPreview && latestCatalogPreview !== stagedInfo;
  const droppedExport = catalogPreviewFrozen && !latestCatalogPreview && !catalogStaged && !!stagedInfo.ids?.length;
  const message = [
    newerExport ? "A newer export is available. Select Import from Catalog to review it." : "",
    droppedExport ? "The latest export is unavailable. You can still use the items already in this preview." : "",
    marketExportError ? (catalogStaged ? "The latest export failed. The previous export is available. Retry in Catalog." : "The export failed. Fix the issue in Catalog and export again.") : ""
  ].filter(Boolean).join(" ");
  if(state.textContent !== message) state.textContent = message;
  state.hidden = !message;
}

function marketExtensionLabel(name, status){
  if(!status) return "Check unavailable";
  if(name === "catalog" && status.catalogConnection === true) return "Ready";
  if(status[name] === true) return "Detected";
  return "Waiting for Chrome";
}

function drawMarketExtensionStatus(status){
  const elVersion = $("marketWhatsNew");
  const architecture = elVersion.dataset.architecture.toLowerCase();
  const permittedArchitectures = new Set(["amd64", "x86", "x86_64", "arm64", "aarch64"]);
  const diagnostics = ["Limdex Market " + elVersion.dataset.version,
    "Architecture: " + (permittedArchitectures.has(architecture) ? architecture : "unknown")];
  const labels = {catalog:"Catalog", adurite:"Adurite Helper", credentials:"Credential Sync"};
  for(const el of document.querySelectorAll("[data-extension]")){
    const name = el.dataset.extension;
    const label = marketExtensionLabel(name, status);
    marketExtensionStates[name] = label;
    if(el.textContent !== label) el.textContent = label;
    el.classList.toggle("connected", label === "Ready" || label === "Detected");
    diagnostics.push(labels[name] + ": " + label);
  }
  $("catalogConnectionHelp").textContent = marketExtensionStates.catalog === "Ready"
    ? "The Catalog Setup connection passed its latest check."
    : status?.catalogReady || status?.catalogFirefoxReady
      ? "The older Market connector is enabled. Export from Catalog to check staging."
      : "Open Catalog to check its connection. If it cannot connect, run Catalog Setup or repair the existing installation.";
  const lastExport = $("catalogLastExport");
  if(status){
    const saved = status.lastExportAt;
    lastExport.hidden = !Number.isInteger(saved) || saved <= 0 || saved >= 253402300800;
    lastExport.textContent = lastExport.hidden ? "" : "Last successful export " + new Date(saved * 1000).toLocaleString();
  }
  if(status) marketExportError = ["INVALID_EXPORT", "SAVE_FAILED"].includes(status.exportError) ? status.exportError : null;
  if(marketExportError) diagnostics.push("Catalog export: " + marketExportError);
  marketDiagnosticsText = diagnostics.join("\n");
  if($("marketDiagnosticsPreview").textContent !== marketDiagnosticsText){
    $("marketDiagnosticsPreview").textContent = marketDiagnosticsText;
    $("marketDiagnosticsStatus").textContent = "";
  }
}

async function copyMarketDiagnostics(){
  const message = $("marketDiagnosticsStatus");
  const preview = $("marketDiagnosticsPreview");
  try {
    await navigator.clipboard.writeText(preview.textContent);
    message.textContent = "Diagnostics copied.";
  } catch {
    message.textContent = "Could not copy. Select the preview text and copy it manually.";
    preview.focus();
  }
}

async function catalogContextAction(){
  if($("marketCatalogAction").textContent === "Set up Catalog") return openExtensions("catalog");
  const action = $("marketCatalogAction");
  action.setAttribute("aria-busy", "true");
  await pollExtensions();
  action.removeAttribute("aria-busy");
  if(latestCatalogPreview) updateStagedPreview(latestCatalogPreview);
  catalogPreviewFrozen = !!stagedInfo.ids?.length;
  $("appExportHint").textContent = "";
  drawMarketExtensionActions();
}

function openMarketCatalog(){
  showTab("deals", document.querySelector('[data-tab="deals"]'));
  const tab = document.querySelector('[data-subtab="extension"]');
  if(!tab.classList.contains("on")) showSubTab("tab-deals", "extension", tab);
  $("marketCatalogAction").focus();
}

function initializeMarketNotes(){
  const notes = $("marketWhatsNew");
  const remembered = cfg.app?.dismissed_release_notes;
  let localDismissal = false;
  try { localDismissal = localStorage.getItem("market-release-" + notes.dataset.version) === "dismissed"; } catch {}
  notes.hidden = !Array.isArray(remembered) || remembered.includes(notes.dataset.version) || localDismissal;
}

function dismissMarketNotes(){
  const notes = $("marketWhatsNew");
  notes.hidden = true;
  try { localStorage.setItem("market-release-" + notes.dataset.version, "dismissed"); } catch {}
  fetch("/api/release-notes/dismiss", {method:"POST"}).catch(()=>{});
}

function reopenMarketNotes(){
  closeSettings();
  $("marketWhatsNew").hidden = false;
  $("marketWhatsNewTitle").focus();
  $("marketWhatsNew").scrollIntoView({block:"nearest"});
}
