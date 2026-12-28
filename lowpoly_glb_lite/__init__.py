bl_info = {
    "name": "LowPoly GLB Exporter Lite",
    "author": "17291856 / Ivan",
    "version": (1, 0, 0),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > GLB Lite",
    "description": "Free MIT-licensed Blender add-on: ground selected mesh pivots to bottom-center and batch-export each mesh centered at origin as GLB.",
    "category": "Import-Export",
}

import os
import re
import bpy
from mathutils import Vector


def _safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "asset"


def _bottom_center(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    return Vector((0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)))


class LPGLBLITE_PG_Settings(bpy.types.PropertyGroup):
    export_dir: bpy.props.StringProperty(
        name="Export Dir",
        default="//glb_exports",
        subtype="DIR_PATH",
    )
    center_origin: bpy.props.BoolProperty(name="Center Each at Origin", default=True)


class LPGLBLITE_OT_GroundPivots(bpy.types.Operator):
    bl_idname = "lpglblite.ground_pivots"
    bl_label = "Ground Pivots (Bottom-Center)"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        meshes = [o for o in context.selected_objects if o.type == "MESH"]
        if not meshes:
            self.report({"WARNING"}, "Select at least one mesh object.")
            return {"CANCELLED"}
        prev_sel = list(context.selected_objects)
        prev_act = context.view_layer.objects.active
        for obj in meshes:
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            context.view_layer.objects.active = obj
            bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
            target = _bottom_center(obj)
            delta_local = obj.matrix_world.inverted() @ target
            for v in obj.data.vertices:
                v.co -= delta_local
            obj.data.update()
            obj.location = target
        bpy.ops.object.select_all(action="DESELECT")
        for o in prev_sel:
            o.select_set(True)
        context.view_layer.objects.active = prev_act
        self.report({"INFO"}, f"Grounded {len(meshes)} mesh pivot(s).")
        return {"FINISHED"}


class LPGLBLITE_OT_BatchGLB(bpy.types.Operator):
    bl_idname = "lpglblite.batch_glb"
    bl_label = "Batch Export Selected GLB"
    bl_options = {"REGISTER"}

    def execute(self, context):
        props = context.scene.lpglblite_settings
        meshes = [o for o in context.selected_objects if o.type == "MESH"]
        if not meshes:
            self.report({"WARNING"}, "Select at least one mesh object.")
            return {"CANCELLED"}
        out_dir = bpy.path.abspath(props.export_dir)
        os.makedirs(out_dir, exist_ok=True)
        prev_sel = list(context.selected_objects)
        prev_act = context.view_layer.objects.active
        count = 0
        for obj in meshes:
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            context.view_layer.objects.active = obj
            saved = obj.location.copy()
            if props.center_origin:
                obj.location = Vector((0.0, 0.0, 0.0))
            try:
                bpy.ops.export_scene.gltf(
                    filepath=os.path.join(out_dir, f"{_safe_name(obj.name)}.glb"),
                    use_selection=True,
                    export_format="GLB",
                    export_apply=True,
                    export_materials="EXPORT",
                )
                count += 1
            finally:
                obj.location = saved
        bpy.ops.object.select_all(action="DESELECT")
        for o in prev_sel:
            o.select_set(True)
        context.view_layer.objects.active = prev_act
        self.report({"INFO"}, f"Exported {count} GLB file(s) to {out_dir}.")
        return {"FINISHED"}


class LPGLBLITE_PT_Panel(bpy.types.Panel):
    bl_label = "LowPoly GLB Lite"
    bl_idname = "LPGLBLITE_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "GLB Lite"

    def draw(self, context):
        props = context.scene.lpglblite_settings
        col = self.layout.column(align=True)
        col.operator("lpglblite.ground_pivots", icon="ANCHOR_BOTTOM")
        col.separator()
        col.prop(props, "export_dir")
        col.prop(props, "center_origin")
        col.operator("lpglblite.batch_glb", icon="EXPORT")


CLASSES = (LPGLBLITE_PG_Settings, LPGLBLITE_OT_GroundPivots, LPGLBLITE_OT_BatchGLB, LPGLBLITE_PT_Panel)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.lpglblite_settings = bpy.props.PointerProperty(type=LPGLBLITE_PG_Settings)


def unregister():
    if hasattr(bpy.types.Scene, "lpglblite_settings"):
        del bpy.types.Scene.lpglblite_settings
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
