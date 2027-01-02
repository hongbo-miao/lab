import asyncio
from pathlib import Path
from unittest.mock import MagicMock

from mem0 import AsyncMemory
from shared.memory.utils.search_memories import search_memories


class TestSearchMemories:
    def test_returns_only_memories_of_the_user(self, tmp_path: Path) -> None:
        memory_client = AsyncMemory.from_config(
            {
                "llm": {"provider": "openai", "config": {"api_key": "test"}},
                "embedder": {"provider": "openai", "config": {"api_key": "test"}},
                "vector_store": {
                    "provider": "qdrant",
                    "config": {"path": str(tmp_path), "embedding_model_dims": 2},
                },
                "history_db_path": str(tmp_path / "history.db"),
            },
        )
        memory_client.embedding_model = MagicMock()
        memory_client.embedding_model.embed.return_value = [1.0, 0.0]

        async def add_and_search() -> list[str]:
            await memory_client.add("Likes tea", user_id="user-1", infer=False)
            await memory_client.add("Likes coffee", user_id="user-2", infer=False)
            return await search_memories(memory_client, "drink", "user-1", limit=5)

        assert asyncio.run(add_and_search()) == ["Likes tea"]
