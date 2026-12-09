# Skills

A collection of skills I’ve found helpful and wanted to share. Use them with the tools you prefer. Each skill describes a repeatable workflow and may include references or scripts.

## Using a skill

Start with the `SKILL.md` in the skill’s folder. Give the instructions to your assistant or follow them yourself. The skill lists any apps or runtimes its scripts need.

## Available skills

### Blender Scene Polish

Refine an existing Blender scene while preserving its intended style. The workflow covers inspecting the scene, saving a recoverable copy, and refining composition, lighting, and materials to match your brief. The bundled Blender Python scripts inspect scene settings and dependencies, compare Cycles and Eevee renders, and resume interrupted animation renders from saved PNG frames.

Example prompt

> Follow the Blender Scene Polish instructions to review this scene from its final camera, refine the lighting while preserving the framing, and produce a comparison render.

The comparison, PNG resume, and MP4 export workflows were tested on a simple scene in Blender 5.3. MP4 audio preservation was outside the scope of that test.

[Skill instructions](blender-scene-polish/SKILL.md) · [Rendering and export guide](blender-scene-polish/references/rendering-and-export.md)
