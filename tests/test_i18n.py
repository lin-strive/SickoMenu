import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import sync_translations as sync
from extract_strings import scan, write
from validate_translations import valid, check, read


class TranslationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root/'gui'/'menu.cpp'
        self.src.parent.mkdir()
        self.d = self.root/'locales'
        self.zh = self.d/'zh-CN.json'
        self.src.write_text('ImGui::Text("Settings");\nImGui::Button("Cancel##x");\n',encoding='utf8')

    def files(self):
        return {p:p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    @patch('sync_translations.request')
    def test_release(self, api):
        sync.sync(self.root, mark=True)
        write(self.zh, {'Settings':'人工设置', 'Cancel##x':'取消##x'})
        self.src.write_text(self.src.read_text('utf8').replace('Cancel##x','Back##x')+
                            'ImGui::Text("Count: %d", n);\n',encoding='utf8')
        before = self.files()
        sync.sync(self.root,ai=True,dry=True,mark=True)
        self.assertEqual(before,self.files())
        api.assert_not_called()
        api.return_value = {'Back##x':'返回##x', 'Count: %d':'数量：%d'}
        sync.sync(self.root,ai=True,mark=True)
        api.assert_called_once_with(['Back##x','Count: %d'])
        self.assertIn('i18n::Tr("Count: %d")',self.src.read_text('utf8'))
        self.assertIn('疑似改写 1',(self.root/'i18n-report.md').read_text('utf8'))
        self.assertEqual(read(self.d/'obsolete.json'),{'Cancel##x':'取消##x'})
        self.assertEqual(read(self.zh)['Settings'],'人工设置')
        check(self.root,True)
        sync.sync(self.root,ai=True,mark=True)
        snapshot = self.files()
        sync.sync(self.root,ai=True,mark=True)
        self.assertEqual(snapshot,self.files())
        self.src.write_text(self.src.read_text('utf8').replace('Back##x','Cancel##x'),encoding='utf8')
        sync.sync(self.root,ai=True)
        self.assertEqual(read(self.zh)['Cancel##x'],'取消##x')
        self.assertEqual(api.call_count,1)

    @patch('sync_translations.time.sleep')
    @patch('sync_translations.request')
    def test_retry_and_resume(self, api, sleep):
        api.side_effect = [{'Cancel##x':'取消##x'}, TimeoutError, TimeoutError, TimeoutError]
        with self.assertRaises(RuntimeError):
            sync.sync(self.root, ai=True, size=1, mark=True)
        self.assertEqual(sleep.call_count,2)
        api.reset_mock(side_effect=True)
        api.return_value = {'Settings':'设置'}
        sync.sync(self.root, ai=True, size=1)
        api.assert_called_once_with(['Settings'])
        check(self.root,True)

    def test_filter_and_fallback(self):
        self.src.write_text(r'''// ImGui::Text("Ignore");
        /* ImGui::Button("no"); */
        JSON_TRYGET("Save", x); OpenLink("https://example.org"); Send("Packet");
        ImGui::Text("C:\\example.txt"); ImGui::Button("##id");
        ImGui::TextColored(ImVec4(1,1,1,1),
            "Say \"Hi\"\n%d", n);
        ToggleButton("Visible", &x);''',encoding='utf8')
        self.assertEqual(set(scan(self.root)),{'Say "Hi"\n%d','Visible'})
        with patch.dict(os.environ,{},clear=True):
            sync.sync(self.root)
            check(self.root)
            with self.assertRaises(ValueError):
                check(self.root,True)

    def test_tokens(self):
        key='Time %02d / %s %% {name}\n"X"\\##id'
        self.assertTrue(valid(key,key.replace('Time','时间')))
        for token in ['%02d','%s','%%','{name}','\n','"','\\','##id']:
            self.assertFalse(valid(key,key.replace(token,'')))
        self.assertFalse(valid('Settings','设置%n'))
        self.assertFalse(valid('Settings','设置\0'))
        self.assertFalse(valid('Settings','设置###x'))

    def test_duplicate(self):
        self.zh.parent.mkdir()
        self.zh.write_text('{"a":"b","a":"c"}',encoding='utf8')
        with self.assertRaises(ValueError):
            read(self.zh)


if __name__ == '__main__':
    unittest.main()
