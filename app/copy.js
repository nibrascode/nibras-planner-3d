const PLANNER_MARKUP = "<div class=\"wrap\">\n\n  <header class=\"top-bar\">\n    <div class=\"top-brand\">\n      <span class=\"top-logo\">🧱</span>\n      <span class=\"top-name\">Nibras Planner <b>3D</b></span>\n    </div>\n    <div class=\"top-right\">\n      __LANG_NAV__\n      <a class=\"top-gallery-link\" href=\"./viewer/\" data-i18n=\"galleryLink\">Blender 4K Qalereya</a>\n    </div>\n  </header>\n\n  <div id=\"home\" class=\"hidden\">\n    <div class=\"logo\">🧱</div>\n    <h1>Nibras Planner</h1>\n    <p>Evin ölçüsünü seç. Materialın sayı və qiyməti özü hesablanır.</p>\n    <div class=\"home-actions\">\n      <button class=\"btn-primary\" data-act=\"yeni\">Başla</button>\n      <button type=\"button\" class=\"btn-ghost hidden\" id=\"btnContinue\" data-act=\"davam\">Son layihəyə davam et</button>\n    </div>\n  </div>\n\n  <div id=\"project\">\n    <div class=\"proj-head\">\n      <div class=\"proj-head-left\">\n        <button class=\"btn-back\" data-act=\"ana\">← Geri</button>\n        <div class=\"proj-title\">Smeta</div>\n        <div class=\"proj-sub\">Rəqəmi dəyişən kimi qiymət yenilənir</div>\n      </div>\n      <div class=\"proj-head-actions\">\n        <button type=\"button\" class=\"btn-ghost btn-sm\" data-act=\"reset\" data-i18n=\"resetBtn\">Sıfırla</button>\n      </div>\n    </div>\n\n    <ol class=\"steps\">\n      <li><b>1. Ölçü</b>Evin eni və otaq sayı</li>\n      <li><b>2. Plan</b>Qapı və pəncərə</li>\n      <li><b>3. Qiymət</b>Material və məbləğ</li>\n    </ol>\n\n    <div class=\"workspace-grid\">\n      <div class=\"workspace-visual\">\n        <div class=\"panel open\" id=\"panel-3d\">\n          <div class=\"panel-header\" data-panel=\"panel-3d\">\n            <h2>2. Model</h2><span class=\"chev\">▾</span>\n          </div>\n          <div class=\"panel-body\"><div class=\"panel-body-inner\">\n            <p class=\"hint\" style=\"margin:0 0 8px;\">Barmağınla fırlat. Addım seçəndə ev o mərhələyə qədər tikilir.</p>\n            <div class=\"scene scene-3d\" id=\"scene\" data-stage=\"5\" data-sky=\"day\">\n              <div id=\"threeMount\" class=\"three-mount\"></div>\n              <div class=\"scene-empty\" id=\"sceneEmpty\">Ölçünü yaz</div>\n              <div class=\"scene-badge\" id=\"sceneBadge\">5/5 · Dam</div>\n              <div class=\"scene-cost\" id=\"fiveCost\"><span>Bu adıma qədər</span><b id=\"fiveCostAmt\">0.00</b><small>AZN</small></div>\n              <div class=\"sky-picks\" id=\"skyPicks\">\n                <button type=\"button\" data-sky=\"day\" class=\"is-on\">Gün</button>\n                <button type=\"button\" data-sky=\"sun\">Günəş</button>\n                <button type=\"button\" data-sky=\"dusk\">Axşam</button>\n                <button type=\"button\" data-sky=\"night\">Gecə</button>\n                <button type=\"button\" data-sky=\"snow\">Qar</button>\n              </div>\n              <input type=\"hidden\" id=\"skyId\" value=\"day\">\n              <div class=\"zoom-ctrl\">\n                <button type=\"button\" data-act=\"zoom-in\" aria-label=\"Böyüt\">＋</button>\n                <button type=\"button\" data-act=\"zoom-out\" aria-label=\"Kiçilt\">－</button>\n                <button type=\"button\" data-act=\"cam-reset\" aria-label=\"Kameranı sıfırla\" title=\"Kameranı sıfırla\">⟲</button>\n              </div>\n              <div class=\"scene-tools\" id=\"sceneTools\">\n                <button type=\"button\" id=\"btnCutaway\" data-act=\"toggle-cutaway\" data-i18n=\"cutawayBtn\">Damı aç</button>\n                <button type=\"button\" id=\"btnYard\" data-act=\"toggle-yard\" class=\"is-on\" data-i18n=\"yardBtn\">Hovuz / Perqola</button>\n                <button type=\"button\" id=\"btnSpin\" data-act=\"toggle-spin\" data-i18n=\"spinBtn\">Avto-fırlat</button>\n              </div>\n            </div>\n            <div class=\"dims\" id=\"dimsLabel\">Uzunluq: <b>10</b> m · En: <b>6</b> m · Hündürlük: <b>3</b> m</div>\n            <div class=\"stage-rail\" id=\"stageRail\" data-stage=\"5\">\n              <button type=\"button\" data-stage=\"1\"><b>Təməl</b></button>\n              <button type=\"button\" data-stage=\"2\"><b>Divar</b></button>\n              <button type=\"button\" data-stage=\"3\"><b>Otaq</b></button>\n              <button type=\"button\" data-stage=\"4\"><b>Suvaq</b></button>\n              <button type=\"button\" data-stage=\"5\" class=\"is-on is-current\"><b>Dam</b></button>\n            </div>\n            <input type=\"range\" id=\"stageSlider\" class=\"stage-slider\" min=\"1\" max=\"5\" value=\"5\" step=\"1\" aria-label=\"Tikinti addımı\">\n            <div class=\"stage-detail\" id=\"stageLabel\"></div>\n            <div class=\"export-bar\">\n              <button type=\"button\" class=\"btn-export\" data-act=\"export-glb\" data-i18n=\"exportGlb\">3D .glb Yüklə</button>\n              <button type=\"button\" class=\"btn-export\" data-act=\"export-png\" data-i18n=\"exportPng\">PNG Şəkil Çək</button>\n              <button type=\"button\" class=\"btn-export\" data-act=\"export-json\" data-i18n=\"exportJson\">Blender 4K JSON</button>\n              <a class=\"btn-export btn-export-accent\" href=\"https://colab.research.google.com/github/nibrascode/nibras-planner-3d/blob/main/Nibras_Planner_3D_Blender_Colab.ipynb\" target=\"_blank\" rel=\"noopener\" data-i18n=\"openColab\">Colab 4K Render ↗</a>\n            </div>\n          </div></div>\n        </div>\n\n        <div class=\"estimate\">\n          <div class=\"label\">Cəmi</div>\n          <div class=\"amount\" id=\"totalPrice\">0.00 AZN</div>\n          <div id=\"estLines\"></div>\n          <div class=\"qty-row\" id=\"qtyChips\"></div>\n        </div>\n        <div class=\"action-row\">\n          <button type=\"button\" class=\"btn-ghost btn-print\" data-act=\"print\">Çap et</button>\n          <button type=\"button\" class=\"btn-ghost btn-copy\" data-act=\"copy\">Kopyala</button>\n        </div>\n      </div>\n\n      <div class=\"workspace-controls\">\n        <div class=\"panel open\" id=\"panel-olcu\">\n          <div class=\"panel-header\" data-panel=\"panel-olcu\">\n            <h2>1. Ölçü</h2><span class=\"chev\">▾</span>\n          </div>\n          <div class=\"panel-body\"><div class=\"panel-body-inner\">\n            <div class=\"size-picks\">\n              <button type=\"button\" data-size=\"8,5,2.8,2\">Kiçik ev · 8×5</button>\n              <button type=\"button\" data-size=\"10,6,3,3\">Orta ev · 10×6</button>\n              <button type=\"button\" data-size=\"12,9,3,4\">Böyük ev · 12×9</button>\n            </div>\n            <label for=\"evForm\">Tikinti forması</label>\n            <select id=\"evForm\"><option value=\"az-brick\">Azərbaycan — Kərpic hörgü</option></select>\n            <p class=\"hint\" id=\"formNote\" style=\"margin:8px 0 12px;\"></p>\n            <div class=\"row\">\n              <div><label for=\"uzunluq\">Uzunluq, m</label><input type=\"number\" id=\"uzunluq\" value=\"10\" min=\"0\" step=\"0.1\" inputmode=\"decimal\"></div>\n              <div><label for=\"en\">En, m</label><input type=\"number\" id=\"en\" value=\"6\" min=\"0\" step=\"0.1\" inputmode=\"decimal\"></div>\n              <div><label for=\"hund\">Hündürlük, m</label><input type=\"number\" id=\"hund\" value=\"3\" min=\"0\" step=\"0.1\" inputmode=\"decimal\"></div>\n            </div>\n            <label for=\"otaqSayi\">Neçə otaq</label>\n            <input type=\"number\" id=\"otaqSayi\" value=\"3\" min=\"1\" max=\"12\" step=\"1\" style=\"max-width:120px;\">\n          </div></div>\n        </div>\n\n        <div class=\"panel open\" id=\"panel-plan\">\n          <div class=\"panel-header\" data-panel=\"panel-plan\">\n            <h2>3. Plan</h2><span class=\"chev\">▾</span>\n          </div>\n          <div class=\"panel-body\"><div class=\"panel-body-inner\">\n            <p class=\"hint\" style=\"margin:0 0 8px;\">Divara toxun — qapı və ya pəncərə qoy. Sonra tutub yerini dəyiş.</p>\n            <svg id=\"planSvg\" viewBox=\"0 0 100 100\" style=\"width:100%; height:auto; display:block; touch-action:none;\"></svg>\n            <div class=\"legend\">\n              <span><i class=\"lg-box\" style=\"background:var(--accent)\"></i>Divar</span>\n              <span><i class=\"lg-box\" style=\"background:#f2d9a8\"></i>Qapı</span>\n              <span><i class=\"lg-box\" style=\"background:#9fd0e8\"></i>Pəncərə</span>\n              <span><i class=\"lg-box\" style=\"background:#4caf50\"></i>Giriş</span>\n            </div>\n            <div class=\"wall-editor hidden\" id=\"wallEditor\">\n              <div class=\"proj-sub\" id=\"weTitle\" style=\"margin:0 0 8px;\">Divar</div>\n              <div class=\"row\" style=\"margin-bottom:10px;\">\n                <button type=\"button\" class=\"we-type\" id=\"we-door\" data-act=\"we-door\">Qapı</button>\n                <button type=\"button\" class=\"we-type\" id=\"we-window\" data-act=\"we-window\">Pəncərə</button>\n              </div>\n              <div class=\"row\">\n                <div><label for=\"weWidth\">En, m</label><input type=\"number\" id=\"weWidth\" value=\"0.9\" step=\"0.1\" min=\"0.3\"></div>\n                <div><label for=\"weHeight\">Hündürlük, m</label><input type=\"number\" id=\"weHeight\" value=\"2.1\" step=\"0.1\" min=\"0.4\"></div>\n              </div>\n              <div class=\"mat-row\" id=\"weEntranceRow\" style=\"margin-top:8px;\">\n                <input type=\"checkbox\" id=\"weEntrance\">\n                <label for=\"weEntrance\">Əsas giriş qapısı</label>\n              </div>\n              <div class=\"row\" style=\"margin-top:12px;\">\n                <button type=\"button\" class=\"btn-primary\" style=\"padding:10px;\" data-act=\"we-save\">Qoy</button>\n                <button type=\"button\" class=\"btn-ghost\" data-act=\"we-del\">Sil</button>\n                <button type=\"button\" class=\"btn-ghost\" data-act=\"we-close\">Bağla</button>\n              </div>\n            </div>\n          </div></div>\n        </div>\n\n        <div class=\"panel\" id=\"panel-xerc\">\n          <div class=\"panel-header\" data-panel=\"panel-xerc\">\n            <h2>4. Material və qiymət</h2><span class=\"chev\">▾</span>\n          </div>\n          <div class=\"panel-body\"><div class=\"panel-body-inner\">\n            <p class=\"hint\" style=\"margin:0 0 10px;\">İşarəni götürsən, həmin sətir cəmdən çıxır. Qiyməti öz bazarına görə yaz.</p>\n\n            <div class=\"mat-item\">\n              <div class=\"mat-item-header\">\n                <input type=\"checkbox\" id=\"c-kerpic\" checked>\n                <span class=\"mat-item-title\" data-mat=\"mi-kerpic\">Divar</span>\n                <span class=\"mat-chev\" id=\"chev-mi-kerpic\">▾</span>\n              </div>\n              <div class=\"mat-item-body\" id=\"mi-kerpic\"><div class=\"mat-item-body-inner\">\n                <label for=\"kerpicSecim\">Hazır ölçü</label>\n                <select id=\"kerpicSecim\">\n                  <option value=\"adi\">kərpic · 250×120×65</option>\n                </select>\n                <p class=\"hint\" id=\"unitNote\" style=\"margin:8px 0 0;\"></p>\n                <div class=\"row hidden\" id=\"unitDims\" style=\"margin-top:12px;\">\n                  <div><label for=\"kUzun\">Uzunluq, mm</label><input type=\"number\" id=\"kUzun\" value=\"250\"></div>\n                  <div><label for=\"kEn\">En, mm</label><input type=\"number\" id=\"kEn\" value=\"120\"></div>\n                  <div><label for=\"kHund\">Hündürlük, mm</label><input type=\"number\" id=\"kHund\" value=\"65\"></div>\n                </div>\n                <div class=\"row\">\n                  <div>\n                    <label for=\"tikis\">Tikiş, mm</label>\n                    <input type=\"number\" id=\"tikis\" value=\"10\" min=\"0\" step=\"1\">\n                  </div>\n                  <div>\n                    <label for=\"divarQalinliq\">Divar qalınlığı</label>\n                    <select id=\"divarQalinliq\">\n                      <option value=\"120\">120 mm — nazik</option>\n                      <option value=\"250\" selected>250 mm — adi</option>\n                      <option value=\"380\">380 mm — qalın</option>\n                      <option value=\"510\">510 mm — iki kərpic</option>\n                      <option value=\"ferdi\">Özüm yazım</option>\n                    </select>\n                    <input type=\"number\" id=\"qalinliqFerdi\" class=\"custom-thick\" placeholder=\"məs. 300\">\n                  </div>\n                </div>\n                <label for=\"qKerpic\">1 ədədin qiyməti, AZN</label>\n                <input type=\"number\" id=\"qKerpic\" value=\"0.35\" step=\"0.01\">\n              </div></div>\n            </div>\n\n            <div class=\"mat-item\">\n              <div class=\"mat-item-header\">\n                <input type=\"checkbox\" id=\"c-sement\" checked>\n                <span class=\"mat-item-title\" data-mat=\"mi-sement\">Sement</span>\n                <span class=\"mat-chev\" id=\"chev-mi-sement\">▾</span>\n              </div>\n              <div class=\"mat-item-body\" id=\"mi-sement\"><div class=\"mat-item-body-inner\">\n                <div class=\"row\">\n                  <div><label for=\"p-sement\">1 m²-ə kq</label><input type=\"number\" id=\"p-sement\" value=\"17\"></div>\n                  <div><label for=\"q-sement\">1 kq, AZN</label><input type=\"number\" id=\"q-sement\" value=\"0.25\" step=\"0.01\"></div>\n                </div>\n              </div></div>\n            </div>\n\n            <div class=\"mat-item\">\n              <div class=\"mat-item-header\">\n                <input type=\"checkbox\" id=\"c-boya\" checked>\n                <span class=\"mat-item-title\" data-mat=\"mi-boya\">Boya</span>\n                <span class=\"mat-chev\" id=\"chev-mi-boya\">▾</span>\n              </div>\n              <div class=\"mat-item-body\" id=\"mi-boya\"><div class=\"mat-item-body-inner\">\n                <div class=\"row\">\n                  <div><label for=\"p-boya\">1 m²-ə litr</label><input type=\"number\" id=\"p-boya\" value=\"0.2\" step=\"0.01\"></div>\n                  <div><label for=\"q-boya\">1 litr, AZN</label><input type=\"number\" id=\"q-boya\" value=\"6\" step=\"0.1\"></div>\n                </div>\n              </div></div>\n            </div>\n\n            <div class=\"mat-item\">\n              <div class=\"mat-item-header\">\n                <input type=\"checkbox\" id=\"c-kafel\" checked>\n                <span class=\"mat-item-title\" data-mat=\"mi-kafel\">Döşəmə</span>\n                <span class=\"mat-chev\" id=\"chev-mi-kafel\">▾</span>\n              </div>\n              <div class=\"mat-item-body\" id=\"mi-kafel\"><div class=\"mat-item-body-inner\">\n                <div class=\"row\">\n                  <div><label for=\"p-kafel\">Ehtiyat, 1.1 = 10%</label><input type=\"number\" id=\"p-kafel\" value=\"1.1\" step=\"0.01\"></div>\n                  <div><label for=\"q-kafel\">1 m², AZN</label><input type=\"number\" id=\"q-kafel\" value=\"12\" step=\"0.1\"></div>\n                </div>\n              </div></div>\n            </div>\n          </div></div>\n        </div>\n\n        <p class=\"hint\">Qapı və pəncərə divar materialından çıxılır. Layihə bu telefonda yadda qalır.</p>\n        <div class=\"site-foot\">Nibras · nibrascode.com</div>\n      </div>\n    </div>\n  </div>\n</div>";



