import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import select  # noqa: E402

D = "acme-robotics.test"
NOW = "2026-03-01T09:00:00+00:00"


def page(url, body, kind=None, published=None, provider="nimble"):
    head = "".join(f"{n}: {v}\n" for n, v in (("Kind", kind), ("Published", published)) if v)
    return {"url": url, "text": head + ("\n" if head else "") + body, "provider": provider}


def ceo(name):
    return f"{name} has led Acme Robotics as chief executive since 2021."


class KindAndTimeTest(unittest.TestCase):
    def test_kind(self):
        self.assertEqual(select.kind_of(D, "https://WWW.Acme-Robotics.test./a", "x"), "own")
        self.assertEqual(select.kind_of(D, "https://bizdata.test/a", "x"), "aggregator")
        self.assertEqual(select.kind_of(D, "https://bizdata.test/a", "Kind: filing\n\nx"), "filing")
        self.assertEqual(select.kind_of(D, "https://acme-robotics.test/", "Kind: Blog\n\nx"), "own")

    def test_published(self):
        self.assertEqual(select.published_of("Published: 2026-01-10T00:00:00+00:00\n\nx"),
                         "2026-01-10T00:00:00+00:00")
        for bad in ("2026-01-10", "2026-01-10T00:00:00", "yesterday", "2026-13-10T00:00:00Z"):
            self.assertIsNone(select.published_of(f"Published: {bad}\n\nx"), bad)


class SelectionTest(unittest.TestCase):
    def values(self, sources):
        field = select.assemble(D, sources, NOW)["ceo"]
        return field, [(c["value"], c["url"]) for c in field["candidates"]]

    def test_authority_then_recency_then_url(self):
        field, order = self.values([
            page("https://agg.test/a", ceo("Sam Ortiz"), "aggregator", "2026-02-20T00:00:00+00:00"),
            page("https://news.test/b", ceo("Lee Park"), "news"),
            page("https://news.test/a", ceo("Kim Hale"), "news"),
            page("https://reg.test/z", ceo("Dana Ruiz"), "filing", "2025-01-01T00:00:00+00:00"),
            page("https://acme-robotics.test/about", ceo("Dana Ruiz"), "own", "2026-01-10T00:00:00+01:00"),
            page("https://acme-robotics.test/old", ceo("Ann Lowe"), "own"),
        ])
        self.assertEqual([u for _, u in order], [
            "https://acme-robotics.test/about", "https://reg.test/z", "https://acme-robotics.test/old",
            "https://news.test/a", "https://news.test/b", "https://agg.test/a"])
        self.assertEqual((field["value"], field["status"]), ("Dana Ruiz", "contested"))
        self.assertEqual([c["url"] for c in field["citations"]],
                         ["https://acme-robotics.test/about", "https://reg.test/z"])
        self.assertEqual([c["selected"] for c in field["candidates"]], [True] + [False] * 5)

    def test_one_candidate_per_page_and_value_known_and_unknown(self):
        body = ceo("Dana Ruiz") + " Dana Ruiz is the CEO of Acme Robotics.\nAcme Robotics CEO: Sam Ortiz."
        field, order = self.values([page("https://agg.test/a", body)])
        self.assertEqual([v for v, _ in order], ["Dana Ruiz", "Sam Ortiz"])  # same URL: smaller value
        self.assertEqual(field["candidates"][0]["excerpt"], ceo("Dana Ruiz"))
        fields = select.assemble(D, [page("https://agg.test/a", ceo("Dana Ruiz"))], NOW)
        self.assertEqual(fields["ceo"]["status"], "known")
        self.assertEqual(fields["hq_city"], {"value": None, "status": "unknown", "citations": [], "candidates": []})

    def test_integers_compare_as_numbers(self):
        body = "Acme Robotics has raised $10M.\nAcme Robotics has raised $9M."
        field = select.assemble(D, [page("https://a.test/", body)], NOW)["funding_total"]
        self.assertEqual([c["value"] for c in field["candidates"]], [9000000, 10000000])

    def test_claims_add_nothing(self):
        claim = {"url": "https://a.test/", "text": ceo("Dana Ruiz"), "provider": "nimble", "kind": "claim"}
        self.assertEqual(select.assemble(D, [claim], NOW)["ceo"]["status"], "unknown")


if __name__ == "__main__":
    unittest.main()
