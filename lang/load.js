// Ek dilleri I18N sözlüğüne çevirir ve dil listesini yerel adlarına göre sıralar.
(function () {
  const keys = window.I18N_KEYS;
  for (const [code, arr] of Object.entries(window.I18N_EXTRA)) {
    window.I18N[code] = Object.fromEntries(keys.map((k, i) => [k, arr[i]]));
  }
  // güncelleme ekranı metinleri (lang/update.js) tüm dillere eklenir
  for (const [code, arr] of Object.entries(window.I18N_UPDATE || {})) {
    if (window.I18N[code]) window.UPDATE_KEYS.forEach((k, i) => { window.I18N[code][k] = arr[i]; });
  }
  const all = [...window.LANGS, ...Object.entries(window.LANG_NAMES)];
  window.LANGS = all.sort((a, b) => a[1].localeCompare(b[1], "en"));
})();