export const LANGS = ["az", "en", "tr", "ar", "ru"];

function cell(row, lang) {
  return row[LANGS.indexOf(lang)];
}

const CHROME = [
  ["Evin ölçüsünü seç. Materialın sayı və qiyməti özü hesablanır.", "Enter the house size. Material counts and prices are calculated for you.", "Ev ölçüsünü seç. Malzeme adedi ve fiyatı kendiliğinden hesaplanır.", "اختر مقاس البيت. يُحسب عدد المواد وسعرها وحدهما.", "Введите размеры дома. Количество и цена материалов считаются сами."],
  ["Son layihəyə davam et", "Continue last project", "Son projeye devam et", "تابع آخر مشروع", "Продолжить последний проект"],
  ["Rəqəmi dəyişən kimi qiymət yenilənir", "The price updates as you change a number", "Rakam değişince fiyat yenilenir", "يتحدّث السعر كلما غيّرت رقماً", "Цена обновляется, как только меняется число"],
  ["Evin eni və otaq sayı", "Width and room count", "Evin eni ve oda sayısı", "عرض البيت وعدد الغرف", "Ширина дома и число комнат"],
  ["Material və məbləğ", "Materials and total", "Malzeme ve tutar", "المواد والمبلغ", "Материалы и сумма"],
  ["Barmağınla fırlat. Addım seçəndə ev o mərhələyə qədər tikilir.", "Drag to rotate. The house builds up to the step you pick.", "Parmağınla döndür. Adım seçilince ev o aşamaya kadar kurulur.", "أدر بإصبعك. عند اختيار الخطوة يُبنى البيت حتى تلك المرحلة.", "Крутите пальцем. Дом строится до выбранного шага."],
  ["Divara toxun — qapı və ya pəncərə qoy. Sonra tutub yerini dəyiş.", "Tap a wall to place a door or window. Then drag it.", "Duvara dokun — kapı veya pencere koy. Sonra tutup yerini değiştir.", "المس الجدار لوضع باب أو نافذة. ثم اسحب لتغيير المكان.", "Коснитесь стены — поставьте дверь или окно. Потом перетащите."],
  ["İşarəni götürsən, həmin sətir cəmdən çıxır. Qiyməti öz bazarına görə yaz.", "Uncheck a row to drop it from the total. Type the price for your market.", "İşareti kaldırırsan o satır toplamdan çıkar. Fiyatı kendi pazarına göre yaz.", "أزل العلامة ليخرج السطر من المجموع. اكتب السعر حسب سوقك.", "Снимите галочку — строка выйдет из суммы. Цену пишите по своему рынку."],
  ["Qapı və pəncərə divar materialından çıxılır. Layihə bu telefonda yadda qalır.", "Doors and windows are subtracted from the wall material. The project stays on this phone.", "Kapı ve pencere duvar malzemesinden düşülür. Proje bu telefonda kalır.", "يُخصم الباب والنافذة من مادة الجدار. يبقى المشروع على هذا الهاتف.", "Двери и окна вычитаются из материала стены. Проект остаётся на этом телефоне."],
  ["4. Material və qiymət", "4. Materials and price", "4. Malzeme ve fiyat", "4. المواد والسعر", "4. Материалы и цена"],
  ["Əsas giriş qapısı", "Main entrance", "Ana giriş kapısı", "باب المدخل الرئيسي", "Главная входная дверь"],
  ["510 mm — iki kərpic", "510 mm — two bricks", "510 mm — iki tuğla", "510 مم — طوبتان", "510 мм — два кирпича"],
  ["120 mm — nazik", "120 mm — thin", "120 mm — ince", "120 مم — رقيق", "120 мм — тонкая"],
  ["250 mm — adi", "250 mm — standard", "250 mm — normal", "250 مم — عادي", "250 мм — обычная"],
  ["380 mm — qalın", "380 mm — thick", "380 mm — kalın", "380 مم — سميك", "380 мм — толстая"],
  ["Divar qalınlığı", "Wall thickness", "Duvar kalınlığı", "سُمك الجدار", "Толщина стены"],
  ["1 ədədin qiyməti, AZN", "Price per piece, AZN", "1 adet fiyatı, AZN", "سعر القطعة، AZN", "Цена 1 штуки, AZN"],
  ["Ehtiyat, 1.1 = 10%", "Extra, 1.1 = 10%", "Pay, 1.1 = %10", "احتياط، 1.1 = 10%", "Запас, 1.1 = 10%"],
  ["Bu adıma qədər", "Up to this step", "Bu adıma kadar", "حتى هذه الخطوة", "До этого шага"],
  ["Kiçik ev · 8×5", "Small house · 8×5", "Küçük ev · 8×5", "بيت صغير · 8×5", "Маленький дом · 8×5"],
  ["Orta ev · 10×6", "Medium house · 10×6", "Orta ev · 10×6", "بيت متوسط · 10×6", "Средний дом · 10×6"],
  ["Böyük ev · 12×9", "Large house · 12×9", "Büyük ev · 12×9", "بيت كبير · 12×9", "Большой дом · 12×9"],
  ["Tikinti forması", "Building type", "Yapı biçimi", "شكل البناء", "Тип постройки"],
  ["Tikinti addımı", "Building step", "Yapı adımı", "خطوة البناء", "Шаг стройки"],
  ["Hündürlük, mm", "Height, mm", "Yükseklik, mm", "الارتفاع، مم", "Высота, мм"],
  ["Hündürlük, m", "Height, m", "Yükseklik, m", "الارتفاع، م", "Высота, м"],
  ["Uzunluq, mm", "Length, mm", "Uzunluk, mm", "الطول، مم", "Длина, мм"],
  ["Uzunluq, m", "Length, m", "Uzunluk, m", "الطول، م", "Длина, м"],
  ["Qapı və pəncərə", "Doors and windows", "Kapı ve pencere", "الباب والنافذة", "Дверь и окно"],
  ["Neçə otaq", "How many rooms", "Kaç oda", "كم غرفة", "Сколько комнат"],
  ["Hazır ölçü", "Standard size", "Hazır ölçü", "مقاس جاهز", "Готовый размер"],
  ["Tikiş, mm", "Joint, mm", "Derz, mm", "الفاصل، مم", "Шов, мм"],
  ["1 m²-ə litr", "Litres per m²", "1 m²'ye litre", "لتر لكل م²", "Литров на м²"],
  ["1 m²-ə kq", "kg per m²", "1 m²'ye kg", "كغ لكل م²", "кг на м²"],
  ["1 litr, AZN", "1 litre, AZN", "1 litre, AZN", "1 لتر، AZN", "1 литр, AZN"],
  ["1 kq, AZN", "1 kg, AZN", "1 kg, AZN", "1 كغ، AZN", "1 кг, AZN"],
  ["1 m², AZN", "1 m², AZN", "1 m², AZN", "1 م²، AZN", "1 м², AZN"],
  ["Ölçünü yaz", "Enter the size", "Ölçüyü yaz", "اكتب المقاس", "Введите размер"],
  ["Özüm yazım", "Custom", "Kendim yazayım", "أكتب بنفسي", "Свой размер"],
  ["məs. 300", "e.g. 300", "ör. 300", "مثلاً 300", "напр. 300"],
  ["← Geri", "← Back", "← Geri", "← رجوع", "← Назад"],
  ["1. Ölçü", "1. Size", "1. Ölçü", "1. المقاس", "1. Размер"],
  ["2. Model", "2. Model", "2. Model", "2. النموذج", "2. Модель"],
  ["2. Plan", "2. Plan", "2. Plan", "2. المخطط", "2. План"],
  ["3. Plan", "3. Plan", "3. Plan", "3. المخطط", "3. План"],
  ["3. Qiymət", "3. Price", "3. Fiyat", "3. السعر", "3. Цена"],
  ["5/5 · Dam", "5/5 · Roof", "5/5 · Çatı", "5/5 · السقف", "5/5 · Крыша"],
  ["Çap et", "Print", "Yazdır", "اطبع", "Печать"],
  ["Kopyala", "Copy", "Kopyala", "انسخ", "Копировать"],
  ["Başla", "Start", "Başla", "ابدأ", "Начать"],
  ["Smeta", "Estimate", "Keşif", "التقدير", "Смета"],
  ["Cəmi", "Total", "Toplam", "المجموع", "Итого"],
  ["Təməl", "Foundation", "Temel", "الأساس", "Фундамент"],
  ["Suvaq", "Plaster", "Sıva", "اللياسة", "Штукатурка"],
  ["Döşəmə", "Floor", "Döşeme", "الأرضية", "Пол"],
  ["Sement", "Cement", "Çimento", "إسمنت", "Цемент"],
  ["Pəncərə", "Window", "Pencere", "نافذة", "Окно"],
  ["Giriş", "Entrance", "Giriş", "مدخل", "Вход"],
  ["Divar", "Wall", "Duvar", "جدار", "Стена"],
  ["Qapı", "Door", "Kapı", "باب", "Дверь"],
  ["Otaq", "Rooms", "Odalar", "غرف", "Комнаты"],
  ["Boya", "Paint", "Boya", "دهان", "Краска"],
  ["Günəş", "Sun", "Güneş", "شمس", "Солнце"],
  ["Axşam", "Evening", "Akşam", "مساء", "Вечер"],
  ["Gecə", "Night", "Gece", "ليل", "Ночь"],
  ["Böyüt", "Zoom in", "Büyüt", "كبّر", "Ближе"],
  ["Kiçilt", "Zoom out", "Küçült", "صغّر", "Дальше"],
  ["Dam", "Roof", "Çatı", "سقف", "Крыша"],
  ["Gün", "Day", "Gün", "نهار", "День"],
  ["Qar", "Snow", "Kar", "ثلج", "Снег"],
  ["Qoy", "Place", "Koy", "ضع", "Поставить"],
  ["Sil", "Delete", "Sil", "احذف", "Удалить"],
  ["Bağla", "Close", "Kapat", "أغلق", "Закрыть"],
  ["Azərbaycan — Kərpic hörgü", "Azerbaijan — Brickwork", "Azerbaycan — Tuğla duvar", "أذربيجان — بناء طوب", "Азербайджан — Кирпичная кладка"],
  ["Hündürlük:", "Height:", "Yükseklik:", "الارتفاع:", "Высота:"],
  ["Uzunluq:", "Length:", "Uzunluk:", "الطول:", "Длина:"],
  ["En:", "Width:", "En:", "العرض:", "Ширина:"],
  ["En, m", "Width, m", "En, m", "العرض، م", "Ширина, м"],
];

