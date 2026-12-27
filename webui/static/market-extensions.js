"use strict";

let latestCatalogPreview = null;
let marketExtensionStates = {};
let marketExportError = null;
let previewHidden = false;
let catalogBusy = false;

async function catalogAction(button, task){
  if(catalogBusy) return;
  catalogBusy = true;
  $("actionError").hidePopover();
  button.setAttribute("aria-busy","true");
  const delay = new Promise(resolve=>setTimeout(resolve,300));
  try {
    const revision = previewRevision;
    const status = await pollExtensions();
    await delay;
    if(!status || marketExportError || revision !== previewRevision)
      return actionError("Failed to import");
    if(!latestCatalogPreview) return actionError("No items to import");
    await task();
  } finally {
    button.removeAttribute("aria-busy");
    catalogBusy = false;
  }
}

function restoreCatalogPreview(){
  return catalogAction($("reviewCatalog"), ()=>{
    previewHidden = false;
    updateStagedPreview(latestCatalogPreview);
    ($("btn-load-app-export").hidden ? $("btn-run-export-filters") : $("btn-load-app-export")).focus();
  });
}

async function clearMarketCatalog(){
  if(catalogBusy) return;
  catalogBusy = true;
  try {
    if(extLoaded.size){
      await clearDealsExtension();
      if(extLoaded.size) return;
    }
    if(latestCatalogPreview){
      previewHidden = true;
      updateStagedPreview({ids:[]});
      $("reviewCatalog").focus();
    }
  } finally { catalogBusy = false; }
}

function importMarketBlacklist(){
  reMaskSettings();
  CatalogReview.open({
    title:"Adurite · Blacklist",
    selectedIds:blacklistPicker.ids,
    namesFor:ids=>blacklistPicker.namesFor(ids),
    replaceIds:ids=>blacklistPicker.replaceIds(ids),
    async read(){
      if(!await pollExtensions()) return null;
      return {snapshot:latestCatalogPreview && {...latestCatalogPreview, revision:previewRevision}, error:marketExportError};
    }
  });
}

function drawMarketExtensionActions(){
  const hasItems = !!stagedInfo.ids?.length;
  const hasFilters = !!Object.keys(stagedInfo.filters || {}).length;
  const available = catalogConnected || catalogStaged || !!marketExportError;
  $("catalogPrompt").hidden = available;
  $("reviewCatalog").hidden = !previewHidden;
  $("btn-load-app-export").hidden = previewHidden || !(hasItems || available && !hasFilters);
  $("blackImport").hidden = !available;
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
  for(const key of ["catalog","adurite"]){
    const links = $(key+"Setup").querySelector(".extension-links");
    const known = status?.[key] === true || key === "catalog" && (catalogConnected || catalogStaged);
    links.querySelector('a[href*="extensions#"]').hidden = known;
    links.querySelector('a[href*="downloads#"]').hidden = !known;
  }
  const credentials = marketExtensionStates.credentials;
  $("credentialReady").hidden = credentials !== "Ready";
  SetupPrompt.update($("marketCredentialsAction").parentElement, "market-sync", credentials === "Ready",
    "Set up Credential Sync", null, $("roliCreds").querySelector("summary"));
  SetupPrompt.update($("helperPrompt"), "market-helper", status?.adurite === true,
    "Get Adurite Helper", "Manage helper links", $("dealsStart").disabled ? $("dealsStop") : $("dealsStart"));
  $("credentialsExtensionLink").textContent = status?.credentials === true ? "Check for updates" : "Get extension";
}

function importCatalogItems(){
  return catalogAction($("btn-load-app-export"), async ()=>{
    const blocked = extBlockHint();
    if(blocked) return actionError(blocked);
    const ids = [...new Set((stagedInfo.ids || []).map(Number).filter(n=>Number.isSafeInteger(n) && n > 0))];
    if(!ids.length) return actionError("No items to import");
    await applyLoadedIds(ids);
  });
}

function openMarketCatalog(){
  showTab("deals", document.querySelector('[data-tab="deals"]'));
  const tab = document.querySelector('[data-subtab="extension"]');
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

const QUICKSTART_STEPS = [
  {title:"Connect your account", body:"Open Settings to add your Roblox ID or set up Credential Sync."},
  {title:"Build trade ads", body:"Add items in Ad Poster, save your loop, and press Start."},
  {title:"Get alerts", body:"Set up Trade Alerts or Adurite Deals and link Discord for pings."},
];
let quickStartIndex = 0;
let quickStartReturnFocus = null;

function renderQuickStart(){
  const step = QUICKSTART_STEPS[quickStartIndex];
  $("quickStartStep").textContent = `Step ${quickStartIndex + 1} of ${QUICKSTART_STEPS.length}`;
  $("quickStartTitle").textContent = step.title;
  $("quickStartBody").textContent = step.body;
  $("quickStartBack").disabled = quickStartIndex === 0;
  $("quickStartNext").textContent = quickStartIndex === QUICKSTART_STEPS.length - 1 ? "Done" : "Next";
}

function initializeQuickStart(){
  const card = $("quickStartCard");
  if(!card) return;
  let localSeen = false;
  try { localSeen = localStorage.getItem("market-quickstart-seen") === "1"; } catch {}
  if(cfg.app?.quickstart_seen === false && !localSeen){
    quickStartIndex = 0;
    renderQuickStart();
    card.hidden = false;
  } else {
    card.hidden = true;
  }
}

function openQuickStart(replay = false){
  const card = $("quickStartCard");
  if(!card) return;
  quickStartReturnFocus = settingsReturnFocus || document.activeElement;
  if($("settingsOverlay").classList.contains("open")) closeSettings();
  quickStartIndex = 0;
  renderQuickStart();
  card.hidden = false;
  if(replay) $("quickStartTitle").focus();
}

function stepQuickStart(delta){
  const next = quickStartIndex + delta;
  if(next >= QUICKSTART_STEPS.length){ dismissQuickStart(); return; }
  if(next < 0) return;
  quickStartIndex = next;
  renderQuickStart();
}

function dismissQuickStart(){
  const card = $("quickStartCard");
  if(!card) return;
  const focused = card.contains(document.activeElement);
  card.hidden = true;
  if(cfg?.app) cfg.app.quickstart_seen = true;
  try { localStorage.setItem("market-quickstart-seen", "1"); } catch {}
  fetch("/api/config", {
    method:"POST",
    headers:{"Content-Type":"application/json"},
    body:JSON.stringify({app:{quickstart_seen:true}}),
  }).catch(()=>{});
  if(focused){
    const target = quickStartReturnFocus && quickStartReturnFocus.isConnected ? quickStartReturnFocus : $("settingsBtn");
    target?.focus();
  }
  quickStartReturnFocus = null;
}
