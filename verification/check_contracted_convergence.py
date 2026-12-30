"""Independent arithmetic and topology of the source-derived graph."""
def need(ok,why):
    if not ok:
        raise ValueError(why)


def sections(api, x, submitted, a):
    """For every differential D check U D V = S. The last columns of V
    generate ker D freely. V^-1 maps boundaries to their relations there.
    The inclusions, quotient and connecting map are obtained by restricting
    the identity, the coordinate restriction and the unreduced differential.
    """
    w=x["weights"]
    dims=list(map(len,w))
    d=[a.matrix(f,dims[j+1],dims[j]) for j,f in enumerate(x["differentials"])]
    levels=sorted({t for ws in w for t in ws})
    api.size(submitted,len(levels))
    if not levels:
        return [[] for _ in dims]
    total=[]
    for level,record in zip(levels,submitted,strict=True):
        api.fields(record,"level A E")
        need(api.same(record["level"],level),"filtration break")
        for key in ("A","E"):
            part=record[key]
            api.fields(part,"coordinates smith")
            keep=[[i for i,t in enumerate(ws) if t==level or key=="A" and t>level] for ws in w]
            need(api.same(keep,part["coordinates"]),"changed filtered basis")
            maps=[f.take(keep[j+1],keep[j]) for j,f in enumerate(d)]
            last=a.zeros(len(keep[0]),0)
            for j,(f,ev) in enumerate(zip(maps,api.size(part["smith"],len(d)),strict=True)):
                if f.m and f.n:
                    diag,_,basis,_,inv=api.smith(f,ev)
                    rank=len(diag)
                else:
                    need(ev is None,"nonempty zero map")
                    basis=inv=a.eye(f.n)
                    rank=0
                rel=inv @ last
                need(not any(any(row) for row in rel.rows[:rank]),"boundary outside kernel")
                cols=list(range(rank,f.n))
                cycles=basis.take(range(f.n),cols)
                coords=inv.take(cols,range(f.n))
                need(f @ cycles==a.zeros(f.m,len(cols)) and
                     cycles @ coords @ last==last,"cycle generators or boundary descent")
                if key=="A" and level==levels[0]:
                    total.append((cycles @ coords).rows)
                last=f
    return total+[a.eye(dims[-1]).rows]


