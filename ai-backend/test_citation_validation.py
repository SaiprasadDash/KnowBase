
import unittest


def validate_citations(answer: str, sources: list[dict]) -> bool:
    import re

    citation_pattern = r"\[(S\d+)\]|【(S\d+)】"
    matches = re.findall(citation_pattern, answer)

    cited_source_ids = {
        source_id
        for match in matches
        for source_id in match
        if source_id
    }

    source_lookup = {
        source["source_id"]: source
        for source in sources
    }

    unknown_source_ids = cited_source_ids - set(source_lookup)

    return bool(cited_source_ids) and not unknown_source_ids


class CitationValidationTests(unittest.TestCase):

    def setUp(self):
        self.sources = [
            {"source_id": "S1"},
            {"source_id": "S2"},
        ]

    def test_valid_citation(self):
        self.assertTrue(
            validate_citations("Answer supported by [S1].", self.sources)
        )

    def test_unknown_citation(self):
        self.assertFalse(
            validate_citations("Answer supported by [S99].", self.sources)
        )

    def test_missing_citation(self):
        self.assertFalse(
            validate_citations("Answer without citations.", self.sources)
        )

    def test_mixed_valid_and_unknown_citations(self):
        self.assertFalse(
            validate_citations("Answer supported by [S1] and [S99].", self.sources)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
