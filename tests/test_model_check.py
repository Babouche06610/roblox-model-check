import contextlib
import io
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import model_check as m  # noqa: E402


def titles(source):
    return [(level, title) for level, _, title, _, _ in m.check(source)]


def run(*arguments):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = m.main([str(a) for a in arguments])
    return code, out.getvalue()


HONEST = r'''
-- require(123456) loadstring() getfenv(): only a comment
--[[ require(123456)
loadstring("x") ]]
local Signal = require(script.Parent.Signal)
local Other = require("./Other")
print("use loadstring and require(123) carefully", 'it\'s "fine"', `{Signal} getfenv`)
local text = [==[ require(99) ]] still text ]==]
local data = store:GetAsync(key)
local letter = string.char(65)
local color = "\27[0m"
local t = {
                                        deep = { indentation = true },
}
'''


class Test(unittest.TestCase):
    def test_honest_code_is_left_alone(self):
        self.assertEqual(titles(HONEST), [])

    def test_dangers(self):
        for source, title in {
            "require(1234567890)": "Loads code from somebody else",
            "require  ( 0xDEADBEEF )": "Loads code from somebody else",
            "local r = require r(1) require(12_345):Fire()": "Loads code from somebody else",
            "loadstring(code)()": "Runs a text as code",
            "getfenv()['req' .. 'uire'](1)": "Plays with the environment",
            "string.char(114, 101, 113, 117, 105, 114, 101, 33)": "Builds code from pieces",
            r'local s = "\114\101\113\117\105\114\101\33"': "Hides a text",
            r'local s = "\x72\x65\x71\x75\x69\x72\x65\x21"': "Hides a text",
            "local a = 1" + " " * 120 + "evil()": "Code pushed out of the screen",
            "a()\n" + " " * 200 + "evil()\nb()": "Code pushed out of the screen",
        }.items():
            self.assertIn((m.HIGH, title), titles(source), source)

    def test_things_to_look_at(self):
        for source, title in {
            "HttpService:PostAsync(url, data)": "Talks to the internet",
            'HttpService:GetAsync("https://x.example")': "Talks to the internet",
            "InsertService:LoadAsset(id)": "Loads a model while the game runs",
            "TeleportService:TeleportAsync(1, players)": "Sends players to another game",
            "MarketplaceService:PromptProductPurchase(player, 1)": "Asks players to pay",
            "script:Clone().Parent = part": "Copies scripts elsewhere",
            'local u = "https://discord.com/api/webhooks/1/a"': "Contains a Discord webhook",
            "local x = " + "a+" * 1000 + "1": "Unreadable line",
            'local x = "' + "QUJD" * 120 + '"': "Contains a very long text without spaces",
        }.items():
            self.assertIn((m.LOOK, title), titles(source), source)
            self.assertNotIn(m.HIGH, [level for level, _ in titles(source)], source)

    def test_no_false_alarm(self):
        for source in ("--[[" + "a" * 200 + "]] go()", 'local a = "' + "\\226\\152\\131" * 6 + '"', "a() --" + " " * 200 + "end of the comment"):
            self.assertEqual(titles(source), [], source)

    def test_shows_what_is_hidden(self):
        found = m.check("go()" + " " * 300 + "require(1)")
        self.assertEqual(found[0][4], "go() [300 spaces] require(1)")
        self.assertIn("It says: 'require!'", m.check(r'x("\114\101\113\117\105\114\101\33")')[0][3])

    def test_line_numbers(self):
        self.assertEqual([f[1] for f in m.check("a\n--[[\n\n]]\nrequire(5)\n\nloadstring(x)")], [5, 7])

    def test_unfinished_code(self):
        for source in ('"abc', "[[abc", "--[[abc", "`a", "'\\", ""):
            self.assertEqual(m.check(source), [])

    def test_model(self):
        code, text = run(ROOT / "examples/free-tree.rbxmx")
        self.assertEqual(code, 1)
        self.assertIn("Free Tree.Leaves.Wind", text)
        self.assertIn("line 2: Loads code from somebody else", text)
        self.assertIn("line 2: Code pushed out of the screen", text)
        self.assertIn("1 script read: 2 dangerous", text)

    def test_files(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = pathlib.Path(folder)
            self.assertIn("No script here", run(folder)[1])
            (folder / "ok.luau").write_text(HONEST, encoding="utf-8")
            self.assertEqual(run(folder)[0], 0)
            (folder / "place.rbxl").write_bytes(b"<roblox!\x89\xff\r\n")
            code, text = run(folder)
            self.assertEqual(code, 1)
            self.assertIn("binary format", text)
            self.assertNotIn("Nothing dangerous", text)
            (folder / "place.rbxl").write_bytes(b'<!DOCTYPE x [<!ENTITY a "b">]><roblox/>')
            self.assertIn("not a normal Roblox file", run(folder)[1])
            (folder / "place.rbxl").write_bytes(b"<roblox>")
            self.assertIn("can't be read", run(folder)[1])
        self.assertEqual(run(folder / "nothing")[0], 2)


if __name__ == "__main__":
    unittest.main()
