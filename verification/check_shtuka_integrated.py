"""Source-bound replay for grouped Schur windows and finite observation design."""
from fractions import Fraction as Q


def _window(d, r, c, bridges):
    c.fields(d, "source blocks step start limit partial")
    c.fields(r, "scope schur support rows witnesses covered complete next")
    blocks, s = d["blocks"], d["source"]
    c.need(type(blocks) is list and 1 <= len(blocks) <= 256, "block list")
    c.need(type(d["partial"]) is bool, "partial mode")
    start = c.integer(d["start"], 0, len(blocks)-1)
    end = min(start + c.integer(d["limit"], 1, 32), len(blocks))
    step = c.integer(d["step"], 0, 4096)
    prepared = c.load("check_integral_schur").check(s, r["schur"], 4096, 10_000_000)
    c.need(sum(map(len, s["weights"])) <= 12, "finite page support")
    c.need(type(r["rows"]) is list and type(r["witnesses"]) is list, "row list")
    ids, covered = {}, 0
    for i, row in zip(range(start, end), r["rows"], strict=True):
        if "unresolved" in row:
            # No negative claim follows from a skipped candidate, including
            # a producer's self-reported budget refusal.
            c.fields(row, "index unresolved")
            c.same(row["index"], i)
            c.need(d["partial"] and row["unresolved"] in ("capacity","outside_contract"), "partial row")
            continue
        n = c.integer(blocks[i], -1_000_000, 1_000_000)
        covered += 1
        if n not in ids:
            ids[n] = len(ids)
            local = dict(r["witnesses"][ids[n]])
            c.fields(local, "original reduced pages reduced_pages projection inclusion summary")
            sides = {k:local.pop(k) for k in ("original","reduced")}
            bridges._schur(c, dict(source=s,block=n), dict(local,schur=r["schur"]), prepared=prepared)
            for name, key in [("original","pages"),("reduced","reduced_pages")]:
                fact, timing = r["support"][name], sides[name]
                c.fields(timing, "active_pages stable_from" + (" translation" if step else ""))
                c.fields(fact, "scope chain_bound" if fact["scope"] == "empty_block" else
                         "scope chain_bound root subject scale")
                record = dict(fact, **timing, stable_by_met=True, chain_at_most_met=True)
                if fact["scope"] == "empty_block":
                    c.same(record.pop("active_pages"), [])
                c.load("check_shtuka_discovery")._block(c, local[key], record, 33, 12, step or None)
        c.same(row, dict(index=i,witness=ids[n]))
    c.fields(r["support"], "original reduced" if ids else "")
    c.need(len(r["witnesses"]) == len(ids), "orphan block")
    c.same([r["scope"],r["covered"],r["complete"],r["next"]],
           ["listed_blocks",covered,covered == len(blocks),end if end < len(blocks) else None])


def check(op, data, result, c):
    bridges = c.load("check_shtuka_bridges")
    if op == "transport_page":
        c.fields(data,"source block page")
        return bridges._schur(c,dict(source=data["source"],block=data["block"]),result,
                              page=c.integer(data["page"],1,63))
    if op == "block_window":
        return _window(data,result,c,bridges)
    return _observations(op,data,result,c)

def _recovery(c,d,r):
    c.fields(d,"measurements costs target loss radius max_error_squared")
    c.fields(r,"parent panels feasible minimum_cost winners scope")
    given = d["measurements"]
    if type(given) is dict:
        c.replay("jets_erasure", given, r["parent"])
        given = r["parent"]["measurements"]
    else:
        c.same(r["parent"],None)
    rows = c.columns(given,8,12)
    multiple = bool(d["target"]) and type(d["target"][0]) is list
    targets = c.columns(d["target"] if multiple else [d["target"]],8,12)
    n, k = len(targets[0]),len(rows)
    c.need(k and n and len(rows[0])==n and type(d["costs"]) is list and len(d["costs"])==k, "design dimensions")
    costs = [c.integer(x,0,1_000_000) for x in d["costs"]]
    loss = c.integer(d["loss"],0,1)
    radius, cap = map(c.scalar,(d["radius"],d["max_error_squared"]))
    c.need(radius >= 0 and cap >= 0 and type(r["panels"]) is list, "design noise")
    def dot(u,v):
        return sum((x*y for x,y in zip(u,v,strict=True)),Q())
    def vec(x,size):
        c.need(type(x) is list and len(x)==size,"certificate dimension")
        return [c.scalar(v,128) for v in x]
    def bound(a,target,w):
        if "separator" in w:
            c.fields(w,"separator")
            u=vec(w["separator"],n)
            c.need(dot(target,u) and not any(dot(v,u) for v in a),"invalid separator")
            return None
        c.fields(w,"decoder coordinates gain_squared error_squared")
        z=vec(w["decoder"],len(a))
        y=vec(w["coordinates"],n)
        # A^T z = t, z = A y. Any other decoder differs by a vector
        # orthogonal to z, so its squared norm is at least this large.
        c.need(z == [dot(v,y) for v in a] and
               target == [dot(z,[v[j] for v in a]) for j in range(n)],"invalid decoder")
        gain=dot(z,z)
        error=gain*radius**2
        c.same([w["gain_squared"],w["error_squared"]],[str(gain),str(error)])
        return error
    feasible, errors = [], []
    for mask, w in zip(range(1<<k), r["panels"],strict=True):
        indices=[i for i in range(k) if mask & (1<<i)]
        a=[rows[i] for i in indices]
        checks=w if multiple else [w]
        c.need(type(checks) is list,"target witnesses")
        noise=[bound(a,t,p) for t,p in zip(targets,checks,strict=True)]
        error=None if None in noise else max(noise)
        errors.append(error)
        bounds = [error]+([errors[mask^(1<<i)] for i in indices] if loss else [])
        if None not in bounds and max(bounds)<=cap:
            feasible.append([mask,sum(costs[i] for i in indices),str(max(bounds))])
    best=min((x[1] for x in feasible),default=None)
    c.same([r["scope"],r["feasible"],r["minimum_cost"],r["winners"]],
           ["all_subsets_declared_loss",feasible,best,[x[0] for x in feasible if x[1]==best]])


