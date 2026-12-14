"""Build verification sections from the same meshes as the full-size parts."""
from c7 import *
def make():
    test=Path('Trial')
    test.mkdir(exist_ok=True)
    models={'UN':('B19',1),'UF':('B19',-1),'UA':('B23',-1),'MN':('B06',1),'MB':('B07',-1),'HN':('B08',1),'HC':('B09',-1),'BA':('N01',1),'HA':('N06',1)}
    records={}
    for k,(key,sign) in models.items():
        src=old.BASE/'guides_v2'/('base_interface.stl'if key=='N01'else 'head_adapter.stl') if key.startswith('N') else srcpath(key)
        mesh=tm.load_mesh(src)
        m=mesh2m(mesh)
        if key in ('N01','N06'):
            out=test/(key+'_'+src.name)
            if key=='N01':mesh.apply_transform(rotation(x=180))
            mesh.export(out)
            assert tm.load_mesh(out).is_volume
        window=md.Manifold.cube([36.8,42,60]).translate([-18.4,-5.8 if sign==1 else -36.2,-30])
        clipped=(m^window).simplify(1.e-6)
        if k=='BA':clipped=clipped.rotate([180,0,0])
        out=test/(k+'_'+key+'_section.stl')
        stlman(clipped).export(out)
        read=tm.load_mesh(out)
        if not(read.is_volume and read.body_count==1):
            read.update_faces(read.unique_faces()&read.nondegenerate_faces(height=0))
            read.remove_unreferenced_vertices()
            read.export(out)
            read=tm.load_mesh(out)
        assert read.is_volume and read.body_count==1 and abs(read.volume-clipped.volume())<.01
        v=mesh2m(read)
        if k=='BA':v=v.rotate([180,0,0])
        error=abs((v-(m^window)).volume())+abs(((m^window)-v).volume())
        assert error<.005
        records[k]=dict(source=src.name,window=window.bounding_box(),invert_x=k=='BA',file=out.name,difference_mm3=error)
    Path('Trial/sections.json').write_text(json.dumps(records,indent=2))
if __name__=='__main__':make()
