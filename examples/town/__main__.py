import json
from .app import simulate
print(json.dumps(simulate(), ensure_ascii=False, sort_keys=True))