def _branch(c,d,r):
    c.fields(d,"leaves threshold exponent")
    c.fields(r,"scope path totals")
    n=len(d["leaves"])
    c.need(type(d["leaves"]) is list and 1<=n<=128 and n&(n-1)==0,"balanced leaves")
    totals=[0]*(n-1)+[c.integer(v,-1_000_000,1_000_000) for v in d["leaves"]]
    for i in reversed(range(n-1)):
        totals[i]=totals[2*i+1]+totals[2*i+2]
    c.same(r["totals"],totals)
    c.same(r["scope"],"signed_branch_only")
    threshold=c.integer(d["threshold"],-1_000_000,1_000_000)
    exponent=c.integer(d["exponent"],0,32)
    path=r["path"]
    c.need(type(path) is list and len(path)==n.bit_length(),"branch extent")
    for j,i in enumerate(path):
        c.integer(i,0,len(totals)-1)
        c.need((i==0 if j==0 else (i-1)//2 == path[j-1]) and
               totals[i]*2**(exponent+j)>=threshold,"charge bound")


def _moments(c,d,r):
    c.fields(d,"nodes center through")
    c.fields(r,"map ranks profile")
    center=c.integer(d["center"],-16,16)
    through=c.integer(d["through"],0,10)
    c.need(type(d["nodes"]) is list and 1<=len(d["nodes"])<=12,"node count")
    nodes=[c.integer(x,-16,16) for x in d["nodes"]]
    a,b,ranks=[],[],[]
    for i in range(through+1):
        a.append([Q(x**i) for x in nodes])
        b.append([Q((x-center)**i) for x in nodes])
        c.need(c.span_equal(a,b),"changed prefix span")
        ranks.append(c.rank(b))
    m=dict(source=list(range(through,-1,-1)),target=[0]*len(nodes),columns=c.text(b))
    c.same([r["ranks"],r["map"]],[ranks,m])
    c.replay("match_image",m,r["profile"])


def _transfer(c,d,r):
    c.fields(d,"parent data source target subspace shift")
    c.fields(r,"parents columns defect image")
    op=d["parent"]
    ps=r["parents"]
    c.need(type(ps) is list,"map parents")
    if op=="division_split":
        c.fields(d["data"],"divisor cap")
        cap=c.integer(d["data"]["cap"],1,4)
        basis=[(i,j) for i in range(cap) for j in range(cap-i)]
        cols=[]
        for (i,j),parent in zip(basis,ps,strict=True):
            c.replay(op,dict(d["data"],input=[[i,j,"1"]],independent=[]),parent)
            terms={(u,v):x for u,v,x in parent["remainder"]}
            c.need(set(terms)<=set(basis),"degree overflow")
            cols.append([terms.get(k,"0") for k in basis])
    else:
        c.need(op in ("trace_transport","action_inspect") and len(ps)==1,"map parent")
        c.replay(op,d["data"],ps[0])
        if op=="trace_transport":
            cols=ps[0]["forward"]["map"]
        else:
            cols,=d["data"]["operators"]
    c.same(r["columns"],cols)
    c.replay("filtered_defect",dict(columns=cols,source=d["source"],target=d["target"],
                                    shift=d["shift"]),r["defect"])
    a,b=len(d["source"]),len(d["target"])
    c.need(len(cols)==a,"map dimensions")
    generators=[[str(int(i==j)) for j in range(a)] + col for i,col in enumerate(cols)]
    relation=dict(source=a,target=b,generators=generators)
    c.replay("relation_image",dict(relation=relation,subspace=d["subspace"]),r["image"])


def _observations(op,d,r,c):
    return {"charge_branch":_branch,"map_transfer":_transfer,"moment_observations":_moments,
            "recovery_design":_recovery}[op](c,d,r)
