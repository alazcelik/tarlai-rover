// Languages. Write every visible text in English through t('...'); in Turkish it is looked up here.
// Screens add their own words with Object.assign(I18N_TR, {...}) in js/tr-*.js.
//   t('Row {n} of {m}', {n: 3, m: 5})  -> "5 sıradan 3."
//   pct(78)                            -> "78%" in English, "%78" in Turkish
//   fmtDay(ms) / fmtTime(ms) / fmtDayLong(ms) -> dates in the right language
const I18N_TR = {
"Field rover":"Tarla robotu","Online · Ready for a mission":"Çevrimiçi · Göreve hazır","Battery":"Pil","Soil":"Toprak","Signal":"Sinyal","Good":"İyi",
"Start mission":"Görevi başlat","Tomato rows":"Domates sıraları","Sat 5 Dec · 23 min · 14 photos":"5 Ara Cmt · 23 dk · 14 fotoğraf",
"11 healthy":"11 sağlıklı","3 check":"3 kontrol","2 check":"2 kontrol","1 unhealthy":"1 sağlıksız",
"Home":"Ana sayfa","Monitor":"İzle","Field":"Tarla","Photos":"Fotoğraflar",
"AUTO":"OTO","STOP":"DUR","LIVE · Pan 12° Tilt −8°":"CANLI · Yatay 12° Dikey −8°","Photo 15 · leaf 64":"Fotoğraf 15 · yaprak 64",
"· soil 38% · check this plant":"· toprak %38 · bu bitkiyi kontrol et","Live map":"Canlı harita","Mission · scanning":"Görev · taranıyor",
"Row 3 of 5":"5 sıradan 3.","62% done":"%62 tamamlandı","about 8 min left":"yaklaşık 8 dk kaldı",
"Next stop in 3 m: photo + soil reading":"3 m sonra: fotoğraf + toprak ölçümü","Pause":"Duraklat","Come back":"Geri dön",
"Sat 5 Dec · 23 min · 41 m driven":"5 Ara Cmt · 23 dk · 41 m yol","Leaf health":"Yaprak sağlığı","Path":"Rota",
"Healthy":"Sağlıklı","Check":"Kontrol et","Unhealthy":"Sağlıksız","Photo 9 · Check":"Fotoğraf 9 · Kontrol et","/ 100 leaf health":"/ 100 yaprak sağlığı",
"Row 3":"3. sıra","Row 4":"4. sıra","row 4":"4. sıra","Green 58%":"Yeşil %58","Yellow 30%":"Sarı %30","Brown 12%":"Kahverengi %12",
"Add note":"Not ekle","Open photo":"Fotoğrafı aç","14 photos · avg 81":"14 fotoğraf · ort. 81","All":"Tümü","Needs a look":"Bakılmalı",
"Sessions":"Oturumlar","Today · 14:03":"Bugün · 14:03","Session 4":"Oturum 4",
"Can't reach the rover":"Robota bağlanılamıyor","Your phone and the rover need to be on the same Wi-Fi. Check these, then try again.":"Telefonun ve robot aynı Wi-Fi ağında olmalı. Şunları kontrol edip tekrar dene.",
"Turn the rover on":"Robotu aç","Wait about 30 s for it to start up":"Açılması için yaklaşık 30 sn bekle","Join \"tarlAI-rover\" Wi-Fi":"\"tarlAI-rover\" ağına bağlan",
"In your phone's Wi-Fi settings":"Telefonunun Wi-Fi ayarlarından","Stay close":"Yakında dur","Within about 20 m works best":"20 m içinde en iyi çalışır",
"Try again":"Tekrar dene","Open Wi-Fi settings":"Wi-Fi ayarlarını aç","Trying again automatically in 5 s":"5 sn sonra kendiliğinden tekrar denenecek",
"All photos":"Tüm fotoğraflar","Trends":"Eğilimler","Reports":"Raporlar","Recent sessions":"Son oturumlar","Sat 5 Dec · 14 photos":"5 Ara Cmt · 14 fotoğraf",
"Pepper bed":"Biber tarhı","Thu 3 Dec · 11 photos":"3 Ara Per · 11 fotoğraf","Greenhouse trays":"Sera viyolleri","Tue 1 Dec · 19 photos":"1 Ara Sal · 19 fotoğraf",
"First test":"İlk deneme","Sun 29 Nov · 8 photos":"29 Kas Paz · 8 fotoğraf","Online · 192.168.1.104":"Çevrimiçi · 192.168.1.104",
"Saturday 5 December · 13:48–14:11 · 41 m driven":"5 Aralık Cumartesi · 13:48–14:11 · 41 m yol","Get new photos":"Yeni fotoğrafları al",
"Export CSV":"CSV dışa aktar","Make report":"Rapor oluştur","14 photos":"14 fotoğraf","Soil along the route":"Rota boyunca toprak","Driest spot":"En kuru nokta",
"Photo":"Fotoğraf","Time":"Saat","Where":"Konum","Photo 8":"Fotoğraf 8","Photo 9":"Fotoğraf 9","Photo 10":"Fotoğraf 10",
"88 Healthy":"88 Sağlıklı","64 Check":"64 Kontrol et","38 Unhealthy":"38 Sağlıksız","Compare":"Karşılaştır","Colour map":"Renk haritası",
"Check this plant":"Bu bitkiyi kontrol et","Camera":"Kamera","Pan 12°":"Yatay 12°","Taken":"Çekildi","Same spot, earlier":"Aynı nokta, önceki",
"81 · 1 Dec":"81 · 1 Ara","74 · 3 Dec":"74 · 3 Ara","64 · today":"64 · bugün",
"More yellow than the plants around it. Soil here is drier than the row average (38%). Check again after watering.":"Çevresindeki bitkilerden daha sarı. Buradaki toprak sıra ortalamasından (%38) daha kuru. Suladıktan sonra tekrar kontrol et.",
// settings
"Settings":"Ayarlar","Appearance":"Görünüm","Theme":"Tema","System":"Sistem","Light":"Açık","Dark":"Koyu","Language":"Dil","Rover":"Robot","Name":"Ad",
"Wi-Fi network":"Wi-Fi ağı","Soil sensor":"Toprak sensörü","Calibrated 4 Dec":"4 Ara'da ayarlandı","Camera limits":"Kamera sınırları",
"Pan ±60° · Tilt ±30°":"Yatay ±60° · Dikey ±30°","Missions":"Görevler","Photo every":"Fotoğraf aralığı","3 m":"Her 3 m","Soil reading":"Toprak ölçümü",
"At every stop":"Her durakta","Come back at battery":"Bu pil seviyesinde dön","Units":"Birimler","Metric":"Metrik","Notifications":"Bildirimler",
"Unhealthy plant found":"Sağlıksız bitki bulununca","Mission finished":"Görev bitince","Low battery":"Pil azalınca","About":"Hakkında",
"App version":"Uygulama sürümü","Follows your phone's setting":"Telefonunun ayarını izler","Restart not needed":"Yeniden başlatmak gerekmez",
// shared remarks (data.js insight())
"More yellow than the plants around it.":"Çevresindeki bitkilerden daha sarı.",
"More brown than the plants around it.":"Çevresindeki bitkilerden daha kahverengi.",
"Healthier than the plants around it.":"Çevresindeki bitkilerden daha sağlıklı.",
"Soil here is drier than the row average ({v}).":"Buradaki toprak sıra ortalamasından ({v}) daha kuru.",
"Soil here is wetter than the row average ({v}).":"Buradaki toprak sıra ortalamasından ({v}) daha ıslak.",
"Check again after watering.":"Suladıktan sonra tekrar kontrol et.",
"Have a closer look at this plant.":"Bu bitkiye yakından bak.",
"From rover":"Robottan",
"Tarlabot V2":"Tarlabot V2",
};

