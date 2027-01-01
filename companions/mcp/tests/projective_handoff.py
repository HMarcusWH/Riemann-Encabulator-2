"""Issue 84, installed stdio handoff to a separate process with no native producer."""
from contextlib import asynccontextmanager
from copy import deepcopy
from fractions import Fraction
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@asynccontextmanager
async def server(produce):
    env = {k:v for k,v in os.environ.items() if not k.startswith("ENCABULATOR_")}
    if produce:
        env["ENCABULATOR_NATIVE"] = str(Path(os.environ["ENCABULATOR_NATIVE"]).resolve(strict=True))
    with tempfile.TemporaryDirectory() as work:
        cmd = StdioServerParameters(command=sys.executable, cwd=work, env=env,
                                    args=["-IB","-m","encabulator_mcp","--profile","linear"])
        async with stdio_client(cmd) as streams, ClientSession(*streams, 90.0) as session:
            await session.initialize()
            yield session


class Handoff(unittest.IsolatedAsyncioTestCase):
    async def call(self,session,tool,arguments):
        result = await session.call_tool(tool,arguments)
        self.assertFalse(result.is_error,str(result.content)[:450])
        self.assertEqual(json.loads(result.content[0].text), result.structured_content)
        return result.structured_content

    async def test_projective_minima(self):
        cases = {"81:w1":5, "81:w2":5, "81:z":5, "81:projection":5, "64:z":4, "64:crossing":5}
        archive = []
        async with server(True) as producer:
            index = await self.call(producer,"engine_status",{"guide":"start"})
            self.assertEqual(set(index["projective"]["guides"]),{"projective:"+k for k in cases})
            for label, cost in cases.items():
                guide = await self.call(producer,"engine_status",{"guide":"projective:"+label})
                self.assertEqual(guide["tool"],"linear_affine_support")
                args = guide["arguments"]
                solution = await self.call(producer,guide["tool"],args)
                cont = solution["continuation"]
                self.assertEqual(cont["status"],"optimal",label)
                replay = cont["replay"]
                self.assertEqual((replay["lower_bound"],replay["upper_bound"]),(cost,cost),label)
                x = {j:Fraction(t) for j,t in replay["solution"]}
                self.assertEqual(len(x),cost)
                y = [Fraction(0)]*args["matrix"]["rows"]
                for i,j,t in args["matrix"]["entries"]:
                    y[i] += x.get(j,0)*Fraction(t)
                self.assertEqual(y,list(map(Fraction,args["rhs"])))
                evidence = cont["evidence"]
                self.assertEqual(evidence["exclusion"]["kind"],"affine_exclusion")
                review = dict(matrix=args["matrix"], rhs=args["rhs"],
                              certificate=solution["certificate"], continuation=evidence)
                archive.append((label,review,replay))
                print(label,solution["objective"],"->",cost,flush=True)
        async with server(False) as reviewer:
            for label,review,expected in archive:
                result = await self.call(reviewer,"linear_check",review)
                self.assertEqual(result["checker"],"python")
                self.assertEqual(result["continuation"]["replay"],expected,label)
            # Forged level counts, a mutated hit and an attempt to attach another target.
            for field in ("level","weight","target"):
                forged = deepcopy(archive[0][1])
                evidence = forged["continuation"]
                if field=="level":
                    evidence["exclusion"]["certificate"]["levels"][-1]["visits"] += 1
                elif field=="weight":
                    evidence["hit"][0][1] = "0"
                else:
                    forged["rhs"] = archive[1][1]["rhs"]
                result = await reviewer.call_tool("linear_check",forged)
                self.assertTrue(result.is_error, field)


if __name__ == "__main__":
    unittest.main()
