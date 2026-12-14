"""Editorial feed staging tests, without live requests or price data."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from supermarket_news import EDITIONS, FEED, stage_news

ITEM = {
    'id':'national-one','slug':'national-one','scope':'national','cities':[],'kind':'recall',
    'published':'2026-12-11','title':'<עדכון ארצי>','summary':'עדכון ארצי מאומת','body':['תוכן מאומת'],
    'source':'https://example.com/national','sourceName':'מקור רשמי',
}
SHELL = ('<!doctype html><html><head></head><body><nav class="super-category-track">'
         '<a href="deals/" data-super-category="deals">מבצעים</a></nav>'
         '<section id="dealsBlock"></section></body></html>')


def verify_news():
    with TemporaryDirectory() as tmp:
        root=Path(tmp)/'src'
        out=Path(tmp)/'out'
        feed=root/FEED
        feed.parent.mkdir(parents=True)
        local=dict(ITEM,id='local-one',slug='local-one',scope='local',cities=['ASHDOD'],
                   title='עדכון מקומי ייחודי',source='https://example.com/local')
        feed.write_text(json.dumps({'version':1,'items':[ITEM,local]}))
        for city in EDITIONS:
            site=out/('SUPER.'+city)
            site.mkdir(parents=True)
            (site/'index.html').write_text(SHELL)
        stage_news(root,out)
        for city in EDITIONS:
            site=out/('SUPER.'+city)
            home=(site/'index.html').read_text()
            news=(site/'news/index.html').read_text()
            if city == 'TLV':
                assert 'השוואת המחירים מושהית' in home
                assert 'http-equiv="refresh"' not in home
                assert '/supermarket-news/national-one/' in home
                assert 'href="/SUPER.TLV/"' in news
                assert 'https://tlvnet.com/super/' not in news
                assert '/supermarket-news/national-one/' in news
                continue
            assert home.count('data-super-category="news"')==1
            assert home.count('id="super-news-title"')==1
            assert home.count('לכל חדשות הסופרים')==1 and 'sn-lead' in home
            assert '/supermarket-news/national-one/' in home and '/supermarket-news/national-one/' in news
            assert ('/supermarket-news/local-one/' in news)==(city=='ASHDOD')
            assert '<עדכון ארצי>' not in home+news
        story=out/'supermarket-news/national-one/index.html'
        assert story.is_file() and 'תוכן מאומת' in story.read_text()
        assert len(list(out.glob('**/national-one/index.html')))==1
        feed.write_text(json.dumps({'version':1,'items':[ITEM,ITEM]}))
        try:stage_news(root,out)
        except ValueError as e:assert 'Duplicate' in str(e)
        else:raise AssertionError('Duplicate canonical story was not rejected')


if __name__=='__main__':
    verify_news()
    print('PASS: seven central editions with TLV stale-price protection, no duplicated article, city routing, safe markup and invalid-feed rejection')
