# Nibras Planner 3D — Blender 4.2 Cycles GPU (2027 ArchViz)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/nibrascode/nibras-planner-3d/blob/main/Nibras_Planner_3D_Blender_Colab.ipynb)

**Nibras Planner** (`nibrascode.com/planner`) üçün **Google Colab Pro (L4/A100 GPU) + Blender 4.2 LTS Cycles (OptiX/CUDA)** əsaslı 2027-ci il səviyyəli 3D memarlıq render və model generatoru.

---

## Nələr Hazırlayır? / What It Produces

`nibras-planner-v1` JSON ev planını (bütün 13 `evForm` ölkə memarlıq üslubu, dəqiq divar qalınlığı, otaq bölgüsü, qapı və pəncərə yerləri ilə) oxuyur və aşağıdakı çıxışları hazırlayır:

1. `01_hero_day.png` — Gündüz 3/4 ön memarlıq renderi (Poly Haven CC0 2K HDRI + AgX)
2. `02_golden_hour.png` — Qürub (Golden Hour) isti günəş işıqlı əks 3/4 renderi
3. `03_night_lit.png` — Gecə renderi (daxili otaq işıqları, karniz LED zolaqları, pillə işıqları, perqola və hovuz işıqlandırması)
4. `04_cutaway_3d.png` — Damı və tavanı açılmış 3D izometrik daxili kəsik plan (otaqlar, qapılar, mebellər)
5. `05_aerial_yard.png` — Həyət, ağaclar, daş yol, taxta terras/perqola və hovuzu göstərən quşbaxışı dron kadrı
6. `06_drone_orbit.mp4` — Tam səssiz (musiqisiz) 360° dron videosu (H.264 `yuv420p`)
7. `nibras_house.glb` — Veb və Three.js üçün hazır 3D GLB modeli
8. `nibras_house.blend` — Tam redaktə edilə bilən Blender 4.2 layihə faylı
9. `summary.json` — GPU, render vaxtları, ev ölçüləri və fayl həcmləri

## 2027 Memarlıq Detalları

- **Poly Haven CC0 2K HDRI** səmaları (gündüz, qürub, gecə) + avtomatik Nishita Sky ehtiyat rejimi
- **Sıfır Boolean xətası:** Dəqiq seqmentli divar həndəsəsi, alüminium çərçivəli pəncərələr, daş pəncərəaltı, real şüşə və daxili pərdələr
- **Karniz və pillə LED-ləri**, yol fənərləri, şüşə məhəccərli giriş eyvanı, taxta terras + müasir perqola və firuzəyi işıqlı hovuz
- **Blender 4.2 Compositor:** Yumşaq `FOG_GLOW` işıq parıltısı, kamera Depth of Field və `AgX - Medium High Contrast` rəng idarəetməsi
- **İstəyə bağlı Google AI Studio (Gemini) mərhələsi:** `GEMINI_API_KEY` təyin edildikdə render və JSON əsasında memarlıq təhlili və material siyahısı hazırlayır

## İstifadə / Quick Start

1. Yuxarıdakı **Open in Colab** düyməsinə basın.
2. Colab-da **Runtime → Change runtime type → L4 / A100 GPU** seçin.
3. **Run All** basın (istəsəniz 2-ci xananın içindəki `PLAN_JSON` hissəsinə öz `nibrascode.com/planner` layihənizi yapışdırın).

## Fayllar

- `Nibras_Planner_3D_Blender_Colab.ipynb` — 1 kliklik Google Colab Pro notebooku
- `nibras_blender_house.py` — Müstəqil Blender 4.2 LTS Cycles Python generatoru
- `sample_plan.json` — Nümunə `nibras-planner-v1` villa planı (13m × 9.5m × 3.2m, 4 otaq, `az-brick`)
