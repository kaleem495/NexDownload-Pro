const token = document.getElementById("token");
const enabled = document.getElementById("enabled");
const status = document.getElementById("status");
chrome.storage.local.get(["token","enabled"]).then(v => {
  token.value = v.token || ""; enabled.checked = !!v.enabled;
});
document.getElementById("save").addEventListener("click", async () => {
  await chrome.storage.local.set({token:token.value.trim(), enabled:enabled.checked});
  status.textContent = "Settings saved.";
});
