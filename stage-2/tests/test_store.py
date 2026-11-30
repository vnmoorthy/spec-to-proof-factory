import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.store import FIELDS, Store, unknown_fields  # noqa: E402

NOW = datetime(2026, 3, 1, 9, 0, tzinfo=timezone.utc)


def fresh():
    store = Store()
    store.reset({"now": NOW, "users": [
        {"id": "u_1", "email": "a@x.test", "password_hash": "h", "display_name": "A"}]})
    return store


def known(value, url="https://acme.test/a"):
    return {"value": value, "status": "known",
            "citations": [{"url": url, "excerpt": "Acme x.", "provider": "nimble"}],
            "candidates": [{"value": value, "url": url, "excerpt": "Acme x.", "provider": "nimble",
                            "kind": "own", "published_at": None, "retrieved_at": NOW.isoformat(),
                            "selected": True}]}


def build(store, domain, ready=True, name="Acme, Inc.", units=1):
    claim = store.claim_build(domain, store.epoch)
    seq = store.open_call(domain, store.epoch, claim["number"], "nimble", "search", {"q": domain}, units)
    store.note_response(store.epoch, seq, {"status": 200})
    store.close_call(store.epoch, seq, "ok")
    fields = unknown_fields()
    fields["legal_name"] = known(name)
    store.finish_build(domain, store.epoch, claim["number"], ready, fields if ready else None)


class ClockTest(unittest.TestCase):
    def test_clock_stands_still_and_cannot_go_back(self):
        store = fresh()
        self.assertEqual(store.now(), NOW)
        self.assertFalse(store.set_clock(NOW - timedelta(seconds=1)))
        self.assertEqual(store.now(), NOW)
        self.assertTrue(store.set_clock(NOW))
        self.assertTrue(store.set_clock(NOW + timedelta(days=1)))
        self.assertEqual(store.now(), NOW + timedelta(days=1))

    def test_before_reset_follows_system_time(self):
        self.assertLess(abs(Store().now() - datetime.now(timezone.utc)), timedelta(seconds=5))


class UserTest(unittest.TestCase):
    def test_email_taken_and_generated_ids_skip_seeded_ones(self):
        store = fresh()
        self.assertIsNone(store.add_user("a@x.test", "h", "B"))
        self.assertEqual(store.add_user("b@x.test", "h", "B")["id"], "u_2")
        token = store.issue_token("u_1")
        self.assertEqual(store.user_by_token(token)["email"], "a@x.test")
        self.assertIsNone(store.user_by_token("nope"))


class DossierTest(unittest.TestCase):
    def test_one_dossier_one_build(self):
        store = fresh()
        first, created = store.ensure_dossier("acme.test")
        again, created_again = store.ensure_dossier("acme.test")
        self.assertTrue(created)
        self.assertFalse(created_again)
        self.assertEqual(first, again)
        self.assertIsNotNone(store.claim_build("acme.test", store.epoch))
        self.assertEqual(store.start_refresh("acme.test")["state"], "building")
        self.assertIsNone(store.claim_build("acme.test", store.epoch))
        self.assertIsNone(store.start_refresh("other.test"))

    def test_failed_build_keeps_fields_and_researched_at(self):
        store = fresh()
        store.ensure_dossier("acme.test")
        build(store, "acme.test")
        store.set_clock(NOW + timedelta(hours=1))
        store.start_refresh("acme.test")
        build(store, "acme.test", ready=False)
        got = store.get_dossier("acme.test")
        self.assertEqual(got["state"], "failed")
        self.assertEqual(got["researched_at"], NOW.isoformat())
        self.assertEqual(got["fields"]["legal_name"]["value"], "Acme, Inc.")
        self.assertEqual(got["spent_units"], 2)
        self.assertEqual(set(got["fields"]), set(FIELDS))

    def test_refund_and_stale_epoch(self):
        store = fresh()
        store.ensure_dossier("acme.test")
        claim = store.claim_build("acme.test", store.epoch)
        epoch = store.epoch
        seq = store.open_call("acme.test", epoch, claim["number"], "nimble", "search", {}, 15)
        self.assertEqual(store.get_dossier("acme.test")["spent_units"], 0)
        store.close_call(epoch, seq, "refused", refund=True)
        self.assertEqual(store.get_dossier("acme.test")["spent_units"], 0)
        store.reset({"now": NOW, "users": []})
        store.ensure_dossier("acme.test")
        self.assertIsNone(store.open_call("acme.test", epoch, claim["number"], "nimble", "search", {}, 1))
        self.assertFalse(store.finish_build("acme.test", epoch, claim["number"], True, unknown_fields()))
        self.assertEqual(store.get_dossier("acme.test")["state"], "building")

    def test_list_filter_order_paging(self):
        store = fresh()
        for domain, name in (("b.test", "Zeta GmbH"), ("a.test", "Acme, Inc."), ("c.test", "C Ltd")):
            store.ensure_dossier(domain)
            build(store, domain, name=name)
        items, more = store.list_dossiers(None, 2, 0)
        self.assertEqual([i["domain"] for i in items], ["a.test", "b.test"])
        self.assertTrue(more)
        self.assertEqual([i["domain"] for i in store.list_dossiers("ZETA", 50, 0)[0]], ["b.test"])
        self.assertEqual(len(store.list_dossiers("", 50, 0)[0]), 3)
        self.assertEqual(store.list_dossiers(None, 1, 2)[1], False)


