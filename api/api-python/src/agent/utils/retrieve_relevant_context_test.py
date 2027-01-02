from unittest.mock import MagicMock

from agent.utils.retrieve_relevant_context import retrieve_relevant_context


class TestRetrieveRelevantContext:
    def test_puts_separator_between_chunks(self) -> None:
        context = MagicMock()
        document_context = context.deps.document_context
        document_context.model.encode.return_value = [[0.1, 0.2]]
        document_context.chunks = ["First", "Second"]
        search = document_context.lance_table.search.return_value
        search.limit.return_value.to_list.return_value = [
            {"text": "First", "pdf_path": "a.pdf", "_distance": 0.0},
            {"text": "Second", "pdf_path": "b.pdf", "_distance": 1.0},
        ]

        result = retrieve_relevant_context(context, "question")

        separator = "=" * 50
        assert result["context"] == (
            f"From a.pdf:\nFirst\n\n{separator}\n\nFrom b.pdf:\nSecond"
        )
