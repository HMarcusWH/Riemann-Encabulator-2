import subprocess,sys,json,resource
v=json.loads(subprocess.check_output(sys.argv[1:],text=True))
print(json.dumps(v+[resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss]))
