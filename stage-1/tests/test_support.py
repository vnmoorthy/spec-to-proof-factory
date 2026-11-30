"""Appendix A and §4 "Domains" / "Pages", test cases derived from the requirement text."""

import unittest

from app import support

D = "acme-robotics.test"


def value(field, excerpt, domain=D):
    return support.supported_value(domain, field, excerpt)


def page(text, url="https://acme-robotics.test/about", provider="nimble", kind="page"):
    return {"url": url, "text": text, "provider": provider, "kind": kind}


class Domains(unittest.TestCase):
    def test_normalisation_names_one_company(self):
        for raw in ("Acme-Robotics.TEST.", "www.acme-robotics.test", "  acme-robotics.test\n"):
            self.assertEqual(support.normalise_domain(raw), D)

    def test_invalid_host_names(self):
        for raw in ("", "test", "www.test", "https://a.test", "a.test/path", "a..test",
                    "-a.test", "a-.test", "a_b.test", "a b.test", "a.test..", "é.test",
                    "a" * 64 + ".test", ".".join(["a" * 63] * 4)):
            self.assertIsNone(support.normalise_domain(raw), raw)

    def test_limits(self):
        self.assertIsNotNone(support.normalise_domain("a" * 63 + ".test"))
        longest = ".".join(["a" * 63] * 3 + ["b" * 61])
        self.assertEqual(len(longest), 253)
        self.assertEqual(support.normalise_domain(longest), longest)

    def test_company_name(self):
        self.assertEqual(support.company_name(D), "acme robotics")


class Sentences(unittest.TestCase):
    def test_lines_and_terminators(self):
        text = 'One.  Two!\tThree? He said "four." (Five.) Six\nSeven.Eight'
        self.assertEqual(support.sentences(text), [
            "One.", "Two!", "Three?", 'He said "four."', "(Five.)", "Six", "Seven.Eight"])

    def test_legal_suffix_does_not_end_a_sentence(self):
        text = "Acme Robotics, Inc. is old. We sell to Foo S.A.) daily. Zinc. Done."
        self.assertEqual(support.sentences(text), [
            "Acme Robotics, Inc. is old.", "We sell to Foo S.A.) daily.", "Zinc.", "Done."])


class Pages(unittest.TestCase):
    def test_header_is_removed_up_to_first_empty_line(self):
        self.assertEqual(support.prose("Title: x\nContent-Type: y\n\nBody: z\n\nMore"),
                         "Body: z\n\nMore")

    def test_text_without_header_is_all_prose(self):
        for text in ("see http://x\n\nb", "URL: x\n\nb", "Title:x\n\nb"):
            self.assertEqual(support.prose(text), text)

    def test_header_with_no_empty_line_leaves_no_prose(self):
        self.assertEqual(support.prose("Title: x\nAcme Robotics CEO: Sam Ortiz."), "")


class ExamplesFromA2(unittest.TestCase):
    def test_table(self):
        self.assertEqual(
            value("ceo", "Dana Ruiz has led Acme Robotics as chief executive since 2021."),
            "Dana Ruiz")
        self.assertEqual(value("ceo", "Acme Robotics CEO: Sam Ortiz."), "Sam Ortiz")
        self.assertEqual(value("founded_year", "Acme Robotics was founded in 2014."), 2014)
        self.assertEqual(value("headcount_range", "Acme Robotics employs about 120 people."),
                         "51-200")
        for field in support.FIELDS:
            self.assertIsNone(value(field, "Acme Robotics is reportedly in talks to raise $40M."))
        self.assertIsNone(value("hq_city", "Acme Robotics opened a sales office in Porto."))

    def test_funding_forms(self):
        for excerpt in ("Acme Robotics has raised $12M.",
                        "Acme Robotics has raised 12 million dollars.",
                        "Acme Robotics has raised US$12 million.",
                        "Acme Robotics has raised USD 12 million.",
                        "Acme Robotics has raised $12m.",
                        "Acme Robotics has raised $12,000,000.",
                        "Acme Robotics has raised 12,000,000 US dollars.",
                        "Acme Robotics has raised $12mn."):
            self.assertEqual(value("funding_total", excerpt), 12000000, excerpt)
        self.assertEqual(value("funding_total", "Acme Robotics raised $12.5 million."), 12500000)
        self.assertEqual(value("funding_total", "Acme Robotics raised $1.5bn."), 1500000000)
        self.assertEqual(value("funding_total", "Acme Robotics raised $750k."), 750000)


