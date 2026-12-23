import unittest

from nexus_router import rank_free_models


class ModelRouterTests(unittest.TestCase):
    def setUp(self):
        self.models = [
            {"id": "general-small:free", "name": "General Small", "context_length": 8192, "input_modalities": ["text"]},
            {"id": "coder:free", "name": "Code Coder", "context_length": 16384, "input_modalities": ["text"]},
            {"id": "reasoner:free", "name": "Deep Reasoning", "context_length": 65536, "input_modalities": ["text"]},
            {"id": "vision:free", "name": "Vision Model", "context_length": 32768, "input_modalities": ["text", "image"]},
        ]

    def test_coding_ranks_code_model_first(self):
        ranked = rank_free_models(self.models, task="CODING")
        self.assertEqual(ranked[0]["id"], "coder:free")

    def test_analysis_prefers_reasoning_and_context(self):
        ranked = rank_free_models(self.models, task="ANALYSIS")
        self.assertEqual(ranked[0]["id"], "reasoner:free")

    def test_vision_filters_to_declared_image_capability(self):
        ranked = rank_free_models(self.models, requires_vision=True)
        self.assertEqual([item["id"] for item in ranked], ["vision:free"])

    def test_input_is_not_mutated(self):
        original = list(self.models)
        rank_free_models(self.models, task="CODING")
        self.assertEqual(self.models, original)

    def test_empty_catalog_is_safe(self):
        self.assertEqual(rank_free_models([]), [])


if __name__ == "__main__":
    unittest.main()
