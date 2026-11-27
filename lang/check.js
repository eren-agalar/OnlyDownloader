// Ek dil dosyalarını doğrular: metin sayısı ve yer tutucular ({n}, <b>, <kbd>…) İngilizceyle aynı mı?
// Kullanım: node lang/check.js
global.window = {};
const fs = require("fs"), path = require("path");
require(path.join(__dirname, "..", "i18n.js"));
require(path.join(__dirname, "keys.js"));
for (const f of fs.readdirSync(__dirname).filter(f => /^b\d+\.js$/.test(f)).sort()) require(path.join(__dirname, f));

const keys = window.I18N_KEYS, en = window.I18N.en;
const enOf = k => en[k] ?? ({ browser_btn: "Download with OnlyDownloader", browser_sent: "Sent" })[k];
const marks = s => [...String(s).matchAll(/\{\w+\}|<\/?(b|kbd)>/g)].map(m => m[0]).sort().join(" ");
let bad = 0;
for (const [code, arr] of Object.entries(window.I18N_EXTRA)) {
  if (arr.length !== keys.length) { console.log(`${code}: ${arr.length} metin (beklenen ${keys.length})`); bad++; continue; }
  arr.forEach((s, i) => {
    const want = marks(enOf(keys[i])), got = marks(s);
    if (typeof s !== "string" || !s.trim()) { console.log(`${code} #${i + 1} ${keys[i]}: boş`); bad++; }
    else if (want !== got) { console.log(`${code} #${i + 1} ${keys[i]}: "${got}" ≠ "${want}"`); bad++; }
  });
  if (!window.LANG_NAMES[code]) { console.log(`${code}: dil adı eksik`); bad++; }
}
// güncelleme ekranı metinleri: 53 dilin hepsinde olmalı, yer tutucular İngilizceyle aynı
require(path.join(__dirname, "update.js"));
const ukeys = window.UPDATE_KEYS, uen = window.I18N_UPDATE.en;
const allCodes = [...Object.keys(window.I18N), ...Object.keys(window.I18N_EXTRA)];
for (const code of allCodes) {
  const arr = window.I18N_UPDATE[code];
  if (!arr || arr.length !== ukeys.length) { console.log(`${code}: güncelleme metinleri eksik (${arr ? arr.length : 0}/${ukeys.length})`); bad++; continue; }
  arr.forEach((s, i) => {
    if (marks(s) !== marks(uen[i])) { console.log(`${code} ${ukeys[i]}: "${marks(s)}" ≠ "${marks(uen[i])}"`); bad++; }
  });
}
console.log(`${Object.keys(window.I18N_EXTRA).length} ek dil + ${allCodes.length} dilde güncelleme metinleri, ${bad} sorun`);
process.exit(bad ? 1 : 0);