class Rule(unittest.TestCase):
    def test_must_be_one_sentence(self):
        self.assertIsNone(value("founded_year", "Acme Robotics was founded in 2014. It grew."))
        self.assertEqual(value("founded_year", "Acme Robotics was\nfounded in 2014."), 2014)

    def test_must_name_the_company_as_whole_words(self):
        self.assertIsNone(value("founded_year", "The firm was founded in 2014."))
        self.assertIsNone(value("founded_year", "Acme Roboticsx was founded in 2014."))
        self.assertIsNone(value("founded_year", "Acme-Robotics was founded in 2014."))
        self.assertEqual(value("founded_year", "ACME ROBOTICS was FOUNDED in 2014."), 2014)
        self.assertEqual(value("founded_year", "The owner of acme-robotics.test was founded in 2014."), 2014)

    def test_statement_phrase_is_whole_word(self):
        self.assertIsNone(value("founded_year", "Acme Robotics cofounded a lab in 2014."))

    def test_negating_phrases(self):
        for word in ("not", "formerly", "might", "plans to"):
            self.assertIsNone(
                value("hq_city", f"Acme Robotics, {word} a rival, is based in Lisbon."), word)
        self.assertEqual(value("hq_city", "Acme Robotics, a notable firm, is based in Lisbon."),
                         "Lisbon")

    def test_every_value_must_agree(self):
        self.assertIsNone(value("founded_year", "Acme Robotics, founded in 2014, moved in 2016."))
        self.assertEqual(value("headcount_range", "Acme Robotics has 60-120 employees."), "51-200")
        self.assertIsNone(value("headcount_range", "Acme Robotics has 40-120 employees."))


class LegalName(unittest.TestCase):
    def test_forms(self):
        self.assertEqual(value("legal_name", "The legal name is Acme Robotics, Inc."),
                         "Acme Robotics, Inc.")
        self.assertEqual(value("legal_name", "Registered as Acme Robotics Holdings EU GmbH in Berlin."),
                         "Acme Robotics Holdings EU GmbH")
        self.assertEqual(value("legal_name", "Legal name: Acme Robotics Pty Ltd."),
                         "Acme Robotics Pty Ltd")
        self.assertEqual(value("legal_name", "Registered name: Acme Robotics S.A.S. today."),
                         "Acme Robotics S.A.S.")

    def test_rejections(self):
        self.assertIsNone(value("legal_name", "The legal name is Acme Robotics , Inc."))
        self.assertIsNone(value("legal_name", "The legal name is Acme Robotics of Texas Inc."))
        self.assertIsNone(value("legal_name", "The legal name is Acme Robotics INC."))
        self.assertIsNone(value("legal_name", "Acme Robotics Inc. is the legal entity, as is Acme Robotics Ltd"))


class City(unittest.TestCase):
    def test_runs(self):
        self.assertEqual(value("hq_city", "Acme Robotics is headquartered in New York City."),
                         "New York City")
        self.assertEqual(value("hq_city", "Acme Robotics is based in Aix-en-Provence."), "Aix")
        self.assertEqual(value("hq_city", "Acme Robotics has its head office in Zürich, near a lake."),
                         "Zürich")
        self.assertEqual(value("hq_city", "Acme Robotics is based in Baden-Baden."), "Baden-Baden")

    def test_not_directly_after_or_part_of_longer_run(self):
        self.assertIsNone(value("hq_city", "Acme Robotics is based in the Lisbon area."))
        self.assertIsNone(value("hq_city", "Acme Robotics Is Based In Lisbon."))
        self.assertIsNone(value("hq_city", "Acme Robotics is based in  USA."))


class Ceo(unittest.TestCase):
    def test_company_name_and_phrases_separate_words(self):
        self.assertEqual(value("ceo", "Acme Robotics Chief Executive Officer Dana Maria Ruiz spoke."),
                         "Dana Maria Ruiz")

    def test_run_length_and_agreement(self):
        self.assertIsNone(value("ceo", "The CEO of Acme Robotics is Dana."))
        self.assertIsNone(value("ceo", "The CEO of Acme Robotics is Dana Maria Lucia Ruiz."))
        self.assertIsNone(value("ceo", "The CEO of Acme Robotics, Dana Ruiz, met Sam Ortiz."))


