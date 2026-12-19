"""Weekly check that the public SHAB API still answers with the shape this package reads."""
from swiss_shab_signals import ShabClient

c = ShabClient()
rows = c.signals("new", max_results=3)
assert rows and all(r.company and r.town and r.canton and r.url for r in rows), "SHAB shape changed"
assert c.count("new", None, None, None) > 0
print("ok", len(rows))
