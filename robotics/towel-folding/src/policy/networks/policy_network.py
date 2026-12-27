import torch
from policy.types.policy_kind import PolicyKind
from simulation.towel_simulation import COMMAND_SIZE
from torch import nn

# The policy plans 1.6 seconds ahead
CHUNK_LENGTH = 16
FLOW_STEP_COUNT = 10
KEYPOINT_COUNT = 32
HIDDEN_SIZE = 512


class PolicyNetwork(nn.Module):
    """Turn a camera image and the state of the gripper into the next commands."""

    command_mean: torch.Tensor
    command_scale: torch.Tensor

    def __init__(self, kind: PolicyKind) -> None:
        super().__init__()
        self.kind = kind
        self.image_encoder = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=5, stride=2, padding=2),
            nn.GroupNorm(8, 32),
            nn.SiLU(),
            nn.Conv2d(32, 64, kernel_size=3, stride=2, padding=1),
            nn.GroupNorm(8, 64),
            nn.SiLU(),
            nn.Conv2d(64, 64, kernel_size=3, padding=1),
            nn.GroupNorm(8, 64),
            nn.SiLU(),
            nn.Conv2d(64, KEYPOINT_COUNT, kernel_size=3, padding=1),
        )
        chunk_size = CHUNK_LENGTH * COMMAND_SIZE
        self.input_layer = nn.Linear(
            chunk_size + 1 + 2 * KEYPOINT_COUNT + COMMAND_SIZE,
            HIDDEN_SIZE,
        )
        self.blocks = nn.ModuleList(
            nn.Sequential(
                nn.LayerNorm(HIDDEN_SIZE),
                nn.Linear(HIDDEN_SIZE, HIDDEN_SIZE),
                nn.SiLU(),
                nn.Linear(HIDDEN_SIZE, HIDDEN_SIZE),
            )
            for _ in range(3)
        )
        self.output_layer = nn.Linear(HIDDEN_SIZE, chunk_size)
        # Saved with the weights, so that the network can be used without the demonstrations
        self.register_buffer("command_mean", torch.zeros(COMMAND_SIZE))
        self.register_buffer("command_scale", torch.ones(COMMAND_SIZE))

    def normalize(self, commands: torch.Tensor) -> torch.Tensor:
        return (commands - self.command_mean) / self.command_scale

    def denormalize(self, commands: torch.Tensor) -> torch.Tensor:
        return commands * self.command_scale + self.command_mean

    def encode(
        self,
        images: torch.Tensor,
        gripper_states: torch.Tensor,
    ) -> torch.Tensor:
        """Describe a (batch, 3, height, width) image by where its most important points are."""
        heatmaps = self.image_encoder(images - 0.5)
        _, _, height, width = heatmaps.shape
        weights = heatmaps.flatten(2).softmax(dim=-1).unflatten(-1, (height, width))
        rows = torch.linspace(-1, 1, height, device=images.device)
        columns = torch.linspace(-1, 1, width, device=images.device)
        return torch.cat(
            [
                (weights.sum(dim=3) * rows).sum(dim=-1),
                (weights.sum(dim=2) * columns).sum(dim=-1),
                self.normalize(gripper_states),
            ],
            dim=-1,
        )

    def forward(
        self,
        chunks: torch.Tensor,
        times: torch.Tensor,
        context: torch.Tensor,
    ) -> torch.Tensor:
        """Predict in which direction to move (batch, 16, 5) noisy chunks at times from 0 to 1."""
        hidden = self.input_layer(
            torch.cat([chunks.flatten(1), times[:, None], context], dim=-1),
        )
        for block in self.blocks:
            hidden = hidden + block(hidden)
        return self.output_layer(hidden).unflatten(-1, (CHUNK_LENGTH, COMMAND_SIZE))

    def calculate_loss(
        self,
        images: torch.Tensor,
        gripper_states: torch.Tensor,
        command_chunks: torch.Tensor,
    ) -> torch.Tensor:
        context = self.encode(images, gripper_states)
        targets = self.normalize(command_chunks)
        if self.kind == PolicyKind.REGRESSION:
            times = torch.zeros(len(targets), device=targets.device)
            predictions = self(torch.zeros_like(targets), times, context)
            return nn.functional.mse_loss(predictions, targets)
        # Mix the demonstration with noise, and learn the direction from noise to demonstration
        noise = torch.randn_like(targets)
        times = torch.rand(len(targets), device=targets.device)
        mixtures = torch.lerp(noise, targets, times[:, None, None])
        return nn.functional.mse_loss(self(mixtures, times, context), targets - noise)

    @torch.inference_mode()
    def predict_commands(
        self,
        images: torch.Tensor,
        gripper_states: torch.Tensor,
        noise: torch.Tensor,
    ) -> torch.Tensor:
        context = self.encode(images, gripper_states)
        if self.kind == PolicyKind.REGRESSION:
            times = torch.zeros(len(noise), device=noise.device)
            return self.denormalize(self(torch.zeros_like(noise), times, context))
        # Start at noise, and follow the learned direction in small steps
        chunks = noise
        for step in range(FLOW_STEP_COUNT):
            times = torch.full((len(noise),), step / FLOW_STEP_COUNT).to(noise.device)
            chunks = chunks + self(chunks, times, context) / FLOW_STEP_COUNT
        return self.denormalize(chunks)
