"""Read-only integrity checks for the generated Blender deliverable."""
import bpy, bmesh, json
from pathlib import Path

s=bpy.context.scene
chunks=[o for o in s.objects if o.name.startswith('Melon_02_')]
fracture=[]
for o in chunks:
    bm=bmesh.new(); bm.from_mesh(o.data)
    fracture.append({'name':o.name,'closed':all(len(e.link_faces)==2 for e in bm.edges),'vertices':len(bm.verts)})
    bm.free()
report={
    'blender':bpy.app.version_string,
    'resolution':[s.render.resolution_x,s.render.resolution_y],
    'fps':s.render.fps,'frame_start':s.frame_start,'frame_end':s.frame_end,
    'cameras':len([o for o in s.objects if o.type=='CAMERA']),
    'camera_cuts':len(s.timeline_markers),
    'assembly_roots':len([o for o in s.objects if o.parent and o.parent.name=='AKM_Cinematic_Root']),
    'fracture_cells':len(chunks),'fracture':fracture,
    'all_fracture_cells_closed':all(x['closed'] for x in fracture),
    'original_source_blocks':list(bpy.data.texts.keys()),
    'audio':[{'name':x.name,'packed':x.packed_file is not None} for x in bpy.data.sounds],
    'fonts':[{'name':x.name,'packed':x.packed_file is not None} for x in bpy.data.fonts if x.filepath and x.filepath!='<builtin>'],
    'external_mesh_libraries':len(bpy.data.libraries),
    'image_textures':len([x for x in bpy.data.images if x.source=='FILE']),
    'samples':s.eevee.taa_render_samples,
    'render_engine':s.render.engine,
}
Path(bpy.data.filepath).with_name('project_quality.json').write_text(json.dumps(report,indent=2)+'\n')
assert report['resolution']==[1920,1080]
assert report['camera_cuts']==17 and report['cameras']==17
assert report['fracture_cells']==38 and report['all_fracture_cells_closed']
assert report['assembly_roots']==23
assert report['audio'] and all(x['packed'] for x in report['audio'])
print('PROJECT_QA_PASSED',json.dumps({k:v for k,v in report.items() if k!='fracture'}))
