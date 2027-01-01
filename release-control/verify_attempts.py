"""Compare hosted evidence without invoking the publisher or creating a tag."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path('verification').resolve()))
import publish_crates as p

root = Path(__file__).parent
config = json.loads((root/'technical-attempts.json').read_bytes())
pins = json.loads((root/'candidate.json').read_bytes())
host = json.loads(Path(sys.argv[1]).read_bytes())
out = Path(sys.argv[2])
sha, tree = pins['commit'], pins['tree']
args = SimpleNamespace(candidate=sha, evidence=out/'evidence',
                       **{k.removesuffix('_run'):v for k,v in config.items() if k not in ('candidate','release_approved')})
p.require(sha == config['candidate'] == p.capture('git','rev-parse','HEAD') and
          tree == p.capture('git','rev-parse','HEAD^{tree}'), 'candidate identity')
p.require(config['release_approved'] is False, 'unexpected authorization')
staging = p.provider_run(args.staging, args.staging_attempt, 'profile-packages.yml')
qualification = p.provider_run(args.qualification, args.qualification_attempt, 'production-qualification.yml')
integration = p.provider_run(args.integration, args.integration_attempt, 'research-integration.yml')
for run, event in [(staging,'push'),(qualification,'workflow_dispatch'),(integration,'workflow_dispatch')]:
    p.require(run['head_sha'] == sha and run['event'] == event,'wrong attempt')
bundle = args.evidence/'packages'
p.download_evidence(staging, f'optional-profile-summary-{sha}-{args.staging}-{args.staging_attempt}',
                    bundle, {'alpha14-dry-run.json', 'profile-package-summary.json',
                             'profile-package-footprints.json', *(f'{name}-{p.VERSION}.crate' for name in p.PACKAGES)},
                    {'Validate candidate release manifest', 'Compare staged archives across hosts',
                     *(f'Staged profiles ({system})' for system in p.HOSTS)})
p.download_evidence(integration, f'research-integration-{sha}-{args.integration}-{args.integration_attempt}',
                    args.evidence/'integration', {'integration.json'}, {'Verify staged research candidate'})
report = p.rehearse(bundle,sha,args.staging,args.staging_attempt)
p.require(json.loads((bundle/'alpha14-dry-run.json').read_bytes()) == report,'dry run discrepancy')
rows = p.archives(args.evidence)
core = rows[p.CORE]
p.require(host['provider_integrity'] == 'FINAL_AND_HOST_ARTIFACT_DIGESTS_VERIFIED'
          and host['candidate_commit'] == sha and host['candidate_tree'] == tree
          and host['provider_run']['run_id'] == int(args.qualification)
          and host['raw_compiler_rechecked'] is True
          and host['package_sha256'] == core['sha256']
          and host['package_size_bytes'] == core['bytes'],'qualified core differs')
p.verify_integration(args,tree,rows)
summary = dict(candidate=sha,tree=tree,attempts=config,independent_e6='PENDING',
               crates={k:rows[k]['sha256'] for k in sorted(rows)})
(out/'technical-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
