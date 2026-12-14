import unittest

from ppdb import appstore


class AppStoreParseTest(unittest.TestCase):
    def test_ids_details_and_match(self):
        html = ('<a href="/store/apps/details?id=com.a.b">A</a><a href="/store/apps/details?id=com.c.d">C</a>'
                '<a href="/store/apps/details?id=com.a.b">A</a>')
        self.assertEqual(appstore.app_ids(html), ["com.a.b", "com.c.d"])
        det = ('<a href="/store/apps/dev?id=1">에스케이플래닛 주식회사</a>'
               '<a href="https://www.google.com/url?q=https://www.example.test/privacy&sa=D">개인정보처리방침</a>'
               '<a href="https://policies.google.com/privacy">개인정보처리방침</a><a href="https://www.example.test">웹사이트</a>')
        got = appstore.app_details(det, "https://play.google.com/store/apps/details?id=com.a.b")
        self.assertEqual(got, {"developer": "에스케이플래닛 주식회사", "policy_url": "https://www.example.test/privacy",
                               "website": "https://www.example.test"})
        self.assertTrue(appstore.name_matches("SK플래닛", "에스케이플래닛 주식회사"))
        self.assertFalse(appstore.name_matches("가상상사", "다른회사"))


if __name__ == "__main__":
    unittest.main()
