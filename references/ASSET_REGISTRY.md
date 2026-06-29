# ASSET_REGISTRY — V1 素材库器件注册表

`Optical_components_pack_V1.blend` 常用器件的推荐用法。**库件优先**:能复用就 `ok.append_component(name, loc,
scale, rotation_deg)`(带入网格+材质,自动把原点重置到几何中心)。
**朝向约定**:每个件的光轴 = 局部 **+Y**,上 = **+Z**(横向 +X 光束的件转 `(0,0,90)`;沿 −Z 朝下的物镜
`(-90,0,0)`)。原生尺寸很小(~0.4 BU),按目标场景缩放。

---

## 可复用器件

### Laser source  `(0.374, 0.791, 0.336)`
- **role**: laser source(激光器机身)
- **anchors**: `exit_port`(出射端口,机身 +Y 端的孔)
- **scale_range**: 4–6(台面图);studio 图 6–8
- **rotation**: 出 +X → `(0,0,-90)`
- **notes**: **光束必须从 `exit_port` 端口发出**,起点藏进机身内一点(端帽隐藏),**不能从外壳中心或外壳前方悬空发出**。

### Biconvex spherical lens  `(0.400, 0.158, 0.400)`  (另有 Plano-convex `…0.112…` / Plano-concave `…0.098…`)
- **role**: lens(成像/中继透镜)
- **anchors**: `entry_surface`, `exit_surface`, `optical_axis`
- **scale_range**: 6–9(口径随场景)
- **rotation**: X 轨 `(0,0,90)`;Y 轨 `(0,0,0)`(默认轴 +Y)
- **notes**: **中心轴前后连续**,透镜只改变 **beam width / convergence**,不让中心轴无理由跳变;凸面朝准直光(best-form)。

### Objective lens  `(0.411, 0.725, 0.411)`
- **role**: microscope objective
- **anchors**: `entrance_pupil`(后孔径), `exit_pupil` / `objective_nose`(鼻端), `sample_focus`
- **scale_range**: 3–5
- **rotation**: 朝下 −Z `(-90,0,0)`;朝样品 +Y/−Y 视布局
- **notes**: 光从 `entrance_pupil` 进、从 `objective_nose` 出,会聚到 `sample_focus`;**不能从镜身中部或侧面发光**;锥角 = `asin(NA/n)`。

### Planar lens  `(0.400, 0.040, 0.400)`
- **role**: filter plate / window / **beam-splitter coating 支撑面**
- **anchors**: `input_port`, `output_port`(垂直光束的两面);作 BS 镀膜面时 `coating_plane`(倾 45°)
- **notes**: 薄平板,可作滤光片/窗口/分束镀膜面;**立起来横在光束上让光穿过**,不要平放台面。

### Mirror  `(0.300, 0.050, 0.300)`
- **role**: reflective fold surface(反射折转面)
- **anchors**: `mirror_surface`
- **scale_range**: 6–10
- **rotation**: 法线默认 +Y;折 +X→−Z 等用 45° 倾;Michelson 端镜法线沿其光束(X 臂 `(0,0,90)`,Y 臂 `(0,0,0)`)
- **notes**: 金属(Metallic≈1),不透光;折转只发生在 `mirror_surface` 上。

### Prism  `(0.260, 0.260, 0.260)`
- **role**: prism redirector(棱镜重定向)
- **anchors**: `entry_face`, `exit_face`, `reflective_face`
- **scale_range**: 6–10
- **notes**: 全反射/色散折转;折转在棱镜面上发生。

### Photodetector  `(0.448, 0.763, 0.246)` / CCD Camera  `(0.359, 0.249, 0.359)`
- **role**: detector / camera
- **anchors**: `input_port`(探测器输入窗) / `sensor_plane`(相机感光面)
- **scale_range**: 4–6
- **rotation**: 面朝来光(如 `-X` 来光 → `(0,0,90)`)
- **notes**: 光必须进入 `input_port`/`sensor_plane`,不能打在机身。CCD 机身材质槽 `CCD red`(机身)/`CCD glass`(感光面)可改色(铜+蓝 / 红+绿)。

### Optical fibre  `(0.675, 0.033, 0.023)`
- **role**: 固定曲线光纤;任意走线优先用 `ok.fiber(path, glow_wavelength)`(带发光纤芯,橙色护套)
- **notes**: 不是自由空间光束;纤芯按波长发光。

### Beam(库存) / Connector / Detector(随光纤附带)
- **Beam**:缩放后渲染发**白且偏粗**,**不要用**——自由空间光束改用 `ok.beam`(3D)或 `rh` ribbon(正面)。
- `Connector`/`Detector`:append `Optical fibre` 时会带出,**多余则删除**。

---

## V1 没有 → 必须自绘(用 `replica_helpers` 小 helper,统一 `rh.AUX` 缩放,⚠ 每个标注 custom)
| 缺失器件 | 自绘 helper | 必须的 anchors |
|---|---|---|
| layered sample stack | `rh.sample_stack(layers)` / `rh.layered_sample_stack()` | `sample_surface` |
| DBR(高/低折射率叠层) | `layered_sample_stack` 内层 | — |
| perovskite thin film | `layered_sample_stack` 有源层(发光) | `sample_surface` |
| beam splitter internal coating plane | `rh.beam_splitter_coating()`(或 `beam_splitter_cube` 整块) | `coating_plane` |
| spectrometer slit | `rh.spectrometer_slit()` | `slit_plane` |
| spectrometer body | `rh.spectrometer_body()` | `input_port` |
| CCD housing details / sensor plane | `rh.ccd_sensor_plane()`(+ V1 `CCD Camera` 机身) | `sensor_plane` |
| SLM active face | `rh.slm_active_face()` | `SLM_active_face` |
| dichroic coating plate | `rh.dichroic_plate()` | `coating_plane` |
| grating coupler / waveguide / chip inset | `ok.grating_coupler()` / `ok.photonic_chip_inset()` | `in_port`, `out_port` |
| optical anchor 标记 | `rh.optical_anchor_marker()` | (标注任意 anchor) |
| 耦合光斑 | `rh.coupling_port()` | (interface 处) |
