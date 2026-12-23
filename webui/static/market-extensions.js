"use strict";

let latestCatalogPreview = null;
let catalogPreviewFrozen = false;
let marketExtensionStates = {};
let marketExportError = null;
let hiddenMarketPreview = null;

function dismissMarketCatalog(){
  SetupPrompt.dismiss("market-catalog");
  const selector = document.querySelector('[data-subtab="selector"]');
  selector.click();
  selector.focus();
  drawMarketExtensionActions();
}

function toggleExportInfo(){
  const info = $("exportMetadata");
  info.hidden = !info.hidden;
  $("stagedDetails").setAttribute("aria-expanded", String(!info.hidden));
}

function restoreCatalogPreview(){
  const preview = latestCatalogPreview || hiddenMarketPreview;
  if(!preview) return;
  hiddenMarketPreview = null;
  catalogPreviewFrozen = true;
  updateStagedPreview(preview);
  ($("btn-load-app-export").hidden ? $("btn-run-export-filters") : $("btn-load-app-export")).focus();
}

// Clearing a preview never deletes the shared export or manual targets.
async function clearMarketCatalog(){
  if(extLoaded.size){
    await clearDealsExtension();
    if(extLoaded.size) return;
  }
  if(stagedInfo.ids?.length || Object.keys(stagedInfo.filters || {}).length){
    hiddenMarketPreview = stagedInfo;
    catalogPreviewFrozen = false;
    $("stagedSearch").value = "";
    updateStagedPreview({ids:[], saved_at:null});
    $("reviewCatalog").focus();
  }
}

function importMarketBlacklist(){
  reMaskSettings();
  CatalogReview.open({
    title:"Adurite \u00b7 Blacklist", label:"Blacklist",
    selectedIds:blacklistPicker.ids,
    namesFor:ids=>blacklistPicker.namesFor(ids),
    replaceIds:ids=>blacklistPicker.replaceIds(ids),
    async read(){
      await pollExtensions();
      const source = latestCatalogPreview || hiddenMarketPreview || stagedInfo;
      return {snapshot:{...source, revision:previewRevision}, error:marketExportError};
    }
  });
}

function drawMarketExtensionActions(){
  const hasItems = !!stagedInfo.ids?.length;
  const hasFilters = !!Object.keys(stagedInfo.filters || {}).length;
  const available = hasItems || hasFilters || catalogConnected || !!hiddenMarketPreview || !!extLoaded.size;
  const tab = document.querySelector('[data-subtab="extension"]');
  tab.hidden = !available && SetupPrompt.dismissed("market-catalog");
  if(tab.hidden && tab.classList.contains("on")) document.querySelector('[data-subtab="selector"]').click();
  $("catalogPrompt").hidden = available || tab.hidden;
  $("reviewCatalog").hidden = !hiddenMarketPreview;
  $("btn-load-app-export").hidden = !!hiddenMarketPreview || !(hasItems || catalogConnected && !hasFilters);
  $("blackImport").hidden = !(hasItems || hiddenMarketPreview?.ids?.length || latestCatalogPreview?.ids?.length || catalogConnected);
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
  for(const key of ["catalog","adurite"]){
    const links = $(key+"Setup").querySelector(".extension-links");
    const known = status?.[key] === true || key === "catalog" && (catalogConnected || catalogStaged);
    links.querySelector('a[href*="extensions#"]').hidden = known;
    links.querySelector('a[href*="downloads#"]').hidden = !known;
  }
  const lastExport = $("catalogLastExport");
  if(status){
    const saved = status.lastExportAt;
    lastExport.hidden = !Number.isInteger(saved) || saved <= 0 || saved >= 253402300800;
    lastExport.textContent = lastExport.hidden ? "" : "Last export " + new Date(saved * 1000).toLocaleString();
  }
  if(status) marketExportError = ["INVALID_EXPORT", "SAVE_FAILED"].includes(status.exportError) ? status.exportError : null;
  const credentials = marketExtensionStates.credentials;
  SetupPrompt.update($("marketCredentialsAction").parentElement, "market-sync", credentials === "Ready",
    "Set up Credential Sync", "Manage sync", $("roliCreds").querySelector("summary"));
  SetupPrompt.update($("helperPrompt"), "market-helper", status?.adurite === true,
    "Get Adurite Helper", "Manage helper links", $("dealsStart").disabled ? $("dealsStop") : $("dealsStart"));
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
  if(tab.hidden) return openExtensions("catalog");
  if(!tab.classList.contains("on")) showSubTab("tab-deals", "extension", tab);
  document.querySelector(".staged-actions button:not([hidden]):not([hidden] *)")?.focus();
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
