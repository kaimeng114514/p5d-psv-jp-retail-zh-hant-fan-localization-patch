import io,sys
sys.path.insert(0,r"C:\dev\tmp")
import importlib.util
spec=importlib.util.spec_from_file_location("b",r"C:\dev\tmp\build_batch4_items.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
inv=m.build_inverse()
for ch in ("假","髪","髮","着","装","裝","舞","台","禮","服","套"):
    print(ch, ch in inv)
