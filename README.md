# Skills

A collection of skills I’ve found helpful and wanted to share. Use them with the tools you prefer. Each skill describes a repeatable workflow and may include references or scripts.

## Using a skill

Start with the `SKILL.md` in the skill’s folder. Give the instructions to your assistant or follow them yourself. The skill lists any apps or runtimes its scripts need.

## Available skills

### UI Cinematography

Turn screenshots, recordings or a running web app into a short MP4 with gentle camera moves, selective focus and a smooth fade. Two cards can drift along their tilted edges while keeping a steady gap.

```sh
npx skills add markri1/skills --skill ui-cinematography
```

Example prompt

> Use UI Cinematography to make a 10-second trailer of this app. Show a selection, the interaction and its result. Keep the final two cards evenly spaced.

You can also render directly from the repository root with [uv](https://docs.astral.sh/uv/). Replace the filenames with your own.

```sh
uv run ui-cinematography/scripts/render.py home.png edit.mp4 result.png -o trailer.mp4 --review
```

The Python scripts use isolated dependencies with uv. Live capture also needs Chrome or Chromium. Tested on macOS with Python 3.14.

[Skill instructions and shot settings](ui-cinematography/SKILL.md)

### Blender Scene Polish

Refine an existing Blender scene while preserving its intended style. The workflow covers inspecting the scene, saving a recoverable copy, and refining composition, lighting, and materials to match your brief. The bundled Blender Python scripts inspect scene settings and dependencies, compare Cycles and Eevee renders, and resume interrupted animation renders from saved PNG frames.

Example prompt

> Follow the Blender Scene Polish instructions to review this scene from its final camera, refine the lighting while preserving the framing, and produce a comparison render.

The comparison, PNG resume, and MP4 export workflows were tested on a simple scene in Blender 5.3. MP4 audio preservation was outside the scope of that test.

[Skill instructions](blender-scene-polish/SKILL.md) · [Rendering and export guide](blender-scene-polish/references/rendering-and-export.md)

## License

The skills in this repository are available under the [MIT License](LICENSE).
