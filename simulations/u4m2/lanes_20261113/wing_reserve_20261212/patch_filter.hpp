// Conservative broad phase for the four-point convex hull swept by a segment.
// Reject a triangle only after an explicit separating projection with a lower
// bound strictly above the requested radius. Otherwise use the original test.
 bool separated(const Tri& t,V a,V b,V c,V d,double radius)const{
    const V v[]={a,b,c,d},q[]={t.a,t.b,t.c};
    auto test=[&](V u){
        double L=u.n2();
        if(L<1.e-22)return false;
        double x=u.dot(a),y=u.dot(b),z=u.dot(c),w=u.dot(d);
        double A=u.dot(t.a),B=u.dot(t.b),C=u.dot(t.c);
        double dx=max(min({A,B,C})-max({x,y,z,w}),min({x,y,z,w})-max({A,B,C}));
        return dx>0 && dx*dx>radius*radius*L;
    };
    if(test((t.b-t.a).cross(t.c-t.a)))return true;
    if(test((b-a).cross(c-a)))return true;
    V u=(a+b+c+d)*.25-(t.a+t.b+t.c)*(1./3.);
    // Generate additional separating directions using a segment update.
    for(int k=0;k<18;k++){
        double h=u.n2();
        if(h<1.e-18)break;
        V x=v[0],y=q[0];
        for(int j=1;j<4;j++)if(u.dot(v[j])<u.dot(x))x=v[j];
        for(int j=1;j<3;j++)if(u.dot(q[j])>u.dot(y))y=q[j];
        V z=x-y;
        double proj=u.dot(z);
        if(proj>0 && proj*proj>radius*radius*h)return true;
        if(h<radius*radius || h<=proj+1.e-18)break;
        V r=z-u;
        double rr=r.n2();
        if(rr<1.e-22)break;
        u=u+r*min(1.,(h-proj)/rr);
    }
    return false;
 }
 bool hull(int k,const Box& area,V a,V b,V c,V d,double r)const{
    auto& v=tree[k];
    if(hi(hi(v.h.a-area.b,area.a-v.h.b),{0.,0.,0.}).n2()>r*r)return true;
    if(v.l>=0)return hull(v.l,area,a,b,c,d,r)&&hull(v.r,area,a,b,c,d,r);
    for(int j=v.i;j<v.j;j++)if(!separated(t[j],a,b,c,d,r))return false;
    return true;
 }
