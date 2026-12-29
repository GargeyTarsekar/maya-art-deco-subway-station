<div align="center">

# 1930s Art Deco Grand Subway Station

*A procedural 3D architectural environment built in Autodesk Maya 2024 and Arnold via an MCP-assisted AI workflow.*

<img src="renders/final_v03/hero_station_main_beauty.png" width="90%" alt="1930s Art Deco Grand Subway Station Hero Render">

![Autodesk Maya 2024](https://img.shields.io/badge/Autodesk%20Maya-2024-0696D7?logo=autodesk&logoColor=white)
![Arnold](https://img.shields.io/badge/Renderer-Arnold-222222)
![Workflow](https://img.shields.io/badge/Workflow-Maya%20MCP-6E40C9)
![Python](https://img.shields.io/badge/Scripts-Python%203-3776AB?logo=python&logoColor=white)

</div>

---

## Overview

This repository contains the scene checkpoints, procedural Python build modules, and final Arnold beauty renders for a **1930s Art Deco Grand Underground Subway Station**. The environment was constructed end-to-end through an **AI-driven Model Context Protocol (MCP) server** connected to **Autodesk Maya 2024**, translating architectural design and reference cues into an organized multi-pass modular Python pipeline.

Key environment elements include:
- Streamlined 1930s express train (lead coach and coupled second coach)
- Vaulted concourse ceilings with subway-tile walls, geometric friezes, and marble diamond-inlay platforms
- Nero columns, tiered glowing amber Art Deco light pylons, chandeliers, hanging station clock, and benches
- World-space procedural Arnold PBR shaders (UV-independent shading) and warm architectural lighting

---

## Render Gallery

| Hero Station View (`final_v03`) | Concourse Vault Wide (`final_v03`) | Train Nose Detail (`final_v03`) |
| :---: | :---: | :---: |
| ![Hero Station](renders/final_v03/hero_station_main_beauty.png) | ![Concourse Vault Wide](renders/final_v03/concourse_vault_wide_beauty.png) | ![Train Nose Detail](renders/final_v03/detail_train_nose_beauty.png) |

<details>
<summary><b>Compare with previous lookdev pass (<code>polish_v02</code>)</b></summary>

| Hero Station (`polish_v02`) | Concourse Vault (`polish_v02`) | Train Nose (`polish_v02`) |
| :---: | :---: | :---: |
| ![Hero v02](renders/polish_v02/hero_station_main_beauty.png) | ![Concourse v02](renders/polish_v02/concourse_vault_wide_beauty.png) | ![Train Nose v02](renders/polish_v02/detail_train_nose_beauty.png) |

</details>

---

## Repository Structure

```text
maya-art-deco-subway-station/
├── renders/
│   ├── final_v03/                      # Final Arnold beauty renders (3 hero cameras)
│   └── polish_v02/                     # Previous polish pass renders for comparison
├── scenes/
│   ├── ArtDecoStation_v01_Structure.ma # Checkpoint 1: core platforms, tracks & shell
│   ├── ArtDecoStation_v02_Detailed.ma  # Checkpoint 2: vaults, props & express train
│   ├── ArtDecoStation_v03_Final.ma     # Checkpoint 3: combined geometry & initial setup
│   ├── ArtDecoStation_Textured_Final.ma# Full world-space Arnold shader assignment
│   ├── ArtDecoStation_Polished_v02.ma  # Lighting, camera & detail polish pass
│   └── ArtDecoStation_Final_v03.ma     # Final micro-polished scene
├── scripts/
│   ├── build_artdeco_station.py        # Main 18-pass procedural scene builder
│   ├── polish_artdeco_station.py       # Lookdev & geometry polish pass (v02)
│   ├── final_polish_v03.py             # Final framing & micro-polish pass (v03)
│   ├── _artdeco_config.py              # Shared dimensions, grid constants & safe helpers
│   ├── _artdeco_shell.py               # Platforms, track pit, rails & columns
│   ├── _artdeco_vaults_props.py        # Vaults, tiled walls, tunnel bore, clock & pylons
│   ├── _artdeco_train.py               # Streamlined 1930s express train assembly
│   ├── _artdeco_materials.py           # Procedural world-space Arnold PBR material library
│   └── _artdeco_lookdev.py             # Lighting rig, AOVs, hero cameras & render loop
├── .gitignore
└── README.md
```

---

## Pipeline & Usage

### Inspect the Final Scene
Open [`scenes/ArtDecoStation_Final_v03.ma`](scenes/ArtDecoStation_Final_v03.ma) directly in **Autodesk Maya 2024** with the **Arnold (mtoa)** plugin loaded.

### Rebuild Procedurally in Maya 2024
Run [`scripts/build_artdeco_station.py`](scripts/build_artdeco_station.py) via Maya's Python Script Editor, `mayapy`, or an active Maya MCP server. The script resolves `scenes/` and `renders/` relative to this repository root.

Optional follow-up polish passes:
1. `scripts/polish_artdeco_station.py` — opens `ArtDecoStation_Textured_Final.ma` and writes `ArtDecoStation_Polished_v02.ma`
2. `scripts/final_polish_v03.py` — opens `ArtDecoStation_Polished_v02.ma` and writes `ArtDecoStation_Final_v03.ma`

> **Note:** Original visual concept/reference images used during interactive MCP sessions are not bundled in this repository. All scene scripts and outputs in this repo are self-contained.
