const API = "http://127.0.0.1:8765/download";

async function sendToApp(url) {
  const {token, enabled} = await chrome.storage.local.get(["token","enabled"]);
  if (!token) throw new Error("Set the app token in the extension popup first.");
  const response = await fetch(API, {
    method: "POST",
    headers: {"Content-Type":"application/json", "X-NexDownload-Token":token},
    body: JSON.stringify({url})
  });
  if (!response.ok) throw new Error("NexDownload Pro did not accept this URL.");
  return true;
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({id:"nexdownload-link", title:"Download with NexDownload Pro", contexts:["link"]});
  chrome.contextMenus.create({id:"nexdownload-page", title:"Send page URL to NexDownload Pro", contexts:["page"]});
  chrome.storage.local.set({enabled:false});
});

chrome.contextMenus.onClicked.addListener(async (info) => {
  const url = info.linkUrl || info.pageUrl;
  if (url && /^https?:\/\//i.test(url)) {
    try { await sendToApp(url); }
    catch (e) { console.warn(e.message); }
  }
});

// Optional auto-capture. Off by default so normal browser downloads are not unexpectedly cancelled.
chrome.downloads.onCreated.addListener(async (item) => {
  const {enabled} = await chrome.storage.local.get(["enabled"]);
  if (!enabled || !item.url || !/^https?:\/\//i.test(item.url)) return;
  try {
    await sendToApp(item.url);
    await chrome.downloads.cancel(item.id);
    await chrome.downloads.erase({id:item.id});
  } catch (e) {
    console.warn("NexDownload capture failed; Chrome download remains available.", e.message);
  }
});
