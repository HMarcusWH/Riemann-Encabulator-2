"""Replay a moved three-block action and challenge every boundary, price and error field."""
import argparse
from copy import deepcopy
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/"verification"),str(ROOT/"companions/discovery")]
import check_weil_action as direct
import check_weil_blocks as blocks
import weil_action as make
import weil_blocks as package
from weil_contract import digest, example, raw, read, require


def rejected(function,*args):
    try:
        function(*args)
    except ValueError:
        return
    raise AssertionError("unverified block campaign accepted")


def audit(kernel):
    q = example(257,dict(log_integer=64))
    result,_ = make.produce(q,kernel)
    direct_hash = direct.verify(q,result)["proof_sha256"]
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        d = root/"proof"
        exported = package.export(q,result,d,5_000_000)
        work = exported["work"]
        require(exported["blocks"]==3 and exported["proof_sha256"]==direct_hash,"fixture")
        for budget in (work,work+1):
            paired = root/str(budget)
            require(package.export(q,result,paired,budget)==exported,"export boundary")
            checked = blocks.verify(q,paired,budget)
            require(checked["proof_sha256"]==direct_hash and checked["work"]==work
                    and checked["max_radius"]==exported["max_radius"]
                    and checked["positivity"]=="unresolved","replay boundary")
        rejected(package.export,q,result,root/"short",work-1)
        require(not (root/"short/manifest.json").exists(),"partial proof")
        rejected(blocks.verify,q,d,work-1)
        rejected(blocks.verify,example(257,dict(log_integer=65)),d,work)
        manifest = d/"manifest.json"
        m = read(manifest)
        p = d/"part-0001.json"
        item = read(p)
        changes = []
        for field in ("ordinal","start","stop","charge"):
            changes.append(dict(item,**{field:item[field]+1}))
        changes.extend((dict(item,ordinal=True),dict(item,previous="0"*64),
                        dict(item,request_sha256="1"*64),dict(item,path="part-0000.json"),
                        dict(item,rows=item["rows"][1:]),dict(item,rows=item["rows"][::-1])))
        for field in ("initial","final"):
            for key in item[field]:
                altered = deepcopy(item)
                altered[field][key] += 1
                changes.append(altered)
        for column in range(3):
            altered = deepcopy(item)
            altered["rows"][0][column] = ["1","2"] if column==0 else "1"
            changes.append(altered)
        # Rehash the changed record. Rejection must also follow from mathematical or structural replay.
        for change in changes:
            altered = deepcopy(m)
            altered["parts"][1] = digest(change)
            p.write_bytes(raw(change))
            manifest.write_bytes(raw(altered))
            rejected(blocks.verify,q,d,work+100)
        p.write_bytes(raw(item))
        for change in (dict(m,parts=m["parts"][:-1]),dict(m,parts=m["parts"][::-1]),
                       dict(m,parts=[m["parts"][0]]*3),dict(m,width=512),dict(m,coordinates=514),
                       dict(m,terminal=item["final"]),dict(m,proof_sha256="1"*64),
                       dict(m,parts=["../header.json"]*3)):
            manifest.write_bytes(raw(change))
            rejected(blocks.verify,q,d,work)
        manifest.write_bytes(raw(m))
        p.rename(root/"missing")
        rejected(blocks.verify,q,d,work)
        (root/"missing").rename(p)
        p.write_bytes(raw(item)+b" ")
        rejected(blocks.verify,q,d,work)
        p.write_bytes(raw(item))
        moved = root/"reader"
        moved.mkdir()
        for name in ("check_weil_blocks.py","check_weil_action.py","weil_contract.py"):
            shutil.copyfile(ROOT/"verification"/name,moved/name)
        (root/"question.json").write_bytes(raw(q))
        replayed = subprocess.check_output([sys.executable,"-IB",moved/"check_weil_blocks.py",
                    root/"question.json",d,"--max-work",str(work)],cwd=moved)
        require(direct_hash.encode() in replayed,"moved replay")
        print("PASS 515 coordinates, 3 blocks,",len(changes)+8+3,
              "integrity controls, exact work boundary and moved review",work)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kernel",type=Path)
    audit(cli.parse_args().kernel.resolve(strict=True))
