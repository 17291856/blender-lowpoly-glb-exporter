import os, sys, tempfile, bpy
sys.path.insert(0, r"c:\Users\Ivan\Desktop\黑客松\進行中\github-distribution\blender-lowpoly-glb-exporter")
import lowpoly_glb_lite

bpy.ops.wm.read_factory_settings(use_empty=True)
lowpoly_glb_lite.register()
bpy.ops.mesh.primitive_cube_add(size=2.0, location=(2.0, 3.0, 5.0))
obj = bpy.context.active_object
obj.name = "Test_Crate"
obj.select_set(True)
with tempfile.TemporaryDirectory() as td:
    st = bpy.context.scene.lpglblite_settings
    st.export_dir = td
    assert bpy.ops.lpglblite.ground_pivots() == {"FINISHED"}
    assert abs(obj.location.z - 4.0) < 0.05, f"unexpected z={obj.location.z}"
    assert bpy.ops.lpglblite.batch_glb() == {"FINISHED"}
    glb = os.path.join(td, "Test_Crate.glb")
    assert os.path.isfile(glb) and os.path.getsize(glb) > 200
    print("LITE_GLB_OK", os.path.getsize(glb), "bytes")
lowpoly_glb_lite.unregister()
print("LITE_ADDON_TEST_PASSED")
