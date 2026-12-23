# FELLAGUE WORLD v1.40 — Visual System & Performance Report

## Implemented

- Fixed polar-blue sky and cool fog palette; global colour grading is disabled so it does not globally re-tint the authored terrain/material albedo.
- White, unshaded cloud layer with quality tiers of 10/16/22 clouds. Each cloud drifts smoothly at its own speed in `_process`, independent of the player and camera.
- Separate ground-hugging snow drift particles with quality tiers of 24/42/64, in addition to the existing camera-volume snowfall (200/450/900). Both layers follow the existing smoothly interpolated wind and stop in sheltered areas.
- Low/medium-quality fighter shadows are now world-space ground projections. Their positions follow fighter X/Z, use sampled ground height, and adjust footprint/opacity as the fighter rises and lands.
- Existing terrain LOD, streaming, collision, 25 named regions, gameplay systems, and Android/PC quality selection were retained.

## Checks actually run

- `python3 tools/static_check.py`: **238 passed, 0 failed**.
- `bash tests/run_godot_validation.sh`: **not run to completion**; it exited with status 2 because `godot` is not installed/on PATH. No engine parse, import, scene launch, rendering, or gameplay test is claimed.
- ZIP integrity: checked after packaging with `unzip -t`.

## Not tested / limitations

- Godot 4.8 script parsing and runtime API compatibility, scene startup, cloud transparency/sorting, fog appearance, terrain colour under multiple camera angles, shadow behaviour in live animation, and physics/gameplay regression all require an actual Godot 4.8 run.
- Android installation, device scaling, thermal behaviour, memory use, and FPS were not measured. No FPS or device-performance figures are claimed.
- High-quality mode continues to use the existing directional-light shadow system; the new projected blob shadows are used only in low/medium tiers, matching the existing quality split.

## Changed files

- `scripts/core/game.gd`
- `systems/optimization/settings.gd`
- `tools/static_check.py`
- `CHANGELOG.md`
- `CHANGELOG_v1_40.md`
- `TEST_REPORT_v1_40.md`
- `README.md`


## תיקון לאחר בדיקת משתמש
- תוקנה שגיאת استنتاج النوع في `scripts/core/game.gd` عند تعيين عدد الغيوم: أصبح المتغير `count` معلناً صراحةً كـ `int` مع تحويل صريح لقيمة المصفوفة.
- سبب الخطأ الظاهر في محرر Godot: تعذر على المحلل استنتاج نوع `count` من تعبير الفهرسة.
- لم يُنفذ تشغيل Godot أو اختبار Android في هذه البيئة؛ هذا التصحيح يعالج خطأ النوع المحدد فقط ولا يُعد إثباتاً لاجتياز بقية الاختبارات.
