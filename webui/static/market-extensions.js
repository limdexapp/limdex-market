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
  const credentialsReady = marketExtensionStates.credentials === "Ready";
  const ready = {catalog:catalogUsable, adurite:helperDetected, credentials:credentialsReady};
  $("marketCatalogAction").textContent = catalogUsable ? "Import from Catalog" : "Set up Catalog";
  $("marketHelperAction").textContent = helperDetected ? "Manage helper links" : "Get Adurite Helper";
  $("marketCredentialsAction").textContent = credentialsReady ? "Manage sync" : "Set up Credential Sync";
  for(const group of document.querySelectorAll("[data-market-context]")){
    const name = group.dataset.marketContext;
    group.querySelector(".market-first-use").hidden = ready[name] || dismissedMarketHints.has(name) || marketHintDismissed(name);
  }
  const state = $("catalogExportStatus");
  const newerExport = catalogPreviewFrozen && latestCatalogPreview && latestCatalogPreview !== stagedInfo;
  const droppedExport = catalogPreviewFrozen && !latestCatalogPreview && !catalogStaged && !!stagedInfo.ids?.length;
  const message = [
    newerExport ? "A newer export is available. Import to review it." : "",
    droppedExport ? "Export unavailable. You can still use this preview." : "",
    marketExportError ? (catalogStaged ? "The latest export failed. Showing the previous export." : "The export failed. Fix the issue in Catalog and export again.") : ""
  ].filter(Boolean).join(" ");
  if(state.textContent !== message) state.textContent = message;
  state.hidden = !message;
}

function marketExtensionLabel(name, status){
  if(!status) return "Check unavailable";
  if(name === "catalog" && status.catalogConnection === true) return "Ready";
  if(name === "credentials" && status.credentials === true && status.credentialsConnection === true) return "Ready";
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
    ? "Import Catalog items into Deals."
    : status?.catalogReady || status?.catalogFirefoxReady
      ? "Export from Catalog to test the older connector."
      : "Open Catalog to connect. If that fails, run Catalog Setup.";
  const lastExport = $("catalogLastExport");
  if(status){
    const saved = status.lastExportAt;
    lastExport.hidden = !Number.isInteger(saved) || saved <= 0 || saved >= 253402300800;
    lastExport.textContent = lastExport.hidden ? "" : "Last export " + new Date(saved * 1000).toLocaleString();
  }
  if(status) marketExportError = ["INVALID_EXPORT", "SAVE_FAILED"].includes(status.exportError) ? status.exportError : null;
  const credentials = marketExtensionStates.credentials;
  const help = {
    "Ready": "Manage sync in Chrome.",
    "Detected": "Check the connection in Chrome. If Market is missing, run Setup.",
    "Waiting for Chrome": "Open Chrome with Credential Sync enabled.",
    "Check unavailable": "Reopen Extensions to retry the status check."
  }[credentials];
  if($("credentialsConnectionHelp").textContent !== help) $("credentialsConnectionHelp").textContent = help;
  $("credentialsExtensionLink").textContent = status?.credentials === true ? "Check for updates" : "Get extension";
  if(status){
    const services = {roblox:"Roblox", rolimons:"Rolimons", routility:"RoUtility", adurite:"Adurite"};
    let latest, service;
    for(const [provider, label] of Object.entries(services)){
      const saved = status.credentialLastSync?.[provider];
      if(Number.isInteger(saved) && saved > (latest ?? 0) && saved < 253402300800){
        latest = saved;
        service = label;
      }
    }
    const lastSync = $("credentialsLastSync");
    lastSync.hidden = latest === undefined;
    lastSync.textContent = lastSync.hidden ? "" : "Last sync " + new Date(latest * 1000).toLocaleString() + " (" + service + ")";
  }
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
  const focused = notes.contains(document.activeElement);
  notes.hidden = true;
  if(focused) (notes.closest("#settingsOverlay")?.querySelector("[data-open-release]") || $("settingsBtn")).focus();
  try { localStorage.setItem("market-release-" + notes.dataset.version, "dismissed"); } catch {}
  fetch("/api/release-notes/dismiss", {method:"POST"}).catch(()=>{});
}

function reopenMarketNotes(){
  if($("settingsOverlay").classList.contains("open")) $("tab-settings").before($("marketWhatsNew"));
  $("marketWhatsNew").hidden = false;
  $("marketWhatsNewTitle").focus();
  $("marketWhatsNew").scrollIntoView({block:"nearest"});
}
