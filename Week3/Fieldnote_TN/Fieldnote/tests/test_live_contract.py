import unittest
from unittest.mock import patch, MagicMock
from src import live
from src.core import CFG, read, FIXTURE
from scripts.refresh import chunks


class Contract(unittest.TestCase):
    def test_chunking(self):
        model = MagicMock()
        model.encode.side_effect = lambda x, **kwargs: list(x)
        model.decode.side_effect = lambda x: "".join(x)
        r = dict(read(FIXTURE)[0], description="a" * 950 + "LAST")
        pieces = list(chunks(r, model))
        self.assertTrue(any("LAST" in part for part in pieces))
        self.assertLessEqual(max(map(len, pieces)), 236)

    def test_wrong_dimension(self):
        with patch.object(
            live,
            "run",
            return_value=[
                dict(
                    state="ONLINE",
                    labelsOrTypes=["Scheme"],
                    properties=["embedding"],
                    options={"indexConfig": {"vector.dimensions": 768}},
                )
            ],
        ):
            with self.assertRaises(RuntimeError):
                live.check_index("test", "Scheme", 384)

    def test_live_mapping(self):
        row = read(FIXTURE)[0]
        graph = dict(
            url=row["source_url"],
            model=CFG["model"],
            district=None,
            dim=384,
            pairs=[["BENEFITS", "Farmers"]],
        )
        with (
            patch.object(live, "encoder") as model,
            patch.object(live, "active", return_value=None),
            patch.object(live, "check_index"),
            patch.object(
                live,
                "run",
                side_effect=[[graph], [dict(row, paths=graph["pairs"], score=0.82)]],
            ),
        ):
            model.return_value.get_sentence_embedding_dimension.return_value = 384
            self.assertEqual(
                live.Live().search("training", {"beneficiaries": "Farmers"}, 5)[0][
                    "score"
                ],
                0.82,
            )