const COUNTRY = {
  Azərbaycan: ["Azərbaycan", "Azerbaijan", "Azerbaycan", "أذربيجان", "Азербайджан"],
  Türkiyə: ["Türkiyə", "Turkey", "Türkiye", "تركيا", "Турция"],
  Almaniya: ["Almaniya", "Germany", "Almanya", "ألمانيا", "Германия"],
  "Böyük Britaniya": ["Böyük Britaniya", "United Kingdom", "Birleşik Krallık", "بريطانيا", "Великобритания"],
  ABŞ: ["ABŞ", "United States", "ABD", "الولايات المتحدة", "США"],
  Avstraliya: ["Avstraliya", "Australia", "Avustralya", "أستراليا", "Австралия"],
  Hindistan: ["Hindistan", "India", "Hindistan", "الهند", "Индия"],
  Çin: ["Çin", "China", "Çin", "الصين", "Китай"],
  İran: ["İran", "Iran", "İran", "إيران", "Иран"],
  Misir: ["Misir", "Egypt", "Mısır", "مصر", "Египет"],
  Fransa: ["Fransa", "France", "Fransa", "فرنسا", "Франция"],
  "BƏƏ və Körfəz": ["BƏƏ və Körfəz", "UAE and the Gulf", "BAE ve Körfez", "الإمارات والخليج", "ОАЭ и Залив"],
};

