"""Blender scene generation scripts that get called by the MCP pipeline."""
import json
import math
import random
import sys
from pathlib import Path

# When run inside Blender, `bpy` is available globally.
# We guard the import so this module can also be imported for testing outside Blender.
try:
    import bpy
    HAS_BPY = True
except ImportError:
    HAS_BPY = False

OUTPUT_DIR = Path(__file__).parent / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)


def clear_scene():
    """Remove all objects from the current scene."""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)


def set_render_settings(width=1920, height=1080, transparent=True, samples=128):
    """Configure Cycles render settings."""
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = transparent
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True


def add_camera(location=(0, -8, 4), rotation=(math.radians(70), 0, 0)):
    """Add and configure the active camera."""
    bpy.ops.object.camera_add(location=location, rotation=rotation)
    cam = bpy.context.active_object
    bpy.context.scene.camera = cam
    return cam


def add_sunlight(location=(3, -5, 8), rotation=(math.radians(45), math.radians(15), math.radians(30)), energy=3.0):
    """Add a sun lamp for directional lighting."""
    bpy.ops.object.light_add(type='SUN', location=location, rotation=rotation)
    light = bpy.context.active_object
    light.data.energy = energy
    return light


def add_area_light(location=(0, -3, 5), energy=200):
    """Add a soft area light for fill."""
    bpy.ops.object.light_add(type='AREA', location=location)
    light = bpy.context.active_object
    light.data.energy = energy
    light.data.size = 5
    return light


def add_hdr_world(hdr_path: str | None = None):
    """Set up an HDRI environment or fallback to a gradient."""
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    bg = nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 0.4
    output = nodes.new('ShaderNodeOutputWorld')
    links.new(bg.outputs['Background'], output.inputs['Surface'])

    if hdr_path and Path(hdr_path).exists():
        tex_coord = nodes.new('ShaderNodeTexCoord')
        env = nodes.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(hdr_path)
        links.new(tex_coord.outputs['Generated'], env.inputs['Vector'])
        links.new(env.outputs['Color'], bg.inputs['Color'])
    else:
        # Gradient sky
        bg.inputs['Color'].default_value = (0.05, 0.08, 0.15, 1.0)


def create_ground(color=(0.02, 0.02, 0.03, 1.0)):
    """Add a subtle ground plane."""
    bpy.ops.mesh.primitive_plane_add(size=30)
    ground = bpy.context.active_object
    mat = bpy.data.materials.new("Ground")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs['Base Color'].default_value = color
    mat.node_tree.nodes["Principled BSDF"].inputs['Roughness'].default_value = 0.9
    ground.data.materials.append(mat)
    return ground


