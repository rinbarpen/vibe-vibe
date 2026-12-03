"""Dependency-free funnel tests and optional real-browser starter checks."""
from __future__ import annotations

from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from threading import Thread
import unittest

ROOT = Path(__file__).resolve().parents[1] / "manifests/vibe-coding"
TEMPLATE = ROOT / "templates/product-ui"
SCRIPT = ROOT / "scripts/product_discovery.py"
SPEC = importlib.util.spec_from_file_location("product_discovery", SCRIPT)
FUNNEL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FUNNEL)
STORAGE_KEY = "vibe-product-ui-decisions-v1"


class FunnelTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((TEMPLATE / "behavior.example.json").read_text(encoding="utf-8"))

    def test_simulation_and_per_group_regression(self):
        report = FUNNEL.analyze(self.data)
        first, repeat = report["groups"]
        self.assertEqual(first["candidate"]["losses"], [7, 7])
        self.assertEqual(first["evidence"], "SIMULATED")
        self.assertEqual(first["delta_percentage_points"], 7)
        self.assertEqual(repeat["target"], "PASS")
        self.assertEqual(repeat["non_regression"], "FAIL")
        self.assertFalse(report["accepted"])

    def test_observed_and_exact_non_regression_boundary(self):
        for group in self.data["groups"]:
            group["baseline"]["kind"] = "observed"
            group["candidate"]["kind"] = "observed"
        self.data["groups"][1]["max_drop_bps"] = 400
        self.assertTrue(FUNNEL.analyze(self.data)["accepted"])
        self.data["groups"][1]["max_drop_bps"] = 399
        self.assertFalse(FUNNEL.analyze(self.data)["accepted"])

    def test_suppress_small_samples(self):
        self.data["groups"][0]["candidate"]["counts"] = [0, 0, 0]
        group = FUNNEL.analyze(self.data)["groups"][0]
        self.assertNotIn("counts", group["candidate"])
        self.assertNotIn("delta_percentage_points", group)
        self.assertEqual(group["target"], "NOT_RUN")
        self.assertEqual(group["evidence"], "INSUFFICIENT")

    def test_new_task_requires_a_reason_instead_of_a_baseline(self):
        group = self.data["groups"][0]
        group["baseline"] = None
        group["candidate"]["kind"] = "observed"
        with self.assertRaisesRegex(ValueError, "baseline_reason"):
            FUNNEL.analyze(self.data)
        group["baseline_reason"] = "new task"
        report = FUNNEL.analyze(self.data)["groups"][0]
        self.assertEqual(report["non_regression"], "N/A")
        self.assertTrue(report["accepted"])

    def test_invalid_non_monotonic_and_boolean_counts(self):
        for counts in ([10, 12, 4], [10, 9, True]):
            with self.subTest(counts=counts), self.assertRaisesRegex(ValueError, r"candidate\.counts"):
                self.data["groups"][0]["candidate"]["counts"] = counts
                FUNNEL.analyze(self.data)

    def test_cli_status_separates_report_gate_and_invalid_input(self):
        command = [sys.executable, str(SCRIPT), str(TEMPLATE / "behavior.example.json")]
        report = subprocess.run(command, capture_output=True, check=True)
        self.assertFalse(json.loads(report.stdout)["accepted"])
        self.assertEqual(subprocess.run([*command, "--require-pass"], capture_output=True).returncode, 1)
        invalid = subprocess.run(
            [sys.executable, str(SCRIPT), str(TEMPLATE / "DESIGN.md")], capture_output=True
        )
        self.assertEqual(invalid.returncode, 2)
        self.assertIn(b"Invalid funnel input:", invalid.stderr)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@contextmanager
