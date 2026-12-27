import multiprocessing
import os
from collections.abc import Callable, Iterator
from concurrent.futures import ProcessPoolExecutor, as_completed

import torch


def run_in_processes[Result](
    function: Callable[..., Result],
    argument_lists: list[tuple],
) -> Iterator[tuple[int, Result]]:
    """Run a function once per argument list, and yield each index and result when it is ready."""
    with ProcessPoolExecutor(
        max_workers=os.cpu_count(),
        mp_context=multiprocessing.get_context("spawn"),
        initializer=torch.set_num_threads,
        initargs=(1,),
    ) as executor:
        futures = {
            executor.submit(function, *arguments): index
            for index, arguments in enumerate(argument_lists)
        }
        for future in as_completed(futures):
            yield futures[future], future.result()
