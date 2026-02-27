"""CNN model for MNIST digit recognition."""

import torch
import torch.nn as nn
import torch.nn.functional as F
import cv2
import numpy as np


class MNISTCNN(nn.Module):
    """Simple CNN for 28×28 grayscale digits. Input shape: (1, 1, 28, 28)."""

    def __init__(self) -> None:
        super().__init__()
        self.conv1 = nn.Conv2d(1, 32, kernel_size=3, padding=1)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
        self.pool = nn.MaxPool2d(2, 2)
        self.fc1 = nn.Linear(64 * 7 * 7, 128)
        self.fc2 = nn.Linear(128, 10)
        self.dropout = nn.Dropout(0.25)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.pool(F.relu(self.conv1(x)))
        x = self.pool(F.relu(self.conv2(x)))
        x = x.view(-1, 64 * 7 * 7)
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        return self.fc2(x)


def preprocess_for_cnn(gray_img: np.ndarray) -> torch.Tensor:
    """Resize to 28×28, normalise, return (1,1,28,28) tensor."""
    resized = cv2.resize(gray_img, (28, 28), interpolation=cv2.INTER_AREA)
    normalised = resized.astype(np.float32) / 255.0
    return torch.from_numpy(normalised).unsqueeze(0).unsqueeze(0)
