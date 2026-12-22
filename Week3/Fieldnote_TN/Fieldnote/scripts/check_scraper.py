"""Exercise the real Playwright parser against local HTML, with no network or database."""
from argparse import Namespace
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch,MagicMock
import os
from playwright.sync_api import BrowserType,Route
from scripts import refresh
from src.core import FIXTURE,read,validate,CFG

raw=read(FIXTURE.with_name("raw.json"))
pages={r["source_url"]:"<table>"+''.join("<tr><td>"+escape(k)+":</td><td>"+escape(v or '')+"</td></tr>" for k,v in r.items() if k!="source_url")+"</table>" for r in raw}
listing=CFG["start"][0]
second=listing+"&page=2"
def links(rows):
    return ''.join(f'<a href="{r["source_url"]}">details</a>' for r in rows)
pages[listing]=links(raw[:26])+f'<a rel="next" href="{second}">next</a>'
pages[second]=links(raw[25:])+f'<a rel="next" href="{listing}">cycle</a>'
launch=BrowserType.launch
def local(self,**kwargs):
    return launch(self,executable_path=os.getenv("CHROME_BIN"),**kwargs)
def fetch(self,**kwargs):
    mock=MagicMock(status=200)
    mock.html=pages[self.request.url]
    return mock
fulfill=Route.fulfill
def serve(self,response=None,**kwargs):
    return fulfill(self,status=200,content_type="text/html; charset=utf-8",body=response.html)

with TemporaryDirectory() as tmp,patch.object(refresh,'STAGE',Path(tmp)),patch.object(BrowserType,'launch',local),patch.object(Route,'fetch',fetch),patch.object(Route,'fulfill',serve),patch('requests.get',return_value=MagicMock(status_code=404)),patch('scripts.refresh.time.sleep'):
    result=refresh.scrape(Namespace(rotate=False,headed=False,inspect=False,resume=False,retry_failed=False))
    for r in result:r.pop("fetched_at")
    assert result==validate(read(FIXTURE)), "Mismatch with saved clean data"
    print('PASS: two listing pages, pagination loop, duplicate link and all 53 saved records')