const UNIT_TITLE = {
  adi: ["Adi kərpic", "Common brick", "Normal tuğla", "طوب عادي", "Обычный кирпич"],
  birbucaq: ["Birbuçaqlı kərpic", "One-and-a-half brick", "Bir buçuk tuğla", "طوب بسمك ونصف", "Полуторный кирпич"],
  ikiqat: ["İkiqat kərpic", "Double brick", "Çift tuğla", "طوب مزدوج", "Двойной кирпич"],
  silikat: ["Silikat kərpic", "Sand-lime brick", "Silikat tuğla", "طوب سيليكات", "Силикатный кирпич"],
  bos: ["Deşikli kərpic", "Hollow brick", "Delikli tuğla", "طوب مفرّغ", "Пустотелый кирпич"],
  qazbeton: ["Qazbeton blok", "Aerated block", "Gazbeton blok", "بلوك خرسانة خلوية", "Газобетонный блок"],
  "tr-harman": ["Harman kərpici", "Handmade brick", "Harman tuğlası", "طوب يدوي", "Кирпич ручной формовки"],
  "tr-delik": ["Deşikli kərpic", "Perforated brick", "Delikli tuğla", "طوب مثقوب", "Дырчатый кирпич"],
  "tr-bims": ["Bims blok", "Pumice block", "Bims blok", "بلوك خفّان", "Пемзоблок"],
  "tr-gaz": ["Qazbeton", "Aerated concrete", "Gazbeton", "خرسانة خلوية", "Газобетон"],
  "de-nf": ["Normal kərpic", "Standard brick", "Normal tuğla", "طوب قياسي", "Стандартный кирпич"],
  "de-df": ["Nazik kərpic", "Thin brick", "İnce tuğla", "طوب رقيق", "Тонкий кирпич"],
  uk: ["Standart kərpic", "Standard brick", "Standart tuğla", "طوب قياسي", "Стандартный кирпич"],
  "us-brick": ["Modul kərpic", "Modular brick", "Modüler tuğla", "طوب معياري", "Модульный кирпич"],
  "us-cmu": ["Beton blok", "Concrete block", "Beton blok", "بلوك خرساني", "Бетонный блок"],
  au: ["Standart kərpic", "Standard brick", "Standart tuğla", "طوب قياسي", "Стандартный кирпич"],
  in: ["Modul kərpic", "Modular brick", "Modüler tuğla", "طوب معياري", "Модульный кирпич"],
  cn: ["Standart kərpic", "Standard brick", "Standart tuğla", "طوب قياسي", "Стандартный кирпич"],
  ir: ["Sıxılmış kərpic", "Pressed brick", "Sıkıştırılmış tuğla", "طوب مضغوط", "Прессованный кирпич"],
  eg: ["Qırmızı kərpic", "Red brick", "Kırmızı tuğla", "طوب أحمر", "Красный кирпич"],
  "fr-brique": ["Kərpic", "Brick", "Tuğla", "طوب", "Кирпич"],
  "fr-parpaing": ["Beton blok", "Concrete block", "Beton blok", "بلوك خرساني", "Бетонный блок"],
  gulf: ["Beton blok", "Concrete block", "Beton blok", "بلوك خرساني", "Бетонный блок"],
};

