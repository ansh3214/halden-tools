# Halden Tools

Procedural content pipeline scripts built while making *Last Train to Halden*, a third-person,
story-driven action-adventure in Unreal Engine 5.8. Everything here is Python that runs headless
in Blender (or standalone) and writes FBX, audio and image files that are imported into Unreal.
The game itself, its licensed third-party assets and its story are not part of this repository.

## What is in here

| Folder | What it does |
|---|---|
| `env/` | Procedural alpine terrain: 363x363 graded height grid, snow and rock vertex shading, forest scattering, tunnel portal, viaduct and track. Exports nine seamless terrain chunks as FBX. |
| `loco/` | Procedural 1930s-style steam train: locomotive, tender, coaches, couplings, wheels and rods, exterior variants per carriage. |
| `cinematic/` | Blender scene and render scripts for the arrival cutscene: weathered materials, spark simulation, procedural steam, motion-blur keyframing, compositor look. |
| `audio/` | Python DSP for the train, ambience and PA-announcement sounds, plus a tape-waveform texture generator. |
| `ui/` | Main-menu art generator. |

## Running

Most scripts are run headless:

    blender -b --factory-startup --python env/regen_all_v5.py -- V5

Several scripts contain absolute paths from the author's machine (`D:\Unreal engine\...`);
edit the path constants at the top of each script before running.

## Licence

MIT, see `LICENSE`.
