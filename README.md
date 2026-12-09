# Skills

## Blender Scene Polish

A Codex skill for refining existing Blender scenes and verifying renders. It guides Codex through inspecting the scene, saving a recoverable copy, and refining composition, lighting, and materials to match your brief. The bundled Blender Python scripts inspect scene settings and dependencies, compare Cycles and Eevee renders, and resume interrupted animation renders from saved PNG frames.

### Install and use

In Codex, ask to install the skill from [this repository's `blender-scene-polish` folder](https://github.com/markri1/skills/tree/main/blender-scene-polish). Then open your Blender scene and try:

> Use $blender-scene-polish to review this scene from its final camera, refine the lighting while preserving the framing, and produce a comparison render.

For command-line examples, see the [rendering and export guide](blender-scene-polish/references/rendering-and-export.md). The scripts run in Blender's background mode. The comparison, PNG resume, and MP4 export workflows were tested on a simple scene in Blender 5.3. MP4 audio preservation was outside the scope of that test.