const FORM_TITLE = {
  "az-brick": ["Kərpic hörgü", "Brickwork", "Tuğla duvar", "بناء طوب", "Кирпичная кладка"],
  "az-qaz": ["Qazbeton", "Aerated concrete", "Gazbeton", "خرسانة خلوية", "Газобетон"],
  "tr-karkas": ["Beton karkas", "Concrete frame", "Betonarme karkas", "هيكل خرساني", "Бетонный каркас"],
  "de-ziegel": ["Dik dam", "Steep roof", "Dik çatı", "سقف حاد", "Крутая крыша"],
  "uk-cavity": ["İkiqat divar", "Cavity wall", "Boşluklu duvar", "جدار مزدوج", "Двойная стена"],
  "us-wood": ["Taxta karkas", "Wood frame", "Ahşap karkas", "هيكل خشبي", "Деревянный каркас"],
  "au-veneer": ["Kərpic üzlük", "Brick veneer", "Tuğla kaplama", "كسوة طوب", "Кирпичная облицовка"],
  "fr-parpaing": ["Beton blok", "Concrete block", "Beton blok", "بلوك خرساني", "Бетонный блок"],
  "in-rcc": ["Beton karkas", "Concrete frame", "Betonarme", "هيكل خرساني", "Бетонный каркас"],
  "eg-flat": ["Düz dam", "Flat roof", "Düz çatı", "سقف مسطح", "Плоская крыша"],
  "gulf-block": ["Beton blok", "Concrete block", "Beton blok", "بلوك خرساني", "Бетонный блок"],
  "cn-brick": ["Kərpic-beton", "Brick and concrete", "Tuğla-beton", "طوب وخرسانة", "Кирпич и бетон"],
  "ir-brick": ["Kərpic hörgü", "Brickwork", "Tuğla duvar", "بناء طوب", "Кирпичная кладка"],
};

