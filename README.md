# Skills

A collection of Codex skills I’ve made and shared publicly because I think others might find them useful. Each skill captures a repeatable workflow for a specific task and may include references or scripts to support it.

## Using a skill

Open the skill’s folder and read its `SKILL.md` for what it does and what it needs. In Codex, ask to install the skill from its GitHub folder. Once installed, mention it by name in your prompt, such as `$blender-scene-polish`.

## Available skills

### Blender Scene Polish

Refine an existing Blender scene while preserving its intended style. The skill guides Codex through inspecting the scene, saving a recoverable copy, and refining composition, lighting, and materials to match your brief. The bundled Blender Python scripts inspect scene settings and dependencies, compare Cycles and Eevee renders, and resume interrupted animation renders from saved PNG frames.

Try this in Codex with your scene open:

> Use $blender-scene-polish to review this scene from its final camera, refine the lighting while preserving the framing, and produce a comparison render.

The comparison, PNG resume, and MP4 export workflows were tested on a simple scene in Blender 5.3. MP4 audio preservation was outside the scope of that test.

[Skill instructions](blender-scene-polish/SKILL.md) · [Rendering and export guide](blender-scene-polish/references/rendering-and-export.md)
