import argparse
import logging
import os
from pathlib import Path

import torch
import torch.distributed as dist
import torch.nn.functional as F  # noqa: N812
from models.net import Net
from torch import optim
from torch.nn.parallel import DistributedDataParallel
from utils.evaluate import evaluate
from utils.get_test_data_loader import get_test_data_loader
from utils.get_train_data_loader import get_train_data_loader
from utils.save_model import save_model

logger = logging.getLogger(__name__)


def train(args: argparse.Namespace) -> None:
    use_cuda = torch.cuda.is_available()
    if use_cuda:
        device = torch.device("cuda", int(os.environ["LOCAL_RANK"]))
        torch.cuda.set_device(device)
    else:
        device = torch.device("cpu")

    # torchrun sets the rank, world size and master address
    dist.init_process_group(backend="nccl" if use_cuda else "gloo")
    try:
        train_model(args, device)
    finally:
        dist.destroy_process_group()


def train_model(args: argparse.Namespace, device: torch.device) -> None:
    is_main_process = dist.get_rank() == 0
    logger.info(f"Rank {dist.get_rank()} of {dist.get_world_size()} uses {device}")

    torch.manual_seed(args.seed)

    kwargs = {"num_workers": 1, "pin_memory": True} if device.type == "cuda" else {}
    train_loader = get_train_data_loader(args.batch_size, args.data_dir, **kwargs)
    test_loader = get_test_data_loader(args.test_batch_size, args.data_dir, **kwargs)

    model = DistributedDataParallel(Net().to(device))
    optimizer = optim.SGD(model.parameters(), lr=args.lr, momentum=args.momentum)

    for epoch in range(1, args.epochs + 1):
        model.train()
        train_loader.sampler.set_epoch(epoch)
        for batch_idx, (data, target) in enumerate(train_loader, 1):
            device_data, device_target = data.to(device), target.to(device)
            optimizer.zero_grad()
            loss = F.nll_loss(model(device_data), device_target)
            loss.backward()
            optimizer.step()
            if is_main_process and batch_idx % args.log_interval == 0:
                logger.info(
                    f"Train Epoch: {epoch} [{batch_idx}/{len(train_loader)} batches] Loss: {loss.item():.6f}",
                )
        if is_main_process:
            evaluate(model.module, test_loader, device)

    if is_main_process:
        save_model(model.module, Path(args.model_dir))