const FORM_NOTE = {
  "az-brick": ["Daşıyıcı kərpic divar, kirəmit dam.", "Load-bearing brick wall, tile roof.", "Taşıyıcı tuğla duvar, kiremit çatı.", "جدار طوب حامل، سقف قرميد.", "Несущая кирпичная стена, черепичная крыша."],
  "az-qaz": ["Blok divar, kirəmit dam.", "Block wall, tile roof.", "Blok duvar, kiremit çatı.", "جدار بلوك، سقف قرميد.", "Стена из блоков, черепичная крыша."],
  "tr-karkas": ["Beton sütun, arası tuğla. Kirəmit dam.", "Concrete columns, brick infill. Tile roof.", "Beton kolon, arası tuğla. Kiremit çatı.", "أعمدة خرسانية وبينها طوب. سقف قرميد.", "Бетонные колонны, заполнение кирпичом. Черепичная крыша."],
  "de-ziegel": ["Kərpic hörgü, dik kirəmit dam.", "Brickwork, steep tile roof.", "Tuğla duvar, dik kiremit çatı.", "بناء طوب، سقف قرميد حاد.", "Кирпичная кладка, крутая черепичная крыша."],
  "uk-cavity": ["Çöldə kərpic, içəridə blok, arada boşluq.", "Brick outside, block inside, a gap between.", "Dışta tuğla, içte blok, arada boşluk.", "طوب من الخارج وبلوك من الداخل وبينهما فراغ.", "Снаружи кирпич, внутри блок, между ними зазор."],
  "us-wood": ["Dirəklər 40 sm aralı. Üstü şingl dam.", "Studs 40 cm apart. Shingle roof.", "Dikmeler 40 cm arayla. Şıngıl çatı.", "قوائم كل 40 سم. سقف ألواح.", "Стойки через 40 см. Гонтовая крыша."],
  "au-veneer": ["İçəridə taxta, çöldə bir sıra kərpic.", "Timber inside, one row of brick outside.", "İçte ahşap, dışta bir sıra tuğla.", "خشب من الداخل وصف طوب من الخارج.", "Внутри дерево, снаружи один ряд кирпича."],
  "fr-parpaing": ["Blok hörülür, üstü suvaq. Kirəmit dam.", "Blockwork, then plaster. Tile roof.", "Blok örülür, üstü sıva. Kiremit çatı.", "بلوك ثم لياسة. سقف قرميد.", "Кладка из блоков, затем штукатурка. Черепичная крыша."],
  "in-rcc": ["Beton sütun, arası kərpic. Düz dam.", "Concrete columns, brick infill. Flat roof.", "Beton kolon, arası tuğla. Düz çatı.", "أعمدة خرسانية وبينها طوب. سقف مسطح.", "Бетонные колонны, заполнение кирпичом. Плоская крыша."],
  "eg-flat": ["Qırmızı kərpic, beton düz dam.", "Red brick, flat concrete roof.", "Kırmızı tuğla, beton düz çatı.", "طوب أحمر وسقف خرساني مسطح.", "Красный кирпич, плоская бетонная крыша."],
  "gulf-block": ["Blok divar, düz dam, alçaq parapet.", "Block wall, flat roof, low parapet.", "Blok duvar, düz çatı, alçak parapet.", "جدار بلوك وسقف مسطح وحاجز منخفض.", "Стена из блоков, плоская крыша, низкий парапет."],
  "cn-brick": ["Kərpic və beton. Az mailli dam.", "Brick and concrete. Low-slope roof.", "Tuğla ve beton. Az eğimli çatı.", "طوب وخرسانة. سقف قليل الميل.", "Кирпич и бетон. Кровля с малым уклоном."],
  "ir-brick": ["Kərpic divar, az mailli dam.", "Brick wall, low-slope roof.", "Tuğla duvar, az eğimli çatı.", "جدار طوب وسقف قليل الميل.", "Кирпичная стена, кровля с малым уклоном."],
};

