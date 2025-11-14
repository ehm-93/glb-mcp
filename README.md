# GLB MCP Server

Quick and dirty MCP server that renders GLB files to isometric PNG images.

## Install

```bash
uv sync
```

## Usage

Add to your MCP settings:

```json
{
  "mcpServers": {
    "glb-renderer": {
      "command": "uv",
      "args": [
        "--directory",
        "/path/to/repo/glb-mcp",
        "run",
        "main.py"
      ]
    }
  }
}
```

## Tool

**`render_glb_isometric`**
- `glb_path` (required): Path to GLB file
- `output_path` (optional): Save PNG to disk

Returns an isometric view of your 3D model as a PNG image.

## What it does

Loads a GLB file, applies isometric camera rotation (45° Y, -35.264° X), and renders it with basic lighting. Simple orthographic projection with face shading.
