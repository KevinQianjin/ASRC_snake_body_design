// Extra directions for a conservative separation certificate in millimetres.
// This is used only after ordinary clipped-polytope separation was inconclusive.
// Every positive result must pass a normalized projection of all 16 corner
// points against all three triangle vertices. Missing directions only reject.
#pragma once
namespace cornerGuard {
inline bool clearTriangle(const Pose& a,const Pose& b, const Tri &t, double need){
    V q[3]={t.a,t.b,t.c},e[3]={t.b-t.a,t.c-t.b,t.a-t.c};
    auto safe=[&](V d) {
        double s=d.n2();
        if(s<1.e-18) return false;
        double lo=1e100,hi=-lo;
        for(int i=0;i<8;i++){
            double x=d.dot(a.box[i]),y=d.dot(b.box[i]);
            lo=min({lo,x,y});hi=max({hi,x,y});
        }
        double u=d.dot(q[0]),v=d.dot(q[1]),w=d.dot(q[2]);
        double gap=max(min({u,v,w})-hi,lo-max({u,v,w}));
        return gap>0. && gap*gap>need*need*s;
    };
    if(safe(e[0].cross(e[1]))) return true;
    for(auto ref:{&a,&b}){
        for(auto d:ref->axis) if(safe(d))return true;
        for(auto d:ref->axis) for(auto edge:e)if(safe(d.cross(edge)))return true;
        V centre{};
        for(auto p:ref->box) centre=centre+p*.125;
        constexpr double radii[3]={33.,12.,16.};
        for(auto p:q){
            V delta=p-centre,r=delta;
            for(int i=0;i<3;i++){
                V u=ref->axis[i];
                r=r-u*clamp(delta.dot(u),-radii[i],radii[i]);
            }
            if(safe(r))return true;
        }
        for(auto p:ref->box)for(int k=0;k<3;k++){
            V r=p-q[k];double l=e[k].n2();
            if(l>1.e-16) r=r-e[k]*clamp(r.dot(e[k])/l,0.,1.);
            if(safe(r))return true;
        }
    }
    for(int j=0;j<8;j++){
        V d=b.box[j]-a.box[j];
        for(int i=0;i<3;i++){
            if(safe(d.cross(e[i]))||safe(d.cross(a.axis[i]))||safe(d.cross(b.axis[i])))return true;
        }
    }
    return false;
}
inline bool clearBox(const Geometry& g,int k,const Box& box,const Pose& a,const Pose& b,double pad){
    const auto &r=g.tree[k];
    if(!r.h.touches(box))return true;
    if(r.l>=0)return clearBox(g,r.l,box,a,b,pad)&&clearBox(g,r.r,box,a,b,pad);
    for(int j=r.i;j<r.j;j++) if(!clearTriangle(a,b,g.t[j],pad))return false;
    return true;
}
} // namespace cornerGuard
