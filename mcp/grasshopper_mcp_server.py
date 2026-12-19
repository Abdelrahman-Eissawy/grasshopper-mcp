# -*- coding: utf-8 -*-
"""
Grasshopper MCP server (stdio). Drives the Grasshopper canvas inside Rhino 8 or newer
through the same bridge as the Rhino MCP.
Run:  python grasshopper_mcp_server.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mini_mcp import MCPServer  # noqa: E402
from bridge_client import call  # noqa: E402

RO = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
WRITE = {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}
DESTRUCTIVE = {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": False}
TIMEOUT = {"type": "number", "description": "Seconds to wait (default 120)", "default": 120}

REF_DOC = ("Object reference: instance id (GUID) | the 'key' you gave it in this call | its unique nickname on the canvas. "
           "Parameter reference: 'ref.param' where param is an input/output nickname, name or 0-based index "
           "(e.g. 'pts.P', 'Move.G', 'slider1'); floating params (sliders, panels, toggles) need no '.param'.")

COMPONENT = {
    "type": "object",
    "description": "Component to place. name = library name or nickname (e.g. 'Number Slider', 'Panel', 'Boolean Toggle', "
                   "'Construct Point', 'Divide Curve', 'Extrude', 'Series', 'Loft'); or guid for an exact component. "
                   "category narrows plugin clashes (e.g. 'Kangaroo2', 'Ladybug'). value sets a slider "
                   "(number or {value,min,max,decimals}), panel text, toggle bool, value-list item or param data.",
    "properties": {
        "key": {"type": "string", "description": "Your handle for this component within the call"},
        "name": {"type": "string"}, "guid": {"type": "string"}, "category": {"type": "string"},
        "nickname": {"type": "string"},
        "x": {"type": "number"}, "y": {"type": "number"},
        "value": {},
    },
    "additionalProperties": False,
}
CONNECTION = {
    "type": "object",
    "properties": {"from": {"type": "string", "description": "source output, e.g. 'slider1' or 'div.P'"},
                   "to": {"type": "string", "description": "target input, e.g. 'move.G'"},
                   "replace": {"type": "boolean", "default": True, "description": "remove existing wires into target first"}},
    "required": ["from", "to"], "additionalProperties": False,
}
VALUE = {
    "type": "object",
    "properties": {"target": {"type": "string", "description": "slider/panel/toggle/value-list ref, or 'comp.input' to set an input's internal data"},
                   "value": {}},
    "required": ["target", "value"], "additionalProperties": False,
}

INSTRUCTIONS = """Drives Grasshopper inside a live Rhino session (Rhino 8 or newer) (AEC MCP bridge).
Workflow tips:
- gh_status first. gh_document opens/creates/saves definitions.
- Build with gh_build: place components (with keys), set slider/panel values and wire them in ONE call. It solves and reports runtime errors/warnings.
- If unsure of a component's exact name or which plugin provides it, use gh_search_library first.
- Inspect with gh_list_components / gh_get_components (inputs, outputs, wires, messages) and read results with gh_get_output.
- gh_capture_canvas shows the canvas as an image; rhino_capture_view (Rhino MCP) shows the geometry preview.
- gh_bake writes results into Rhino layers. gh_exec_python is the escape hatch with the full Grasshopper SDK."""

mcp = MCPServer("aec-grasshopper", "1.0.0", INSTRUCTIONS)


@mcp.tool("gh_status", "Grasshopper state: editor loaded?, open documents, active definition, object count, objects with errors.",
          {}, annotations=RO)
def gh_status():
    return call("gh_status", timeout=30)


@mcp.tool("gh_document",
          "Manage definitions: new, open (.gh/.ghx), save / save_as (path), close, enable/disable solver, info. Opens the GH editor if needed.",
          {"action": {"type": "string", "enum": ["new", "open", "save", "save_as", "close", "enable", "info"]},
           "path": {"type": "string", "description": "Absolute Windows path to .gh/.ghx"},
           "enabled": {"type": "boolean"}, "show_editor": {"type": "boolean", "default": True}, "timeout": TIMEOUT},
          ["action"], annotations=WRITE)
def gh_document(timeout=180, **kw):
    return call("gh_document", kw, timeout=timeout)


@mcp.tool("gh_list_components",
          "List objects on the active canvas: id, name, nickname, category, position, inputs/outputs, slider/panel values, runtime state. "
          "detail=true includes wires and data counts. only_with_messages=true finds broken components.",
          {"filter": {"type": "string", "description": "substring of name/nickname/category"},
           "only_with_messages": {"type": "boolean", "default": False},
           "detail": {"type": "boolean", "default": False},
           "limit": {"type": "integer", "default": 200}, "offset": {"type": "integer", "default": 0}},
          annotations=RO)
def gh_list_components(**kw):
    return call("gh_list", kw)


@mcp.tool("gh_get_components", "Full detail of specific canvas objects: every input/output with type, access, data count and source wires; messages; slider/panel values. " + REF_DOC,
          {"refs": {"type": "array", "items": {"type": "string"}}}, ["refs"], annotations=RO)
def gh_get_components(refs):
    return call("gh_get", {"refs": refs})


@mcp.tool("gh_search_library",
          "Search all installed Grasshopper components (core + plugins like Ladybug, Kangaroo, Human, Elefront...) by name/description. Returns exact names, categories and guids.",
          {"query": {"type": "string"}, "category": {"type": "string", "description": "tab/category or subcategory filter"},
           "limit": {"type": "integer", "default": 20}},
          ["query"], annotations=RO)
def gh_search_library(**kw):
    return call("gh_search_library", kw)


@mcp.tool("gh_build",
          "The main building tool. In ONE call: place components, set values, remove wires, add wires, then solve. "
          "Components without x/y are auto-laid out to the right of existing content. Returns created ids with their input/output "
          "nicknames, per-item errors, and runtime errors/warnings so you can fix them. " + REF_DOC,
          {"components": {"type": "array", "items": COMPONENT},
           "values": {"type": "array", "items": VALUE},
           "connections": {"type": "array", "items": CONNECTION},
           "disconnections": {"type": "array", "items": {"type": "object", "properties": {
               "from": {"type": "string"}, "to": {"type": "string"}}, "required": ["to"], "additionalProperties": False},
               "description": "omit 'from' to remove all wires into 'to'"},
           "solve": {"type": "boolean", "default": True}, "timeout": TIMEOUT},
          annotations=WRITE)
def gh_build(timeout=120, **kw):
    return call("gh_build", kw, timeout=timeout)


@mcp.tool("gh_add_components", "Place components on the canvas (shortcut for gh_build with only components). " + COMPONENT["description"],
          {"components": {"type": "array", "items": COMPONENT, "minItems": 1}}, ["components"], annotations=WRITE)
def gh_add_components(components):
    return call("gh_build", {"components": components})


@mcp.tool("gh_connect", "Wire outputs to inputs. " + REF_DOC,
          {"connections": {"type": "array", "items": CONNECTION, "minItems": 1}}, ["connections"], annotations=WRITE)
def gh_connect(connections):
    return call("gh_build", {"connections": connections})


@mcp.tool("gh_set_values",
          "Set slider values/ranges, panel text, toggles, value-list selections, or an input's internal data ('comp.input'). Then solves. " + REF_DOC,
          {"values": {"type": "array", "items": VALUE, "minItems": 1}}, ["values"], annotations=WRITE)
def gh_set_values(values):
    return call("gh_build", {"values": values})


@mcp.tool("gh_get_output",
          "Read computed data from a parameter: tree paths and items (numbers, text, points, geometry type + bbox + length). "
          "ref is 'comp.output' (or a floating param). side='in' reads an input instead.",
          {"ref": {"type": "string"}, "side": {"type": "string", "enum": ["out", "in"], "default": "out"},
           "limit": {"type": "integer", "default": 100}, "max_branches": {"type": "integer", "default": 50},
           "solve_first": {"type": "boolean", "default": False}},
          ["ref"], annotations=RO)
def gh_get_output(**kw):
    return call("gh_get_output", kw)


@mcp.tool("gh_solve", "Recompute the definition (expire_all=true forces everything) and list components with errors/warnings.",
          {"expire_all": {"type": "boolean", "default": True}, "timeout": TIMEOUT}, annotations=WRITE)
def gh_solve(expire_all=True, timeout=300):
    return call("gh_solve", {"expire_all": expire_all}, timeout=timeout)


@mcp.tool("gh_bake",
          "Bake geometry from component outputs into the Rhino document (undoable). refs: ['comp'] (all outputs) or ['comp.output'].",
          {"refs": {"type": "array", "items": {"type": "string"}, "minItems": 1},
           "layer": {"type": "string", "description": "Target layer path (created if missing)"},
           "color": {}, "name": {"type": "string"}, "user_text": {"type": "object"},
           "group": {"type": "boolean", "default": False}, "timeout": TIMEOUT},
          ["refs"], annotations=WRITE)
def gh_bake(timeout=180, **kw):
    return call("gh_bake", kw, timeout=timeout)


@mcp.tool("gh_delete_components", "Remove objects from the canvas. " + REF_DOC,
          {"refs": {"type": "array", "items": {"type": "string"}, "minItems": 1}}, ["refs"], annotations=DESTRUCTIVE)
def gh_delete_components(refs):
    return call("gh_delete", {"refs": refs})


@mcp.tool("gh_capture_canvas", "Screenshot of the Grasshopper canvas (zoomed to fit by default) so you can see the definition layout.",
          {"zoom_extents": {"type": "boolean", "default": True}, "save_path": {"type": "string"}}, annotations=RO)
def gh_capture_canvas(**kw):
    return call("gh_capture_canvas", kw)


@mcp.tool("gh_exec_python",
          "Run Python 3 inside Rhino with the Grasshopper SDK: Grasshopper module, ghdoc (active GH_Document), gh.find(ref), gh.canvas(), "
          "plus Rhino, rg, rs, sc, doc. Assign `result` to return data; solve=true re-solves afterwards.",
          {"code": {"type": "string"}, "solve": {"type": "boolean", "default": False}, "timeout": TIMEOUT},
          ["code"], annotations=DESTRUCTIVE)
def gh_exec_python(code, solve=False, timeout=120):
    return call("gh_exec_python", {"code": code, "solve": solve}, timeout=timeout)


if __name__ == "__main__":
    mcp.run()
