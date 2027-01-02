import logging
import re

from config import MAX_RESULT_NUMBER
from utils.lru_cache import LRUCache

logger = logging.getLogger(__name__)


cached_filtered_signals: LRUCache = LRUCache(maxsize=100)


# Build signal search index (call once when signals are loaded)
def build_signal_index(signals: list[str]) -> dict[str, list[str]]:
    index: dict[str, list[str]] = {}
    for signal in signals:
        # Skip special signals
        if signal == "_time":
            continue

        # Add to term index
        signal_lower: str = signal.lower()

        # Add whole term
        if signal_lower not in index:
            index[signal_lower] = []
        index[signal_lower].append(signal)

        # Add each word
        for word in re.findall(r"[a-z0-9_]+", signal_lower):
            if word not in index:
                index[word] = []
            if signal not in index[word]:
                index[word].append(signal)
    return index


def advanced_search(  # noqa: C901, PLR0912
    signal_list: list[str],
    search_term: str,
    data_source: str,
    event_id: str,
    max_results: int = MAX_RESULT_NUMBER,
) -> list[str]:
    if not search_term or search_term.strip() == "":
        return []

    search_term = search_term.strip().lower()

    # Create a cache key for filtered signals
    cache_key: tuple[str, ...] = ("filter", data_source, event_id, search_term)

    # Check if we have cached results for this search term
    if cache_key in cached_filtered_signals:
        logger.info(f"Using cached results for search term: '{search_term}'")
        return cached_filtered_signals[cache_key]

    # Check if we have an index for these signals
    index_key: tuple[str, ...] = ("index", data_source, event_id)
    if index_key not in cached_filtered_signals:
        # Build index if we don't have one
        logger.info(f"Building search index for {len(signal_list)} signals")
        signal_index: dict[str, list[str]] = build_signal_index(signal_list)
        cached_filtered_signals[index_key] = signal_index
    else:
        signal_index = cached_filtered_signals[index_key]

    # Split the search term into words for multi-term search
    search_words: list[str] = re.findall(r"[a-z0-9_]+", search_term)
    if not search_words:
        return []

    # Different matching categories (ordered by relevance)
    exact_matches: list[str] = []
    prefix_matches: list[str] = []
    all_words_matches: list[str] = []
    any_word_matches: list[str] = []
    substring_matches: list[str] = []

    # Set to track what we've already found to avoid duplicates
    found_signals: set[str] = set()

    # First try exact match on the full search term
    if search_term in signal_index:
        for signal in signal_index[search_term]:
            if signal not in found_signals:
                exact_matches.append(signal)
                found_signals.add(signal)

    # Then try prefix matches (for each word in signals)
    for signal in signal_list:
        if signal == "_time" or signal in found_signals:
            continue

        signal_lower: str = signal.lower()
        words: list[str] = re.findall(r"[a-z0-9_]+", signal_lower)
        # Check if any word in the signal starts with the search term
        for word in words:
            if word.startswith(search_term):
                prefix_matches.append(signal)
                found_signals.add(signal)
                break

    # All words match - every search word must be in the signal
    if len(search_words) > 1:  # Only relevant for multi-word searches
        for signal in signal_list:
            if signal == "_time" or signal in found_signals:
                continue

            signal_lower = signal.lower()
            if all(word in signal_lower for word in search_words):
                all_words_matches.append(signal)
                found_signals.add(signal)

    # Check for full substring match (the entire search term appears somewhere)
    for signal in signal_list:
        if signal == "_time" or signal in found_signals:
            continue

        signal_lower = signal.lower()
        if search_term in signal_lower:
            substring_matches.append(signal)
            found_signals.add(signal)

    # Any word match - at least one search word must be in the signal
    for word in search_words:
        if word in signal_index:
            for signal in signal_index[word]:
                if signal not in found_signals:
                    any_word_matches.append(signal)
                    found_signals.add(signal)

    # Combine results in order of relevance
    results: list[str] = (
        exact_matches
        + prefix_matches
        + all_words_matches
        + substring_matches
        + any_word_matches
    )

    # Limit to max_results
    limited_results: list[str] = results[:max_results]
    # Cache and return results
    cached_filtered_signals[cache_key] = limited_results

    # Log search statistics
    found_count: int = len(limited_results)
    total_found: int = len(results)
    logger.info(f"Search '{search_term}': Found {found_count}/{total_found} matches")
    logger.info(
        f"  Exact: {len(exact_matches)}, Prefix: {len(prefix_matches)}, "
        f"All words: {len(all_words_matches)}, Substring: {len(substring_matches)}, "
        f"Any word: {len(any_word_matches)}",
    )

    return limited_results
