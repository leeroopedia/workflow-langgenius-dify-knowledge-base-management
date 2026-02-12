"""Tests for the chunking service."""

from dify_knowledge.models.dataset import ChunkingMode, ProcessMode
from dify_knowledge.services.chunking import ChunkingService


class TestBuildCustomRules:
    def test_defaults(self) -> None:
        rule = ChunkingService.build_custom_rules()
        assert rule.mode == ProcessMode.CUSTOM
        assert rule.rules.segmentation.max_tokens == 500
        assert rule.rules.segmentation.chunk_overlap == 50
        assert rule.rules.segmentation.separator == "\n\n"

    def test_custom_values(self) -> None:
        rule = ChunkingService.build_custom_rules(
            max_tokens=1000,
            chunk_overlap=100,
            separator="\n",
            remove_extra_spaces=False,
            remove_urls_emails=True,
        )
        assert rule.rules.segmentation.max_tokens == 1000
        pre_rules = {r.id: r.enabled for r in rule.rules.pre_processing_rules}
        assert pre_rules["remove_extra_spaces"] is False
        assert pre_rules["remove_urls_emails"] is True


class TestBuildHierarchicalRules:
    def test_defaults(self) -> None:
        rule = ChunkingService.build_hierarchical_rules()
        assert rule.mode == ProcessMode.HIERARCHICAL
        assert rule.rules.parent_mode == "full-doc"
        assert rule.rules.segmentation.max_tokens == 2000
        assert rule.rules.subchunk_segmentation.max_tokens == 500

    def test_paragraph_mode(self) -> None:
        rule = ChunkingService.build_hierarchical_rules(
            parent_mode="paragraph",
            parent_max_tokens=3000,
            child_max_tokens=300,
        )
        assert rule.rules.parent_mode == "paragraph"
        assert rule.rules.segmentation.max_tokens == 3000
        assert rule.rules.subchunk_segmentation.max_tokens == 300


class TestDescribeChunkingModes:
    def test_all_modes_described(self) -> None:
        descriptions = ChunkingService.describe_chunking_modes()
        assert ChunkingMode.TEXT in descriptions
        assert ChunkingMode.QA in descriptions
        assert ChunkingMode.PARENT_CHILD in descriptions
        for mode, info in descriptions.items():
            assert "name" in info
            assert "description" in info
            assert "best_for" in info
            assert "key_params" in info
