# Nibras Planner 3D — Blender 4.2 Cycles GPU (2027 ArchViz)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/nibrascode/nibras-planner-3d/blob/main/Nibras_Planner_3D_Blender_Colab.ipynb)

**Nibras Planner** (`nibrascode.com/planner`) üçün **Google Colab Pro (L4/A100 GPU) + Blender 4.2 LTS Cycles (OptiX + OpenImageDenoise)** əsaslı 2027-ci il səviyyəli 3D memarlıq render və model generatoru.

---

## Sınaq Render Qalereyası (Colab Pro NVIDIA L4 GPU)

| Gündüz 3/4 Ön (`01_hero_day.png`) | Qürub — Golden Hour (`02_golden_hour.png`) |
| :---: | :---: |
| ![Gündüz 3/4 Ön](sample_renders/01_hero_day.png) | ![Qürub Golden Hour](sample_renders/02_golden_hour.png) |

| Gecə LED İşıqlandırması (`03_night_lit.png`) | 3D Kəsik Daxili Plan (`04_cutaway_3d.png`) |
| :---: | :---: |
| ![Gecə LED İşıqlandırması](sample_renders/03_night_lit.png) | ![3D Kəsik Daxili Plan](sample_renders/04_cutaway_3d.png) |

| Quşbaxışı Dron — Həyət, Perqola və Hovuz (`05_aerial_yard.png`) |
| :---: |
| ![Quşbaxışı Dron](sample_renders/05_aerial_yard.png) |

- **Tam səssiz 360° dron videosu (musiqisiz):** [`sample_renders/06_drone_orbit.mp4`](sample_renders/06_drone_orbit.mp4)
- **İnteraktiv 2027 Three.js Veb Vitrin:** [`viewer/index.html`](viewer/index.html) (brauzerdə `.glb` modelini fırlatma, gündüz/qürub/gecə işıqlandırması, karkas rejimi, istənilən `.glb` sürüklə-burax və tam render qalereyası)

---

## v2 (2027 Memarlıq Jurnalı Səviyyəsi) Yenilikləri

- **Detallı memarlıq yaşıllığı və təmiz kamera baxış xətləri:** qabıqlı gövdə, 5 bucaq altında şaxələnən budaq və 3 yaşıl çalarda (zeytun, zümrüd, adaçayı) 24 qıvrım yarpaq salxımlı ağaclar, Aralıq dənizi sərvləri və ön yol kənarında daş gül qutuları — heç bir ağac ön 3/4 kadrların qarşısını kəsmir.
- **240m × 240m ərazi və məhəllə yolu:** həyətdən kənarda yumşaq təpələr, səki, bordür, ağ qırıq xətli asfalt yol və ön daş yolla hizalanmış müasir tünd-metal sürüşən darvaza.
- **Şimal-Şərq (NE) quşbaxışı dron kadrı:** dam, baca, taxta perqola və arxa həyətdə şezlonq + çətirli firuzəyi hovuzu tam açır.
- **Balanslaşdırılmış 3D kəsik ekspozisiyası (`-0.75`)** və **Qürub kadrı üçün 11° isti günəş işığı**, eləcə də dörd meyilli damın bütün 4 künc xəttində tünd metal qapaqlar və 2-miqyaslı təbii çəmən.

---

## Nələr Hazırlayır? / What It Produces

`nibras-planner-v1` JSON ev planını (bütün 13 `evForm` ölkə memarlıq üslubu, dəqiq divar qalınlığı, otaq bölgüsü, qapı və pəncərə yerləri ilə) oxuyur və aşağıdakı çıxışları hazırlayır:

1. `01_hero_day.png` — Gündüz 3/4 ön memarlıq renderi (Poly Haven CC0 2K HDRI + AgX)
2. `02_golden_hour.png` — Qürub (Golden Hour) 11° isti günəş işıqlı əks 3/4 renderi
3. `03_night_lit.png` — Gecə renderi (daxili otaq işıqları, karniz LED zolaqları, pillə işıqları, perqola və hovuz işıqlandırması)
4. `04_cutaway_3d.png` — Damı və tavanı açılmış 3D izometrik daxili kəsik plan (otaqlar, qapılar, mebellər)
5. `05_aerial_yard.png` — Dam, perqola, həyət, yol və hovuzu göstərən şimal-şərq quşbaxışı dron kadrı
6. `06_drone_orbit.mp4` — Tam səssiz (musiqisiz, `-an`) 360° dron videosu (H.264 `yuv420p`)
7. `nibras_house.glb` — Veb və Three.js üçün hazır 3D GLB modeli
8. `nibras_house.blend` — Tam redaktə edilə bilən Blender 4.2 layihə faylı
9. `summary.json` — GPU, render vaxtları, ev ölçüləri və fayl həcmləri

## İstifadə (1 Kliklə Colab Pro)

1. Yuxarıdakı **Open In Colab** düyməsinə klikləyin.
2. **Runtime → Change runtime type → L4 GPU** (və ya **A100 GPU**) seçin.
3. **Runtime → Run all** işə salın — bütün fayllar `/content/nibras_outputs/` qovluğuna və istəyə görə Google Drive-a saxlanacaq.
4. Yerli kompüterdə interaktiv 3D vitrini açmaq üçün repo qovluğunda `python3 -m http.server 8000` işə salıb `http://localhost:8000/viewer/` ünvanına daxil olun.

## Fayllar

- `Nibras_Planner_3D_Blender_Colab.ipynb` — Hazır Colab Pro notebooku (Blender 4.2.23 LTS, Poly Haven HDRI, isteğe bağlı Google AI Studio memarlıq analizi daxildir)
- `nibras_blender_house.py` — Müstəqil Blender 4.2 headless Python generatoru
- `viewer/index.html` — İnteraktiv Three.js 3D model və render qalereyası vitrini
- `sample_plan.json` — Nümunə `nibras-planner-v1` 13.0m × 9.5m Azərbaycan kərpic villası
- `sample_renders/` — Colab Pro L4 GPU çıxışları (5 PNG, səssiz 360° MP4, `.glb`, `.blend`, `summary.json`)