function lang() { return Settings.get('lang') === 'en' ? 'en' : 'tr'; }
const missingTR = new Set();
// s: English text, or [text, vars] (as returned by insight()).
function t(s, vars) {
  if (Array.isArray(s)) { vars = s[1]; s = s[0]; }
  let out = s;
  if (lang() === 'tr') {
    if (I18N_TR[s] !== undefined) out = I18N_TR[s];
    else missingTR.add(s);
  }
  if (vars) out = out.replace(/\{(\w+)\}/g, (_, k) => {
    const v = vars[k];
    return typeof v === 'number' && /pct|v|soil/.test(k) && k !== 'n' ? pct(v) : v;
  });
  return out;
}
function pct(n) { return n == null ? '—' : lang() === 'tr' ? '%' + n : n + '%'; }
// "78" + small "%" as HTML, in the right order
function pctHtml(n) { return n == null ? '—' : lang() === 'tr' ? '<small style="margin:0 2px 0 0">%</small>' + n : n + '<small>%</small>'; }
const locale = () => lang() === 'tr' ? 'tr-TR' : 'en-GB';
function fmtTime(ms, secs) { return new Date(ms).toLocaleTimeString(locale(), { hour: '2-digit', minute: '2-digit', ...(secs ? { second: '2-digit' } : {}) }); }
function fmtDay(ms) {   // "Today", "Yesterday", or "Sat 5 Dec" / "5 Ara Cmt"
  const d = new Date(ms), now = new Date();
  const days = Math.round((new Date(now.toDateString()) - new Date(d.toDateString())) / 864e5);
  if (days === 0) return t('Today');
  if (days === 1) return t('Yesterday');
  return d.toLocaleDateString(locale(), { weekday: 'short', day: 'numeric', month: 'short' });
}
function fmtDayLong(ms) { return new Date(ms).toLocaleDateString(locale(), { weekday: 'long', day: 'numeric', month: 'long' }); }
function fmtMin(ms) { return t('{n} min', { n: Math.max(1, Math.round(ms / 60000)) }); }
function applyTheme() {
  const th = Settings.get('theme');
  const dark = th === 'dark' || (th === 'system' && matchMedia('(prefers-color-scheme: dark)').matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  document.documentElement.lang = lang();      // CSS uppercase then turns i into İ in Turkish
}
Object.assign(I18N_TR, { "Today": "Bugün", "Yesterday": "Dün", "{n} min": "{n} dk" });
