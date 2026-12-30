"""Bench-only local stdio server. No RE2 code or protocol extensions."""
import sys
from mcp.server.fastmcp import FastMCP
from panel import common, lag, shift, canonical

server = FastMCP("comparison-only",log_level="ERROR")
PEERS = {"B07":shift, "B11":lag, "C06":common}


def validate(name, question, proof=None):
    if name not in PEERS or len(canonical([question,proof])) > 32768:
        raise ValueError("outside comparison panel")
    return PEERS[name]


if "--review-only" not in sys.argv:
    @server.tool(structured_output=True)
    def peer_solve(workflow:str, question:dict) -> dict[str, object]:
        """Construct evidence for one comparison question."""
        peer = validate(workflow,question)
        return {"proof":peer.produce(question)}


@server.tool(structured_output=True)
def peer_check(workflow:str, question:dict, proof:dict) -> dict[str, object]:
    """Recompute the finite claim against the separately retained question."""
    peer = validate(workflow,question,proof)
    try:
        return {"accepted":True, "review":peer.review(question,proof)}
    except ValueError:
        return {"accepted":False, "cause":"rejected_evidence"}


if __name__=="__main__":
    server.run(transport="stdio")
