# SCENE_SCHEMA — 统一中间语义层(器件 / 锚点 / 光束 / 光路)

项目用一层与 Blender 解耦的**语义描述**来表达一张光路图:先写出 components + anchors + beam segments,
再据此建模和验收。`scripts/validate_optical_scene.py` 直接读这个格式做**结构性物理验收**。
建议存为 JSON(UTF-8):`{"components":[...], "anchors":[...], "beams":[...], "paths":[...]}`。

---

## 实体定义

### Component(器件)
| 字段 | 说明 |
|---|---|
| `id` | 唯一标识(如 `"objective"`) |
| `role` | 语义角色:`laser` / `lens` / `objective` / `mirror` / `prism` / `beam_splitter` / `filter` / `waveplate` / `slm` / `sample` / `detector` / `camera` / `spectrometer` |
| `source` | `"v1:<asset name>"`(库件) / `"custom:<helper>"`(自绘) / `"procedural:<ok.fn>"` |
| `transform` | `{loc:[x,y,z], rot_deg:[rx,ry,rz], scale:s}` |
| `anchors` | 该器件拥有的 anchor id 列表 |

### Anchor(锚点 —— 器件上的真实光学面/端口)
| 字段 | 说明 |
|---|---|
| `id` | 唯一标识(如 `"objective.entrance_pupil"`) |
| `component_id` | 所属 component |
| `role` | `exit_port` / `entry_surface` / `exit_surface` / `optical_axis` / `entrance_pupil` / `exit_pupil` / `objective_nose` / `sample_focus` / `sample_surface` / `mirror_surface` / `coating_plane` / `entry_face` / `exit_face` / `reflective_face` / `SLM_active_face` / `input_port` / `output_port` / `slit_plane` / `sensor_plane` |
| `position` | `[x,y,z]` |
| `normal` | `[nx,ny,nz]`(面法线,可选但折转/透射面建议给) |
| `aperture_or_size` | 口径/尺寸(数值或 `[w,h]`) |
| `wavelength_constraints` | 可选:该面允许/限制的波长(如滤光片 `{"pass":">520nm"}`) |

### BeamSegment(光束段)
| 字段 | 说明 |
|---|---|
| `id` | 唯一标识 |
| `wavelength` | nm(或 `"false-color:1550"` 表示 IR 假彩色) |
| `color` | 线性 rgb(可选;否则由波长推) |
| `from_anchor` | 起点 anchor id(**必须**) |
| `to_anchor` | 终点 anchor id(**必须**) |
| `behavior` | `transmit` / `reflect` / `focus` / `collect` / `relay` / `emit` |
| `width_start`,`width_end` | 束宽(透镜/会聚处变化) |

### OpticalPath(光路)
| 字段 | 说明 |
|---|---|
| `id` | 光路标识(如 `"arpl_collection"`) |
| `segments` | 有序 beam id 列表(首尾相接) |
| `physical_notes` | 该路的物理说明(机制、波长、假彩色声明等) |

---

