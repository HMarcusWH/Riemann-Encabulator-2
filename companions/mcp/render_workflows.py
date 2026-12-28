"""Generate the searchable offline companion from the matching installed wheel."""
import argparse
from html import escape
from pathlib import Path
import json

from encabulator_mcp import registry, workflows


def render(book):
    tags = lambda items: "".join("<code>" + escape(t) + "</code>" for t in items)
    rows = []
    for key, row in book["workflows"].items():
        links = "".join(f'<dt>{escape(label.replace("_"," "))}</dt><dd>{tags(items)}</dd>'
                        for label, items in row["links"].items())
        entry = "workflow:"+key
        branches = [branch["selector"] for branch in row.get("branches", [])]
        if row.get("selector"):
            branches.insert(0, row["selector"])
        if row.get("example"):
            branches.append("condition:"+row["example"])
        rows.append(f'''<article id="{key}" data-profiles="{' '.join(row['profiles'])}"
data-family="{escape(row['family'])}">
<p class="eyebrow">{key} · {escape(row['family'])} · {row['status']}</p>
<h2><a href="#{key}">{escape(row['title'])}</a></h2>
<p>{escape(row['actions'])}</p><p class="review">{escape(row['review'])}</p>
<details><summary>Calls and evidence</summary>
<dl><dt>engine_status guide</dt><dd>{tags([entry])}</dd>
<dt>Inputs</dt><dd>{escape(row['inputs'])}</dd>
{('<dt>Focused guides</dt><dd>'+tags(branches)+'</dd>') if branches else ''}
<dt>Profiles</dt><dd>{tags(row['profiles'])}</dd>
<dt>Tools</dt><dd>{tags(row['tools'])}</dd>{links}
<dt>Protocols</dt><dd>{tags(row["stages"])}</dd></dl>
{''.join('<p>'+escape(book['protocols'][stage]['bind'])+'</p>' for stage in row['stages'])}
</details></article>''')
    sequences = []
    for key, seq in book["journeys"].items():
        links = " ".join(f'<a href="#{item}">{item}</a>' for item in seq["guides"])
        sequences.append(f'''<details><summary>{key} · {escape(seq["title"])}</summary>
<p>{tags(["journey:"+key, seq["state"]])} {escape(seq["profiles"])}</p>
<p>{escape(seq["steps"])}</p><p>{escape(seq["contract"])}</p>
<p class="review">{escape(seq["control"])}</p>{links}</details>''')
    options = lambda names: "".join("<option>"+escape(n)+"</option>" for n in names)
    return '''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RE2 · Workflow catalogue</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:2rem clamp(1rem,5vw,5rem);max-width:85rem;
background:#f3f5ef;color:#152f33;font:1rem/1.53 system-ui,sans-serif}
h1,h2{font-family:Georgia,serif;letter-spacing:-.03em;line-height:1.13}
h1{font-size:clamp(2rem,4vw,3.8rem);margin:.6rem 0}h2{font-size:1.6rem;margin:.5rem 0}
header{max-width:52rem}nav{background:#f3f5ef;padding:1rem 0;display:flex;flex-wrap:wrap;gap:.6rem;
align-items:center;position:sticky;top:0;border-bottom:1px solid #bbccc1;margin-bottom:1rem}
input,select,button{padding:.65rem .8rem;border:1px solid #8eaaa4;border-radius:.3rem;
font:inherit;background:white;color:inherit;max-width:100%}input{flex:1;min-width:12rem}
button{color:white;background:#165a51;cursor:pointer}a{color:#145c58}h2 a{text-decoration:none}
a:hover{text-decoration:underline}details{margin-top:.7rem}summary{cursor:pointer;color:#115d55;font-weight:600}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,29rem),1fr));gap:1rem;align-items:start}
article{background:white;border:1px solid #d5dfd9;padding:1.45rem;border-radius:.5rem;
scroll-margin-top:10rem;overflow-wrap:anywhere}article:target{border-color:#117663}
.eyebrow,dt{letter-spacing:.08em;font-size:.74rem;font-weight:bold;text-transform:uppercase;color:#446766}
.eyebrow{margin:0}dd{margin:0 0 .65rem}code{background:#e8f3f1;padding:.2rem .4rem;display:inline-block;
margin:.15rem;font-size:.88rem;max-width:100%}.review{border-left:3px solid #c68138;padding-left:.9rem}
@media(max-width:680px){nav{position:static}article{scroll-margin-top:1rem}}
</style>
<header><p class="eyebrow">Riemann Encabulator 2 · Research workflows</p>
<h1>What do you want to check?</h1>
<p>Find a question, keep its original inputs and review the evidence. Use <code>engine_status</code>
with <code>guide="workflow:W01"</code> or any listed ID for live availability. Offline entries require
a separate proof. A guide cannot authorize a mathematical inference.</p>
<details><summary>How the engine fits together</summary>
<p>''' + str(len(registry.advertised("full"))) + ''' tools in full. Composition adds two tools through
the solver-composition profile. A single goal selects a provider. Composition binds several checked
premises to one object. Keep formal requirements during fallback.</p>
<p>Policy 2 considers completion costs before preferences. Policy 1 retains checkpoint-first search.
For a common vector across panels, require the joint rule if you need the linked proof. Never use a
different assignment for each row.</p></details>
<details><summary>Explore eight linked investigations</summary>''' + "".join(sequences) + '''</details>
</header><nav><input id="query" type="search" aria-label="Search workflows" placeholder="Search title, tool or method">
<select aria-label="Profile" id="profile"><option value="">All profiles</option>''' + options(workflows.ORDER) + '''
</select><select id="family" aria-label="Family"><option value="">All families</option>''' + options(sorted(
        {w["family"] for w in book["workflows"].values()})) + '''</select>
<button id="reset">Reset</button><output aria-live="polite"></output></nav>
<main>''' + "\n".join(rows) + '''</main>
<script>
const byId=id=>document.getElementById(id);
const cards=[...document.querySelectorAll('article')], search=byId('query'), profile=byId('profile'), family=byId('family');
function update(){
 const words=search.value.toLowerCase().trim().split(/\\s+/);
 for(const a of cards){
   a.hidden=!(words.every(word=>a.textContent.toLowerCase().includes(word)) &&
    (!profile.value||a.dataset.profiles.split(' ').includes(profile.value)) &&
    (!family.value||a.dataset.family===family.value));
 }
 document.querySelector('output').textContent=cards.filter(a=>!a.hidden).length+' of '+cards.length;
}
function reset(){search.value=profile.value=family.value='';update()}
for(const el of [search,profile,family])el.addEventListener('input',update);
byId('reset').addEventListener('click',reset);
for(const link of document.querySelectorAll('header a'))link.addEventListener('click',reset);
update();
</script></html>
'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    book = workflows.catalogue()
    book.pop("sequences", None)  # Keep the canonical J identifiers in both files.
    files = {"RE2_workflows.html": render(book),
             "RE2_workflows.json": json.dumps(book, ensure_ascii=False, indent=2)+"\n"}
    for name, text in files.items():
        dest = args.out/name
        if args.check:
            if dest.read_bytes() != text.encode():
                raise SystemExit("stale " + name)
        else:
            args.out.mkdir(exist_ok=True, parents=True)
            with dest.open("xb") as out:
                out.write(text.encode())