def check(req,s,choice,proofs,load,digest,raw,structural=0):
    limits=req["limits"]
    source=s["source"]
    projected=choice["strategy"]=="projected_refutation"
    work=limits["replay_work"]-structural
    bits=limits["max_bits"]
    cert=proofs["projection" if projected else "reduction"]
    root=dict(source_sha256=digest(source),target=s["target"])
    context={}
    if source["kind"]=="integral_schur":
        api=load("check_integral_schur")
        api.fields(cert,"response contraction root")
        a=api.Arithmetic(bits,work)
        claim,_=api.check(source,cert,bits,work,arithmetic=a)
        reduced=claim["reduced"]
        coupled=proofs["couples"]
        api.fields(coupled,"source reduced connecting_degree page_origin")
        need(raw([coupled["connecting_degree"],coupled["page_origin"]])==b"[1,0]\n","page convention")
        for key,x in (("source",source),("reduced",reduced)):
            context[key]=sections(api,x,coupled[key],a)
        weights=[t for ws in source["weights"] for t in ws]
        torsion=[t for t in claim["smith_diagonal"] if t!="1"]
        degree=source["degree"]+1
        root.update(image_member=claim["image_member"],torsion=torsion,torsion_degree=degree)
        w=reduced["weights"]
        if len(w)==2 and len(w[0])==len(w[1])==1 and w[0][0]+1==w[1][0]:
            root["first_differential"]=reduced["differentials"][0][0][0]
        inverse=s["target"]=="limit"
        need(raw(proofs["target"])==raw(dict(model="zero_inverse_limit" if inverse else "cycles_mod_boundaries",degree=degree,torsion=torsion)),
             "changed cohomology presentation")
        expected=dict(criterion="acyclicity" if inverse else "exiting",low=min(weights,default=None),high=max(weights)+1 if weights else None)
        strong=True
        if inverse:
            forms=coupled["source"][0]["A"]["smith"] if weights else [None]*len(source["differentials"])
            ranks=[0]+[f["rank"] if f else 0 for f in forms]+[0]
            strong=all(len(ws)==ranks[i]+ranks[i+1] for i,ws in enumerate(source["weights"])) and all(
                k=="1" for f in forms if f for k in f["diagonal"])
            root.update(acyclic=strong)
            if not strong:
                root.update(reason="nonzero_cohomology")
            context.update(forms=forms,acyclic=strong)
    else:
        if bits<4096 or work<load("check_ic").reserve(source)+len(proofs):
            raise OverflowError("causal replay budget")
        c=load("check_ic").check(source,cert,chosen=True)
        need(("projection" in cert["witness"])==projected,"wrong projection rule")
        inverse=s["target"]=="limit"
        if "nonseparation" in cert["witness"]:
            need(not projected and not inverse and not req["objective"].get("formal")
                 and c["obstruction"]=="nonseparated_target", "unsupported nonseparation route")
            w=cert["witness"]
            t=w["nonseparation"]
            # The change of rows is a filtered isomorphism in degree one.
            # Its inverse subtracts the identical polynomial correction.
            shear=dict(assembly="direct_sum",model="polynomial_row_shear",connecting_degree=1,
                       pivot=w.get("selected"),correction=t["shear"])
            target={"class":t["class"],"model":"polynomial_cokernel",
                    "shift_factor":t["shift_factor"],"unit":t["pivot_unit"]}
            detection=dict(criterion="nonseparation_v1",evaluation=t["evaluation"],
                           functional=t["functional"],support="direct_sum")
            root.update(status="obstructed",strong_convergence=False,reason="nonseparated_target",
                        formal_scope="computational")
            for key, expected in (("couples",shear),("target",target),("premises",detection),("root",root)):
                need(raw(proofs[key])==raw(expected), "changed nonseparation premise "+key)
            return root,False,context
        if projected:
            need(not inverse and not c["compression"] and c["obstruction"]=="incomplete_target","missing source obstruction")
            t=c["projected_target"]
            need(raw(t)==raw(proofs["cokernel"]),"changed projected quotient")
        else:
            t=c["convergence"]
            target=dict(colimit=t,limit="zero_threads") if inverse else t
            need(c["compression"] and t and raw(target)==raw(proofs["target"]),"missing target")
            w=cert["witness"]
            couple=dict(assembly=source["assembly"],delay=t["delay"],connecting_degree=1,pivot=w.get("selected"))
            if "shears" not in w:
                m=w["numerator"][t["delay"]]
                cols=len(t["smith"])+t["kernel_free"]
                if len(m)!=1 or cols!=1:
                    api=load("check_integral_schur")
                    a=api.Arithmetic(bits,work-load("check_ic").reserve(source)-len(proofs))
                    x=dict(weights=[[0]*cols,[0]*len(m)],differentials=[m])
                    couple["kernel"]=proofs["couples"].get("kernel")
                    context["kernel"]=sections(api,x,couple["kernel"],a)[0]
            need(raw(proofs["couples"])==raw(couple),"changed causal couple")
        strong=(not any(t[k] for k in ("head_free","kernel_free","cokernel_free","torsion"))
                if inverse else t["strong"])
        expected=dict(criterion="zero_colimit" if inverse else "delayed" if strong else "incomplete_target",support=source["assembly"])
        root.update({k:t[k] for k in ("head_free","delay","torsion")})
        if not strong:
            root.update(reason="nonzero_colimit" if inverse else "incomplete_target")
    need(raw(expected)==raw(proofs["incomplete" if projected else "premises"]),"changed criterion")
    scope="source_strong" if strong else "source_refutation"
    root.update(status="certified" if strong else "obstructed",strong_convergence=strong,
                formal_scope=scope if req["objective"].get("formal") else "computational")
    need(raw(root)==raw(proofs["root"]),"changed source verdict")
    return root,strong,context
