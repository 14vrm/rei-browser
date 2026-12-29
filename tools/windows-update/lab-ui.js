// MPL-2.0. Inserted only in the isolated b8 application packages.
(async () => {
  const root = Services.env.get("REI_B8_LAB");
  if (!root || PrivateBrowsingUtils.isWindowPrivate(window)) {
    return;
  }
  const build = Services.appinfo.appBuildID;
  const bar = document.createXULElement("hbox");
  bar.id = "rei-lab";
  bar.setAttribute("align", "center");
  bar.style.cssText = "background:#322849;color:white;padding:10px 16px;font-size:15px";
  const label = document.createXULElement("label");
  label.setAttribute("flex", "1");
  const button = document.createXULElement("button");
  button.label = "Restart to update";
  button.hidden = true;
  bar.append(label, button);
  document.documentElement.prepend(bar);
  button.addEventListener("command", async () => {
    const path = PathUtils.join(root, "restart");
    await IOUtils.writeUTF8(path, build);
    const cancel = Cc["@mozilla.org/supports-PRBool;1"].createInstance(Ci.nsISupportsPRBool);
    Services.obs.notifyObservers(cancel, "quit-application-requested", "restart");
    if (cancel.data) {
      await IOUtils.remove(path);
      return;
    }
    Services.startup.quit(Ci.nsIAppStartup.eAttemptQuit);
    // A beforeunload cancellation keeps this window alive.
    if (!window.closed) await IOUtils.remove(path, {ignoreAbsent: true});
  });
  for (let i = 0; i < 300 && !window.closed; i++) {
    const status = await IOUtils.readUTF8(PathUtils.join(root, "status")).catch(() => "Checking");
    label.value = "Rei   /   b8    " + build + "     •     Local update test    /    " + status;
    if (status === "Ready to restart") button.hidden = false;
    if (!["Checking", "Downloading", "Metadata verified", "Interrupted - retrying",
          "Verifying", "Signature and SHA256 verified"].includes(status)) break;
    await new Promise(resolve => window.setTimeout(resolve, 500));
  }
})().catch(console.error);
