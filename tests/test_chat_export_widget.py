import json
import unittest
from html.parser import HTMLParser
from tools.chat_export import ROOT, INTRO, TASK
from tools.chat_export_widget import render_widget, script, NAV
from tools.build_site import render
from tools.install_pack import load_packs

class SkillInputs(HTMLParser):
    def __init__(self):
        super().__init__();self.names=[];self.ids=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:self.ids.append(attrs['id'])
        if 'data-chat-skill' in attrs:self.names.append(attrs['value'])

class WidgetTests(unittest.TestCase):
    def test_widget_has_all_skills(self):
        entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
        p=SkillInputs();p.feed(render_widget(entries,load_packs()))
        self.assertEqual(p.names,sorted(row['name'] for row in entries))
        self.assertEqual(len(p.ids),len(set(p.ids)))

    def test_search_metadata_and_controls(self):
        entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
        s=render_widget(entries,load_packs())
        self.assertEqual(s.count('data-chat-search='),len(entries))
        self.assertIn('id="chat-search"',s)
        self.assertIn('id="chat-selection-count"',s)
        self.assertIn('id="chat-no-results" hidden',s)

    def test_search_metadata_escapes_quotes_and_markup(self):
        row={'name':'demo','title':'"<tag>"','title_ru':'Тест','summary_ru':'&', 'keywords':['<x>']}
        s=render_widget([row],[])
        self.assertIn('&quot;&lt;tag&gt;&quot;',s)
        self.assertIn('&lt;x&gt;',s)
        self.assertNotIn('<tag>',s)

    def test_data_script_escapes_html(self):
        s=script([{'name':'</script><script>','skills':['x&y']}])
        self.assertNotIn('</script>',s);self.assertIn('\\u003c/script\\u003e',s)
        self.assertIn('\\u0026',s)

    def test_generated_document_integrates_widget(self):
        s=render(ROOT);self.assertIn(NAV,s)
        self.assertIn('id="chat-panel" hidden',s)
        for lang in INTRO:
            self.assertIn(INTRO[lang],s)
        self.assertIn("Array.from(result).length",s)
        self.assertNotIn('fetch(',script(load_packs()))

if __name__=='__main__':unittest.main()
