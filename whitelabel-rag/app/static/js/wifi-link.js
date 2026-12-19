/* PocketProRoot WiFi phone link: clickable header link on every page.
   The backend supplies this computer's LAN address (start.sh detects it
   on the host and passes POCKETPROOT_LAN_IP through Docker); the port
   is the one this page was actually opened on, so a bumped port stays
   correct. No usable address = plain fallback text, never invented.
   Also exposes window.PocketProWifiLanIp (a Promise of the LAN address
   or null) so the Jarvis hub can build WiFi links for running builds. */
(function () {
  "use strict";

  function usableLanHost(host) {
    var parts = String(host || "").split(".");
    if (parts.length !== 4) return false;
    for (var i = 0; i < 4; i++) {
      if (!/^\d+$/.test(parts[i]) || Number(parts[i]) > 255) return false;
    }
    var o1 = Number(parts[0]), o2 = Number(parts[1]);
    if (o1 === 0 || o1 === 127 || o1 >= 224) return false;
    if (o1 === 169 && o2 === 254) return false;
    if (o1 === 100 && o2 >= 64 && o2 <= 127) return false;
    return true;
  }

  function fetchLanIp() {
    /* Already opened over the LAN (e.g. from the phone): link itself. */
    if (usableLanHost(window.location.hostname)) {
      return Promise.resolve(window.location.hostname);
    }
    return fetch("/api/wifi-link")
      .then(function (res) { return res.json(); })
      .then(function (data) {
        return data && usableLanHost(data.lan_ip) ? data.lan_ip : null;
      })
      .catch(function () { return null; });
  }

  var lanIpPromise = fetchLanIp();
  window.PocketProWifiLanIp = lanIpPromise;

  function render(lanIp) {
    var port = window.location.port;
    var suffix = port ? ":" + port : "";
    document.querySelectorAll("[data-wifi-link]").forEach(function (el) {
      el.innerHTML = "";
      if (lanIp) {
        var url = "http://" + lanIp + suffix;
        el.appendChild(document.createTextNode("📱 Open on your phone (same WiFi): "));
        var a = document.createElement("a");
        a.href = url;
        a.textContent = url;
        el.appendChild(a);
      } else {
        el.textContent = "📱 Open on your phone (same WiFi): could not find your WiFi address — use the localhost link on this computer";
      }
    });
  }

  function ready() { lanIpPromise.then(render); }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", ready);
  } else {
    ready();
  }
})();
