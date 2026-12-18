"""Compare the exact via-centre and connected-pair sets after each erosion."""
import runpy
import sys
import pcbnew as k
compare=runpy.run_path("supply_reader.py")["compare"]
old,new=[k.LoadBoard(name) for name in sys.argv[1:]]
print("erosion_um","old_sites","new_sites","lost_sites","added_sites","old_pairs","new_pairs","lost_pairs","added_pairs",sep="\t")
for a,b in zip(compare(old),compare(new)):
    assert a[0]==b[0]
    sites,pairs=a[3:]
    post,connected=b[3:]
    if sites-post: print(a[0],sorted(sites-post),file=sys.stderr)
    print(a[0],len(sites),len(post),len(sites-post),len(post-sites),len(pairs),len(connected),len(pairs-connected),len(connected-pairs),sep="\t")
