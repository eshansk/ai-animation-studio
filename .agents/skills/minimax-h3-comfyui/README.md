# MiniMax H3 ComfyUI skill for Claude Code

A Claude Code skill for building and troubleshooting MiniMax H3 workflows in ComfyUI.

It does also add nodes from [`ComfyUI-MiniMax-H3-Guide`](https://github.com/ethanfel/ComfyUI-MiniMax-H3-Guide) if you explicitly request them. The repository is useful source of prompting, reference-routing, timing, and validation practices, and those practices are applied directly to native workflows.

## What it covers

- T2VA, I2VA, L2VA, FL2VA, and Ref2VA selection
- Native MiniMax H3 graph construction
- Correct H3 prompt sections and media labels
- Up to nine reference images using native auto-growing sockets
- Reference videos, synchronized soundtracks, and standalone audio
- Reference roles and retention intent
- Shot timing, dialogue tags, soundscape, and music
- Media-count and duration checks
- Safe ComfyUI workflow JSON editing
- Optional Prompt Guide and Qwen3-VL Prompt Enhancer troubleshooting

## Install Claude Code

Follow the official installation documentation for your operating system: <https://code.claude.com/docs/en/setup>

On macOS, Linux, or WSL, Anthropic currently recommends:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Check the installation and sign in:

```bash
claude --version
claude doctor
claude auth login
```

Claude Code requires a supported Claude subscription, Anthropic Console account, or configured enterprise provider.

## Install the skill for your user

A personal skill is available in every Claude Code project for your account:

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/hkhdair/minimax-h3-comfyui-skill.git \
  ~/.claude/skills/minimax-h3-comfyui
```

If the directory already exists, update it instead:

```bash
git -C ~/.claude/skills/minimax-h3-comfyui pull --ff-only
```

Start Claude Code after installation:

```bash
claude
```

Inside Claude Code, run:

```text
/reload-skills
/skills
```

The skill should appear as:

```text
/minimax-h3-comfyui
```

Claude can also load it automatically when your request clearly concerns a MiniMax H3 ComfyUI workflow.

## Install it in one project

To share the skill with collaborators, install it under the project repository:

```bash
mkdir -p .claude/skills
git clone https://github.com/hkhdair/minimax-h3-comfyui-skill.git \
  .claude/skills/minimax-h3-comfyui
```

For a repository that should track the skill as a dependency, use a submodule:

```bash
git submodule add \
  https://github.com/hkhdair/minimax-h3-comfyui-skill.git \
  .claude/skills/minimax-h3-comfyui

git commit -m "Add MiniMax H3 Claude Code skill"
```

Project skills are loaded when Claude Code starts in that project or one of its subdirectories.

## Use the skill

Invoke it directly:

```text
/minimax-h3-comfyui create a native Ref2VA workflow using three character images and one motion-reference video
```

Other examples:

```text
/minimax-h3-comfyui review ./workflows/h3_ref2va.json without running it
```

```text
/minimax-h3-comfyui debug why ref_video_audio_0 is not paired with ref_video_0
```

```text
Create a native MiniMax H3 FL2VA workflow from these first and last images. Do not use extension nodes.
```

```text
Update this existing MiniMax H3 workflow to accept six reference images and validate its auto-growing links.
```

The last two requests can trigger the skill automatically because its description names those tasks.

## Give Claude access to the workflow files

The simplest arrangement is to launch Claude Code from the ComfyUI directory:

```bash
cd /path/to/ComfyUI
claude
```

If the workflow is outside the current project, add its directory:

```bash
claude --add-dir /path/to/ComfyUI
```

For a remote ComfyUI server, Claude Code also needs working SSH access. Keep private keys and API credentials outside the repository. Ask Claude to inspect `/object_info` and `/queue` before changing or restarting the server.

## Native-node policy

For a new workflow, the skill requires Claude to:

1. Use official/native ComfyUI MiniMax H3 nodes.
2. Apply the guide extension's prompt, timing, role, and validation practices manually.
3. Avoid making `ComfyUI-MiniMax-H3-Guide` a runtime dependency.
4. Add extension nodes only when you explicitly request them or when maintaining an existing extension-based workflow.
5. Explain why an extension node is needed if native nodes cannot provide the requested behavior.

The optional Qwen3-VL Prompt Enhancer remains documented because it is useful for existing workflows and explicit automated prompt-rewriting requests. It is not part of the default graph.

## Updating

Personal installation:

```bash
git -C ~/.claude/skills/minimax-h3-comfyui pull --ff-only
```

Project submodule:

```bash
git submodule update --remote .claude/skills/minimax-h3-comfyui
```

Then use `/reload-skills` in an active Claude Code session or start a new session.

## Troubleshooting

### The skill does not appear

Check the file:

```bash
test -f ~/.claude/skills/minimax-h3-comfyui/SKILL.md && echo "skill installed"
```

Run `/reload-skills`, then `/skills`. Also run `claude doctor` to check malformed settings or skill metadata.

### Claude does not invoke it automatically

Invoke it directly with `/minimax-h3-comfyui`. Automatic selection depends on how closely the request matches the skill description.

### Claude adds guide extension nodes to a new workflow

State this explicitly in the request:

```text
Use /minimax-h3-comfyui. Create this with official native ComfyUI nodes only. Apply the guide's best practices without adding its custom nodes.
```

This should already be the default policy. The explicit sentence is useful when continuing a session that previously worked on an extension-based graph.

## Sources

- [MiniMax H3 model card](https://huggingface.co/MiniMaxAI/MiniMax-H3)
- [MiniMax H3 Ref2VA prompt guide](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md)
- [Official ComfyUI MiniMax H3 Ref2VA template](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/video_minimax_h3_r2v.json)
- [Claude Code skills documentation](https://code.claude.com/docs/en/skills)
- [ComfyUI-MiniMax-H3-Guide](https://github.com/ethanfel/ComfyUI-MiniMax-H3-Guide)

## License

MIT
