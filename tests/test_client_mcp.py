import io
import json

import pytest

from swiss_shab_signals import ShabClient, ShabError
from swiss_shab_signals.mcp_server import serve


def item(num, title, canton="ZH", sub="HR01", date="2026-12-18T00:00:00.000Z"):
    return {"meta": {"id": "id-" + num, "publicationNumber": num, "publicationDate": date, "subRubric": sub,
                     "cantons": [canton], "title": {"de": title}}}


PAGE = {"total": 4, "content": [
    item("HR01-1", "Neueintragung Alnea GmbH, Horgen"),
    item("HR01-2", "Neueintragung Pilates4all Kathrin Kummer, Lindau"),
    item("HR01-3", "Neueintragung ISFA Partners AG, Wallisellen"),
    item("HR01-4", "Neueintragung Domus Incolis SNC, Genève", "GE"),
]}


def fake(urls):
    def get(url):
        urls.append(url)
        return PAGE
    return get


def test_signals_filter_and_query():
    urls = []
    s = ShabClient(fake(urls)).signals("new", canton="zh", date_from="2026-12-01", max_results=10)
    assert [x.company for x in s] == ["Alnea GmbH", "ISFA Partners AG"]
    assert s[0].url.endswith("/detail/id-HR01-1") and s[0].canton == "ZH" and s[0].date == "2026-12-18"
    q = urls[0]
    assert "subRubrics=HR01" in q and "cantons=ZH" in q and "publicationDate.start=2026-12-01" in q


def test_max_results_and_paging_stop():
    urls = []
    assert len(ShabClient(fake(urls)).signals("deleted", max_results=1)) == 1
    assert len(urls) == 1


def test_bad_arguments():
    c = ShabClient(fake([]))
    with pytest.raises(ShabError):
        c.signals("new", canton="XX")
    with pytest.raises(ShabError):
        c.signals("bogus")
    with pytest.raises(ShabError):
        c.signals("new", date_from="18.12.2026")
    with pytest.raises(ShabError):
        c.summary("", "2026-12-31")


def test_summary_is_names_free():
    r = ShabClient(lambda u: {"total": 7, "content": [item("x", "Neueintragung Secret AG, Bern")]}).summary(
        "2026-12-01", "2026-12-07", by_canton=True)
    assert r["totals"] == {"new": 7, "changed": 7, "deleted": 7}
    assert len(r["by_canton"]) == 26
    assert "Secret" not in json.dumps(r)


def run(lines):
    out = io.StringIO()
    serve(ShabClient(lambda u: PAGE), io.StringIO("\n".join(json.dumps(m) for m in lines) + "\n"), out)
    return [json.loads(x) for x in out.getvalue().splitlines()]


def call(i, name, args):
    return {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": name, "arguments": args}}


def test_handshake_tools_and_calls():
    r = run([
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        call(3, "list_swiss_company_signals", {"kind": "new", "max_results": 5}),
        call(4, "list_swiss_company_signals", {"canton": "XX"}),
        call(5, "swiss_signal_counts", {"date_from": "", "date_to": ""}),
        call(6, "nope", {}),
    ])
    assert r[0]["result"]["serverInfo"]["name"] == "swiss-shab-signals"
    assert [t["name"] for t in r[1]["result"]["tools"]] == ["list_swiss_company_signals", "swiss_signal_counts"]
    rows = json.loads(r[2]["result"]["content"][0]["text"])
    assert [x["company"] for x in rows] == ["Alnea GmbH", "ISFA Partners AG"]
    assert r[3]["result"]["isError"] is True and r[4]["result"]["isError"] is True
    assert r[5]["error"]["code"] == -32602