class UpgradeTest(unittest.TestCase):
    def test_stage_one_export_gains_candidates_from_served_text(self):
        store = fresh()
        store.ensure_dossier("acme.test")
        claim = store.claim_build("acme.test", store.epoch)
        text = "Kind: news\n\nDana Ruiz is the CEO of Acme.\nSam Ortiz is the CEO of Acme."
        seq = store.open_call("acme.test", store.epoch, claim["number"], "nimble", "extract",
                              {"url": "https://news.test/a"}, 1)
        store.note_response(store.epoch, seq, {"status": 200, "body": json.dumps(
            {"status": "success", "url": "https://news.test/a", "data": {"markdown": text}})})
        store.close_call(store.epoch, seq, "ok")
        store.finish_build("acme.test", store.epoch, claim["number"], True, unknown_fields())
        old = json.loads(json.dumps(store.export_state()))
        fields = old["state"]["dossiers"][0]["fields"]
        for entry in fields.values():
            del entry["candidates"]
        fields["ceo"] = {"value": "Dana Ruiz", "status": "known", "citations": [
            {"url": "https://news.test/a", "excerpt": "Dana Ruiz is the CEO of Acme.", "provider": "nimble"}]}
        other = Store()
        self.assertTrue(other.import_state(old))
        ceo = other.get_dossier("acme.test")["fields"]["ceo"]
        self.assertEqual((ceo["status"], [c["value"] for c in ceo["candidates"]]),
                         ("contested", ["Dana Ruiz", "Sam Ortiz"]))
        self.assertEqual((ceo["candidates"][0]["kind"], ceo["candidates"][0]["retrieved_at"]),
                         ("news", NOW.isoformat()))
        again = other.export_state()
        third = Store()
        self.assertTrue(third.import_state(json.loads(json.dumps(again))))
        self.assertEqual(third.export_state(), again)


class TransferTest(unittest.TestCase):
    def test_round_trip_is_identical_and_keeps_everything(self):
        store = fresh()
        token = store.issue_token("u_1")
        store.ensure_dossier("acme.test")
        build(store, "acme.test", units=5)
        store.idem_store("u_1", "POST", "/dossiers", "k", '{"domain":"acme.test"}', {"dossier_id": "d_1"})
        dump = json.loads(json.dumps(store.export_state()))
        other = Store()
        other.reset({"now": NOW + timedelta(days=2), "users": []})
        self.assertTrue(other.import_state(dump))
        self.assertEqual(other.export_state(), dump)
        self.assertEqual(other.now(), NOW + timedelta(days=2))
        self.assertEqual(other.user_by_token(token)["id"], "u_1")
        self.assertEqual(other.get_dossier("acme.test"), store.get_dossier("acme.test"))
        self.assertEqual(other.idem_lookup("u_1", "POST", "/dossiers", "k")[1], {"dossier_id": "d_1"})
        self.assertEqual(other.ensure_dossier("new.test")[0]["dossier_id"], "d_2")

    def test_export_during_build_is_state_before_it(self):
        store = fresh()
        store.ensure_dossier("acme.test")
        claim = store.claim_build("acme.test", store.epoch)
        store.open_call("acme.test", store.epoch, claim["number"], "nimble", "research", {}, 25)
        snapshot = store.export_state()
        dossier = snapshot["state"]["dossiers"][0]
        self.assertEqual((dossier["state"], dossier["spent_units"], dossier["researched_at"]),
                         ("failed", 0, None))
        other = Store()
        self.assertTrue(other.import_state(snapshot))
        self.assertEqual(other.export_state(), snapshot)
        self.assertEqual(store.get_dossier("acme.test")["state"], "building")

    def test_invalid_import_changes_nothing(self):
        store = fresh()
        store.ensure_dossier("acme.test")
        build(store, "acme.test")
        good = store.export_state()
        epoch = store.epoch
        bad = [None, [], {}, {**good, "track": "x"}, {**good, "format_version": 2},
               {**good, "format_version": True}, {**good, "state": {}}]
        broken = json.loads(json.dumps(good))
        broken["state"]["dossiers"][0]["fields"]["ceo"] = {"value": "X", "status": "known", "citations": []}
        bad.append(broken)
        for envelope in bad:
            self.assertFalse(store.import_state(envelope), envelope)
        self.assertEqual(store.export_state(), good)
        self.assertEqual(store.epoch, epoch)


if __name__ == "__main__":
    unittest.main()