def create_text_object(text: str, location=(0, 0, 1.5), size=1.5, extrude=0.1,
                       color=(1.0, 1.0, 1.0, 1.0), font_path: str | None = None):
    """Create a 3D text object."""
    bpy.ops.object.text_add(location=location)
    txt = bpy.context.active_object
    txt.data.body = text
    txt.data.size = size
    txt.data.extrude = extrude
    txt.data.bevel_depth = 0.02

    # Material
    mat = bpy.data.materials.new("TextMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Metallic'].default_value = 0.8
    bsdf.inputs['Roughness'].default_value = 0.2
    txt.data.materials.append(mat)

    # Center the text
    txt.data.align_x = 'CENTER'
    return txt


def create_sphere(location=(0, 0, 1), radius=0.8, color=(0.2, 0.5, 1.0, 1.0)):
    """Add a metallic sphere."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=location, segments=64, ring_count=32)
    sphere = bpy.context.active_object
    mat = bpy.data.materials.new("SphereMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Metallic'].default_value = 0.9
    bsdf.inputs['Roughness'].default_value = 0.1
    sphere.data.materials.append(mat)
    return sphere


def create_cube(location=(0, 0, 0.5), size=1.0, color=(1.0, 0.4, 0.2, 1.0), bevel=0.05):
    """Add a beveled cube."""
    bpy.ops.mesh.primitive_cube_add(size=size, location=location)
    cube = bpy.context.active_object
    # Bevel modifier
    bevel_mod = cube.modifiers.new(name="Bevel", type='BEVEL')
    bevel_mod.width = bevel
    bevel_mod.segments = 4
    mat = bpy.data.materials.new("CubeMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Metallic'].default_value = 0.3
    bsdf.inputs['Roughness'].default_value = 0.4
    cube.data.materials.append(mat)
    return cube


def create_torus(location=(0, 0, 1.5), major=1.0, minor=0.3, color=(0.3, 1.0, 0.5, 1.0)):
    """Add a glowing torus."""
    bpy.ops.mesh.primitive_torus_add(location=location, major_radius=major, minor_radius=minor,
                                     major_segments=64, minor_segments=32)
    torus = bpy.context.active_object
    mat = bpy.data.materials.new("TorusMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Metallic'].default_value = 0.5
    bsdf.inputs['Roughness'].default_value = 0.3
    # Emission glow
    bsdf.inputs['Emission Color'].default_value = color
    bsdf.inputs['Emission Strength'].default_value = 0.5
    torus.data.materials.append(mat)
    return torus


def create_floating_rings(n=5, base_radius=2.0):
    """Create a set of floating orbital rings."""
    rings = []
    for i in range(n):
        angle = (2 * math.pi * i) / n
        x = base_radius * math.cos(angle) * 0.3
        y = base_radius * math.sin(angle) * 0.1
        z = 1.0 + i * 0.3
        torus = create_torus(
            location=(x, y, z),
            major=base_radius + i * 0.2,
            minor=0.05,
            color=(0.4 + i * 0.1, 0.7, 1.0, 1.0)
        )
        torus.rotation_euler = (math.radians(60), angle, 0)
        rings.append(torus)
    return rings


# ─── Scene presets ───────────────────────────────────────────────────────────

def scene_tech_hero(prompt_text: str = "BUILD THE FUTURE"):
    """Tech / SaaS hero: dark bg, glowing text, floating sphere."""
    clear_scene()
    add_hdr_world()
    add_sunlight(energy=2.0)
    add_area_light(energy=150)
    create_ground()
    create_text_object(prompt_text.upper(), location=(0, 0, 2.0), size=1.8,
                       color=(0.6, 0.8, 1.0, 1.0))
    create_sphere(location=(3, 0, 1.0), radius=0.6, color=(0.3, 0.6, 1.0, 1.0))
    create_sphere(location=(-3, 0, 0.8), radius=0.4, color=(0.8, 0.4, 1.0, 1.0))
    create_torus(location=(0, 0, 2.5), major=2.5, minor=0.05, color=(0.2, 0.8, 1.0, 1.0))
    add_camera(location=(0, -9, 5), rotation=(math.radians(72), 0, 0))


def scene_product_showcase(product_name: str = "YOUR PRODUCT"):
    """Product landing: centered hero text with floating geometric shapes."""
    clear_scene()
    add_hdr_world()
    add_sunlight(location=(5, -5, 10), energy=2.5)
    add_area_light(location=(-3, -3, 5), energy=200)
    create_ground()
    create_text_object(product_name.upper(), location=(0, 0, 1.5), size=1.5,
                       color=(1.0, 0.85, 0.6, 1.0))
    create_cube(location=(2.5, 0, 0.8), size=1.2, color=(1.0, 0.5, 0.2, 1.0))
    create_cube(location=(-2.5, 0, 0.6), size=0.8, color=(0.3, 0.8, 1.0, 1.0))
    create_sphere(location=(0, 1.5, 2.0), radius=0.5, color=(1.0, 0.3, 0.5, 1.0))
    create_floating_rings(n=3, base_radius=2.5)
    add_camera(location=(0, -8, 4), rotation=(math.radians(70), 0, 0))


def scene_bold_statement(text: str = "SHIP FAST"):
    """Minimal, bold, dramatic lighting."""
    clear_scene()
    add_hdr_world()
    add_sunlight(location=(0, -5, 10), rotation=(math.radians(30), 0, 0), energy=4.0)
    create_ground(color=(0.01, 0.01, 0.02, 1.0))
    create_text_object(text.upper(), location=(0, 0, 1.5), size=2.5,
                       extrude=0.2, color=(1.0, 1.0, 1.0, 1.0))
    create_torus(location=(0, 0, 1.5), major=3.5, minor=0.03, color=(1.0, 0.3, 0.2, 1.0))
    add_camera(location=(0, -10, 4), rotation=(math.radians(78), 0, 0))


SCENES = {
    "tech_hero": scene_tech_hero,
    "product_showcase": scene_product_showcase,
    "bold_statement": scene_bold_statement,
}


def render_scene(scene_key: str, prompt_text: str, output_name: str) -> Path:
    """Build a scene and render it to a PNG."""
    if not HAS_BPY:
        raise RuntimeError("This function must be called from inside Blender (bpy unavailable)")

    if scene_key not in SCENES:
        raise ValueError(f"Unknown scene: {scene_key}. Available: {list(SCENES.keys())}")

    set_render_settings()
    SCENES[scene_key](prompt_text)

    output_path = OUTPUT_DIR / f"{output_name}.png"
    bpy.context.scene.render.filepath = str(output_path)
    bpy.ops.render.render(write_still=True)
    return output_path


# ─── CLI entry point (called from subprocess by the app) ─────────────────────

if __name__ == "__main__":
    # Usage: blender --background --python blender_gen.py -- <scene> <text> <output_name>
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    scene_key = args[0] if len(args) > 0 else "tech_hero"
    text = args[1] if len(args) > 1 else "HELLO"
    out_name = args[2] if len(args) > 2 else "render"

    result = render_scene(scene_key, text, out_name)
    print(f"RENDER_COMPLETE:{result}")
