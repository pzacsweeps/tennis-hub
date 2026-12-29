"""By hand: the next matches with prices, as the site would read them."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import get, safe; from books import unibet, bovada
for f in (unibet, bovada):
    for r in f(get, safe): print(json.dumps(r))
