"""Independent offline replay of ordered direct-source action blocks.

The only accepted names are determined by the dimension of the original request.
No producer, rule, executable or file location is taken from an evidence document.
"""
import argparse
from contextlib import ExitStack
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_weil_action as review
from weil_contract import KERNEL, UNIT, bounded, digest, fraction, raw, read, require, validate


def load(path,limit):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size<=limit,"invalid file")
    item = read(path,limit)
    data = raw(item)
    with path.open("rb") as file:
        require(file.read(len(data)+1)==data,"noncanonical block data")
    return item, len(data), sha256(data).hexdigest()


def expanded(header,columns):
    """Hash the original canonical object without accumulating the output vector in RAM."""
    result = sha256(b"{")
    for index,key in enumerate(sorted(set(header)|set(columns))):
        if index:
            result.update(b",")
        result.update(raw(key)[:-1]+b":")
        if key in header:
            result.update(raw(header[key])[:-1])
        else:
            result.update(b"[")
            file = columns[key]
            file.seek(0)
            for data in iter(lambda: file.read(65536),b""):
                result.update(data)
            result.update(b"]")
    result.update(b"}\n")
    return result.hexdigest()


def verify(q,folder,budget,verbose=False):
    validate(q)
    require(bounded(budget,1,1_300_000_000),"campaign limit")
    n = 2*q["source"]["K"]+1
    count = (n+255)//256
    require(folder.is_dir() and not folder.is_symlink(),"invalid directory")
    filenames = {"manifest.json","header.json"}|{f"part-{i:04}.json" for i in range(count)}
    for entry in folder.iterdir():
        require(entry.name in filenames,"unexpected file")
        filenames.remove(entry.name)
    require(not filenames,"missing file")
    manifest,mbytes,_ = load(folder/"manifest.json",65536)
    review.fields(manifest,"format request_sha256 header_sha256 proof_sha256 width coordinates parts terminal")
    qid = digest(q)
    require(manifest["format"]=="encabulator/weil-blocks-v1" and manifest["width"]==256 and
            manifest["coordinates"]==n and manifest["request_sha256"]==qid and
            type(manifest["parts"]) is list and len(manifest["parts"])==count,"incorrect panel")
    header,hbytes,previous = load(folder/"header.json",40_000_000)
    require(previous==manifest["header_sha256"],"header mismatch")
    review.check_header(q,header,blocked=True)
    total_bytes = mbytes+hbytes
    source_work = header["source"]["ledger"]["work"]
    require(bounded(source_work,1,q["limits"]["event_work"]) and
            bounded(header["work"],1,q["limits"]["action_work"]),"invalid work")
    total = source_work+1024+(hbytes+63)//64
    require(total+header["work"]+count*64<=budget,"campaign budget")
    d,p,stats = review.check_source(q,header["source"],verbose)
    action,expected = review.product_rows(q,header,d,p)
    require(action%n==0,"invalid action charge")
    cursor = accumulated = largest = 0

    def snapshot():
        return dict(next_index=cursor,work=total,sum_radius_ticks=accumulated,max_radius_ticks=largest)

    with ExitStack() as stack:
        columns = {name:stack.enter_context(tempfile.TemporaryFile()) for name in
                   ("value","coefficient_error","kernel_error")}
        for ordinal,checksum in enumerate(manifest["parts"]):
            part,size,current = load(folder/f"part-{ordinal:04}.json",512_000)
            total_bytes += size
            require(total_bytes<=80_000_000 and current==checksum,"part mismatch")
            review.fields(part,"ordinal start stop request_sha256 previous initial final charge rows")
            end = min(n,cursor+256)
            require(raw([part[k] for k in ("ordinal","start","stop","request_sha256","previous","initial")])
                    ==raw([ordinal,cursor,end,qid,previous,snapshot()]),"boundary mismatch")
            rows = part["rows"]
            require(type(rows) is list and len(rows)==end-cursor,"invalid block length")
            payload = len(raw(rows))
            charge = 64+(payload+63)//64+(end-cursor)*(action//n)
            total += charge
            require(total<=budget and size-payload<=4096 and part["charge"]==charge,"campaign budget or price")
            for row in rows:
                correct = next(expected)
                require(row==correct,("coordinate",cursor))
                lo,hi = map(fraction,correct[0])
                radius = (hi-lo)*(UNIT*KERNEL//2)
                require(radius>=0 and radius.denominator==1,"off grid")
                accumulated += int(radius)
                largest = max(largest,int(radius))
                for file,field in zip(columns.values(),correct,strict=True):
                    file.write((b"," if cursor else b"")+raw(field)[:-1])
                cursor += 1
            require(raw(part["final"])==raw(snapshot()),"state or error mismatch")
            previous = current
        require(cursor==n and next(expected,None) is None and raw(manifest["terminal"])==raw(snapshot()),
                "incomplete action")
        proof_hash = expanded(header,columns)
        require(proof_hash==manifest["proof_sha256"],"expanded proof identity")
    return dict(verified=True,coordinates=n,blocks=count,work=total,request_sha256=qid,
                max_radius=str(Fraction(largest,UNIT*KERNEL)),sum_radius=str(Fraction(accumulated,UNIT*KERNEL)),
                proof_sha256=proof_hash,source_work=source_work,action_work=action,positivity="unresolved",
                bytes=total_bytes,**stats)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question",type=Path)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--max-work",type=int,required=True)
    args = parser.parse_args()
    print(raw(verify(read(args.question),args.directory,args.max_work,True)).decode(),end="")


if __name__=="__main__":
    main()
