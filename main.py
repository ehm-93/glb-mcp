#!/usr/bin/env python3
"""
GLB to Isometric PNG MCP Server
Install: uv pip install mcp trimesh pillow numpy-quaternion
"""

import asyncio
import base64
import io
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from mcp.server import Server
from mcp.types import Tool, TextContent, ImageContent
import mcp.server.stdio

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
                    "glb_path": {"type": "string", "description": "Path to the GLB file"},
                    "output_path": {"type": "string", "description": "Optional path to save the PNG file to disk"}
                },
                "required": ["glb_path"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent | ImageContent]:
    if name == "render_glb_isometric":
        glb_path = arguments["glb_path"]
        output_path = arguments.get("output_path")
        
        # Load GLB
        scene = trimesh.load(glb_path)
        
        # Convert single mesh to scene if needed
        if not isinstance(scene, trimesh.Scene):
            scene = trimesh.Scene(scene)
        
        # Create image
        img = Image.new('RGB', (1024, 1024), color=(230, 230, 230))
        draw = ImageDraw.Draw(img)
        
        # Get all vertices from all meshes in the scene
        all_vertices = []
        all_faces = []
        vertex_offset = 0
        
        for geometry_name in scene.geometry:
            mesh = scene.geometry[geometry_name]
            if hasattr(mesh, 'vertices') and hasattr(mesh, 'faces'):
                # Get transform for this mesh
                transform = np.eye(4)
                for node_name in scene.graph.nodes_geometry:
                    if scene.graph[node_name][1] == geometry_name:
                        transform, _ = scene.graph[node_name]
                        break
                
                # Apply transform to vertices
                transformed_verts = trimesh.transform_points(mesh.vertices, transform)
                all_vertices.extend(transformed_verts)
                
                # Offset faces and add them
                offset_faces = mesh.faces + vertex_offset
                all_faces.extend(offset_faces)
                vertex_offset += len(mesh.vertices)
        
        if all_vertices:
            vertices = np.array(all_vertices)
            faces = np.array(all_faces)
            
            # Get bounds and center
            bounds_min = vertices.min(axis=0)
            bounds_max = vertices.max(axis=0)
            center = (bounds_min + bounds_max) / 2
            
            # Center the model
            vertices -= center
            
            # Apply isometric rotation
            # Isometric: 45° around Y, then -35.264° around X
            angle_y = np.radians(45)
            angle_x = np.radians(-35.264)
            
            # Rotation around Y
            cos_y, sin_y = np.cos(angle_y), np.sin(angle_y)
            rot_y = np.array([
                [cos_y, 0, sin_y],
                [0, 1, 0],
                [-sin_y, 0, cos_y]
            ])
            
            # Rotation around X
            cos_x, sin_x = np.cos(angle_x), np.sin(angle_x)
            rot_x = np.array([
                [1, 0, 0],
                [0, cos_x, -sin_x],
                [0, sin_x, cos_x]
            ])
            
            # Combined rotation
            rotation = rot_x @ rot_y
            vertices = vertices @ rotation.T
            
            # Orthographic projection (drop Z coordinate)
            points_2d = vertices[:, :2]
            
            # Scale to fit image
            min_pt = points_2d.min(axis=0)
            max_pt = points_2d.max(axis=0)
            range_pt = max_pt - min_pt
            
            # Add margin
            margin = 100
            scale = min((1024 - 2*margin) / range_pt[0], (1024 - 2*margin) / range_pt[1]) if np.all(range_pt > 0) else 1
            
            # Center and scale
            points_2d = (points_2d - min_pt) * scale
            points_2d += margin
            
            # Draw faces as polygons
            for face in faces:
                try:
                    face_points = []
                    for vertex_idx in face:
                        x, y = points_2d[vertex_idx]
                        face_points.append((int(x), int(1024 - y)))  # Flip Y
                    
                    # Calculate face normal for simple shading
                    v0, v1, v2 = vertices[face[:3]]
                    normal = np.cross(v1 - v0, v2 - v0)
                    normal = normal / (np.linalg.norm(normal) + 1e-10)
                    
                    # Simple lighting (light from above-right)
                    light_dir = np.array([0.5, 0.7, 0.5])
                    light_dir = light_dir / np.linalg.norm(light_dir)
                    brightness = max(0.3, abs(np.dot(normal, light_dir)))
                    
                    color_val = int(brightness * 200)
                    color = (color_val, color_val, color_val)
                    
                    draw.polygon(face_points, fill=color, outline=(50, 50, 50))
                except:
                    pass  # Skip invalid faces
        
        # Convert to PNG bytes
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        png_data = img_bytes.getvalue()
        
        # Optionally save to disk
        if output_path:
            with open(output_path, 'wb') as f:
                f.write(png_data)
        
        # Return as base64 encoded image
        png_base64 = base64.b64encode(png_data).decode('utf-8')
        
        result = [
            ImageContent(
                type="image",
                data=png_base64,
                mimeType="image/png"
            )
        ]
        
        if output_path:
            result.append(TextContent(
                type="text",
                text=f"Saved to {output_path}"
            ))
        
        return result

async def main():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