def serve_template():
    handler = partial(QuietHandler, directory=str(TEMPLATE))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            raise unittest.SkipTest("Playwright not installed") from None
        cls.expect = staticmethod(expect)
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        browser_path = Path(playwright.chromium.executable_path)
        if not browser_path.is_file():
            raise unittest.SkipTest("Local Playwright Chromium browser not found")
        cls.browser = playwright.chromium.launch()
        cls.addClassCleanup(cls.browser.close)
        context = serve_template()
        cls.url = context.__enter__()
        cls.addClassCleanup(context.__exit__, None, None, None)

    def page(self, width=1200):
        context = self.browser.new_context(viewport={"width": width, "height": 780})
        self.addCleanup(context.close)
        return context.new_page()

    def decisions(self, page):
        return page.evaluate("(key) => JSON.parse(localStorage.getItem(key) ?? '[]')", STORAGE_KEY)

    def test_keyboard_cancel_then_revise_and_reload(self):
        page = self.page(375)
        page.goto(self.url)
        self.expect(page.locator("#queue-summary")).to_have_text("2 项等待决定")
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth === innerWidth"))
        self.assertTrue(page.evaluate("getComputedStyle(document.querySelector('.workspace')).gridTemplateColumns.split(' ').length === 1"))
        approve = page.get_by_role("button", name="同意提案")
        approve.focus()
        page.keyboard.press("Enter")
        self.expect(page.get_by_role("dialog", name="同意提案")).to_be_visible()
        self.expect(page.get_by_role("button", name="取消")).to_be_focused()
        page.keyboard.press("Escape")
        self.expect(approve).to_be_focused()
        self.assertEqual(self.decisions(page), [])

        page.get_by_role("button", name="请求调整").click()
        page.get_by_role("button", name="记录决定").click()
        self.expect(page.get_by_role("alert")).to_have_text("请说明需要调整的内容。")
        note = page.get_by_role("textbox", name="需要调整的内容（必填）")
        self.expect(note).to_be_focused()
        note.fill("补上保存失败的键盘验证")
        page.get_by_role("button", name="记录决定").click()
        self.expect(page.locator("#review-status")).to_have_text("待调整")
        self.expect(page.locator("#review")).to_be_focused()
        page.reload()
        self.expect(page.locator("#decision-result")).to_contain_text("补上保存失败的键盘验证")
        self.assertEqual(self.decisions(page), [
            {"id": "UI-24", "revision": "r2", "action": "revise", "note": "补上保存失败的键盘验证"}
        ])

        page.get_by_role("button", name="调整任务列表的默认排序", exact=False).click()
        self.expect(page.locator("#review-status")).to_have_text("等待决定")
        self.expect(page.get_by_role("button", name="同意提案")).to_be_visible()
        page.get_by_role("button", name="恢复详情页的返回入口", exact=False).click()
        self.expect(page.locator("#review-status")).to_have_text("已归档")
        self.expect(page.get_by_role("button", name="同意提案")).to_be_hidden()

    def test_existing_decision_prevents_second_dialog_from_committing(self):
        page = self.page()
        page.goto(self.url)
        page.get_by_role("button", name="同意提案").click()

        other = page.context.new_page()
        other.goto(self.url)
        other.get_by_role("button", name="同意提案").click()
        other.get_by_role("button", name="记录决定").click()
        self.expect(other.locator("#review-status")).to_have_text("已同意")
        self.expect(page.locator("#review-status")).to_have_text("已同意")
        page.get_by_role("button", name="记录决定").click()
        self.expect(page.get_by_role("alert")).to_contain_text("提案已变化")
        page.get_by_role("button", name="取消").click()
        self.assertEqual(len(self.decisions(page)), 1)

    def test_storage_failure_preserves_draft_and_does_not_show_success(self):
        page = self.page()
        page.add_init_script("Storage.prototype.setItem = () => { throw new Error('fixture'); };")
        page.goto(self.url)
        page.get_by_role("button", name="请求调整").click()
        note = page.get_by_role("textbox")
        note.fill("需保留")
        page.get_by_role("button", name="记录决定").click()
        self.expect(page.get_by_role("alert")).to_contain_text("记录未保存")
        self.expect(note).to_have_value("需保留")
        self.expect(page.locator("#review-status")).to_have_text("等待决定")
        self.assertEqual(self.decisions(page), [])


if __name__ == "__main__":
    unittest.main()