const STAGE = [
  {
    name: ["1. Təməl", "1. Foundation", "1. Temel", "1. الأساس", "1. Фундамент"],
    short: ["Təməl", "Foundation", "Temel", "الأساس", "Фундамент"],
    blurb: ["Yalnız beton əsas görünür.", "Only the concrete base shows.", "Yalnız beton taban görünür.", "يظهر الأساس الخرساني فقط.", "Видно только бетонное основание."],
  },
  {
    name: ["2. Divar", "2. Wall", "2. Duvar", "2. الجدار", "2. Стена"],
    short: ["Divar", "Wall", "Duvar", "الجدار", "Стена"],
    blurb: ["Divarlar hörülür. Material xərci buradan başlayır.", "Walls go up. Material cost starts here.", "Duvarlar örülür. Malzeme gideri buradan başlar.", "تُبنى الجدران. تكلفة المادة تبدأ من هنا.", "Стены кладутся. Расход материала начинается здесь."],
  },
  {
    name: ["3. Otaq", "3. Rooms", "3. Odalar", "3. الغرف", "3. Комнаты"],
    short: ["Otaq", "Rooms", "Odalar", "الغرف", "Комнаты"],
    blurb: ["Dam yoxdur. Otaqlar yuxarıdan görünür.", "No roof. Rooms are visible from above.", "Çatı yok. Odalar yukarıdan görünür.", "لا سقف. الغرف تظهر من الأعلى.", "Крыши нет. Комнаты видны сверху."],
  },
  {
    name: ["4. Suvaq", "4. Plaster", "4. Sıva", "4. اللياسة", "4. Штукатурка"],
    short: ["Suvaq", "Plaster", "Sıva", "اللياسة", "Штукатурка"],
    blurb: ["Divar suvanır, döşəmə hazırlanır. Dam hələ açıqdır.", "Walls are plastered and the floor is prepared. The roof is still open.", "Duvar sıvanır, döşeme hazırlanır. Çatı hâlâ açık.", "يُليّس الجدار وتُجهّز الأرضية. السقف ما زال مفتوحاً.", "Стена штукатурится, пол готовится. Крыша ещё открыта."],
  },
  {
    name: ["5. Dam", "5. Roof", "5. Çatı", "5. السقف", "5. Крыша"],
    short: ["Dam", "Roof", "Çatı", "السقف", "Крыша"],
    blurb: ["Dam bağlanır. Aşağıdakı məbləğ tam smetadır.", "The roof closes. The amount below is the full estimate.", "Çatı kapanır. Aşağıdaki tutar tam keşiftir.", "يُغلق السقف. المبلغ أدناه هو التقدير الكامل.", "Крыша закрывается. Сумма ниже — полная смета."],
  },
];

const WALL = {
  "ext-N": ["Arxa divar", "Back wall", "Arka duvar", "الجدار الخلفي", "Задняя стена"],
  "ext-S": ["Ön divar", "Front wall", "Ön duvar", "الجدار الأمامي", "Передняя стена"],
  "ext-E": ["Sağ divar", "Right wall", "Sağ duvar", "الجدار الأيمن", "Правая стена"],
  "ext-W": ["Sol divar", "Left wall", "Sol duvar", "الجدار الأيسر", "Левая стена"],
  room: ["Otaq bölməsi", "Room divider", "Oda bölmesi", "فاصل الغرفة", "Перегородка"],
};

function replacePhrase(html, from, to) {
  const escaped = from.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return html.replace(new RegExp(`(?<![\\p{L}\\p{N}])${escaped}(?![\\p{L}\\p{N}])`, "gu"), () => to);
}

export function langNav(lang) {
  const buttons = LANGS.map((code) => {
    const current = code === lang ? ' aria-current="page" class="is-on"' : "";
    const label = code === "ar" ? "عربي" : code.toUpperCase();
    return `<button type="button" data-lang="${code}" lang="${code}"${current}>${label}</button>`;
  }).join("");
  return `<nav class="planner-langs" aria-label="Language">${buttons}</nav>`;
}

export function plannerMarkup(lang) {
  let html = PLANNER_MARKUP.replace("__LANG_NAV__", langNav(lang));
  const extra = extraCopy(lang);
  html = html.replace(/data-i18n="([^"]+)">[^<]*/g, (match, key) => {
    return extra[key] ? `data-i18n="${key}">${extra[key]}` : match;
  });
  if (lang === "az") return html;
  const rows = [...CHROME].sort((a, b) => b[0].length - a[0].length);
  for (const row of rows) html = replacePhrase(html, row[0], cell(row, lang));
  return html;
}

const LOCALE = {
  az: "az-AZ",
  en: "en-GB",
  tr: "tr-TR",
  ar: "ar",
  ru: "ru-RU",
};

