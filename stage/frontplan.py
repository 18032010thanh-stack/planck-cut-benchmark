# Same Blender camera & time, one clean exposure per held camera group.
held={1:[(1,11,7)],2:[(12,35,24)],3:[(36,38,36),(39,39,39),(40,40,40),(41,41,41),(42,53,43)],4:[(54,68,60)],5:[(69,70,69),*[(i,i,i) for i in range(71,78)],(78,85,79)],6:[(86,117,100)],8:[(141,180,175),*[(i,i,i) for i in range(181,185)]],9:[*[(i,i,i) for i in range(185,194)],(194,199,194)]}
base={f:z for entries in held.values() for a,b,z in entries for f in range(a,b+1)}
need=[39,41,71,73,74,76,77,186,187,189,190,192,193]
