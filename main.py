#!/usr/bin/env python3
"""
GLB to Isometric PNG MCP Server
Install: uv pip install mcp trimesh pyrender pillow pyglet
"""

import asyncio
import numpy as np
import trimesh
import pyrender
from PIL import Image
from mcp.server import Server
from mcp.types import Tool, TextContent
import mcp.server.stdio
import os

app = Server("glb-renderer")

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="render_glb_isometric",
            description="Render a GLB file to an isometric PNG image",
            inputSchema={
                "type": "object",
                "properties": {
                    "glb_path": {
                        "type": "string",
                        "description": "Path to the GLB file"
                    },
                    "output_path": {
                        "type": "string",
                        "description": "Path where to save the PNG file"
                    }
                },
                "required": ["glb_path", "output_path"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if name == "render_glb_isometric":
        glb_path = arguments["glb_path"]
        output_path = arguments["output_path"]
        
        # Load GLB
        mesh = trimesh.load(glb_path)
        scene = pyrender.Scene.from_trimesh_scene(mesh)
        
        # Isometric camera
        camera = pyrender.OrthographicCamera(xmag=1.0, ymag=1.0)
        # 45° rotation, looking down
        cam_pose = np.array([
            [0.707, -0.408, 0.577, 2.0],
            [0.707, 0.408, -0.577, 2.0],
            [0.0, 0.816, 0.577, 2.0],
            [0.0, 0.0, 0.0, 1.0]
        ])
        scene.add(camera, pose=cam_pose)
        
        # Lighting
        light = pyrender.DirectionalLight(color=np.ones(3), intensity=3.0)
        scene.add(light, pose=cam_pose)
        
        # Render
        r = pyrender.OffscreenRenderer(1024, 1024)
        color, _ = r.render(scene)
        r.delete()
        
        # Save
        Image.fromarray(color).save(output_path)
        
        return [TextContent(
            type="text",
            text=f"Rendered isometric PNG saved to {output_path}"
        )]

async def main():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())