export function plannerCopy(lang) {
  const say = (row) => cell(row, lang);
  const named = (table, id, fallback) => (table[id] ? say(table[id]) : fallback);
  return {
    locale: LOCALE[lang],
    country: (name) => named(COUNTRY, name, name),
    unitTitle: (id, fallback) => named(UNIT_TITLE, id, fallback),
    formTitle: (id, fallback) => named(FORM_TITLE, id, fallback),
    formNote: (id, fallback) => named(FORM_NOTE, id, fallback),
    stages: STAGE.map((stage) => ({ name: say(stage.name), short: say(stage.short), blurb: say(stage.blurb) })),
    noteFoundation: say([" Təməl xərci bu smetada yoxdur.", " Foundation cost is not in this estimate.", " Temel gideri bu keşifte yok.", " تكلفة الأساس ليست في هذا التقدير.", " Расход на фундамент в эту смету не входит."]),
    noteRoof: say([" Dam ayrıca qiymətlənməyib.", " The roof is not priced separately.", " Çatı ayrıca fiyatlanmadı.", " السقف لم يُسعّر وحده.", " Крыша отдельно не оценена."]),
    upTo: say(["Bu mərhələyə qədər", "Up to this stage", "Bu aşamaya kadar", "حتى هذه المرحلة", "До этого этапа"]),
    customUnit: say(["Fərdi ölçü (özün yaz)", "Custom size (type your own)", "Özel ölçü (kendin yaz)", "مقاس خاص (اكتب بنفسك)", "Свой размер (впишите)"]),
    customSizeHint: say(["Ölçünü millimetrlə özün yaz.", "Enter the size in millimetres.", "Ölçüyü milimetreyle kendin yaz.", "اكتب المقاس بالمليمتر.", "Впишите размер в миллиметрах."]),
    unitNote: (country, local, wall) =>
      say([
        `${country}: buna ${local} deyirlər. Divar adətən ${wall} mm olur.`,
        `${country}: locally called ${local}. A wall is usually ${wall} mm.`,
        `${country}: yerelde adı ${local}. Duvar genelde ${wall} mm olur.`,
        `${country}: يُسمّى محلياً ${local}. سُمك الجدار عادة ${wall} مم.`,
        `${country}: местное название — ${local}. Стена обычно ${wall} мм.`,
      ]),
    localName: say(["yerli adı", "local name", "yerel adı", "الاسم المحلي", "местное название"]),
    piecePrice: say(["1 ədədin qiyməti, AZN", "Price per piece, AZN", "1 adet fiyatı, AZN", "سعر القطعة، AZN", "Цена 1 штуки, AZN"]),
    studPrice: say(["1 dirəyin qiyməti, AZN", "Price of one stud, AZN", "1 dikmenin fiyatı, AZN", "سعر القائم، AZN", "Цена 1 стойки, AZN"]),
    element: say(["element", "piece", "parça", "قطعة", "элемент"]),
    studLine: (boards) =>
      say([
        `Dirək — ${boards} əd (40 sm aralı)`,
        `Studs — ${boards} pcs (40 cm apart)`,
        `Dikme — ${boards} adet (40 cm arayla)`,
        `قوائم — ${boards} قطعة (كل 40 سم)`,
        `Стойки — ${boards} шт. (шаг 40 см)`,
      ]),
    pieceLine: (piece, count, layers) =>
      say([
        `${piece} — ${count} əd (${layers} sıra)`,
        `${piece} — ${count} pcs (${layers} courses)`,
        `${piece} — ${count} adet (${layers} sıra)`,
        `${piece} — ${count} قطعة (${layers} صف)`,
        `${piece} — ${count} шт. (${layers} ряд.)`,
      ]),
    cementLine: (qty) => say([`Sement — ${qty} kg`, `Cement — ${qty} kg`, `Çimento — ${qty} kg`, `إسمنت — ${qty} كغ`, `Цемент — ${qty} кг`]),
    paintLine: (qty) => say([`Boya — ${qty} litr`, `Paint — ${qty} L`, `Boya — ${qty} litre`, `دهان — ${qty} لتر`, `Краска — ${qty} л`]),
    floorLine: (qty) => say([`Kafel/laminat — ${qty} m²`, `Tile/laminate — ${qty} m²`, `Fayans/laminat — ${qty} m²`, `بلاط/لامينيت — ${qty} م²`, `Плитка/ламинат — ${qty} м²`]),
    wallChip: (area) => say([`Divar ${area} m²`, `Wall ${area} m²`, `Duvar ${area} m²`, `جدار ${area} م²`, `Стена ${area} м²`]),
    floorChip: (area) => say([`Döşəmə ${area} m²`, `Floor ${area} m²`, `Döşeme ${area} m²`, `أرضية ${area} م²`, `Пол ${area} м²`]),
    openChip: (area) => say([`Açılış −${area} m²`, `Openings −${area} m²`, `Boşluk −${area} m²`, `فتحات −${area} م²`, `Проёмы −${area} м²`]),
    noOpen: say(["Açılış yoxdur", "No openings", "Boşluk yok", "لا فتحات", "Проёмов нет"]),
    dims: (length, width, height, rooms) =>
      say([
        `Uzunluq: <b>${length}</b> m · En: <b>${width}</b> m · Hündürlük: <b>${height}</b> m · Otaq: <b>${rooms}</b>`,
        `Length: <b>${length}</b> m · Width: <b>${width}</b> m · Height: <b>${height}</b> m · Rooms: <b>${rooms}</b>`,
        `Uzunluk: <b>${length}</b> m · En: <b>${width}</b> m · Yükseklik: <b>${height}</b> m · Oda: <b>${rooms}</b>`,
        `الطول: <b>${length}</b> م · العرض: <b>${width}</b> م · الارتفاع: <b>${height}</b> م · الغرف: <b>${rooms}</b>`,
        `Длина: <b>${length}</b> м · Ширина: <b>${width}</b> м · Высота: <b>${height}</b> м · Комнаты: <b>${rooms}</b>`,
      ]),
    wall: (id) => named(WALL, id, say(WALL.room)),
    room: (n) => say([`Otaq ${n}`, `Room ${n}`, `Oda ${n}`, `غرفة ${n}`, `Комната ${n}`]),
    copied: say(["Kopyalandı", "Copied", "Kopyalandı", "تم النسخ", "Скопировано"]),
    estimateTitle: say(["Nibras smeta", "Nibras estimate", "Nibras keşif", "تقدير Nibras", "Смета Nibras"]),
  };
}


const EXTRA_UI = {
  galleryLink: ["Blender 4K Qalereya", "Blender 4K Gallery", "Blender 4K Galeri", "معرض Blender 4K", "Галерея Blender 4K"],
  resetBtn: ["Sıfırla", "Reset", "Sıfırla", "إعادة ضبط", "Сбросить"],
  cutawayBtn: ["Damı aç", "Cutaway", "Çatıyı aç", "افتح السقف", "Снять крышу"],
  cutawayOn: ["Damı bağla", "Close roof", "Çatıyı kapat", "أغلق السقف", "Закрыть крышу"],
  yardBtn: ["Hovuz / Perqola", "Pool & Pergola", "Havuz / Pergola", "مسبح وبرجولا", "Бассейн / Пергола"],
  spinBtn: ["Avto-fırlat", "Auto-spin", "Oto-döndür", "دوران تلقائي", "Авто-вращение"],
  exportGlb: ["3D .glb Yüklə", "Download .glb", "3D .glb İndir", "تنزيل .glb", "Скачать .glb"],
  exportPng: ["PNG Şəkil Çək", "Save PNG", "PNG Kaydet", "حفظ PNG", "Снимок PNG"],
  exportJson: ["Blender 4K JSON", "Blender 4K JSON", "Blender 4K JSON", "Blender 4K JSON", "Blender 4K JSON"],
  openColab: ["Colab 4K Render ↗", "Colab 4K Render ↗", "Colab 4K Render ↗", "Colab 4K Render ↗", "Colab 4K Render ↗"],
  resetConfirm: [
    "Bütün ölçülər və plan sıfırlansın?",
    "Reset all dimensions and floor plan?",
    "Tüm ölçüler ve plan sıfırlansın mı?",
    "هل تريد إعادة ضبط كل المقاسات والمخطط؟",
    "Сбросить все размеры и план?"
  ],
  exporting: ["Hazırlanır...", "Preparing...", "Hazırlanıyor...", "جارٍ التجهيز...", "Подготовка..."],
};

export function extraCopy(lang) {
  const out = {};
  for (const [k, row] of Object.entries(EXTRA_UI)) {
    out[k] = cell(row, lang);
  }
  return out;
}