class Numbers(unittest.TestCase):
    def test_years(self):
        for excerpt in ("Acme Robotics was founded with $2014.",
                        "Acme Robotics was founded in 2,014.",
                        "Acme Robotics was founded in the 2010s.",
                        "Acme Robotics was founded in 1799."):
            self.assertIsNone(value("founded_year", excerpt), excerpt)

    def test_headcount_bounds(self):
        cases = {"1": "1-10", "10": "1-10", "11": "11-50", "200": "51-200", "201": "201-500",
                 "1,000": "501-1000", "5000": "1001-5000", "10,000": "5001-10000",
                 "10001": "10001+"}
        for number, label in cases.items():
            self.assertEqual(value("headcount_range", f"Acme Robotics employs {number} people."),
                             label, number)

    def test_headcount_ignores_non_values(self):
        for excerpt in ("Acme Robotics employs 0 people.", "Acme Robotics employs 1.5 people.",
                        "Acme Robotics employs 1,20 people.", "Acme Robotics employs staff worth $5."):
            self.assertIsNone(value("headcount_range", excerpt), excerpt)

    def test_amounts(self):
        for excerpt in ("Acme Robotics raised €12M.", "Acme Robotics raised A$12M.",
                        "Acme Robotics raised $12Mx.", "Acme Robotics raised $1.0000001 million.",
                        "Acme Robotics raised 12 million.", "Acme Robotics raised $5M, then $7M."):
            self.assertIsNone(value("funding_total", excerpt), excerpt)


