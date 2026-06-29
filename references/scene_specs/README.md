# scene_specs — JSON 场景规格(离线验收回归基线)

三个参考装置按 `references/SCENE_SCHEMA.md` 导出的语义规格(components / anchors / beams / paths):

| 文件 | 装置 | 链路 |
|---|---|---|
| `arpl.json` | ARPL 角分辨光致发光 | 激发→BS→物镜→样品→发射收集→滤波→中继透镜→狭缝→光谱仪 |
| `coherence.json` | coherence 干涉成像 | ARPL 前端→BS2→{镜/棱镜}→竖直中继透镜→CCD |
| `shg.json` | SHG + 干涉 | 激光(红)→非线性晶体(绿 SHG)→蓝立方→棱镜/滤片→相机 + BS 片→镜/波片→探测器 |
| `mz.json` | Mach-Zehnder 干涉仪(小红书 5970584162) | Pump Laser→Spliter(BS1)→{底臂:Lens+Prism;上臂:Lens+两折镜}→cube(BS2)复合→Detector I(透射)+ Detector(下,经镜折转);450 nm 蓝光。`scripts/make_mz.py` 生成,`scripts/render_mz.py` 出成品图 |
| `dhm.json` | 数字全息/干涉显微镜(带标注参考图) | laser diode→BS1 分成 **样品臂(红 660)**:mirror2→mirror1→2轴galvo→lens1→聚光镜(in)→样品光栅→聚光镜(out)→BS2;**参考臂(蓝 470)**:mirror3→光栅(色散)→lens2→空间滤波→BS2;两臂在 BS2 复合→lens3→camera。16 器件 6 折转。`scripts/make_dhm.py` 生成,`scripts/render_dhm.py` 出成品图(物镜筒聚光镜+彩虹光栅+网格样品+红/青蓝双色光束+全标签) |
| `thz_tds.json` | THz 时域光谱 + EO 采样泵浦-探测(带标注参考图,31 器件 13 折转) | Ti:Sapph 800nm(NIR,false-color 橙)经 PBS 分成 **泵浦臂**(→M8→凸透镜→天线发射 THz)与 **探测臂**(→延迟台 M2/M3→M4/M5→快门/偏振片/Probe λ2→BS)。**THz(far-IR,false-color 蓝)**:PM1→偏振片→(M9→QWP棱镜→M10)→M11→偏振片→PM2→样品/EO 晶体;探测光经显微物镜进 EO 晶体反射回→λ/4→沃拉斯顿→M6/M7→平衡探测器。先经 **观察单**(`thz_tds.observation.md`)+ 人工确认拓扑;`scripts/make_thz_tds.py`(镜面法线自动算)生成,`scripts/render_thz_tds.py` 出成品图 |

## 用法
```
python scripts/validate_optical_scene.py references/scene_specs/arpl.json
```
重建/编辑:`python scripts/make_specs.py`(重新生成三份 JSON 并验收)。

## 从 spec 直接建 Blender 场景(端到端)
```
blender -b -P scripts/build_from_spec.py -- references/scene_specs/arpl.json arpl_built.png
```
`build_from_spec.py` 读 spec → append V1 件 / 自绘耦合面(按 role 派发,朝向从光束推断)→ 按 anchor 画全部光束
→ 跑 Blender 内 `validate_optical_scene()` → 渲染。组件比例/朝向是粗摆,光束(anchor→anchor)精确;
渲染后在 Blender 里微调即可。arpl/coherence 建出 0 问题;shg 余 4 个轻微 FLOAT-BEAM(探测臂锚点离小器件 ~1.5,微调器件大小即可)。

## 一键回归(离线 + 建模 + Blender 内验收)
```
python scripts/run_all.py            # 全跑:每个 spec 离线验收 + Blender 建模 + 建图后验收 → PASS/FAIL 表
python scripts/run_all.py --no-build # 只跑离线(快)
```
当前三例全 PASS(offline 0 err / build 0 issues)。改了规则或 spec 后跑这个确认全绿。

## 回归基线
三份都应 **0 error / 0 warning**(`✓ structurally valid`)。修改 `validate_optical_scene.py` 的规则后,
重跑这三份确认仍为绿;若某份开始报错,要么是规则改动引入回归,要么是该 spec 需同步更新。

约定提醒(SCENE_SCHEMA §硬规则):reflect 段的 `from_anchor` 取折转表面(`coating_plane`/`mirror_surface`/
`prism_face`),透镜进出束沿同轴,objective 含 `entrance_pupil/objective_nose/sample_focus`,探测端落
`input_port`/`sensor_plane`/`slit_plane`,激光从 `exit_port` 出射,IR/NIR 须标 false-color。
