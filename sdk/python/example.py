import sys
from idemify import Registry
r = Registry.load(sys.argv[1])
d = r.definition("file", "google.com", "item")
print(d.identify({"file_id": "abc"}))