class Decide(unittest.TestCase):
    def test_all_fields_unknown_without_evidence(self):
        fields = support.decide(D, [])
        self.assertEqual(tuple(fields), support.FIELDS)
        for f in fields.values():
            self.assertEqual(f, {"value": None, "status": "unknown", "citations": []})

    def test_header_never_cited_and_excerpt_collapsed(self):
        text = ('Title: Acme Robotics CEO: Sam Ortiz.\nFacts: {"ceo": "Sam Ortiz"}\n\n'
                "Intro. Acme  Robotics was\tfounded in 2014.")
        fields = support.decide(D, [page(text)])
        self.assertEqual(fields["ceo"]["status"], "unknown")
        self.assertEqual(fields["founded_year"]["citations"], [{
            "url": "https://acme-robotics.test/about",
            "excerpt": "Acme Robotics was founded in 2014.", "provider": "nimble"}])

    def test_majority_then_first_appearance(self):
        a = page("Acme Robotics was founded in 2010.", url="u1")
        b = page("Acme Robotics was founded in 2014.", url="u2")
        c = page("Acme Robotics was founded in 2014.", url="u3")
        self.assertEqual(support.decide(D, [a, b])["founded_year"]["value"], 2010)
        field = support.decide(D, [a, b, c])["founded_year"]
        self.assertEqual(field["value"], 2014)
        self.assertEqual([x["url"] for x in field["citations"]], ["u2", "u3"])

    def test_citations_deduplicated_and_capped(self):
        sources = [page("Acme Robotics was founded in 2014.", url=f"u{i % 7}") for i in range(20)]
        self.assertEqual(len(support.decide(D, sources)["founded_year"]["citations"]), 5)

    def test_name_split_by_any_whitespace_or_given_as_domain(self):
        for text in ("Acme\u00a0\t Robotics was founded in 2014.",
                     "Filler.\r\nThe owner of ACME-ROBOTICS.test was founded in 2014. More."):
            self.assertEqual(support.decide(D, [page(text)])["founded_year"]["value"], 2014, text)
        across_lines = "Acme\nRobotics was founded in 2014."
        self.assertEqual(support.decide(D, [page(across_lines)])["founded_year"]["status"],
                         "unknown")

    def test_long_excerpt_skipped(self):
        long = "Acme Robotics was founded in 2014 " + "x" * 500 + "."
        self.assertEqual(support.decide(D, [page(long)])["founded_year"]["status"], "unknown")

    def test_unusable_sources_are_ignored(self):
        text = "Acme Robotics was founded in 2014."
        sources = [page(text, url=None), page(text, url=""), page(None)]
        self.assertEqual(support.decide(D, sources)["founded_year"]["status"], "unknown")

    def claim(self, text, field, claimed, url="r"):
        return dict(page(text, url=url, kind="claim"), field=field, claimed_value=claimed)

    def test_claim_counts_for_its_own_field_and_value(self):
        text = "Acme Robotics CEO: Sam Ortiz."
        fields = support.decide(D, [self.claim(text, "ceo", "Sam Ortiz")])
        self.assertEqual(fields["ceo"]["value"], "Sam Ortiz")
        self.assertEqual(fields["ceo"]["citations"],
                         [{"url": "r", "excerpt": text, "provider": "nimble"}])
        for source in (self.claim(text, "ceo", "Dana Ruiz"), self.claim(text, "ceo", None),
                       self.claim(text, "hq_city", "Sam Ortiz"),
                       page(text, url="r", kind="claim"),
                       self.claim("Sam Ortiz leads it.", "ceo", "Sam Ortiz")):
            self.assertEqual(support.decide(D, [source])["ceo"]["status"], "unknown")
        both = "Acme Robotics CEO: Sam Ortiz, founded 2014."
        fields = support.decide(D, [self.claim(both, "founded_year", 2014)])
        self.assertEqual(fields["founded_year"]["value"], 2014)
        self.assertEqual(fields["ceo"]["status"], "unknown")

    def test_two_claims_may_share_an_excerpt(self):
        text = "Acme Robotics, founded in 2014, is based in Lisbon."
        fields = support.decide(D, [self.claim(text, "founded_year", "2014"),
                                    self.claim(text, "hq_city", "Lisbon, Portugal")])
        self.assertEqual((fields["founded_year"]["value"], fields["hq_city"]["value"]),
                         (2014, "Lisbon"))

    def test_claimed_values_in_any_spelling(self):
        for claimed in (12000000, 12000000.0, "12000000", "12,000,000", "$12M", "12 million",
                        "USD 12 million", "US$12m", "$12.0 million dollars", "12MM"):
            self.assertTrue(support.claim_matches("funding_total", claimed, 12000000), claimed)
        for claimed in (12, "$12", "13 million", True, None, [], "twelve"):
            self.assertFalse(support.claim_matches("funding_total", claimed, 12000000), claimed)
        for claimed in (120, "120", "51-200", "about 120 people", "100 - 150", "51 to 200"):
            self.assertTrue(support.claim_matches("headcount_range", claimed, "51-200"), claimed)
        for claimed in (0, 500, "201-500", "40-120", "many"):
            self.assertFalse(support.claim_matches("headcount_range", claimed, "51-200"), claimed)
        self.assertTrue(support.claim_matches("headcount_range", "10,001+", "10001+"))
        self.assertTrue(support.claim_matches("headcount_range", "1,001-5,000", "1001-5000"))
        self.assertTrue(support.claim_matches("founded_year", "in 2014", 2014))
        self.assertFalse(support.claim_matches("founded_year", "2015", 2014))
        self.assertTrue(support.claim_matches(
            "legal_name", "acme  robotics Inc", "Acme Robotics, Inc."))

    def test_claim_on_a_held_page_must_occur_in_its_prose(self):
        cited = "Acme Robotics CEO: Sam Ortiz."
        claim = self.claim(cited, "ceo", "Sam Ortiz")
        for text in ("Title: " + cited + "\n\nHello.", "Hello."):
            fields = support.decide(D, [claim, page(text, url="r")])
            self.assertEqual(fields["ceo"]["status"], "unknown", text)
        for text in ("As listed: " + cited, "Title: x\n\nStaff.\nAcme  Robotics CEO:\nSam Ortiz."):
            fields = support.decide(D, [claim, page(text, url="r")])
            self.assertIn(cited, [c["excerpt"] for c in fields["ceo"]["citations"]], text)
        elsewhere = page("Hello.", url="other")
        self.assertEqual(support.decide(D, [claim, elsewhere])["ceo"]["value"], "Sam Ortiz")


if __name__ == "__main__":
    unittest.main()