## 硬规则(validate 脚本逐条检查)
1. **光束只能连接 anchor**:每个 beam 必须有 `from_anchor` 和 `to_anchor`,且二者都指向**已存在的** anchor;不允许凭视觉漂浮(无 anchor 的端点)。
2. **折转只能发生在明确表面**:`behavior=reflect` 的段,其 `from_anchor`/`to_anchor` 至少一端的 anchor.role ∈ {`mirror_surface`, `coating_plane`, `prism_face`/`reflective_face`, `SLM_active_face`}。
3. **透镜中心轴连续**:经过 `lens` 的相邻段(进/出同一透镜),其轴应共线(进出 anchor 与 `optical_axis` 同线);透镜只改 `width/convergence`,中心轴不跳变。
4. **objective 链完整**:凡含 `objective` 的光路,必须存在 `entrance_pupil → (objective_nose/exit_pupil) → sample_focus` 的连接顺序。
5. **探测端必须落在端口**:到 `detector`/`camera`/`spectrometer` 的最后一段,`to_anchor.role` ∈ {`input_port`, `sensor_plane`, `slit_plane`}。
6. **光源出射**:从 `laser` 出发的首段,`from_anchor.role` = `exit_port`(光束从出射端口发出,而非外壳中心)。
7. **IR/NIR 假彩色**:`wavelength ≥ 700nm`(或不可见)的 beam 必须标注 `false-color`(在 `wavelength` 或所属 path 的 `physical_notes` 中),否则报警。
8. **反射定律(几何)**:`behavior=reflect` 的段,若其折转面 anchor 带 `normal` 且有入射光束(以该面为 `to_anchor`),则出射方向须满足 `out ≈ reflect(in, normal)`(>~20° 偏差报警)。给镜面/镀膜面 anchor 写 `normal` 即可启用此项几何检查;无 normal 或入射端落在端口(如 BS 的 input_port)则跳过。
9. **PATH-CONTIGUITY(连通性,ERROR)**:每条 beam 的 `from_anchor` 所属器件,要么是光源(`laser`),要么被场景中**某条 beam 的 `to_anchor` 到达**;否则是孤立/写错的段(typo 的 anchor、漏接的折转)。全场景判定,所以分束后送往另一条 path 的支路不会误报。
10. **ANCHOR-ON-SURFACE(WARN)**:薄透射件(`filter`/`waveplate`)的 `input_port`/`output_port` 必须贴在器件面上(距 `transform.loc` ≤~2.5),不要按器件半径外移;否则光束端点会悬空(Blender 内验收报 FLOAT-BEAM)。
11. **COVERAGE(WARN,可选)**:若 component 声明了 `source`,必须是 `v1:` / `custom:` / `procedural:` 之一;未写 `source` 的跳过(离线 source 可选)。

> **锚点放置提醒**:薄器件(滤光片/波片,面朝光束、沿光轴很薄)的 `input_port`/`output_port` 应放在器件面上(±很小),不要按器件"半径"外移;否则光束端点会离薄片很远(在 Blender 内验收里报 FLOAT-BEAM)。探测端口放在器件内/面上。
> **离线 vs Blender 内验收**:离线(本文件 + `validate_optical_scene.py`)做结构 + 反射几何检查(光束端点=anchor 位置,天然无悬空);`replica_helpers.validate_optical_scene()` 在建好的 Blender 场景里做几何检查(器件实际大小/朝向是否够到 anchor)。两者互补,见 `scripts/run_all.py` 一键全跑。

---

## 最小示例(JSON 片段)
```json
{
  "components": [
    {"id":"laser","role":"laser","source":"v1:Laser source","transform":{"loc":[-12,0,2]},"anchors":["laser.exit"]},
    {"id":"bs","role":"beam_splitter","source":"custom:beam_splitter_cube","transform":{"loc":[0,0,2]},"anchors":["bs.coat","bs.negX","bs.posY","bs.negY"]},
    {"id":"obj","role":"objective","source":"v1:Objective lens","transform":{"loc":[0,-6,2]},"anchors":["obj.pupil","obj.nose","obj.focus"]}
  ],
  "anchors": [
    {"id":"laser.exit","component_id":"laser","role":"exit_port","position":[-10,0,2]},
    {"id":"bs.negX","component_id":"bs","role":"input_port","position":[-1.5,0,2]},
    {"id":"bs.coat","component_id":"bs","role":"coating_plane","position":[0,0,2],"normal":[0.707,0.707,0]},
    {"id":"bs.negY","component_id":"bs","role":"output_port","position":[0,-1.5,2]},
    {"id":"obj.pupil","component_id":"obj","role":"entrance_pupil","position":[0,-4.5,2]},
    {"id":"obj.nose","component_id":"obj","role":"objective_nose","position":[0,-7,2]},
    {"id":"obj.focus","component_id":"obj","role":"sample_focus","position":[0,-8,2]}
  ],
  "beams": [
    {"id":"b1","wavelength":532,"from_anchor":"laser.exit","to_anchor":"bs.negX","behavior":"transmit"},
    {"id":"b2","wavelength":532,"from_anchor":"bs.coat","to_anchor":"obj.pupil","behavior":"reflect"},
    {"id":"b3","wavelength":532,"from_anchor":"obj.nose","to_anchor":"obj.focus","behavior":"focus"}
  ],
  "paths": [
    {"id":"main","segments":["b1","b2","b3"],"physical_notes":"532 nm; reflect at bs.coating_plane; focus through objective."}
  ]
}
```

跑验收:`python scripts/validate_optical_scene.py my_scene.json`。
