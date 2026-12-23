"use strict";

let latestCatalogPreview = null;
let catalogPreviewFrozen = false;
let marketExtensionStates = {};
let marketExportError = null;

function drawMarketExtensionActions(){
  $("catalogSetupAction").hidden = !!stagedInfo.ids?.length || catalogConnected || catalogStaged;
  const state = $("catalogExportStatus");
  const newerExport = catalogPreviewFrozen && latestCatalogPreview && latestCatalogPreview !== stagedInfo;
  const droppedExport = catalogPreviewFrozen && !latestCatalogPreview && !catalogStaged && !!stagedInfo.ids?.length;
  $("marketCatalogAction").hidden = !newerExport;
  const message = [
    newerExport ? "A newer export is available." : "",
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
  for(const el of document.querySelectorAll("[data-extension]")){
    const name = el.dataset.extension;
    const label = marketExtensionLabel(name, status);
    marketExtensionStates[name] = label;
    if(el.textContent !== label) el.textContent = label;
    el.classList.toggle("connected", label === "Ready" || label === "Detected");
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
}

// With an existing preview, import exactly the reviewed items. If an export
// arrived since the last poll, let the user review it before changing Deals.
async function importCatalogItems(){
  if(stagedInfo.ids?.length) return loadAppExport();
  const button = $("btn-load-app-export");
  if(button.getAttribute("aria-busy") === "true") return;
  button.setAttribute("aria-busy", "true");
  try {
    await pollExtensions();
    if(latestCatalogPreview && !stagedInfo.ids?.length) updateStagedPreview(latestCatalogPreview);
    $("appExportHint").textContent = stagedInfo.ids?.length ? "" :
      marketExtensionStates.catalog === "Check unavailable" ? "Check failed. Try again." : "No export yet. Choose Export to Limdex in Catalog.";
  } finally {
    button.removeAttribute("aria-busy");
  }
}

async function catalogContextAction(){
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
  $("btn-load-app-export").focus();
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
