import runpy, os, bpy
root=os.path.dirname(os.path.abspath(__file__))
d=runpy.run_path(os.path.join(root,'make_assets.py'))
out=os.environ.get('ELF_PREVIEW_DIR',os.path.join(root,'previews'))
os.makedirs(os.path.join(out,'models'),exist_ok=True)
for k,f in d['BUILDERS'].items():
 d['reset_scene'](); d['setup_render'](600,600,True); d['studio']()
 o,a=f('cosy')
 if k in ['penguin','polar-bear','reindeer','red-panda']: d['build_outfit']({'polar-bear':'starter-scarf-navy','reindeer':'starter-scarf-green'}.get(k,'starter-scarf-red'),a)
 if k=='penguin': d['build_outfit']('santa-hat',a)
 if k=='reindeer': 
  d['sphere']('jingle',(0,-.62,1.17),(.1,.085,.1),d['mat']('gold','#FFC247'))
 if k in ['otter','bunny']:
  for obj in o:
   if obj.name.startswith('paw'):
    obj.location.x *= .64 if k=='otter' else .48
    obj.location.y=-.5
    obj.rotation_euler.x=-.8
  for side in [-1,1]:
   if k=='otter':
    for name,y,col,w,h in [('cover',-.565,'#BA2A31',.202,.22),('pages',-.524,'#FFEDC4',.19,.23)]:
     d['cube'](name,(.189*side,y,.83),(w,.023,h),(0,-side*.28,0),d['mat'](name,col))
   else:
    d['sphere']('leaf',(.061*side,-.455,1.084),(.074,.049,.138),d['mat']('leaf','#699A36')).rotation_euler.y=.45*side
  if k=='otter':
   d['sphere']('spine',(0,-.614,.81),(.049,.043,.217),d['mat']('cover','#BA2A31'))
  if k=='bunny':
   carrot=d['sphere']('carrot',(0,-.54,.795),(.18,.125,.268),d['mat']('carrot','#FF771F'))
   for v in carrot.data.vertices: v.co.x *= 1+.45*v.co.z
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,'models',k+'.blend'),compress=True)
 d['render_to'](os.path.join(out,k+'.png'))

