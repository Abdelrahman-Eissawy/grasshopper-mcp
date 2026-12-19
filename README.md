# Grasshopper MCP

An MCP server that lets Claude build and run Grasshopper definitions on the live canvas inside Rhino: search every installed component, place and wire them, set sliders, solve, read the outputs, bake to Rhino layers and take canvas screenshots.

Want Claude to model directly in Rhino too? Add [rhino-mcp](https://github.com/Abdelrahman-Eissawy/rhino-mcp). Both use the same bridge inside Rhino.

## What you need

- Windows 10 or 11
- Rhino 8 or newer, tested on Rhino 9 (the bridge runs in Rhino's Python 3 Script Editor, which Rhino 7 does not have)
- [Claude Desktop](https://claude.ai/download)

No pip packages are needed. The server only uses the Python standard library, and it can run on the Python that ships with Rhino.

## Install

**Option 1: one command.** Open PowerShell and paste:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/Abdelrahman-Eissawy/grasshopper-mcp/main/install.ps1 | iex"
```

**Option 2: double-click.** Click **Code > Download ZIP** on this page, unzip it, and double-click `install.bat`.

The installer copies the server to `C:\Users\<you>\mcp-servers\grasshopper-mcp` and adds it to Claude Desktop's `claude_desktop_config.json`. Your old config is backed up next to it first.

Then two steps:

1. In Rhino, paste the line the installer prints into the command line. It looks like this and starts the bridge:
   ```
   _-ScriptEditor _Run "C:\Users\<you>\mcp-servers\grasshopper-mcp\rhino_bridge\aec_rhino_bridge.py"
   ```
   The command line shows `[AEC MCP bridge] listening on 127.0.0.1:9876`. To start it with Rhino every time, go to **Tools > Options > General > Run these commands every time Rhino starts** and paste the same line there.
2. Quit Claude Desktop fully (right-click its icon near the clock and choose Quit) and open it again.

## Try it

> Check Grasshopper, then build a definition for a twisting tower: sliders for floor count, floor height and twist per floor, an elliptical floor plate copied and rotated up the height, and a loft through the plates. Solve it, tell me about any errors, and show me the canvas.

## Tools (15)

| Tool | What it does |
|---|---|
| `gh_status`, `gh_document` | Editor state. New, open, save, close, enable |
| `gh_search_library` | Searches every installed component, including plugins |
| `gh_build` | Places components, sets values, wires them and solves in one call, then reports runtime errors |
| `gh_add_components`, `gh_connect`, `gh_set_values` | Shortcuts for parts of `gh_build` |
| `gh_list_components`, `gh_get_components` | Canvas inventory, wires, messages, slider and panel values |
| `gh_get_output` | Reads data trees, including geometry summaries |
| `gh_solve` | Recomputes and lists errors and warnings |
| `gh_bake` | Writes outputs to Rhino layers, with colour, name and user text |
| `gh_delete_components`, `gh_capture_canvas` | Removes objects. Takes a canvas screenshot |
| `gh_exec_python` | Full Grasshopper SDK access |

References in Grasshopper calls can be an instance id, a `key` you set in the same call, or a unique nickname. Parameters use `ref.param`, for example `div.P` or `move.G`.

## How it works

```
Claude Desktop --stdio--> grasshopper_mcp_server.py --TCP 127.0.0.1:9876--> aec_rhino_bridge.py (inside Rhino)
```

The bridge runs inside Rhino and executes every command on Rhino's UI thread, so it is safe for the document and the Grasshopper canvas. It only listens on your own PC (127.0.0.1).

## Troubleshooting

- **"Cannot reach the Rhino bridge"**: Rhino isn't open, or the bridge line hasn't been run yet (step 1).
- **Port in use**: set the environment variable `AEC_MCP_RHINO_PORT` to the same value for Rhino and Claude.
- **Rhino is busy or shows a dialog**: tools time out with a clear message. Close the dialog and try again.
- Running the bridge line again restarts the bridge.

## Uninstall

Remove the `"grasshopper"` entry from `claude_desktop_config.json` (Claude Desktop: Settings > Developer > Edit Config) and delete `C:\Users\<you>\mcp-servers\grasshopper-mcp`.

## License

MIT
